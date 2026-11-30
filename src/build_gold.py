import pandas as pd

def build_gold():
    print("=== Démarrage du pipeline Silver -> Gold ===")
    df_inc = pd.read_parquet("data/silver/silver_incidents.parquet")
    df_tel = pd.read_parquet("data/silver/silver_telemetry.parquet")

    # -------------------------------------------------------------------------
    # TABLE 1 : gold_machine_daily (Grain : 1 machine x 1 jour)
    # -------------------------------------------------------------------------
    df_tel["date"] = df_tel["timestamp"].dt.floor("D")
    df_inc["date"] = df_inc["incident_timestamp"].dt.floor("D")

    agg_tel = df_tel.groupby(["machine_id", "date"], as_index=False).agg(
        heures_relevees=("timestamp", "count"),
        total_pieces=("pieces_produced", "sum"),
        temp_moy_c=("temperature_c", "mean"),
        temp_max_c=("temperature_c", "max"),
        pression_moy_bar=("pressure_bar", "mean"),
        pression_min_bar=("pressure_bar", "min"),
        tension_moy_v=("voltage_mean_v", "mean"),
        rotation_moy_rpm=("rotation_mean_rpm", "mean"),
    )

    agg_inc = df_inc.groupby(["machine_id", "date"], as_index=False).agg(
        nb_incidents=("incident_id", "count"),
        severite_max=("severity", "max"),
        nb_arrets_urgence=("type_arret_urgence", "sum"),
        nb_surchauffes=("type_surchauffe", "sum"),
    )

    gold_daily = pd.merge(agg_tel, agg_inc, on=["machine_id", "date"], how="left")
    gold_daily["nb_incidents"] = gold_daily["nb_incidents"].fillna(0).astype(int)
    gold_daily["nb_arrets_urgence"] = gold_daily["nb_arrets_urgence"].fillna(0).astype(int)
    gold_daily["nb_surchauffes"] = gold_daily["nb_surchauffes"].fillna(0).astype(int)

    gold_daily.to_parquet("data/gold/gold_machine_daily.parquet", index=False)
    print(f"[GOLD 1] gold_machine_daily : {len(gold_daily)} lignes générées")

    # -------------------------------------------------------------------------
    # TABLE 2 : gold_incident_context (Grain : 1 incident avec capteurs H et H-1)
    # -------------------------------------------------------------------------
    df_inc["heure_h"] = df_inc["incident_timestamp"].dt.floor("h")
    df_inc["heure_h_moins_1"] = df_inc["heure_h"] - pd.Timedelta(hours=1)

    cols_capteurs = [
        "machine_id", "timestamp", "temperature_c", "pressure_bar",
        "voltage_mean_v", "rotation_mean_rpm", "pieces_produced"
    ]
    tel_h = df_tel[cols_capteurs].rename(columns={
        "timestamp": "heure_h",
        "temperature_c": "temp_c_h0",
        "pressure_bar": "pression_bar_h0",
        "voltage_mean_v": "tension_v_h0",
        "rotation_mean_rpm": "rotation_rpm_h0",
        "pieces_produced": "pieces_h0"
    })
    tel_h1 = df_tel[cols_capteurs].rename(columns={
        "timestamp": "heure_h_moins_1",
        "temperature_c": "temp_c_h_minus_1",
        "pressure_bar": "pression_bar_h_minus_1",
        "voltage_mean_v": "tension_v_h_minus_1",
        "rotation_mean_rpm": "rotation_rpm_h_minus_1",
        "pieces_produced": "pieces_h_minus_1"
    })

    gold_context = (
        df_inc.drop(columns=["date"])
        .merge(tel_h, on=["machine_id", "heure_h"], how="left")
        .merge(tel_h1, on=["machine_id", "heure_h_moins_1"], how="left")
    )

    # Calcul des variations (delta H - H-1) pour faciliter l'analyse des dérives
    gold_context["delta_temp_c"] = gold_context["temp_c_h0"] - gold_context["temp_c_h_minus_1"]
    gold_context["delta_pression_bar"] = gold_context["pression_bar_h0"] - gold_context["pression_bar_h_minus_1"]

    gold_context.to_parquet("data/gold/gold_incident_context.parquet", index=False)
    print(f"[GOLD 2] gold_incident_context : {len(gold_context)} lignes générées")
    print("=== Pipeline Gold terminé avec succès ===")

if __name__ == "__main__":
    build_gold()