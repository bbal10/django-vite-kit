import json
from pathlib import Path

from django_vite_kit.scaffolding import scaffold_frontend


def test_scaffold_frontend_creates_expected_files(tmp_path: Path) -> None:
    target = tmp_path / "frontend"
    result = scaffold_frontend(target, static_url="/static/", static_prefix="dist")

    expected = {
        target / "package.json",
        target / "vite.config.js",
        target / "index.html",
        target / ".gitignore",
        target / "src" / "style.css",
        target / "src" / "django-vite-kit.js",
        target / "src" / "django-vite-kit.plugins.js",
        target / "src" / "index.js",
    }
    assert set(result.created) == expected
    assert result.skipped == []

    helpers_js = (target / "src" / "django-vite-kit.js").read_text(encoding="utf-8")
    assert "export function getDjangoData" in helpers_js
    assert "export function getCsrfToken" in helpers_js

    pkg = json.loads((target / "package.json").read_text(encoding="utf-8"))
    assert "@tailwindcss/vite" in pkg["dependencies"]
    assert "tailwindcss" in pkg["dependencies"]
    assert "vite" in pkg["devDependencies"]

    vite_cfg = (target / "vite.config.js").read_text(encoding="utf-8")
    assert "base: command === 'build' ? '/static/dist/' : '/'" in vite_cfg
    assert "cors: true" in vite_cfg
    assert "tailwindcss()" in vite_cfg
    assert "manifest: true" in vite_cfg

    style_css = (target / "src" / "style.css").read_text(encoding="utf-8")
    assert '@import "tailwindcss";' in style_css


def test_scaffold_frontend_skips_existing_without_force(tmp_path: Path) -> None:
    target = tmp_path / "frontend"
    scaffold_frontend(target)

    marker = target / "src" / "index.js"
    marker.write_text("// custom\n", encoding="utf-8")

    second = scaffold_frontend(target, force=False)
    assert second.created == []
    assert len(second.skipped) == 8
    assert marker.read_text(encoding="utf-8") == "// custom\n"

    forced = scaffold_frontend(target, force=True)
    assert len(forced.created) == 8
    assert forced.skipped == []
    assert "// custom" not in marker.read_text(encoding="utf-8")


def test_scaffold_frontend_preserves_cdn_static_url(tmp_path: Path) -> None:
    target = tmp_path / "frontend"
    scaffold_frontend(target, static_url="https://cdn.example.com/static/", static_prefix="dist")

    vite_cfg = (target / "vite.config.js").read_text(encoding="utf-8")
    assert "base: command === 'build' ? 'https://cdn.example.com/static/dist/' : '/'" in vite_cfg
