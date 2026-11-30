# Pipeline Data Engineering — Architecture Médaillon (Bronze -> Silver -> Gold)

Ce projet implémente un pipeline complet de traitement, de contrôle qualité et d'agrégation de données industrielles (relevés télémétriques horaires et déclarations d'incidents sur un parc de 15 machines).

## Architecture du Projet

- `config/silver_config.json` : Paramètres externalisés (chemins, bornes, dédoublonnage)
- `data/bronze/` : Fichiers CSV sources bruts (ignorés par Git)
- `data/silver/` : Tables Parquet nettoyées et dédoublonnées
- `data/quarantine/` : Lignes rejetées avec motif (`_reject_reason`)
- `data/gold/` : Tables analytiques finales (KPIs & contexte pannes)
- `docs/` : Fiche de cadrage (`fiche_guide.md`), contrats Silver et Gold
- `scripts/generer_fiche.py` : Script d'audit automatique Bronze -> Fiche du guide
- `src/transform_silver.py` : Pipeline Bronze -> Silver + Quarantaine
- `src/build_gold.py` : Pipeline Silver -> Gold
- `tests/` : Tests automatisés de qualité (`test_silver.py` et `test_gold.py`)

## Exécution du Pipeline

### 1. Prérequis
```powershell
.\.venv\Scripts\Activate.ps1
uv pip install pandas pyarrow
```

### 2. Transformation Bronze -> Silver
```powershell
python src\transform_silver.py
python tests\test_silver.py
```
- **silver_incidents** : 1 245 lignes valides, 0 rejet.
- **silver_telemetry** : 135 626 lignes brutes -> **134 280 lignes uniques** (1 346 doublons nettoyés).

### 3. Construction Silver -> Gold
```powershell
python src\build_gold.py
python tests\test_gold.py
```
- **gold_machine_daily** : 5 595 lignes (15 machines x 373 jours) avec KPIs de production et incidents.
- **gold_incident_context** : 1 245 incidents enrichis avec les capteurs à H et H-1 (`delta_temp_c`, `delta_pression_bar`).
