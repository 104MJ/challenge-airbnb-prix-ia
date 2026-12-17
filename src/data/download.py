"""Téléchargement des fichiers listings.csv.gz listés dans config/sources.yaml.

Usage :
    python -m src.data.download                 # toutes les villes, toutes les dates
    python -m src.data.download --city lyon     # une seule ville
    python -m src.data.download --dry-run       # affiche ce qui serait téléchargé
"""

import argparse
import time
from pathlib import Path
from urllib.parse import quote

import requests
import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = PROJECT_ROOT / "config" / "sources.yaml"
RAW_DIR = PROJECT_ROOT / "data" / "raw"


def load_sources(config_path: Path = CONFIG_PATH) -> dict:
    """Lit le fichier de configuration des sources."""
    with open(config_path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def build_url(base_url: str, city_path: str, date: str, file: str) -> str:
    """Construit l'URL d'un fichier, en encodant les accents (pyrénées)."""
    return f"{base_url}/{quote(city_path)}/{date}/{file}"


def raw_path(city: str, date: str) -> Path:
    """Chemin local d'un fichier : data/raw/<city>/<date>/listings.csv.gz."""
    return RAW_DIR / city / date / "listings.csv.gz"


def list_files(sources: dict, city: str | None = None) -> list[tuple[str, str, str]]:
    """Liste (ville, date, url) pour toutes les dates de la configuration."""
    files = []
    for name, info in sources["cities"].items():
        if city and name != city:
            continue
        for date in info["dates"]:
            url = build_url(sources["base_url"], info["path"], date, sources["file"])
            files.append((name, date, url))
    return files


def download_file(url: str, target: Path, retries: int = 3) -> None:
    """Télécharge url vers target, via un fichier .part renommé à la fin."""
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_name(target.name + ".part")
    for attempt in range(1, retries + 1):
        try:
            with requests.get(url, stream=True, timeout=60) as resp:
                resp.raise_for_status()
                with open(tmp, "wb") as f:
                    for chunk in resp.iter_content(chunk_size=1 << 20):
                        f.write(chunk)
            tmp.replace(target)
            return
        except requests.RequestException:
            if attempt == retries:
                tmp.unlink(missing_ok=True)
                raise
            time.sleep(5 * attempt)


def main() -> None:
    parser = argparse.ArgumentParser(description="Télécharge les données Inside Airbnb.")
    parser.add_argument("--city", help="ne télécharger qu'une ville (ex. lyon)")
    parser.add_argument("--dry-run", action="store_true", help="afficher sans télécharger")
    args = parser.parse_args()

    files = list_files(load_sources(), args.city)
    todo = [f for f in files if not raw_path(f[0], f[1]).exists()]
    print(f"{len(files)} fichiers configurés, {len(files) - len(todo)} déjà présents, {len(todo)} à télécharger.")

    failed = []
    for i, (city, date, url) in enumerate(todo, start=1):
        print(f"[{i}/{len(todo)}] {city} {date}", flush=True)
        if args.dry_run:
            continue
        try:
            download_file(url, raw_path(city, date))
        except requests.RequestException as e:
            failed.append((city, date, str(e)))
            print(f"  échec : {e}")

    if failed:
        print(f"{len(failed)} échecs. Relancer la commande pour réessayer :")
        for city, date, err in failed:
            print(f"  {city} {date} : {err}")
    else:
        print("Terminé.")


if __name__ == "__main__":
    main()
