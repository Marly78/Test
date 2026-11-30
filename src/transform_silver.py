import json
import os
from datetime import datetime, timezone
import pandas as pd

with open("config/silver_config.json", "r", encoding="utf-8") as f:
    CFG = json.load(f)

INGESTED_AT = datetime.now(timezone.utc).isoformat()
BATCH_ID = CFG["batch_id"]


def preparer_bronze(chemin_csv):
    df = pd.read_csv(chemin_csv)
    df["_source_file"] = os.path.basename(chemin_csv)
    df["_source_row_number"] = range(1, len(df) + 1)
    df["_batch_id"] = BATCH_ID
    df["_ingested_at"] = INGESTED_AT

    cols_utiles = [c for c in df.columns if not c.endswith("__type")]
    df = df[cols_utiles].copy()

    if "hash" in df.columns:
        df = df.rename(columns={"hash": "source_hash"})
    return df


def traiter_incidents():
    conf = CFG["incidents"]
    df = preparer_bronze(conf["source_path"])
    rejets = []

    masque_pk = df["incident_id"].notna() & df["incident_id"].astype(str).str.match(r"^INC-\d{6}$")
    rejets.append((~masque_pk, "PK incident_id invalide ou nulle"))

    ts = pd.to_datetime(df["date"].astype(str) + " " + df["time"].astype(str), errors="coerce")
    df["incident_timestamp"] = ts
    rejets.append((ts.isna(), "Horodatage date/time invalide"))

    masque_shift = df["shift"].isin(conf["valid_shifts"])
    rejets.append((~masque_shift, "Valeur shift non autorisée"))

    masque_sev = df["severity"].between(conf["severity_min"], conf["severity_max"])
    rejets.append((~masque_sev, "Severity hors bornes"))

    cols_type = [c for c in df.columns if c.startswith("type_")]
    for col in cols_type:
        masque_bool = df[col].isin([0, 1])
        rejets.append((~masque_bool, f"Valeur non binaire sur {col}"))

    df["_reject_reason"] = ""
    for masque_err, motif in rejets:
        df.loc[masque_err, "_reject_reason"] += motif + "; "

    df_quarantine = df[df["_reject_reason"] != ""].copy()
    df_silver = df[df["_reject_reason"] == ""].drop(columns=["_reject_reason", "date", "time"]).copy()

    for col in cols_type:
        df_silver[col] = df_silver[col].astype(bool)

    avant_dedup = len(df_silver)
    df_silver = df_silver.sort_values("_source_row_number").drop_duplicates(subset=["incident_id"], keep="last")
    doublons_ecartes = avant_dedup - len(df_silver)

    df_silver.to_parquet(conf["silver_path"], index=False)
    df_quarantine.to_csv(conf["quarantine_path"], index=False)

    print(f"[INCIDENTS] Bronze: {len(df)} | Silver: {len(df_silver)} | Quarantaine: {len(df_quarantine)} | Doublons PK écartés: {doublons_ecartes}")


def traiter_telemetry():
    conf = CFG["telemetry"]
    df = preparer_bronze(conf["source_path"])
    rejets = []

    masque_mach = df["machine_id"].notna() & df["machine_id"].astype(str).str.match(r"^MACH-\d{2}$")
    rejets.append((~masque_mach, "machine_id invalide"))

    ts = pd.to_datetime(df["timestamp"], errors="coerce")
    df["timestamp"] = ts
    masque_heure_pile = ts.notna() & (ts.dt.minute == 0) & (ts.dt.second == 0)
    rejets.append((~masque_heure_pile, "timestamp invalide ou non aligné à l'heure pile"))

    for col, bornes in conf["bounds"].items():
        valide = df[col].isna() | df[col].between(bornes["min"], bornes["max"])
        rejets.append((~valide, f"{col} hors plage physique [{bornes['min']}, {bornes['max']}]"))

    df["_reject_reason"] = ""
    for masque_err, motif in rejets:
        df.loc[masque_err, "_reject_reason"] += motif + "; "

    df_quarantine = df[df["_reject_reason"] != ""].copy()
    df_silver = df[df["_reject_reason"] == ""].drop(columns=["_reject_reason"]).copy()

    avant_dedup = len(df_silver)
    df_silver = df_silver.sort_values("_source_row_number")
    if conf["dedup_strategy"] == "keep_last":
        df_silver = df_silver.drop_duplicates(subset=["machine_id", "timestamp"], keep="last")
    elif conf["dedup_strategy"] == "keep_first":
        df_silver = df_silver.drop_duplicates(subset=["machine_id", "timestamp"], keep="first")

    doublons_ecartes = avant_dedup - len(df_silver)

    df_silver.to_parquet(conf["silver_path"], index=False)
    df_quarantine.to_csv(conf["quarantine_path"], index=False)

    print(f"[TELEMETRY] Bronze: {len(df)} | Silver: {len(df_silver)} | Quarantaine: {len(df_quarantine)} | Doublons PK écartés: {doublons_ecartes}")


if __name__ == "__main__":
    print("=== Démarrage du pipeline Bronze -> Silver ===")
    traiter_incidents()
    traiter_telemetry()
    print("=== Pipeline terminé avec succès ===")