"""Bot settings saved by /settings. Saved values override env vars and survive restarts."""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path

log = logging.getLogger("bot.settings")

DATA_DIR = Path(__file__).resolve().parent
SETTINGS_FILE = DATA_DIR / "settings.json"
DEFAULT_NAME = "A.V.A. Reborn"
DEFAULT_TONE = "casual"
MAX_AVATAR_BYTES = 10 * 1024 * 1024

IMAGE_MAGIC = (
    (b"\x89PNG\r\n\x1a\n", ".png"),
    (b"\xff\xd8", ".jpg"),
    (b"GIF87a", ".gif"),
    (b"GIF89a", ".gif"),
)

_values: dict[str, str] | None = None


def _load() -> dict[str, str]:
    global _values
    if _values is None:
        try:
            raw = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
        except FileNotFoundError:
            _values = {}
        except (OSError, ValueError):
            log.exception("Could not read %s. Using env settings.", SETTINGS_FILE)
            _values = {}
        else:
            if not isinstance(raw, dict):
                _values = {}
            else:
                _values = {str(key): value for key, value in raw.items() if isinstance(value, str)}
    return _values


def saved(key: str) -> str:
    """Return a value saved by /settings, or ''."""
    return _load().get(key, "")


def save(**changes: str) -> bool:
    global _values
    values = {**_load(), **changes}
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        temp = SETTINGS_FILE.with_suffix(".tmp")
        temp.write_text(json.dumps(values, indent=2), encoding="utf-8")
        temp.replace(SETTINGS_FILE)
    except OSError:
        log.exception("Could not save settings to %s.", SETTINGS_FILE)
        return False
    _values = values
    return True


def bot_name() -> str:
    """Return the saved name, then BOT_NAME, then the default."""
    name = (saved("name") or os.getenv("BOT_NAME", "")).strip() or DEFAULT_NAME
    return name if 2 <= len(name) <= 32 else DEFAULT_NAME


def avatar_file() -> str:
    """Return the path of the saved avatar image, or '' when there is none."""
    name = saved("avatar")
    path = DATA_DIR / name if name else None
    return str(path) if path is not None and path.is_file() else ""


def image_extension(data: bytes) -> str | None:
    """Return the file extension for a PNG, JPG, GIF, or WebP image, or None."""
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp"
    for magic, extension in IMAGE_MAGIC:
        if data.startswith(magic):
            return extension
    return None


def save_avatar(data: bytes, extension: str) -> bool:
    """Write the avatar image, remember it, and delete the old one. Return False on a disk error."""
    old = saved("avatar")
    new = f"avatar{extension}"
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        (DATA_DIR / new).write_bytes(data)
    except OSError:
        log.exception("Could not save the avatar image in %s.", DATA_DIR)
        return False
    if not save(avatar=new):
        return False
    if old and old != new:
        (DATA_DIR / old).unlink(missing_ok=True)
    return True
