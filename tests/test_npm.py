import subprocess
from pathlib import Path
from unittest.mock import MagicMock, patch

from django_vite_kit.npm import NpmManager, NpmPackageSpec, parse_npm_package_spec


def test_is_npm_installed_true(tmp_path: Path) -> None:
    manager = NpmManager(cwd=tmp_path, npm_bin="npm")
    with patch("django_vite_kit.npm.subprocess.run") as mock_run:
        mock_run.return_value = MagicMock(returncode=0)
        assert manager.is_npm_installed() is True
        mock_run.assert_called_once_with(
            ["npm", "--version"],
            capture_output=True,
            check=True,
        )


def test_is_npm_installed_false_when_missing(tmp_path: Path) -> None:
    manager = NpmManager(cwd=tmp_path, npm_bin="missing-npm")
    with patch("django_vite_kit.npm.subprocess.run", side_effect=FileNotFoundError):
        assert manager.is_npm_installed() is False


def test_npm_install_and_build_invoke_expected_commands(tmp_path: Path) -> None:
    manager = NpmManager(cwd=tmp_path, npm_bin="npm")
    with (
        patch.object(manager, "is_npm_installed", return_value=True),
        patch("django_vite_kit.npm.subprocess.run") as mock_run,
    ):
        assert manager.npm_install() is True
        assert manager.npm_run_build() is True
        assert manager.npm_install_package("alpinejs") is True
        assert manager.npm_install_package("terser", dev=True) is True

        called_cmds = [call.args[0] for call in mock_run.call_args_list]
        assert called_cmds == [
            ["npm", "install"],
            ["npm", "run", "build"],
            ["npm", "install", "alpinejs"],
            ["npm", "install", "--save-dev", "terser"],
        ]


def test_run_command_returns_false_on_error(tmp_path: Path) -> None:
    manager = NpmManager(cwd=tmp_path, npm_bin="npm")
    with (
        patch.object(manager, "is_npm_installed", return_value=True),
        patch(
            "django_vite_kit.npm.subprocess.run",
            side_effect=subprocess.CalledProcessError(returncode=1, cmd=["npm", "run", "build"]),
        ),
    ):
        assert manager.npm_run_build() is False


def test_parse_npm_package_spec_valid_formats() -> None:
    assert parse_npm_package_spec("lodash") == NpmPackageSpec(raw="lodash", name="lodash", version=None)
    assert parse_npm_package_spec("chart.js@4.4.0") == NpmPackageSpec(
        raw="chart.js@4.4.0", name="chart.js", version="4.4.0"
    )
    assert parse_npm_package_spec("@alpinejs/focus") == NpmPackageSpec(
        raw="@alpinejs/focus", name="@alpinejs/focus", version=None
    )
    assert parse_npm_package_spec("@tiptap/core@^2.11.0") == NpmPackageSpec(
        raw="@tiptap/core@^2.11.0", name="@tiptap/core", version="^2.11.0"
    )


def test_parse_npm_package_spec_rejects_invalid_names() -> None:
    import pytest

    for invalid in ("", "   ", "ChartJS", "my package", "@scope-only", "lodash@", ".hidden", "_private"):
        with pytest.raises(ValueError):
            parse_npm_package_spec(invalid)
