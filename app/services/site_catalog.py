import json
from functools import lru_cache
from pathlib import Path

from app.schemas.enumeration import SiteRule

# app/services/site_catalog.py -> raíz del proyecto es parents[2]
SITES_FILE = Path(__file__).resolve().parents[2] / "data" / "sites.json"


def load_sites(path: Path = SITES_FILE) -> list[SiteRule]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    return [SiteRule.model_validate(item) for item in raw["sites"]]


@lru_cache
def get_sites() -> list[SiteRule]:
    """Carga la configuración una sola vez por proceso."""
    return load_sites()