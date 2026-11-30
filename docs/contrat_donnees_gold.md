# Contrat de Données — Couche Gold (`gold_machine_daily` & `gold_incident_context`)

* **Statut :** Version 1.0 (Implémentée et testée)
* **Date de mise à jour :** 30/11/2026
* **Sources Silver :** `data/silver/silver_incidents.parquet` et `data/silver/silver_telemetry.parquet`

---

## 1. Objectif de la couche Gold
La couche Gold croise les relevés télémétriques horaires et les déclarations d'incidents pour fournir des tables directement exploitables par les outils BI et l'analyse de maintenance prédictive.

---

## 2. Table 1 : `gold_machine_daily`

### 2.1. Grain et Clé Primaire
* **Fichier cible :** `data/gold/gold_machine_daily.parquet`
* **Grain :** **1 ligne = 1 machine × 1 journée calendaire** (5 595 lignes = 15 machines × 373 jours).
* **Clé Primaire (PK) :** `(machine_id, date)`

### 2.2. Dictionnaire et Règles de Calcul

| Colonne | Type | Nullable | Règle d'agrégation / Source |
| :--- | :--- | :--- | :--- |
| `machine_id` | `STRING` | Non (PK) | Identifiant de la machine (`MACH-01` à `MACH-15`). |
| `date` | `TIMESTAMP` | Non (PK) | Troncature à la journée (`00:00:00`) de `telemetry.timestamp`. |
| `heures_relevees` | `INT` | Non | `COUNT(timestamp)` sur la journée (24h attendues par jour complet). |
| `total_pieces` | `INT` | Non | `SUM(pieces_produced)` sur la journée. |
| `temp_moy_c` | `DOUBLE` | Oui | `AVG(temperature_c)` sur les relevés non nuls du jour. |
| `temp_max_c` | `DOUBLE` | Oui | `MAX(temperature_c)` sur la journée. |
| `pression_moy_bar` | `DOUBLE` | Oui | `AVG(pressure_bar)` sur les relevés non nuls du jour. |
| `pression_min_bar` | `DOUBLE` | Oui | `MIN(pressure_bar)` sur la journée. |
| `tension_moy_v` | `DOUBLE` | Non | `AVG(voltage_mean_v)` sur la journée. |
| `rotation_moy_rpm` | `DOUBLE` | Oui | `AVG(rotation_mean_rpm)` sur les relevés non nuls du jour. |
| `nb_incidents` | `INT` | Non | `COUNT(incident_id)` du jour (`0` si aucun incident). |
| `severite_max` | `INT` | Oui | `MAX(severity)` du jour (`NULL` si `nb_incidents = 0`). |
| `nb_arrets_urgence` | `INT` | Non | `SUM(type_arret_urgence)` du jour (`0` par défaut). |
| `nb_surchauffes` | `INT` | Non | `SUM(type_surchauffe)` du jour (`0` par défaut). |

---

## 3. Table 2 : `gold_incident_context`

### 3.1. Grain et Clé Primaire
* **Fichier cible :** `data/gold/gold_incident_context.parquet`
* **Grain :** **1 ligne = 1 incident déclaré enrichi par le contexte télémétrique à l'heure `H` et `H-1`** (1 245 lignes).
* **Clé Primaire (PK) :** `incident_id`

### 3.2. Règles de Jointure Temporelle
* Chaque incident (`incident_timestamp` à la minute près) est rattaché :
  1. Au relevé télémétrique de l'heure courante `heure_h = FLOOR(incident_timestamp, 'hour')`.
  2. Au relevé télémétrique de l'heure précédente `heure_h_moins_1 = heure_h - 1h`.
* **Indicateurs de dérive calculés :**
  * `delta_temp_c = temp_c_h0 - temp_c_h_minus_1` (variation de température juste avant l'incident).
  * `delta_pression_bar = pression_bar_h0 - pression_bar_h_minus_1` (chute ou pic de pression).

---

## 4. Contrôles de Qualité Gold (`tests/test_gold.py`)
1. **Complétude calendaire :** Vérification stricte des `5 595` lignes sur `gold_machine_daily`.
2. **Conservation des événements :** `SUM(gold_machine_daily.nb_incidents) == COUNT(silver_incidents) == 1 245`.
3. **Intégrité des jointures :** `COUNT(gold_incident_context) == 1 245` (aucune duplication lors des jointures `LEFT JOIN` sur la télémétrie).