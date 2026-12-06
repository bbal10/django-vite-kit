import json
from pathlib import Path

import pytest
from django.test import override_settings

from django_vite_kit.manifest import (
    ViteManifestError,
    clear_manifest_cache,
    get_manifest,
    resolve_entry,
)


@pytest.fixture(autouse=True)
def _reset_cache() -> None:
    clear_manifest_cache()


def test_get_manifest_missing_file_raises(tmp_path: Path) -> None:
    missing = tmp_path / "manifest.json"
    with pytest.raises(ViteManifestError, match="Vite manifest not found"):
        get_manifest(missing)


def test_get_manifest_invalid_json_raises(tmp_path: Path) -> None:
    bad = tmp_path / "manifest.json"
    bad.write_text("{not-json", encoding="utf-8")
    with pytest.raises(ViteManifestError, match="Invalid JSON"):
        get_manifest(bad)


def test_resolve_entry_collects_js_and_transitive_css(tmp_path: Path) -> None:
    manifest_file = tmp_path / "manifest.json"
    manifest_file.write_text(
        json.dumps(
            {
                "index.html": {
                    "file": "assets/index-abc.js",
                    "css": ["assets/index-abc.css"],
                    "imports": ["_shared-123.js"],
                },
                "_shared-123.js": {
                    "file": "assets/shared-123.js",
                    "css": ["assets/shared-123.css"],
                },
            }
        ),
        encoding="utf-8",
    )

    with override_settings(DJANGO_VITE_KIT_MANIFEST_PATH=manifest_file, DJANGO_VITE_KIT_STATIC_URL_PREFIX="dist"):
        resolved = resolve_entry("index.html")

    assert resolved.js_files == ["dist/assets/index-abc.js"]
    assert resolved.css_files == ["dist/assets/shared-123.css", "dist/assets/index-abc.css"]
    assert resolved.preload_files == ["dist/assets/shared-123.js"]


def test_resolve_entry_css_only_entrypoint() -> None:
    manifest = {
        "src/print.css": {
            "file": "assets/print-xyz.css",
            "src": "src/print.css",
            "isEntry": True,
        }
    }
    resolved = resolve_entry("src/print.css", manifest=manifest, static_prefix="dist")
    assert resolved.js_files == []
    assert resolved.css_files == ["dist/assets/print-xyz.css"]
    assert resolved.preload_files == []


def test_get_manifest_non_object_json_raises(tmp_path: Path) -> None:
    bad = tmp_path / "manifest.json"
    bad.write_text('["not", "an", "object"]', encoding="utf-8")
    with pytest.raises(ViteManifestError, match="expected a JSON object"):
        get_manifest(bad)


def test_resolve_entry_missing_entry_raises() -> None:
    with pytest.raises(ViteManifestError, match="Entry 'missing.js' not found"):
        resolve_entry("missing.js", manifest={"index.html": {"file": "assets/a.js"}})


def test_manifest_cache_used_when_debug_false(tmp_path: Path) -> None:
    manifest_file = tmp_path / "manifest.json"
    manifest_file.write_text(json.dumps({"index.html": {"file": "assets/v1.js"}}), encoding="utf-8")

    with override_settings(DEBUG=False, DJANGO_VITE_KIT_MANIFEST_PATH=manifest_file):
        first = get_manifest()
        manifest_file.write_text(json.dumps({"index.html": {"file": "assets/v2.js"}}), encoding="utf-8")
        second = get_manifest()

    assert first["index.html"]["file"] == "assets/v1.js"
    assert second["index.html"]["file"] == "assets/v1.js"
