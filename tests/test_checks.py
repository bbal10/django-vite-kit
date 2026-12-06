import json
from pathlib import Path

from django.core.checks import run_checks
from django.test import override_settings


def test_deploy_check_warns_when_dev_mode_enabled() -> None:
    with override_settings(DJANGO_VITE_KIT_DEV_MODE=True):
        messages = run_checks(include_deployment_checks=True)
    ids = {msg.id for msg in messages}
    assert "django_vite_kit.W001" in ids


def test_deploy_check_errors_when_manifest_missing(tmp_path: Path) -> None:
    missing = tmp_path / "missing-manifest.json"
    with override_settings(DJANGO_VITE_KIT_DEV_MODE=False, DJANGO_VITE_KIT_MANIFEST_PATH=missing):
        messages = run_checks(include_deployment_checks=True)
    ids = {msg.id for msg in messages}
    assert "django_vite_kit.E001" in ids


def test_deploy_check_passes_with_valid_manifest(tmp_path: Path) -> None:
    manifest_file = tmp_path / "manifest.json"
    manifest_file.write_text(json.dumps({"index.html": {"file": "assets/app.js"}}), encoding="utf-8")

    with override_settings(
        DJANGO_VITE_KIT_DEV_MODE=False,
        DJANGO_VITE_KIT_MANIFEST_PATH=manifest_file,
        STATIC_URL="/static/",
    ):
        messages = run_checks(include_deployment_checks=True)
    kit_ids = {msg.id for msg in messages if msg.id and msg.id.startswith("django_vite_kit.")}
    assert kit_ids == set()


def test_staticfiles_check_warns_when_static_url_missing() -> None:
    with override_settings(STATIC_URL=None):
        messages = run_checks()
    ids = {msg.id for msg in messages}
    assert "django_vite_kit.W003" in ids
