# Fiche du guide — Cadrage des données (Pré-contrat Silver)

## Dataset : incidents
* **Fichier source :** C:/Users/mauri/projet1/data/bronze/bronze_releves_incidents.csv (1245 lignes)
* **Grain supposé :** 1 ligne = 1 incident déclaré sur une machine à une date et heure données.
* **Clé candidate testée :** ['incident_id'] → **✅ UNIQUE**

### 1. Inventaire et constats objectifs (issus des données)

| Colonne | Type déclaré | Nulls | Constats observés | Règle / Seuil / Unité (À valider) |
| :--- | :--- | :--- | :--- | :--- |
| incident_id | string | 0 | De INC-000001 à INC-001245 (1245 uniques) | [À VALIDER MÉTIER] |
| date | date | 0 | De 2025-06-01 à 2026-06-08 (353 uniques) | [À VALIDER MÉTIER] |
| time | string | 0 | De 00:06 à 23:55 (620 uniques) | [À VALIDER MÉTIER] |
| operator_name | string | 0 | Modalités (15) : Lucas Bernard, Hugo Thomas, Sophie Leclerc, Marie Dupont, Chloé Robert, Camille Martin, Nathan Richard, Emma Dubois, Jules Moreau, Pierre Martin, Antoine Moreau, Sarah Leroy, Julie Petit, Enzo Durand, Lina Petit | [À VALIDER MÉTIER] |
| machine_id | string | 0 | Modalités (15) : MACH-06, MACH-15, MACH-10, MACH-14, MACH-01, MACH-13, MACH-03, MACH-07, MACH-12, MACH-05, MACH-04, MACH-08, MACH-11, MACH-09, MACH-02 | [À VALIDER MÉTIER] |
| severity | int | 0 | Min: 2 / Max: 5 | [À VALIDER MÉTIER] |
| operator_badge | string | 0 | Modalités (10) : OP1002, OP1004, OP1006, OP1001, OP1005, OP1003, OP1010, OP1007, OP1009, OP1008 | [À VALIDER MÉTIER] |
| comment | string | 0 | De alarme capteur à échauffement bobinage moteur (46 uniques) | [À VALIDER MÉTIER] |
| shift | string | 0 | Modalités (3) : nuit, apres-midi, matin | [À VALIDER MÉTIER] |
| type_surchauffe | int | 0 | Min: 0 / Max: 1 | [À VALIDER MÉTIER] |
| type_baisse_pression | int | 0 | Min: 0 / Max: 1 | [À VALIDER MÉTIER] |
| type_vibration | int | 0 | Min: 0 / Max: 1 | [À VALIDER MÉTIER] |
| type_bruit_mecanique | int | 0 | Min: 0 / Max: 1 | [À VALIDER MÉTIER] |
| type_surconsommation | int | 0 | Min: 0 / Max: 1 | [À VALIDER MÉTIER] |
| type_blocage_mecanique | int | 0 | Min: 0 / Max: 1 | [À VALIDER MÉTIER] |
| type_alarme_capteur | int | 0 | Min: 0 / Max: 1 | [À VALIDER MÉTIER] |
| type_arret_urgence | int | 0 | Min: 0 / Max: 1 | [À VALIDER MÉTIER] |
| type_defaut_qualite | int | 0 | Min: 0 / Max: 1 | [À VALIDER MÉTIER] |
| hash | str | 0 | De 000de4fccf2ea8a9af681e0477111636e4bc1dc084e7d350929d0d40cb4a473a à ffefcaef3f3adda4db8135af534725e6d71c9b3feb7fa1c11b7b28ecfb467612 (1245 uniques) | [À VALIDER MÉTIER] |

### 2. Questions à trancher avec le formateur / métier
* **Temps & Fuseau :** Les horodatages représentent-ils l'instant de mesure réel ou l'ingestion ? Quel fuseau horaire (UTC ou Europe/Paris) ?
* **Clé & Doublons :** Confirmer l'unicité stricte.
* **Plages impossibles :** Quelles sont les bornes physiquement impossibles pour chaque mesure (sans supprimer les vraies pannes) ?
* **Provenance :** Confirmer l'ajout technique de _source_file, _source_row_number, _batch_id à l'ingestion.

---
## Dataset : telemetry
* **Fichier source :** C:/Users/mauri/projet1/data/bronze/bronze_telemetry.csv (135626 lignes)
* **Grain supposé :** 1 ligne = 1 relevé horaire des paramètres physiques et de production par machine.
* **Clé candidate testée :** ['machine_id', 'timestamp'] → **❌ ÉCHEC (1346 doublons)**

### 1. Inventaire et constats objectifs (issus des données)

| Colonne | Type déclaré | Nulls | Constats observés | Règle / Seuil / Unité (À valider) |
| :--- | :--- | :--- | :--- | :--- |
| machine_id | string | 0 | Modalités (15) : MACH-01, MACH-02, MACH-03, MACH-04, MACH-05, MACH-06, MACH-07, MACH-08, MACH-09, MACH-10, MACH-11, MACH-12, MACH-13, MACH-14, MACH-15 | [À VALIDER MÉTIER] |
| timestamp | datetime | 0 | De 2025-06-01 00:00:00 à 2026-06-08 23:00:00 (8952 uniques) | [À VALIDER MÉTIER] |
| temperature_c | float | 894 | Min: 32.0 / Max: 80.0 | [À VALIDER MÉTIER] |
| pressure_bar | float | 995 | Min: 159.982 / Max: 215.814 | [À VALIDER MÉTIER] |
| voltage_mean_v | float | 0 | Min: 220.9 / Max: 242.0 | [À VALIDER MÉTIER] |
| rotation_mean_rpm | float | 958 | Min: 1100.0 / Max: 1900.0 | [À VALIDER MÉTIER] |
| pieces_produced | int | 0 | Min: 0 / Max: 114 | [À VALIDER MÉTIER] |
| hash | str | 0 | De 0000272059c7c747b25e0093a5768e2d8942f233caf264fbb251f6b335db8fcf à ffffbb171f7c5aa96991d7cf5d34aa51914b983500a2e878d2f6d4eea61a0da2 (135626 uniques) | [À VALIDER MÉTIER] |

### 2. Questions à trancher avec le formateur / métier
* **Temps & Fuseau :** Les horodatages représentent-ils l'instant de mesure réel ou l'ingestion ? Quel fuseau horaire (UTC ou Europe/Paris) ?
* **Clé & Doublons :** Comment traiter les 1346 doublons sur ['machine_id', 'timestamp'] (garder dernière ligne, moyenne, rejet) ?
* **Plages impossibles :** Quelles sont les bornes physiquement impossibles pour chaque mesure (sans supprimer les vraies pannes) ?
* **Provenance :** Confirmer l'ajout technique de _source_file, _source_row_number, _batch_id à l'ingestion.

---
