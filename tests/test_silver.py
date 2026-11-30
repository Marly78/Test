import pandas as pd

def test_silver_incidents():
    df = pd.read_parquet("data/silver/silver_incidents.parquet")
    assert len(df) == 1245, f"Attendu 1245 lignes, obtenu {len(df)}"
    assert df["incident_id"].is_unique, "Doublons détectés sur incident_id"
    assert df["incident_timestamp"].isna().sum() == 0, "Timestamps nuls détectés"
    assert set(df["machine_id"].unique()) == {f"MACH-{i:02d}" for i in range(1, 16)}
    print("✅ Tests silver_incidents : SUCCÈS")

def test_silver_telemetry():
    df = pd.read_parquet("data/silver/silver_telemetry.parquet")
    assert len(df) == 134280, f"Attendu 134280 lignes, obtenu {len(df)}"
    assert not df.duplicated(subset=["machine_id", "timestamp"]).any(), "Doublons détectés sur (machine_id, timestamp)"
    assert (df["pieces_produced"] >= 0).all(), "Valeurs négatives sur pieces_produced"
    print("✅ Tests silver_telemetry : SUCCÈS")

if __name__ == "__main__":
    test_silver_incidents()
    test_silver_telemetry()