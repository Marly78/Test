# Documentation du script `ingest_bronze.py`

Premier maillon du pipeline : ingestion des données brutes dans le **dataset Bronze** (format CSV, un fichier bronze par fichier source).

## Vue d'ensemble

| Étape | Objectif | Fonction / bloc |
|---|---|---|
| 1 | Configurer le script (chemins, colonne opérateur, salt) | Bloc `Configuration` |
| 2 | Préparer les outils (anonymisation, détection de type, hash de ligne) | Bloc `Utilitaires` |
| 3 | Lire le fichier source sans rien altérer | `ingest()` : lecture |
| 4 | Détecter le type de chaque colonne | `ingest()` : types |
| 5 | Anonymiser la colonne opérateur | `ingest()` : anonymisation |
| 6 | Calculer le hash de chaque ligne | `ingest()` : hash |
| 7 | Ajouter les colonnes techniques (versionnage, traçabilité) | `ingest()` : métadonnées |
| 8 | Assembler et écrire le CSV bronze dans le dossier du batch | `ingest()` : sortie |
| 9 | Lancer le traitement sur tous les fichiers | Bloc `__main__` |

---

## Étape 1 : Configuration

On définit où lire, où écrire, quelle colonne anonymiser et d'où vient le salt.

```python
import os
import re
import hashlib
from pathlib import Path
import pandas as pd

SOURCE_DIR = Path("data/raw")      # dossier des fichiers sources (jamais modifiés)
BRONZE_DIR = Path("data/bronze")   # dossier de sortie : un CSV bronze par source
OPERATOR_COLS = ["operateur"]      # colonne(s) contenant l'opérateur (nom exact à adapter)
SALT = os.environ["PIPELINE_SALT"] # salt lu dans une variable d'environnement, jamais dans le code
SEP = "\x1f"                       # séparateur invisible pour concaténer les colonnes avant hash
NULL_MARK = "\x00NULL\x00"         # marqueur pour distinguer une valeur vide d'un texte

BRONZE_DIR.mkdir(parents=True, exist_ok=True)  # crée le dossier de sortie s'il n'existe pas
```

**Pourquoi :** le salt n'est jamais écrit dans le code ni versionné, ce qui protège l'anonymisation.

---

## Étape 2 : Utilitaires

### 2.1 Anonymisation : `sha256(salt + valeur)`

```python
def sha256_salted(value: str) -> str:
    # On préfixe la valeur par le salt, puis on calcule l'empreinte SHA-256 (64 caractères hex)
    return hashlib.sha256((SALT + value).encode("utf-8")).hexdigest()
```

Même valeur + même salt = même empreinte, ce qui permet de faire des jointures sans exposer l'identité.

### 2.2 Détection du type d'une valeur

```python
RE_INT = re.compile(r"^[+-]?\d+$")                                   # entier : 42, -7
RE_FLOAT = re.compile(r"^[+-]?\d+[.,]\d+([eE][+-]?\d+)?$")           # décimal : 3.14 ou 3,14
RE_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$|^\d{2}/\d{2}/\d{4}$")     # date : 2026-11-26 ou 26/11/2026
RE_DATETIME = re.compile(r"^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}(:\d{2})?")  # date + heure
RE_BOOL = re.compile(r"^(true|false|vrai|faux)$", re.IGNORECASE)     # booléen

def detect_type(v: str) -> str:
    v = v.strip()
    if v == "":              return "null"      # valeur vide
    if RE_INT.match(v):      return "int"
    if RE_FLOAT.match(v):    return "float"
    if RE_DATETIME.match(v): return "datetime"  # testé avant "date" (plus précis)
    if RE_DATE.match(v):     return "date"
    if RE_BOOL.match(v):     return "bool"
    return "string"                             # par défaut : texte
```

### 2.3 Hash de ligne

```python
def row_hash(row: pd.Series, cols: list[str]) -> str:
    # On concatène toutes les colonnes sources de la ligne avec un séparateur,
    # en remplaçant les vides par un marqueur, puis on calcule le SHA-256
    payload = SEP.join(NULL_MARK if row[c] == "" else row[c] for c in cols)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()
```

Le hash est l'empreinte précise de la ligne : si une seule valeur change, le hash change.

---

## Étape 3 : Lecture du fichier source

```python
def ingest(path: Path) -> None:
    # dtype=str : tout est lu en texte, rien n'est converti (zéros initiaux, formats de dates conservés)
    # keep_default_na=False : les cellules vides restent "" au lieu de devenir NaN
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    source_cols = list(df.columns)  # on mémorise les colonnes d'origine
```

> Si le fichier utilise `;` comme séparateur, ajouter `sep=";"`. Si les accents sont mal lus, ajouter `encoding="latin-1"`.

---

## Étape 4 : Détection des types

```python
    # Les types sont détectés sur les valeurs d'ORIGINE, avant anonymisation
    types = {c: df[c].map(detect_type) for c in source_cols}
```

Pour chaque colonne, on obtient une série de types (un par ligne).

---

## Étape 5 : Anonymisation de l'opérateur

```python
    for c in OPERATOR_COLS:
        if c in df.columns:
            # Remplace chaque valeur par sha256(salt + valeur) ; on laisse les vides tels quels
            df[c] = df[c].map(lambda x: sha256_salted(x) if x != "" else "")
```

