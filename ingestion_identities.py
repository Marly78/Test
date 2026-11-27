# %% [markdown]
# # Ingestion – carte d'identité des fichiers CSV
# Structure attendue (le notebook / script est à la racine du projet) :
#
# ```
# projet1/
# ├── datas/                  <- releves_incidents.csv, telemetry.csv
# ├── artifacts/ingestion/identities/AAAAMMJJ/   <- généré
# └── ingestion_identities.py (ou notebook)
# ```
# Chaque cellule `# %%` peut être copiée telle quelle dans une cellule de Notebook.

# %% Imports et configuration
# Module standard pour lire/analyser les fichiers CSV (détection du séparateur)
import csv
# Classe datetime pour horodater le début/fin de traitement et nommer les fichiers
from datetime import datetime
# Pathlib pour manipuler les chemins de façon portable (Windows/Linux)
from pathlib import Path

# Pandas pour charger les CSV et calculer les statistiques
import pandas as pd

# On essaie d'utiliser l'emplacement du script comme racine du projet
try:  # __file__ n'existe pas dans un Notebook
    # Racine du projet = dossier qui contient ce script
    ROOT = Path(__file__).resolve().parent
# Dans un Notebook, __file__ est indéfini : on bascule sur le répertoire courant
except NameError:
    # Racine du projet = dossier de travail courant du Notebook
    ROOT = Path.cwd()

# Dossier contenant les fichiers sources (datas, à la racine du projet)
DATAS_DIR = ROOT / "datas"
# Dossier de base où seront écrites les cartes d'identité
IDENTITIES_DIR = ROOT / "artifacts" / "ingestion" / "identities"

# Séparateurs possibles : virgule, point-virgule, tabulation, barre verticale
CANDIDATE_DELIMITERS = [",", ";", "\t", "|"]
# Encodages testés dans l'ordre, avec le libellé affiché dans la carte d'identité
CANDIDATE_ENCODINGS = [
    ("utf-8-sig", "UTF8 (BOM)"),
    ("utf-8", "UTF8"),
    ("cp1252", "Windows-1252 (Latin)"),
    ("iso-8859-1", "ISO8859-1 (Latin)"),
]
# Nombre d'octets lus pour détecter le séparateur (inutile de lire tout le fichier)
SAMPLE_SIZE = 64 * 1024


# %% Fonctions : fichier, encodage, séparateur
# Convertit une taille en octets vers une unité lisible
def human_size(num_bytes: int) -> str:
    """Taille lisible : 9999.99 [o | Ko | Mo | Go | To]."""
    # On travaille en flottant pour pouvoir diviser et garder les décimales
    size = float(num_bytes)
    # On parcourt les unités de la plus petite à la plus grande
    for unit in ["o", "Ko", "Mo", "Go"]:
        # Si la taille tient dans l'unité courante (< 1024), on s'arrête là
        if size < 1024:
            # Retourne la taille avec 2 décimales et son unité
            return f"{size:.2f} {unit}"
        # Sinon on passe à l'unité supérieure (1 Ko = 1024 o, etc.)
        size /= 1024
    # Si aucune unité précédente ne convient, la taille est exprimée en To
    return f"{size:.2f} To"


# Détermine l'encodage du fichier (UTF-8, Latin, ...)
def detect_charset(path: Path) -> tuple[str, str]:
    """Retourne (encodage python, libellé affiché).

    On teste le fichier ENTIER : un décodage réussi sur un simple échantillon
    pourrait masquer un caractère invalide plus loin dans le fichier.
    """
    # Lit tout le fichier en octets bruts (sans décodage)
    raw = path.read_bytes()
    # Si le fichier commence par la signature BOM UTF-8 (EF BB BF)...
    if raw.startswith(b"\xef\xbb\xbf"):
        # ... on retourne directement "utf-8-sig" et son libellé
        return CANDIDATE_ENCODINGS[0]
    # Sinon, on teste chaque encodage candidat (hors BOM) dans l'ordre
    for enc, label in CANDIDATE_ENCODINGS[1:]:
        # On tente de décoder le fichier complet avec cet encodage
        try:
            # Si le décodage réussit sans erreur, c'est l'encodage retenu
            raw.decode(enc)
            # Retourne l'encodage et son libellé
            return enc, label
        # Si des octets sont invalides pour cet encodage...
        except UnicodeDecodeError:
            # ... on passe au candidat suivant
            continue
    # Aucun encodage n'a fonctionné : repli sur latin-1 (accepte tous les octets)
    return "latin-1", "Latin (par défaut)"


