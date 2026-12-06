import json
from pathlib import Path

from django.template import Context, Template
from django.test import override_settings

from django_vite_kit.manifest import clear_manifest_cache


def test_vite_assets_dev_mode() -> None:
    with override_settings(
        DJANGO_VITE_KIT_DEV_MODE=True,
        DJANGO_VITE_KIT_DEV_SERVER_URL="http://localhost:5173",
    ):
        tpl = Template("{% load django_vite_kit %}{% vite_assets %}")
        rendered = tpl.render(Context())

    assert 'src="http://localhost:5173/@vite/client"' in rendered
    assert 'src="http://localhost:5173/src/index.js"' in rendered
    assert 'href="http://localhost:5173/src/style.css"' in rendered


def test_enable_vite_alias_production_mode(tmp_path: Path) -> None:
    clear_manifest_cache()
    manifest_file = tmp_path / "manifest.json"
    manifest_file.write_text(
        json.dumps(
            {
                "index.html": {
                    "file": "assets/index-HASH.js",
                    "css": ["assets/index-HASH.css"],
                }
            }
        ),
        encoding="utf-8",
    )

    with override_settings(
        DJANGO_VITE_KIT_DEV_MODE=False,
        DJANGO_VITE_KIT_MANIFEST_PATH=manifest_file,
        DJANGO_VITE_KIT_STATIC_URL_PREFIX="dist",
    ):
        tpl = Template("{% load django_vite_kit %}{% enable_vite %}")
        rendered = tpl.render(Context())

    assert 'src="/static/dist/assets/index-HASH.js"' in rendered
    assert 'href="/static/dist/assets/index-HASH.css"' in rendered
    assert "@vite/client" not in rendered


def test_vite_hmr_client_tag() -> None:
    with override_settings(DJANGO_VITE_KIT_DEV_MODE=True, DJANGO_VITE_KIT_DEV_SERVER_URL="http://localhost:5173"):
        rendered = Template("{% load django_vite_kit %}{% vite_hmr_client %}").render(Context())
        assert rendered == '<script type="module" src="http://localhost:5173/@vite/client"></script>'

    with override_settings(DJANGO_VITE_KIT_DEV_MODE=False):
        rendered = Template("{% load django_vite_kit %}{% vite_hmr_client %}").render(Context())
        assert rendered == ""


def test_vite_entry_dev_mode_js_and_css() -> None:
    with override_settings(DJANGO_VITE_KIT_DEV_MODE=True, DJANGO_VITE_KIT_DEV_SERVER_URL="http://localhost:5173"):
        js_html = Template("{% load django_vite_kit %}{% vite_entry 'src/dashboard.js' %}").render(Context())
        css_html = Template("{% load django_vite_kit %}{% vite_entry 'src/print.css' %}").render(Context())

    assert 'src="http://localhost:5173/src/dashboard.js"' in js_html
    assert "@vite/client" not in js_html
    assert '<link rel="stylesheet" href="http://localhost:5173/src/print.css">' in css_html


def test_vite_entry_production_mode(tmp_path: Path) -> None:
    clear_manifest_cache()
    manifest_file = tmp_path / "manifest.json"
    manifest_file.write_text(
        json.dumps(
            {
                "src/dashboard.js": {
                    "file": "assets/dashboard-XYZ.js",
                    "css": ["assets/dashboard-XYZ.css"],
                }
            }
        ),
        encoding="utf-8",
    )

    with override_settings(
        DJANGO_VITE_KIT_DEV_MODE=False,
        DJANGO_VITE_KIT_MANIFEST_PATH=manifest_file,
        DJANGO_VITE_KIT_STATIC_URL_PREFIX="dist",
    ):
        rendered = Template("{% load django_vite_kit %}{% vite_entry 'src/dashboard.js' %}").render(Context())

    assert 'src="/static/dist/assets/dashboard-XYZ.js"' in rendered
    assert 'href="/static/dist/assets/dashboard-XYZ.css"' in rendered


def test_vite_data_serializes_json_safely() -> None:
    tpl = Template('{% load django_vite_kit %}{% vite_data payload "chart-data" %}')
    rendered = tpl.render(Context({"payload": {"labels": ["Jan", "Feb"], "xss": "</script>"}}))

    assert 'id="chart-data"' in rendered
    assert 'type="application/json"' in rendered
    assert '"labels": ["Jan", "Feb"]' in rendered
    assert "</script><" not in rendered


def test_production_renders_modulepreload_and_css_only_entry(tmp_path: Path) -> None:
    clear_manifest_cache()
    manifest_file = tmp_path / "manifest.json"
    manifest_file.write_text(
        json.dumps(
            {
                "index.html": {
                    "file": "assets/index-AAA.js",
                    "css": ["assets/index-AAA.css"],
                    "imports": ["_vendor-BBB.js"],
                },
                "_vendor-BBB.js": {
                    "file": "assets/vendor-BBB.js",
                },
                "src/print.css": {
                    "file": "assets/print-CCC.css",
                    "isEntry": True,
                },
            }
        ),
        encoding="utf-8",
    )

    with override_settings(
        DJANGO_VITE_KIT_DEV_MODE=False,
        DJANGO_VITE_KIT_MANIFEST_PATH=manifest_file,
        DJANGO_VITE_KIT_STATIC_URL_PREFIX="dist",
    ):
        assets_html = Template("{% load django_vite_kit %}{% vite_assets %}").render(Context())
        css_html = Template("{% load django_vite_kit %}{% vite_entry 'src/print.css' %}").render(Context())

    assert '<link rel="modulepreload" href="/static/dist/assets/vendor-BBB.js">' in assets_html
    assert '<link rel="stylesheet" href="/static/dist/assets/print-CCC.css">' in css_html
    assert "<script" not in css_html


def test_csp_nonce_from_request_and_explicit_argument(tmp_path: Path) -> None:
    clear_manifest_cache()
    manifest_file = tmp_path / "manifest.json"
    manifest_file.write_text(
        json.dumps({"index.html": {"file": "assets/app.js", "css": ["assets/app.css"]}}),
        encoding="utf-8",
    )

    class _DummyRequest:
        csp_nonce = "req-nonce-123"

    with override_settings(
        DJANGO_VITE_KIT_DEV_MODE=False,
        DJANGO_VITE_KIT_MANIFEST_PATH=manifest_file,
        DJANGO_VITE_KIT_STATIC_URL_PREFIX="dist",
    ):
        from_req = Template("{% load django_vite_kit %}{% vite_assets %}").render(
            Context({"request": _DummyRequest()})
        )
        explicit = Template("{% load django_vite_kit %}{% vite_assets nonce='explicit-456' %}").render(
            Context()
        )

    assert 'nonce="req-nonce-123"' in from_req
    assert 'nonce="explicit-456"' in explicit

    with override_settings(DJANGO_VITE_KIT_DEV_MODE=True, DJANGO_VITE_KIT_DEV_SERVER_URL="http://localhost:5173"):
        hmr = Template("{% load django_vite_kit %}{% vite_hmr_client %}").render(
            Context({"request": _DummyRequest()})
        )
    assert hmr == '<script type="module" src="http://localhost:5173/@vite/client" nonce="req-nonce-123"></script>'