Après cette étape, plus aucun nom d'opérateur n'apparaît en clair.

---

## Étape 6 : Hash de la ligne

```python
    # Calculé APRÈS l'anonymisation : le hash ne permet donc pas de retrouver la donnée personnelle
    df["hash"] = df.apply(row_hash, axis=1, cols=source_cols)
```

---

## Étape 7 : Colonnes techniques (versionnage et traçabilité)

Le script complet à jour est dans `ingest_bronze.py`. Ces colonnes sont ajoutées **après** le `hash`, sans colonne de type associée (elles ne viennent pas de la source).

| Colonne | Contenu | Utilité |
|---|---|---|
| `_batch_id` | Identifiant de l'exécution, ex : `20261126T143005Z` | Version de l'ingestion, commune à tous les fichiers d'un même lancement |
| `_ingested_at` | Date et heure d'ingestion en UTC (ISO 8601) | Horodatage |
| `_source_file` | Nom du fichier source | Origine de la ligne |
| `_source_file_hash` | SHA-256 du fichier source entier | Détecter une source modifiée entre deux ingestions |
| `_source_row_number` | Numéro de ligne dans la source (à partir de 1) | Retrouver la ligne d'origine |
| `_pipeline_version` | Version du script, ex : `1.0.0` | Savoir quel code a produit la donnée |

```python
PIPELINE_VERSION = "1.0.0"
BATCH_ID = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")   # calculé une seule fois

df["_batch_id"] = BATCH_ID
df["_ingested_at"] = INGESTED_AT
df["_source_file"] = path.name
df["_source_file_hash"] = file_sha256(path)
df["_source_row_number"] = range(1, len(df) + 1)
df["_pipeline_version"] = PIPELINE_VERSION
```

**Règle importante :** le `hash` de ligne est calculé uniquement sur les colonnes sources. Les colonnes techniques n'y entrent pas, sinon la même ligne aurait un hash différent à chaque ingestion et le dédoublonnage deviendrait impossible.

**Dossier par exécution :** les fichiers sont écrits dans `data/bronze/<batch_id>/`, ce qui conserve l'historique au lieu d'écraser les résultats précédents.

```
data/bronze/
├── 20261126T143005Z/
│   └── bronze_releves_incidents.csv
└── 20261127T090012Z/
    └── bronze_releves_incidents.csv
```

---

## Étape 8 : Assemblage et écriture

```python
    ordered = []
    for c in source_cols:
        df[f"{c}__type"] = types[c]      # colonne de type placée juste après sa colonne source
        ordered += [c, f"{c}__type"]
    ordered.append("hash")               # le hash est la dernière colonne

    out = BRONZE_DIR / f"bronze_{path.stem}.csv"
    df[ordered].to_csv(out, index=False, encoding="utf-8")
    print(f"{path.name} -> {out} ({len(df)} lignes)")  # message de suivi
```

**Résultat attendu** pour un fichier `age, ville, operateur` :

```
age,age__type,ville,ville__type,operateur,operateur__type,hash,_batch_id,_ingested_at,_source_file,_source_file_hash,_source_row_number,_pipeline_version
42,int,Paris,string,9f86d0...,string,ab12c3...,20261126T143005Z,2026-11-26T14:30:05+00:00,fichier.csv,c0ffee...,1,1.0.0
```

---

## Étape 9 : Lancement sur tous les fichiers

```python
if __name__ == "__main__":
    # Traite chaque CSV du dossier source, dans l'ordre alphabétique
    for f in sorted(SOURCE_DIR.glob("*.csv")):
        ingest(f)
```

---

## Exécution sous Windows (PowerShell)

```powershell
# 1. Activer l'environnement virtuel (le préfixe (.ven) ou (.venv) doit apparaître)
.ven\Scripts\Activate.ps1

# 2. Définir le salt dans CE terminal (à refaire à chaque nouvelle session)
$env:PIPELINE_SALT="un_texte_long_et_secret_123"

# 3. Lancer le script
python ingest_bronze.py
```

## Vérifications du résultat

- Chaque colonne source est suivie de `<colonne>__type`.
- La colonne opérateur contient 64 caractères hexadécimaux.
- La colonne `hash` suit la dernière colonne de type, puis viennent les 6 colonnes techniques `_batch_id` à `_pipeline_version`.
- Le nombre de lignes est identique à la source :

```powershell
(Import-Csv data\raw\fichier.csv).Count
(Import-Csv data\bronze\bronze_fichier.csv).Count
```

## Choix de conception à justifier

| Choix | Justification |
|---|---|
| Lecture tout en texte | Aucune altération de la donnée brute (principe Bronze) |
| Hash calculé après anonymisation | Le hash ne permet pas de retrouver l'opérateur par force brute |
| Salt en variable d'environnement | Le secret n'est ni dans le code ni dans Git |
| Même salt à chaque exécution | Garantit des empreintes stables et des jointures possibles |
| Hash déterministe | Ingestion idempotente : même entrée, même sortie |
| Typage réel reporté à la couche Silver | Le Bronze reste fidèle à la source |
| Colonnes techniques hors du hash | Le hash reste stable entre deux ingestions de la même ligne |
| Un dossier par `_batch_id` | Historique conservé, aucune ingestion écrasée |
| Hash du fichier source | Permet de savoir si la source a changé |
