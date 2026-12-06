import json
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from django.core.management import call_command
from django.test import override_settings

from django_vite_kit.conf import get_config, is_typescript_project
from django_vite_kit.registry import register_package, register_preset
from django_vite_kit.scaffolding import scaffold_frontend


def test_scaffold_typescript_creates_ts_files(tmp_path: Path) -> None:
    target = tmp_path / "frontend"
    result = scaffold_frontend(target, typescript=True)

    expected = {
        target / "package.json",
        target / "tsconfig.json",
        target / "vite.config.js",
        target / "index.html",
        target / ".gitignore",
        target / "src" / "style.css",
        target / "src" / "django-vite-kit.ts",
        target / "src" / "django-vite-kit.plugins.ts",
        target / "src" / "django-vite-kit.d.ts",
        target / "src" / "index.ts",
    }
    assert set(result.created) == expected

    pkg = json.loads((target / "package.json").read_text(encoding="utf-8"))
    assert "typescript" in pkg["devDependencies"]
    assert pkg["scripts"]["typecheck"] == "tsc --noEmit"

    index_html = (target / "index.html").read_text(encoding="utf-8")
    assert 'src="/src/index.ts"' in index_html

    assert is_typescript_project(target) is True


def test_conf_auto_detects_typescript_entrypoint(tmp_path: Path) -> None:
    frontend = tmp_path / "frontend"
    scaffold_frontend(frontend, typescript=True)

    with override_settings(BASE_DIR=tmp_path, DJANGO_VITE_KIT_FRONTEND_DIR=frontend):
        assert get_config("DJANGO_VITE_KIT_JS_ENTRYPOINT") == "http://localhost:5173/src/index.ts"


def test_registry_generates_ts_plugins_and_dts_for_ts_project(tmp_path: Path) -> None:
    frontend = tmp_path / "frontend"
    scaffold_frontend(frontend, typescript=True)

    plugins_path = register_package(
        frontend,
        "chart.js@4.4.0",
        expose="Chart",
        import_path="chart.js/auto",
    )
    register_preset(frontend, "htmx")

    assert plugins_path == frontend / "src" / "django-vite-kit.plugins.ts"
    plugins_code = plugins_path.read_text(encoding="utf-8")
    assert "import Chart from 'chart.js/auto'" in plugins_code
    assert "(event as CustomEvent)?.detail" in plugins_code

    dts = (frontend / "src" / "django-vite-kit.d.ts").read_text(encoding="utf-8")
    assert "interface Window" in dts
    assert "Chart: typeof import('chart.js/auto').default" in dts
    assert "htmx: typeof import('htmx.org').default" in dts
    assert "djangoViteKit:" in dts


def test_vite_init_ts_and_typecheck_commands(tmp_path: Path) -> None:
    frontend = tmp_path / "frontend"
    out = StringIO()

    with override_settings(
        BASE_DIR=tmp_path,
        DJANGO_VITE_KIT_FRONTEND_DIR=frontend,
        DJANGO_VITE_KIT_MANIFEST_PATH=tmp_path / "static" / "dist" / ".vite" / "manifest.json",
    ):
        call_command("vite", "init", typescript=True, stdout=out)
        assert "TypeScript" in out.getvalue()
        assert (frontend / "tsconfig.json").is_file()
        assert (frontend / "src" / "index.ts").is_file()

    with (
        override_settings(DJANGO_VITE_KIT_FRONTEND_DIR=frontend),
        patch("django_vite_kit.management.commands.vite.NpmManager") as mock_cls,
    ):
        instance = mock_cls.return_value
        instance.is_npm_installed.return_value = True
        instance.run_command.return_value = True

        call_command("vite", "typecheck")
        instance.run_command.assert_called_once_with(["run", "typecheck"])
