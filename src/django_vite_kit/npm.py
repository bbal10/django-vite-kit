"""Subprocess wrapper around npm for managing Vite frontend assets."""

from __future__ import annotations

import os
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

from django_vite_kit.conf import get_config

_NPM_PACKAGE_NAME_RE = re.compile(r"^(?:@[a-z0-9][a-z0-9._-]*/)?[a-z0-9][a-z0-9._-]*$")
_MAX_NPM_NAME_LEN = 214


@dataclass(frozen=True)
class NpmPackageSpec:
    """Parsed npm package specifier (e.g. ``chart.js@4.4.0`` or ``@alpinejs/focus@^3.14.0``)."""

    raw: str
    name: str
    version: str | None = None


def parse_npm_package_spec(spec: str) -> NpmPackageSpec:
    """Validate and parse an npm-compatible package specifier.

    Supports unscoped (``lodash``, ``chart.js@^4.4.0``) and scoped
    (``@alpinejs/focus``, ``@tiptap/core@2.11.0``) npm package names.
    Raises ``ValueError`` if the package name is not valid for npm.
    """
    cleaned = spec.strip()
    if not cleaned or any(ch.isspace() for ch in cleaned):
        raise ValueError(f"Invalid npm package specifier {spec!r}: must not be empty or contain whitespace.")

    if cleaned.startswith("@"):
        if "/" not in cleaned:
            raise ValueError(
                f"Invalid scoped npm package specifier {spec!r}: expected '@scope/package'."
            )
        scope_part, rest = cleaned.split("/", 1)
        if "@" in rest:
            pkg_part, version = rest.split("@", 1)
            name = f"{scope_part}/{pkg_part}"
        else:
            name = cleaned
            version = None
    elif "@" in cleaned:
        name, version = cleaned.split("@", 1)
    else:
        name = cleaned
        version = None

    if len(name) > _MAX_NPM_NAME_LEN or not _NPM_PACKAGE_NAME_RE.match(name):
        raise ValueError(
            f"Invalid npm package name {name!r} in {spec!r}. "
            "npm package names must be lowercase, start with a letter or digit, "
            "and use only letters, digits, '.', '_', '-', with an optional '@scope/' prefix."
        )

    if version is not None and not version:
        raise ValueError(f"Invalid npm package specifier {spec!r}: version after '@' cannot be empty.")

    return NpmPackageSpec(raw=cleaned, name=name, version=version)


class NpmManager:
    """Manage npm commands inside a frontend directory."""

    def __init__(self, cwd: str | Path | None = None, npm_bin: str | None = None) -> None:
        self.cwd = Path(cwd) if cwd is not None else Path(os.getcwd())
        self.npm_bin = npm_bin or get_config("DJANGO_VITE_KIT_NPM_BIN_PATH")

    def ensure_cwd_exists(self) -> Path:
        self.cwd.mkdir(parents=True, exist_ok=True)
        return self.cwd

    def is_npm_installed(self) -> bool:
        try:
            subprocess.run(
                [self.npm_bin, "--version"],
                capture_output=True,
                check=True,
            )
            return True
        except (FileNotFoundError, subprocess.CalledProcessError):
            return False

    def run_command(
        self,
        args: list[str],
        *,
        stream_output: bool = True,
        return_process: bool = False,
    ) -> bool | subprocess.Popen[str]:
        """Run an npm command in ``self.cwd``.

        ``args`` may either start with ``self.npm_bin`` / ``"npm"`` or be the subcommand
        arguments directly (e.g. ``["install"]`` or ``["npm", "install"]``).
        """
        if not self.is_npm_installed():
            return False

        self.ensure_cwd_exists()

        if args and args[0] in ("npm", self.npm_bin):
            cmd = [self.npm_bin, *args[1:]]
        else:
            cmd = [self.npm_bin, *args]

        if return_process:
            return subprocess.Popen(cmd, cwd=self.cwd, text=True)

        try:
            if stream_output:
                subprocess.run(cmd, cwd=self.cwd, check=True)
            else:
                subprocess.run(
                    cmd,
                    cwd=self.cwd,
                    capture_output=True,
                    text=True,
                    check=True,
                )
            return True
        except subprocess.CalledProcessError:
            return False

    def npm_install(self) -> bool:
        return bool(self.run_command(["install"]))

    def npm_run_dev(self, *, return_process: bool = False) -> bool | subprocess.Popen[str]:
        return self.run_command(["run", "dev"], return_process=return_process)

    def npm_run_build(self) -> bool:
        return bool(self.run_command(["run", "build"]))

    def npm_install_package(self, package_name: str, *, dev: bool = False) -> bool:
        args = ["install", "--save-dev", package_name] if dev else ["install", package_name]
        return bool(self.run_command(args))

    def npm_install_packages(self, packages: list[str], *, dev: bool = False) -> bool:
        if not packages:
            return True
        args = ["install", "--save-dev", *packages] if dev else ["install", *packages]
        return bool(self.run_command(args))

    def npm_uninstall_packages(self, packages: list[str]) -> bool:
        if not packages:
            return True
        return bool(self.run_command(["uninstall", *packages]))
