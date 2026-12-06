"""Configuration helpers for djvite.

Supports ``DJVITE_*`` Django settings with transparent fallback to legacy
``VITE_*`` / ``NPM_BIN_PATH`` settings so existing projects can migrate cleanly.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from django.conf import settings

_SENTINEL = object()


def _get_setting(primary: str, fallback: str | None = None, default: Any = None) -> Any:
    value = getattr(settings, primary, _SENTINEL)
    if value is not _SENTINEL:
        return value
    if fallback is not None:
        fallback_value = getattr(settings, fallback, _SENTINEL)
        if fallback_value is not _SENTINEL:
            return fallback_value
    return default


def _get_base_dir() -> Path:
    base_dir = getattr(settings, "BASE_DIR", None)
    if base_dir is None:
        return Path.cwd()
    return Path(base_dir)


def is_typescript_project(frontend_dir: Path | str) -> bool:
    """Return True if ``frontend_dir`` appears to be a TypeScript Vite project."""
    root = Path(frontend_dir)
    return (root / "tsconfig.json").is_file() or (root / "src" / "index.ts").is_file()


def get_config(setting_name: str) -> Any:
    """Return the resolved configuration value for ``setting_name``.

    Accepts both ``DJVITE_*`` names (preferred) and legacy ``VITE_*`` / ``NPM_BIN_PATH`` names.
    """
    base_dir = _get_base_dir()
    dev_server_url = str(
        _get_setting("DJVITE_DEV_SERVER_URL", "VITE_DEV_SERVER_URL", "http://localhost:5173")
    ).rstrip("/")

    dev_mode = bool(
        _get_setting("DJVITE_DEV_MODE", "VITE_DEV_MODE", getattr(settings, "DEBUG", True))
    )
    frontend_dir = Path(
        _get_setting("DJVITE_FRONTEND_DIR", "VITE_FRONTEND_DIR", base_dir / "frontend")
    )
    static_url_prefix = str(
        _get_setting("DJVITE_STATIC_URL_PREFIX", "VITE_STATIC_URL_PREFIX", "dist")
    ).strip("/")
    manifest_path = Path(
        _get_setting(
            "DJVITE_MANIFEST_PATH",
            "VITE_MANIFEST_PATH",
            base_dir / "static" / "dist" / ".vite" / "manifest.json",
        )
    )
    default_js_entry = (
        f"{dev_server_url}/src/index.ts"
        if is_typescript_project(frontend_dir)
        else f"{dev_server_url}/src/index.js"
    )
    js_entrypoint = _get_setting(
        "DJVITE_JS_ENTRYPOINT",
        "VITE_JS_ENTRYPOINT",
        default_js_entry,
    )
    css_entrypoint = _get_setting(
        "DJVITE_CSS_ENTRYPOINT",
        "VITE_CSS_ENTRYPOINT",
        f"{dev_server_url}/src/style.css",
    )
    npm_bin_path = str(
        _get_setting("DJVITE_NPM_BIN_PATH", "NPM_BIN_PATH", "npm")
    )
    honcho_bin_path = str(
        _get_setting("DJVITE_HONCHO_BIN_PATH", None, "honcho")
    )

    config: dict[str, Any] = {
        # Preferred DJVITE_* keys
        "DJVITE_DEV_SERVER_URL": dev_server_url,
        "DJVITE_DEV_MODE": dev_mode,
        "DJVITE_FRONTEND_DIR": frontend_dir,
        "DJVITE_STATIC_URL_PREFIX": static_url_prefix,
        "DJVITE_MANIFEST_PATH": manifest_path,
        "DJVITE_JS_ENTRYPOINT": js_entrypoint,
        "DJVITE_CSS_ENTRYPOINT": css_entrypoint,
        "DJVITE_NPM_BIN_PATH": npm_bin_path,
        "DJVITE_HONCHO_BIN_PATH": honcho_bin_path,
        # Backward-compatible VITE_* / NPM_BIN_PATH aliases
        "VITE_DEV_SERVER_URL": dev_server_url,
        "VITE_DEV_MODE": dev_mode,
        "VITE_FRONTEND_DIR": frontend_dir,
        "VITE_STATIC_URL_PREFIX": static_url_prefix,
        "VITE_MANIFEST_PATH": manifest_path,
        "VITE_JS_ENTRYPOINT": js_entrypoint,
        "VITE_CSS_ENTRYPOINT": css_entrypoint,
        "NPM_BIN_PATH": npm_bin_path,
    }

    if setting_name not in config:
        raise KeyError(f"Unknown djvite configuration key: {setting_name!r}")

    return config[setting_name]
