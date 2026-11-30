"""
Étape A du guide Bronze -> Silver : photographier le Bronze.

Lecture seule : aucune donnée n'est modifiée, rien n'est supprimé.
Pour chaque CSV Bronze, produit un rapport Markdown dans
artifacts/silver/profil_bronze/<date>/ avec uniquement des agrégats
(comptages, taux, min/max), jamais de valeurs ligne à ligne.

Usage :
    python profile_bronze.py                  # tous les CSV de data/bronze
    python profile_bronze.py data/bronze/x.csv
"""
import hashlib
import sys
from datetime import date
from pathlib import Path

import pandas as pd

BRONZE_ROOT = Path("data/bronze")
OUT_DIR = Path("artifacts/silver/profil_bronze") / date.today().isoformat()
TOP_N = 10

KNOWN_TYPES = {
    "int", "integer", "float", "double", "decimal", "date", "datetime",
    "timestamp", "bool", "boolean", "string", "str", "text", "null", "none",
}


# ---------- Utilitaires ----------
def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def read_bronze(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    if df.shape[1] == 1:  # mauvais séparateur probable
        df = pd.read_csv(path, dtype=str, keep_default_na=False, sep=";")
    return df


def md_table(headers: list[str], rows: list[list]) -> str:
    out = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    for r in rows:
        out.append("| " + " | ".join(str(x) for x in r) + " |")
    return "\n".join(out)


def is_type_column(df: pd.DataFrame, col: str) -> bool:
    if col.endswith("__type"):
        return True
    vals = set(df[col].str.strip().str.lower().unique())
    return bool(vals) and vals <= KNOWN_TYPES


def find_pairs(df: pd.DataFrame) -> list[tuple[str, str]]:
    """Associe chaque colonne source à la colonne de type qui la suit."""
    cols = list(df.columns)
    pairs = []
    for prev, col in zip(cols, cols[1:]):
        if prev == "hash" or prev.startswith("_") or prev.endswith("__type"):
            continue
        if is_type_column(df, col):
            pairs.append((prev, col))
    return pairs


def to_numeric(s: pd.Series) -> pd.Series:
    return pd.to_numeric(s.str.strip().str.replace(",", ".", regex=False), errors="coerce")


# ---------- Profil d'une colonne ----------
def profile_column(df: pd.DataFrame, src: str, typ: str):
    s = df[src]
    t = df[typ].str.strip().str.lower()
    is_null = (t == "null") | (s.str.strip() == "")
    nulls = int(is_null.sum())
    counts = t[~is_null].value_counts()
    dominant = counts.index[0] if len(counts) else "null"
    dist = ", ".join(f"{k}: {v}" for k, v in counts.items()) or "-"

    extra = ""
    non_null = s[~is_null]
    if dominant in ("int", "float", "integer", "double", "decimal") and len(non_null):
        num = to_numeric(non_null)
        bad = int(num.isna().sum())
        if num.notna().any():
            extra = f"min {num.min():g} / médiane {num.median():g} / max {num.max():g}"
        if bad:
            extra += f" ; {bad} valeur(s) non numérique(s)"
    elif dominant in ("date", "datetime", "timestamp") and len(non_null):
        slash = non_null.str.contains("/", regex=False).any()
        ts = pd.to_datetime(non_null, errors="coerce", utc=True, format="mixed", dayfirst=slash)
        bad = int(ts.isna().sum())
        if ts.notna().any():
            extra = f"du {ts.min():%Y-%m-%d %H:%M} au {ts.max():%Y-%m-%d %H:%M} (UTC supposé)"
        if bad:
            extra += f" ; {bad} horodatage(s) invalide(s)"
        if slash:
            extra += " ; format jj/mm/aaaa lu en jour d'abord, à confirmer"

    row = [
        f"`{src}`",
        dominant,
        dist,
        f"{nulls} ({nulls / len(df):.1%})" if len(df) else "0",
        non_null.nunique(),
        extra or "-",
    ]
    return row, is_null, len(counts) > 1


# ---------- Rapport d'un fichier ----------
def profile_file(path: Path) -> None:
    df = read_bronze(path)
    n = len(df)
    pairs = find_pairs(df)

    lines = [f"# Profil du Bronze : `{path.name}`", ""]
    lines += ["## 1. Entrée figée", ""]
    entree = [
        ["Fichier", f"`{path.as_posix()}`"],
        ["Taille", f"{path.stat().st_size} octets"],
        ["Empreinte SHA-256 du fichier", f"`{file_sha256(path)}`"],
        ["Lignes", n],
        ["Colonnes sources détectées", len(pairs)],
    ]
    if "_batch_id" in df.columns:
        entree.append(["Lot(s) `_batch_id`", ", ".join(sorted(df["_batch_id"].unique()))])
    if "_source_file" in df.columns:
        entree.append(["Fichier(s) source", ", ".join(sorted(df["_source_file"].unique()))])
    lines += [md_table(["Élément", "Valeur"], entree), ""]

    if not pairs:
        lines += ["Aucune paire colonne / colonne de type détectée : vérifier le format du fichier.", ""]
        write_report(path, lines)
        return

    # Colonnes
    rows, masks, mixed = [], {}, []
    for src, typ in pairs:
        row, is_null, is_mixed = profile_column(df, src, typ)
        rows.append(row)
        masks[src] = is_null
        if is_mixed:
            mixed.append(src)
    lines += ["## 2. Colonnes : types, valeurs manquantes, plages", ""]
    lines += [md_table(
        ["Colonne", "Type dominant", "Répartition des types", "Nulls", "Valeurs distinctes", "Plage / remarques"],
        rows), ""]
    if mixed:
        lines += ["**Types mélangés** (à traiter en Silver, ni `0` ni suppression silencieuse) : "
                  + ", ".join(f"`{c}`" for c in mixed), ""]

    # Doublons
    lines += ["## 3. Doublons techniques", ""]
    if "hash" in df.columns:
        copies = n - df["hash"].nunique()
        in_groups = int(df["hash"].duplicated(keep=False).sum())
        lines += [md_table(
            ["Mesure", "Valeur"],
            [["Lignes dont le `hash` apparaît plusieurs fois", in_groups],
             ["Copies excédentaires (lignes - hash distincts)", copies]]), ""]
        lines += ["Un même `hash` signifie des colonnes sources identiques : copie technique probable. "
                  "Deux lectures voisines ne sont pas des doublons : la clé métier reste à valider avec le métier.", ""]
    else:
        lines += ["Pas de colonne `hash` : doublons non mesurables.", ""]

    # Concentration des nulls par machine
    machine_col = next((c for c, _ in pairs if "machine" in c.lower()), None)
    with_nulls = {c: m for c, m in masks.items() if m.any() and c != machine_col}
    lines += ["## 4. Où se concentrent les valeurs manquantes", ""]
    if machine_col and with_nulls:
        g = pd.DataFrame(with_nulls).groupby(df[machine_col]).sum()
        g["lignes"] = df.groupby(machine_col).size()
        g["total_nulls"] = g.drop(columns="lignes").sum(axis=1)
        g = g.sort_values("total_nulls", ascending=False).head(TOP_N)
        cols = [c for c in g.columns if c != "total_nulls"]
        lines += [f"Top {TOP_N} des valeurs de `{machine_col}` par nombre de nulls :", ""]
        lines += [md_table([machine_col] + cols,
                           [[idx] + [int(g.loc[idx, c]) for c in cols] for idx in g.index]), ""]
    elif with_nulls:
        lines += ["Aucune colonne machine détectée : voir les taux par colonne en section 2 ; "
                  "croiser ensuite par machine, capteur et période.", ""]
    else:
        lines += ["Aucune valeur manquante.", ""]

    lines += ["## 5. Suite", "",
              "- Valider avec le métier le grain, la clé, les unités et le sens des `null` (contrat de données).",
              "- Ne rien supprimer ni imputer avant ce contrat : `dropna()` et `drop_duplicates()` sont à éviter à ce stade.",
              ""]
    write_report(path, lines)


def write_report(path: Path, lines: list[str]) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out = OUT_DIR / f"profil_{path.stem}.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"{path.name} -> {out}")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        targets = [Path(a) for a in sys.argv[1:]]
    else:
        targets = sorted(BRONZE_ROOT.rglob("*.csv"))
    if not targets:
        print("Aucun CSV trouvé dans data/bronze.")
    for f in targets:
        profile_file(f)
