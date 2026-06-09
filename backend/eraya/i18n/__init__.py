"""i18n loader — reads JSON files per language, falls back to English."""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

_I18N_DIR = Path(__file__).parent
_cache: dict = {}


@lru_cache(maxsize=32)
def _load(lang: str) -> dict:
    path = _I18N_DIR / f"{lang}.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {}


def t(key: str, lang: str = "en") -> str:
    """Translate key to lang, fall back to English."""
    strings = _load(lang)
    if key in strings:
        return strings[key]
    en = _load("en")
    return en.get(key, key)
