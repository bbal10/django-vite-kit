from pathlib import Path

import pytest
from django.test import override_settings

from django_vite_kit.conf import get_config


def test_defaults(tmp_path: Path) -> None:
    with override_settings(BASE_DIR=tmp_path, DEBUG=True):
        assert get_config("DJANGO_VITE_KIT_DEV_MODE") is True
        assert get_config("DJANGO_VITE_KIT_DEV_SERVER_URL") == "http://localhost:5173"
        assert get_config("DJANGO_VITE_KIT_FRONTEND_DIR") == tmp_path / "frontend"
        assert get_config("DJANGO_VITE_KIT_STATIC_URL_PREFIX") == "dist"
        assert (
            get_config("DJANGO_VITE_KIT_MANIFEST_PATH")
            == tmp_path / "static" / "dist" / ".vite" / "manifest.json"
        )
        assert get_config("DJANGO_VITE_KIT_JS_ENTRYPOINT") == "http://localhost:5173/src/index.js"
        assert get_config("DJANGO_VITE_KIT_CSS_ENTRYPOINT") == "http://localhost:5173/src/style.css"
        assert get_config("DJANGO_VITE_KIT_NPM_BIN_PATH") == "npm"


def test_django_vite_kit_settings_take_precedence_over_legacy_settings(tmp_path: Path) -> None:
    with override_settings(
        BASE_DIR=tmp_path,
        DJANGO_VITE_KIT_DEV_MODE=False,
        DJVITE_DEV_MODE=True,
        VITE_DEV_MODE=True,
        DJANGO_VITE_KIT_DEV_SERVER_URL="http://127.0.0.1:5174/",
        DJVITE_DEV_SERVER_URL="http://localhost:8888",
        VITE_DEV_SERVER_URL="http://localhost:9999",
    ):
        assert get_config("DJANGO_VITE_KIT_DEV_MODE") is False
        assert get_config("DJVITE_DEV_MODE") is False
        assert get_config("VITE_DEV_MODE") is False
        assert get_config("DJANGO_VITE_KIT_DEV_SERVER_URL") == "http://127.0.0.1:5174"
        assert get_config("DJANGO_VITE_KIT_JS_ENTRYPOINT") == "http://127.0.0.1:5174/src/index.js"


def test_legacy_djvite_and_vite_settings_fallback(tmp_path: Path) -> None:
    manifest = tmp_path / "custom" / "manifest.json"
    with override_settings(
        BASE_DIR=tmp_path,
        DJVITE_DEV_MODE=False,
        VITE_MANIFEST_PATH=manifest,
        NPM_BIN_PATH="/usr/local/bin/npm",
    ):
        assert get_config("DJANGO_VITE_KIT_DEV_MODE") is False
        assert get_config("DJANGO_VITE_KIT_MANIFEST_PATH") == manifest
        assert get_config("DJANGO_VITE_KIT_NPM_BIN_PATH") == "/usr/local/bin/npm"


def test_unknown_setting_raises_key_error() -> None:
    with pytest.raises(KeyError, match="Unknown django-vite-kit configuration key"):
        get_config("NON_EXISTENT_KEY")