# Détermine le caractère séparateur de colonnes du CSV
def detect_delimiter(path: Path, encoding: str) -> str:
    """Détecte le séparateur (',', ';', tabulation, '|')."""
    # Ouvre le fichier en lecture avec l'encodage détecté (newline="" requis par csv)
    with open(path, "r", encoding=encoding, newline="") as f:
        # Lit uniquement le début du fichier pour l'analyse
        sample = f.read(SAMPLE_SIZE)
    # Première tentative : laisser le Sniffer du module csv deviner le séparateur
    try:
        # Analyse l'échantillon en limitant le choix aux séparateurs candidats
        return csv.Sniffer().sniff(sample, delimiters="".join(CANDIDATE_DELIMITERS)).delimiter
    # Si le Sniffer n'arrive pas à conclure...
    except csv.Error:
        # Repli : séparateur le plus fréquent dans la ligne d'en-tête
        # Récupère la première ligne (l'en-tête), ou une chaîne vide si échantillon vide
        header = sample.splitlines()[0] if sample else ""
        # Retourne le séparateur candidat qui apparaît le plus souvent dans l'en-tête
        return max(CANDIDATE_DELIMITERS, key=header.count)


# Charge le CSV complet dans un DataFrame pandas
def load_csv(path: Path, encoding: str, delimiter: str) -> pd.DataFrame:
    """Charge tout en texte (dtype=str) : l'inférence de type est faite par nos soins."""
    # Lit le CSV : tout en texte, et sans convertir "NA"/"null" en valeurs manquantes
    return pd.read_csv(
        path, sep=delimiter, encoding=encoding, dtype=str, keep_default_na=False
        # Remplace ensuite uniquement les cellules vides par des valeurs manquantes (NA)
    ).replace("", pd.NA)


# %% Fonctions : inférence de type
# Indique si une colonne est un identifiant
def _is_identity(name: str, s: pd.Series) -> bool:
    """IDENTITY : nom se terminant par 'id' ou colonne 100 % unique non numérique."""
    # Nom de colonne en minuscules pour une comparaison insensible à la casse
    lname = name.lower()
    # Si la colonne s'appelle "id" ou finit par "_id"...
    if lname == "id" or lname.endswith("_id"):
        # ... c'est un identifiant
        return True
    # Sinon : identifiant si toutes les valeurs sont uniques ET non toutes numériques
    return s.is_unique and pd.to_numeric(s, errors="coerce").isna().any()


# Déduit le type d'une colonne à partir de son nom et de ses valeurs
def infer_type(name: str, series: pd.Series) -> str:
    """IDENTITY | INTEGER | FLOAT | DATETIME | DATE | TIME | TEXT."""
    # Ne garde que les valeurs renseignées (on ignore les cellules vides)
    s = series.dropna()
    # Si la colonne est entièrement vide...
    if s.empty:
        # ... on la signale comme vide
        return "EMPTY"
    # Si la colonne ressemble à un identifiant...
    if _is_identity(name, s):
        # ... son type est IDENTITY
        return "IDENTITY"

    # Tente de convertir les valeurs en nombres (les non-numériques deviennent NaN)
    num = pd.to_numeric(s, errors="coerce")
    # Si TOUTES les valeurs sont numériques...
    if num.notna().all():
        # ... entier si aucune décimale ni notation scientifique, sinon flottant
        return "INTEGER" if (num % 1 == 0).all() and not s.str.contains(r"[.,eE]").any() else "FLOAT"

    # Heure seule (HH:MM ou HH:MM:SS)
    # Si toutes les valeurs ont la forme d'une heure...
    if s.str.fullmatch(r"\d{1,2}:\d{2}(:\d{2})?").all():
        # ... le type est TIME
        return "TIME"

    # Dates : YYYY-MM-DD[ HH:MM[:SS]] ou JJ/MM/AAAA[ HH:MM[:SS]]
    # Vrai si toutes les valeurs sont au format ISO (AAAA-MM-JJ, heure optionnelle)
    iso = s.str.fullmatch(r"\d{4}-\d{2}-\d{2}( \d{2}:\d{2}(:\d{2})?)?").all()
    # Vrai si toutes les valeurs sont au format français (JJ/MM/AAAA, heure optionnelle)
    fr = s.str.fullmatch(r"\d{2}/\d{2}/\d{4}( \d{2}:\d{2}(:\d{2})?)?").all()
    # Si la colonne est entièrement au format ISO ou français...
    if iso or fr:
        # Vrai si au moins une valeur contient une partie horaire (présence de ":")
        has_time = s.str.contains(":").any()
        # DATETIME si une heure est présente, sinon DATE
        return "DATETIME" if has_time else "DATE"

    # Aucun des cas précédents : la colonne est du texte libre
    return "TEXT"


