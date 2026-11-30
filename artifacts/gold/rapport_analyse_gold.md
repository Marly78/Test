# Rapport d'Analyse Exploratoire — Couche Gold

## 1. Vue d'ensemble du parc (15 machines sur 373 jours)
* **Production totale cumulée :** 6,651,882 pièces
* **Nombre total d'incidents :** 1,245 événements (dont 19 arrêts d'urgence)
* **Taux moyen global :** 1.87 incidents pour 10 000 pièces produites

## 2. Classement des machines (Top critique -> plus fiable)

| machine_id   |   total_pieces |   nb_incidents |   nb_arrets_urgence |   temp_moy_c |   pression_moy_bar |   incidents_pour_10k_pieces |
|:-------------|---------------:|---------------:|--------------------:|-------------:|-------------------:|----------------------------:|
| MACH-03      |         589270 |            200 |                   1 |      53.4456 |            199.076 |                        3.39 |
| MACH-13      |         381050 |            194 |                   0 |      51.2122 |            199.148 |                        5.09 |
| MACH-01      |         322049 |            130 |                   1 |      49.5032 |            199.53  |                        4.04 |
| MACH-09      |         445013 |             78 |                   1 |      47.8316 |            199.936 |                        1.75 |
| MACH-10      |         329483 |             78 |                   2 |      47.2868 |            199.547 |                        2.37 |
| MACH-08      |         484021 |             74 |                   1 |      49.9905 |            199.931 |                        1.53 |
| MACH-14      |         499728 |             74 |                   0 |      47.3345 |            199.585 |                        1.48 |
| MACH-05      |         579001 |             70 |                   6 |      49.1631 |            200.102 |                        1.21 |
| MACH-06      |         565251 |             69 |                   0 |      46.4256 |            199.747 |                        1.22 |
| MACH-15      |         431322 |             63 |                   2 |      48.6565 |            199.747 |                        1.46 |
| MACH-12      |         350665 |             57 |                   2 |      46.9119 |            200.102 |                        1.63 |
| MACH-11      |         419331 |             51 |                   0 |      48.5968 |            199.767 |                        1.22 |
| MACH-04      |         317270 |             41 |                   2 |      45.6165 |            199.953 |                        1.29 |
| MACH-07      |         600862 |             35 |                   0 |      46.0806 |            200.291 |                        0.58 |
| MACH-02      |         337566 |             31 |                   1 |      44.7184 |            200.108 |                        0.92 |

## 3. Corrélation Capteurs & Causes Racines (`H` vs `H-1`)
* **Surchauffes (`type_surchauffe`) :** Variation moyenne de température `delta_temp_c` = **+0.32 °C** (contre **+0.20 °C** pour les autres incidents).
* **Baisses de pression (`type_baisse_pression`) :** Variation moyenne de pression `delta_pression_bar` = **-1.17 bar** (contre **-0.01 bar** pour les autres incidents).

## 4. Visualisations générées
* `artifacts/gold/01_incidents_vs_production.png`
* `artifacts/gold/02_typologie_et_shifts.png`
