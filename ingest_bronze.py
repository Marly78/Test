import os
import re
import hashlib
from pathlib import Path
import pandas as pd

# ---------- Configuration ----------
SOURCE_DIR = Path("data/raw")
BRONZE_DIR = Path("data/bronze")
OPERATOR_COLS = ["operateur"]        # <-- adapter au nom réel de la colonne
SALT = os.environ["PIPELINE_SALT"]
SEP = "\x1f"
NULL_MARK = "\x00NULL\x00"

BRONZE_DIR.mkdir(parents=True, exist_ok=True)

# ---------- Utilitaires ----------
def sha256_salted(value: str) -> str:
    return hashlib.sha256((SALT + value).encode("utf-8")).hexdigest()

RE_INT = re.compile(r"^[+-]?\d+$")
RE_FLOAT = re.compile(r"^[+-]?\d+[.,]\d+([eE][+-]?\d+)?$")
RE_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$|^\d{2}/\d{2}/\d{4}$")
RE_DATETIME = re.compile(r"^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}(:\d{2})?")
RE_BOOL = re.compile(r"^(true|false|vrai|faux)$", re.IGNORECASE)

def detect_type(v: str) -> str:
    v = v.strip()
    if v == "":              return "null"
    if RE_INT.match(v):      return "int"
    if RE_FLOAT.match(v):    return "float"
    if RE_DATETIME.match(v): return "datetime"
    if RE_DATE.match(v):     return "date"
    if RE_BOOL.match(v):     return "bool"
    return "string"

def row_hash(row: pd.Series, cols: list[str]) -> str:
    payload = SEP.join(NULL_MARK if row[c] == "" else row[c] for c in cols)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()

# ---------- Ingestion ----------
def ingest(path: Path) -> None:
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    source_cols = list(df.columns)

    # 1. Types détectés sur les valeurs d'origine
    types = {c: df[c].map(detect_type) for c in source_cols}

    # 2. Anonymisation de l'opérateur
    for c in OPERATOR_COLS:
        if c in df.columns:
            df[c] = df[c].map(lambda x: sha256_salted(x) if x != "" else "")

    # 3. Hash de ligne (après anonymisation)
    df["hash"] = df.apply(row_hash, axis=1, cols=source_cols)

    # 4. Chaque colonne suivie de son type
    ordered = []
    for c in source_cols:
        df[f"{c}__type"] = types[c]
        ordered += [c, f"{c}__type"]
    ordered.append("hash")

    out = BRONZE_DIR / f"bronze_{path.stem}.csv"
    df[ordered].to_csv(out, index=False, encoding="utf-8")
    print(f"{path.name} -> {out} ({len(df)} lignes)")

if __name__ == "__main__":
    for f in sorted(SOURCE_DIR.glob("*.csv")):
        ingest(f)