# Convertit une colonne texte DATE/DATETIME/TIME en vraies dates pandas
def parse_dates(series: pd.Series, col_type: str) -> pd.Series:
    """Convertit une colonne DATE / DATETIME / TIME en valeurs comparables."""
    # Ignore les valeurs manquantes
    s = series.dropna()
    # Cas d'une colonne d'heures seules
    if col_type == "TIME":
        # Format avec secondes si toutes les valeurs ont 2 ":", sinon HH:MM
        fmt = "%H:%M:%S" if s.str.count(":").eq(2).all() else "%H:%M"
        # Convertit les heures en objets datetime
        return pd.to_datetime(s, format=fmt)
    # Si les dates sont au format français JJ/MM/...
    if s.str.fullmatch(r"\d{2}/\d{2}/.*").all():
        # Conversion en précisant que le jour vient en premier
        return pd.to_datetime(s, dayfirst=True, format="mixed")
    # Sinon (format ISO) : conversion standard
    return pd.to_datetime(s, format="mixed")


# %% Fonctions : statistiques
# Calcule min/max (et moyenne/médiane) des colonnes numériques et date
def column_stats(df: pd.DataFrame, types: dict[str, str]) -> list[dict]:
    """Min / Max (+ Mean / Median pour les numériques) des colonnes numériques et date."""
    # Liste qui accumulera une ligne de statistiques par colonne concernée
    stats = []
    # Parcourt chaque colonne avec son type inféré
    for col, t in types.items():
        # Cas des colonnes numériques
        if t in ("INTEGER", "FLOAT"):
            # Convertit en nombres et retire les valeurs manquantes
            num = pd.to_numeric(df[col], errors="coerce").dropna()
            # Ajoute min, max, moyenne et médiane de la colonne
            stats.append({
                "col": col, "type": t,
                "min": num.min(), "max": num.max(),
                "mean": num.mean(), "median": num.median(),
            })
        # Cas des colonnes date / date-heure / heure
        elif t in ("DATE", "DATETIME", "TIME"):
            # Convertit les textes en vraies dates
            d = parse_dates(df[col], t)
            # Format d'affichage adapté au type de la colonne
            fmt = {"DATE": "%Y-%m-%d", "DATETIME": "%Y-%m-%d %H:%M:%S", "TIME": "%H:%M:%S"}[t]
            # Ajoute min et max seulement (pas de moyenne/médiane pour les dates)
            stats.append({
                "col": col, "type": t,
                "min": d.min().strftime(fmt), "max": d.max().strftime(fmt),
                "mean": None, "median": None,
            })
    # Retourne la liste des statistiques
    return stats


# Formate une valeur pour l'affichage dans le tableau markdown
def _fmt(value) -> str:
    # Valeur absente (ex. moyenne d'une date) : cellule vide
    if value is None:
        return ""
    # Texte (dates déjà formatées) : renvoyé tel quel
    if isinstance(value, str):
        return value
    # Nombre à décimales : 3 décimales max sans zéros inutiles ; entier : sans décimale
    return f"{value:.3f}".rstrip("0").rstrip(".") if value % 1 else f"{int(value)}"


