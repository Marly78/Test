# Profil du Bronze : `bronze_telemetry.csv`

## 1. Entrée figée

| Élément | Valeur |
|---|---|
| Fichier | `data/bronze/bronze_telemetry.csv` |
| Taille | 23239629 octets |
| Empreinte SHA-256 du fichier | `812a669a96f993bb7d2365ee1ee49059d41149a9e6910a61ade39d7f870f1388` |
| Lignes | 135626 |
| Colonnes sources détectées | 7 |

## 2. Colonnes : types, valeurs manquantes, plages

| Colonne | Type dominant | Répartition des types | Nulls | Valeurs distinctes | Plage / remarques |
|---|---|---|---|---|---|
| `machine_id` | string | string: 135626 | 0 (0.0%) | 15 | - |
| `timestamp` | datetime | datetime: 135626 | 0 (0.0%) | 8952 | du 2025-06-01 00:00 au 2026-06-08 23:00 (UTC supposé) |
| `temperature_c` | float | float: 134732 | 894 (0.7%) | 18312 | min 32 / médiane 48.055 / max 80 |
| `pressure_bar` | float | float: 134631 | 995 (0.7%) | 10708 | min 159.982 / médiane 199.866 / max 215.814 |
| `voltage_mean_v` | float | float: 135626 | 0 (0.0%) | 4392 | min 220.9 / médiane 227.42 / max 242 |
| `rotation_mean_rpm` | float | float: 134668 | 958 (0.7%) | 27474 | min 1100 / médiane 1590.37 / max 1900 |
| `pieces_produced` | int | int: 135626 | 0 (0.0%) | 115 | min 0 / médiane 49 / max 114 |

## 3. Doublons techniques

| Mesure | Valeur |
|---|---|
| Lignes dont le `hash` apparaît plusieurs fois | 0 |
| Copies excédentaires (lignes - hash distincts) | 0 |

Un même `hash` signifie des colonnes sources identiques : copie technique probable. Deux lectures voisines ne sont pas des doublons : la clé métier reste à valider avec le métier.

## 4. Où se concentrent les valeurs manquantes

Top 10 des valeurs de `machine_id` par nombre de nulls :

| machine_id | temperature_c | pressure_bar | rotation_mean_rpm | lignes |
|---|---|---|---|---|
| MACH-09 | 65 | 114 | 39 | 9048 |
| MACH-10 | 25 | 85 | 99 | 9043 |
| MACH-04 | 49 | 53 | 105 | 9042 |
| MACH-13 | 61 | 109 | 37 | 9043 |
| MACH-07 | 51 | 92 | 63 | 9034 |
| MACH-11 | 110 | 56 | 39 | 9040 |
| MACH-15 | 63 | 57 | 85 | 9037 |
| MACH-01 | 44 | 66 | 77 | 9033 |
| MACH-03 | 55 | 52 | 80 | 9054 |
| MACH-06 | 43 | 72 | 71 | 9049 |

## 5. Suite

- Valider avec le métier le grain, la clé, les unités et le sens des `null` (contrat de données).
- Ne rien supprimer ni imputer avant ce contrat : `dropna()` et `drop_duplicates()` sont à éviter à ce stade.
