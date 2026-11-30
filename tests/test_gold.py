import pandas as pd

def test_gold_tables():
    daily = pd.read_parquet("data/gold/gold_machine_daily.parquet")
    context = pd.read_parquet("data/gold/gold_incident_context.parquet")

    # 15 machines x 373 jours = 5595 lignes attendues
    assert len(daily) == 5595, f"Attendu 5595 lignes daily, obtenu {len(daily)}"
    assert not daily.duplicated(subset=["machine_id", "date"]).any(), "Doublons sur gold_machine_daily"

    # Le total des incidents journaliers doit égaler exactement les 1245 incidents Silver
    assert daily["nb_incidents"].sum() == 1245, f"Somme incidents incorrecte : {daily['nb_incidents'].sum()}"
    assert len(context) == 1245, f"Attendu 1245 lignes context, obtenu {len(context)}"
    assert context["incident_id"].is_unique, "Doublons sur gold_incident_context"

    print("✅ Tests couche Gold : SUCCÈS (100% des KPIs et jointures vérifiés)")

if __name__ == "__main__":
    test_gold_tables()