# %% Fonctions : génération du markdown
# Assemble le contenu markdown de la carte d'identité
def build_identity_markdown(path, size, begin, end, charset, df, types, stats) -> str:
    # Construit la liste des lignes du document
    lines = [
        # Titre du document
        f"# Carte d'identité : {path.name}",
        "",
        # Chemin complet du fichier source
        f"- **Source** : {path.resolve()}",
        # Taille du fichier en unité lisible
        f"- **Filesize** : {human_size(size)}",
        # Heure de début du traitement
        f"- **ProcessBeginAt** : {begin:%H:%M:%S}",
        # Heure de fin du traitement
        f"- **ProcessEndAt** : {end:%H:%M:%S}",
        # Encodage détecté
        f"- **Charset** : {charset}",
        # Nombre de lignes de données (en-tête exclu)
        f"- **Rows Number** : {len(df)}",
        # Nombre de colonnes
        f"- **Cols Number** : {df.shape[1]}",
        "",
        "## Column list",
        "",
        # En-tête du tableau des colonnes
        "| Colname | Infered Type |",
        "| ------- | ------------ |",
        # Une ligne de tableau par colonne : nom et type inféré
        *[f"| {c} | {t} |" for c, t in types.items()],
        "",
        "## Statistiques (colonnes numériques et date)",
        "",
        # En-tête du tableau des statistiques
        "| Col name | Min value | Max value | Mean value | Median value |",
        "| -------- | --------- | --------- | ---------- | ------------ |",
        # Une ligne de tableau par colonne numérique ou date
        *[
            f"| {s['col']} | {_fmt(s['min'])} | {_fmt(s['max'])} | {_fmt(s['mean'])} | {_fmt(s['median'])} |"
            for s in stats
        ],
        "",
    ]
    # Joint toutes les lignes en un seul texte séparé par des retours à la ligne
    return "\n".join(lines)


# %% Fonction principale : traiter un fichier
# Enchaîne toutes les étapes pour un CSV et écrit sa carte d'identité
def process_file(path: Path, out_dir: Path) -> Path:
    # Mémorise l'heure de début du traitement
    begin = datetime.now()

    # Taille du fichier en octets
    size = path.stat().st_size
    # Détecte l'encodage (valeur technique et libellé affichable)
    encoding, charset_label = detect_charset(path)
    # Détecte le séparateur de colonnes
    delimiter = detect_delimiter(path, encoding)
    # Charge le CSV dans un DataFrame
    df = load_csv(path, encoding, delimiter)

    # Infère le type de chaque colonne : {nom_colonne: type}
    types = {col: infer_type(col, df[col]) for col in df.columns}
    # Calcule les statistiques des colonnes numériques et date
    stats = column_stats(df, types)

    # Mémorise l'heure de fin du traitement
    end = datetime.now()
    # Génère le texte markdown de la carte d'identité
    markdown = build_identity_markdown(path, size, begin, end, charset_label, df, types, stats)

    # Crée le dossier de sortie (et ses parents) s'il n'existe pas encore
    out_dir.mkdir(parents=True, exist_ok=True)
    # Nom du fichier de sortie : <nom_source>_HHMMSS.md
    out_file = out_dir / f"{path.stem}_{begin:%H%M%S}.md"
    # Écrit le markdown dans le fichier de sortie, en UTF-8
    out_file.write_text(markdown, encoding="utf-8")
    # Affiche un récapitulatif du traitement dans la console
    print(f"{path.name}: séparateur={delimiter!r}, encodage={charset_label} -> {out_file}")
    # Retourne le chemin du fichier généré
    return out_file


# %% Exécution
# Lance le traitement si le script est exécuté directement ou depuis un Notebook
if __name__ == "__main__" or "get_ipython" in globals():
    # Dossier de sortie du jour : identities/AAAAMMJJ
    today_dir = IDENTITIES_DIR / f"{datetime.now():%Y%m%d}"
    # Boucle sur les deux fichiers à traiter
    for filename in ["releves_incidents.csv", "telemetry.csv"]:
        # Génère la carte d'identité de chaque fichier dans le dossier du jour
        process_file(DATAS_DIR / filename, today_dir)
