from io import StringIO
from pathlib import Path
from unittest.mock import patch

import pytest
from django.core.management import CommandError, call_command
from django.test import override_settings


def test_vite_init_command(tmp_path: Path) -> None:
    out = StringIO()
    frontend_dir = tmp_path / "frontend"
    manifest_path = tmp_path / "static" / "dist" / ".vite" / "manifest.json"

    with override_settings(
        BASE_DIR=tmp_path,
        DJANGO_VITE_KIT_FRONTEND_DIR=frontend_dir,
        DJANGO_VITE_KIT_MANIFEST_PATH=manifest_path,
    ):
        call_command("vite", "init", stdout=out)

    assert (frontend_dir / "package.json").is_file()
    assert (frontend_dir / "vite.config.js").is_file()
    assert (frontend_dir / "src" / "style.css").is_file()
    assert "Vite + Tailwind CSS v4 (JavaScript) scaffolded" in out.getvalue()


def test_vite_build_command_delegates_to_npm(tmp_path: Path) -> None:
    frontend_dir = tmp_path / "frontend"
    with (
        override_settings(DJANGO_VITE_KIT_FRONTEND_DIR=frontend_dir),
        patch("django_vite_kit.management.commands.vite.NpmManager") as mock_cls,
    ):
        instance = mock_cls.return_value
        instance.is_npm_installed.return_value = True
        instance.run_command.return_value = True

        call_command("vite", "build")

        mock_cls.assert_called_once_with(cwd=frontend_dir)
        instance.run_command.assert_called_once_with(["run", "build"])


def test_vite_npm_command_requires_extra_args(tmp_path: Path) -> None:
    with (
        override_settings(DJANGO_VITE_KIT_FRONTEND_DIR=tmp_path / "frontend"),
        pytest.raises(CommandError, match="Provide npm arguments"),
    ):
        call_command("vite", "npm")


def test_vite_add_and_remove_commands(tmp_path: Path) -> None:
    frontend_dir = tmp_path / "frontend"
    with (
        override_settings(DJANGO_VITE_KIT_FRONTEND_DIR=frontend_dir),
        patch("django_vite_kit.management.commands.vite.NpmManager") as mock_cls,
    ):
        instance = mock_cls.return_value
        instance.is_npm_installed.return_value = True
        instance.npm_install_packages.return_value = True
        instance.npm_uninstall_packages.return_value = True

        call_command(
            "vite",
            "add",
            "chart.js",
            expose="Chart",
            import_path="chart.js/auto",
        )
        instance.npm_install_packages.assert_called_once_with(["chart.js"], dev=False)
        plugins_js = (frontend_dir / "src" / "django-vite-kit.plugins.js").read_text(encoding="utf-8")
        assert "import Chart from 'chart.js/auto'" in plugins_js
        assert "window.Chart = Chart" in plugins_js

        call_command("vite", "remove", "chart.js")
        instance.npm_uninstall_packages.assert_called_once_with(["chart.js"])
        plugins_js_after = (frontend_dir / "src" / "django-vite-kit.plugins.js").read_text(encoding="utf-8")
        assert "Chart" not in plugins_js_after


def test_vite_preset_list_and_enable(tmp_path: Path) -> None:
    frontend_dir = tmp_path / "frontend"
    out = StringIO()

    with override_settings(DJANGO_VITE_KIT_FRONTEND_DIR=frontend_dir):
        call_command("vite", "preset", list_presets=True, stdout=out)
        assert "alpine" in out.getvalue()
        assert "htmx" in out.getvalue()

        call_command("vite", "preset", "alpine", "htmx", no_install=True, stdout=out)

    plugins_js = (frontend_dir / "src" / "django-vite-kit.plugins.js").read_text(encoding="utf-8")
    assert "window.Alpine = Alpine" in plugins_js
    assert "window.htmx = htmx" in plugins_js
    assert "X-CSRFToken" in plugins_js


def test_vite_add_scoped_and_versioned_package_normalizes_import(tmp_path: Path) -> None:
    frontend_dir = tmp_path / "frontend"
    with (
        override_settings(DJANGO_VITE_KIT_FRONTEND_DIR=frontend_dir),
        patch("django_vite_kit.management.commands.vite.NpmManager") as mock_cls,
    ):
        instance = mock_cls.return_value
        instance.is_npm_installed.return_value = True
        instance.npm_install_packages.return_value = True
        instance.npm_uninstall_packages.return_value = True

        call_command(
            "vite",
            "add",
            "@tiptap/core@^2.11.0",
            expose="TiptapCore",
            namespace=True,
        )
        # Raw versioned spec is passed to npm install
        instance.npm_install_packages.assert_called_once_with(["@tiptap/core@^2.11.0"], dev=False)
        # Bare npm package name is used in JS import (no @^2.11.0)
        plugins_js = (frontend_dir / "src" / "django-vite-kit.plugins.js").read_text(encoding="utf-8")
        assert "import * as TiptapCore from '@tiptap/core'" in plugins_js
        assert "window.TiptapCore = TiptapCore" in plugins_js

        # Removing by bare name (or versioned) uninstalls bare name and cleans registry
        call_command("vite", "remove", "@tiptap/core")
        instance.npm_uninstall_packages.assert_called_once_with(["@tiptap/core"])
        assert "TiptapCore" not in (frontend_dir / "src" / "django-vite-kit.plugins.js").read_text(encoding="utf-8")


def test_vite_add_rejects_invalid_npm_package_name(tmp_path: Path) -> None:
    with (
        override_settings(DJANGO_VITE_KIT_FRONTEND_DIR=tmp_path / "frontend"),
        pytest.raises(CommandError, match="Invalid npm package name"),
    ):
        call_command("vite", "add", "InvalidUpperCasePkg", no_install=True)
