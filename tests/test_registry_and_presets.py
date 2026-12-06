from pathlib import Path

import pytest

from django_vite_kit.presets import get_preset, list_presets
from django_vite_kit.registry import (
    load_registry,
    register_package,
    register_preset,
    unregister_item,
)


def test_list_and_get_presets() -> None:
    presets = list_presets()
    names = [p.name for p in presets]
    assert {"alpine", "htmx", "sortable", "chartjs", "lucide"}.issubset(set(names))

    htmx = get_preset("HTMX")
    assert htmx.name == "htmx"
    assert "htmx.org" in htmx.packages
    assert "X-CSRFToken" in htmx.code


def test_unknown_preset_raises_key_error() -> None:
    with pytest.raises(KeyError, match="Unknown preset"):
        get_preset("does-not-exist")


def test_register_package_and_unregister(tmp_path: Path) -> None:
    frontend = tmp_path / "frontend"
    (frontend / "src").mkdir(parents=True)
    index_js = frontend / "src" / "index.js"
    index_js.write_text("console.log('user code')\n", encoding="utf-8")

    plugins_path = register_package(
        frontend,
        "flatpickr",
        expose="flatpickr",
        css="flatpickr/dist/flatpickr.min.css",
    )

    plugins_text = plugins_path.read_text(encoding="utf-8")
    assert "import 'flatpickr/dist/flatpickr.min.css'" in plugins_text
    assert "import flatpickr from 'flatpickr'" in plugins_text
    assert "window.flatpickr = flatpickr" in plugins_text

    # index.js now imports ./django-vite-kit.plugins.js while preserving user code
    index_text = index_js.read_text(encoding="utf-8")
    assert index_text.startswith("import './django-vite-kit.plugins.js'\n")
    assert "console.log('user code')" in index_text

    # Calling again does not duplicate the import
    register_preset(frontend, "alpine")
    assert index_js.read_text(encoding="utf-8").count("./django-vite-kit.plugins.js") == 1
    assert "Alpine.start()" in plugins_path.read_text(encoding="utf-8")

    # Unregistering cleans up django-vite-kit.json and regenerates plugins file
    assert unregister_item(frontend, "flatpickr") is True
    assert unregister_item(frontend, "flatpickr") is False
    assert "flatpickr" not in plugins_path.read_text(encoding="utf-8")
    assert "alpine" in load_registry(frontend)["plugins"]


def test_register_package_rejects_invalid_identifier(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="Invalid JavaScript global identifier"):
        register_package(tmp_path, "chart.js", expose="123-bad")


def test_register_package_rejects_unsafe_specifiers(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="Invalid JS/CSS module specifier"):
        register_package(tmp_path, "flatpickr", css="flatpickr'; alert(1)//")

    with pytest.raises(ValueError, match="Invalid JS/CSS module specifier"):
        register_package(tmp_path, "chart.js", expose="Chart", import_path="chart.js'\nalert(1)")
