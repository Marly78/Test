import os
import pandas as pd

def analyser_et_formater(chemin_csv, nom_dataset, cle_candidate, grain_suppose):
    if not os.path.exists(chemin_csv):
        return f"## Dataset : {nom_dataset}\n⚠️ Fichier introuvable : {chemin_csv}\n\n"

    df = pd.read_csv(chemin_csv)
    cols_donnees = [c for c in df.columns if not c.endswith("__type")]
    df_clean = df[cols_donnees]

    nb_lignes = len(df_clean)
    nb_cles_uniques = len(df_clean.drop_duplicates(subset=cle_candidate))
    doublons = nb_lignes - nb_cles_uniques
    statut_cle = "✅ UNIQUE" if doublons == 0 else f"❌ ÉCHEC ({doublons} doublons)"

    lignes_colonnes = []
    for col in cols_donnees:
        serie = df_clean[col]
        type_col = df[f"{col}__type"].iloc[0] if f"{col}__type" in df.columns else str(serie.dtype)
        nulls = int(serie.isna().sum())

        if pd.api.types.is_numeric_dtype(serie):
            obs = f"Min: {serie.min()} / Max: {serie.max()}"
        elif serie.nunique() <= 15:
            vals = ", ".join(map(str, serie.dropna().unique().tolist()))
            obs = f"Modalités ({serie.nunique()}) : {vals}"
        else:
            obs = f"De {serie.dropna().min()} à {serie.dropna().max()} ({serie.nunique()} uniques)"

        lignes_colonnes.append(f"| {col} | {type_col} | {nulls} | {obs} | [À VALIDER MÉTIER] |")

    tableau_cols = "\n".join(lignes_colonnes)

    return f"""## Dataset : {nom_dataset}
* **Fichier source :** {chemin_csv} ({nb_lignes} lignes)
* **Grain supposé :** {grain_suppose}
* **Clé candidate testée :** {cle_candidate} → **{statut_cle}**

### 1. Inventaire et constats objectifs (issus des données)

| Colonne | Type déclaré | Nulls | Constats observés | Règle / Seuil / Unité (À valider) |
| :--- | :--- | :--- | :--- | :--- |
{tableau_cols}

### 2. Questions à trancher avec le formateur / métier
* **Temps & Fuseau :** Les horodatages représentent-ils l'instant de mesure réel ou l'ingestion ? Quel fuseau horaire (UTC ou Europe/Paris) ?
* **Clé & Doublons :** {"Confirmer l'unicité stricte." if doublons == 0 else f"Comment traiter les {doublons} doublons sur {cle_candidate} (garder dernière ligne, moyenne, rejet) ?"}
* **Plages impossibles :** Quelles sont les bornes physiquement impossibles pour chaque mesure (sans supprimer les vraies pannes) ?
* **Provenance :** Confirmer l'ajout technique de _source_file, _source_row_number, _batch_id à l'ingestion.

---
"""

CONFIG_DATASETS = [
    {
        "chemin": "C:/Users/mauri/projet1/data/bronze/bronze_releves_incidents.csv",
        "nom": "incidents",
        "cle": ["incident_id"],
        "grain": "1 ligne = 1 incident déclaré sur une machine à une date et heure données."
    },
    {
        "chemin": "C:/Users/mauri/projet1/data/bronze/bronze_telemetry.csv",
        "nom": "telemetry",
        "cle": ["machine_id", "timestamp"],
        "grain": "1 ligne = 1 relevé horaire des paramètres physiques et de production par machine."
    }
]
FICHIER_SORTIE = "docs/fiche_guide.md"

contenu_md = "# Fiche du guide — Cadrage des données (Pré-contrat Silver)\n\n"
for ds in CONFIG_DATASETS:
    contenu_md += analyser_et_formater(ds["chemin"], ds["nom"], ds["cle"], ds["grain"])

os.makedirs(os.path.dirname(FICHIER_SORTIE), exist_ok=True)
with open(FICHIER_SORTIE, "w", encoding="utf-8") as f:
    f.write(contenu_md)

print(f"✅ Fiche générée avec succès dans : {FICHIER_SORTIE}")
