import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

sns.set_theme(style="whitegrid")

def analyser_gold():
    print("=== Démarrage de l'analyse exploratoire Gold ===")
    daily = pd.read_parquet("data/gold/gold_machine_daily.parquet")
    ctx = pd.read_parquet("data/gold/gold_incident_context.parquet")

    # 1. KPIs par machine
    kpi_machine = daily.groupby("machine_id", as_index=False).agg(
        total_pieces=("total_pieces", "sum"),
        nb_incidents=("nb_incidents", "sum"),
        nb_arrets_urgence=("nb_arrets_urgence", "sum"),
        temp_moy_c=("temp_moy_c", "mean"),
        pression_moy_bar=("pression_moy_bar", "mean"),
    ).sort_values("nb_incidents", ascending=False)

    kpi_machine["incidents_pour_10k_pieces"] = (
        kpi_machine["nb_incidents"] / kpi_machine["total_pieces"] * 10000
    ).round(2)

    # 2. Répartition par type d'incident
    cols_types = [c for c in ctx.columns if c.startswith("type_")]
    stats_types = ctx[cols_types].sum().sort_values(ascending=False)

    # 3. Analyse des dérives capteurs (H vs H-1) selon le type d'incident
    derive_surchauffe = ctx[ctx["type_surchauffe"] == True]["delta_temp_c"].mean()
    derive_normale_temp = ctx[ctx["type_surchauffe"] == False]["delta_temp_c"].mean()

    derive_pression = ctx[ctx["type_baisse_pression"] == True]["delta_pression_bar"].mean()
    derive_normale_pres = ctx[ctx["type_baisse_pression"] == False]["delta_pression_bar"].mean()

    # -------------------------------------------------------------------------
    # GRAPHIQUE 1 : Incidents vs Production par Machine
    # -------------------------------------------------------------------------
    fig, ax1 = plt.subplots(figsize=(12, 5))
    sns.barplot(data=kpi_machine, x="machine_id", y="nb_incidents", color="#d9534f", ax=ax1, label="Incidents")
    ax1.set_ylabel("Nombre total d'incidents", color="#d9534f", fontweight="bold")
    ax1.set_xlabel("Machine")
    ax1.tick_params(axis="x", rotation=45)

    ax2 = ax1.twinx()
    sns.lineplot(data=kpi_machine, x="machine_id", y="total_pieces", color="#0275d8", marker="o", ax=ax2, label="Pièces produites")
    ax2.set_ylabel("Total pièces produites", color="#0275d8", fontweight="bold")
    ax2.grid(False)

    plt.title("Parc Machines : Volume d'incidents vs Production totale")
    fig.tight_layout()
    plt.savefig("artifacts/gold/01_incidents_vs_production.png", dpi=150)
    plt.close()

    # -------------------------------------------------------------------------
    # GRAPHIQUE 2 : Typologie des incidents et répartition par poste (shift)
    # -------------------------------------------------------------------------
    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    stats_types.index = [c.replace("type_", "") for c in stats_types.index]
    sns.barplot(x=stats_types.values, y=stats_types.index, palette="viridis", ax=axes[0])
    axes[0].set_title("Nombre d'occurrences par type d'incident")
    axes[0].set_xlabel("Nombre d'incidents")

    sns.countplot(data=ctx, x="shift", hue="severity", palette="YlOrRd", ax=axes[1])
    axes[1].set_title("Incidents par équipe (shift) et sévérité")
    axes[1].set_xlabel("Poste de travail")
    axes[1].set_ylabel("Nombre d'incidents")

    fig.tight_layout()
    plt.savefig("artifacts/gold/02_typologie_et_shifts.png", dpi=150)
    plt.close()

    # -------------------------------------------------------------------------
    # RAPPORT MARKDOWN : Synthèse des résultats Gold
    # -------------------------------------------------------------------------
    rapport = f"""# Rapport d'Analyse Exploratoire — Couche Gold

## 1. Vue d'ensemble du parc (15 machines sur 373 jours)
* **Production totale cumulée :** {daily['total_pieces'].sum():,} pièces
* **Nombre total d'incidents :** {len(ctx):,} événements (dont {ctx['type_arret_urgence'].sum()} arrêts d'urgence)
* **Taux moyen global :** {(len(ctx) / daily['total_pieces'].sum() * 10000):.2f} incidents pour 10 000 pièces produites

## 2. Classement des machines (Top critique -> plus fiable)

{kpi_machine.to_markdown(index=False)}

## 3. Corrélation Capteurs & Causes Racines (`H` vs `H-1`)
* **Surchauffes (`type_surchauffe`) :** Variation moyenne de température `delta_temp_c` = **{derive_surchauffe:+.2f} °C** (contre **{derive_normale_temp:+.2f} °C** pour les autres incidents).
* **Baisses de pression (`type_baisse_pression`) :** Variation moyenne de pression `delta_pression_bar` = **{derive_pression:+.2f} bar** (contre **{derive_normale_pres:+.2f} bar** pour les autres incidents).

## 4. Visualisations générées
* `artifacts/gold/01_incidents_vs_production.png`
* `artifacts/gold/02_typologie_et_shifts.png`
"""
    with open("artifacts/gold/rapport_analyse_gold.md", "w", encoding="utf-8") as f:
        f.write(rapport)

    print("✅ Rapport généré : artifacts/gold/rapport_analyse_gold.md")
    print("✅ Graphiques générés dans : artifacts/gold/")

if __name__ == "__main__":
    analyser_gold()
