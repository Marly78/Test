# Profil du Bronze : `bronze_releves_incidents.csv`

## 1. Entrée figée

| Élément | Valeur |
|---|---|
| Fichier | `data/bronze/bronze_releves_incidents.csv` |
| Taille | 337444 octets |
| Empreinte SHA-256 du fichier | `c7c1ecb0918a5f6df9fbac55fdc2adcfa1ab80b64288ff038c17add9d0b5d19f` |
| Lignes | 1245 |
| Colonnes sources détectées | 18 |

## 2. Colonnes : types, valeurs manquantes, plages

| Colonne | Type dominant | Répartition des types | Nulls | Valeurs distinctes | Plage / remarques |
|---|---|---|---|---|---|
| `incident_id` | string | string: 1245 | 0 (0.0%) | 1245 | - |
| `date` | date | date: 1245 | 0 (0.0%) | 353 | du 2025-06-01 00:00 au 2026-06-08 00:00 (UTC supposé) |
| `time` | string | string: 1245 | 0 (0.0%) | 620 | - |
| `operator_name` | string | string: 1245 | 0 (0.0%) | 15 | - |
| `machine_id` | string | string: 1245 | 0 (0.0%) | 15 | - |
| `severity` | int | int: 1245 | 0 (0.0%) | 4 | min 2 / médiane 3 / max 5 |
| `operator_badge` | string | string: 1245 | 0 (0.0%) | 10 | - |
| `comment` | string | string: 1245 | 0 (0.0%) | 46 | - |
| `shift` | string | string: 1245 | 0 (0.0%) | 3 | - |
| `type_surchauffe` | int | int: 1245 | 0 (0.0%) | 2 | min 0 / médiane 0 / max 1 |
| `type_baisse_pression` | int | int: 1245 | 0 (0.0%) | 2 | min 0 / médiane 0 / max 1 |
| `type_vibration` | int | int: 1245 | 0 (0.0%) | 2 | min 0 / médiane 0 / max 1 |
| `type_bruit_mecanique` | int | int: 1245 | 0 (0.0%) | 2 | min 0 / médiane 0 / max 1 |
| `type_surconsommation` | int | int: 1245 | 0 (0.0%) | 2 | min 0 / médiane 0 / max 1 |
| `type_blocage_mecanique` | int | int: 1245 | 0 (0.0%) | 2 | min 0 / médiane 0 / max 1 |
| `type_alarme_capteur` | int | int: 1245 | 0 (0.0%) | 2 | min 0 / médiane 0 / max 1 |
| `type_arret_urgence` | int | int: 1245 | 0 (0.0%) | 2 | min 0 / médiane 0 / max 1 |
| `type_defaut_qualite` | int | int: 1245 | 0 (0.0%) | 2 | min 0 / médiane 0 / max 1 |

## 3. Doublons techniques

| Mesure | Valeur |
|---|---|
| Lignes dont le `hash` apparaît plusieurs fois | 0 |
| Copies excédentaires (lignes - hash distincts) | 0 |

Un même `hash` signifie des colonnes sources identiques : copie technique probable. Deux lectures voisines ne sont pas des doublons : la clé métier reste à valider avec le métier.

## 4. Où se concentrent les valeurs manquantes

Aucune valeur manquante.

## 5. Suite

- Valider avec le métier le grain, la clé, les unités et le sens des `null` (contrat de données).
- Ne rien supprimer ni imputer avant ce contrat : `dropna()` et `drop_duplicates()` sont à éviter à ce stade.
