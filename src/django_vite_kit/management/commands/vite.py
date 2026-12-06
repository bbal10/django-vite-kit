"""Django management command: ``python manage.py vite <subcommand>``."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path
from typing import Any

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError, CommandParser

from django_vite_kit.conf import get_config
from django_vite_kit.npm import NpmManager, parse_npm_package_spec
from django_vite_kit.presets import get_preset, list_presets
from django_vite_kit.registry import (
    load_registry,
    register_package,
    register_preset,
    unregister_item,
)
from django_vite_kit.scaffolding import scaffold_frontend


class Command(BaseCommand):
    help = (
        "Manage Vite + Tailwind CSS + JavaScript/TypeScript libraries "
        "(init, install, build, dev, typecheck, add, remove, preset, npm)."
    )

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument(
            "subcommand",
            choices=["init", "install", "build", "dev", "typecheck", "add", "remove", "preset", "npm"],
            help="Subcommand to execute.",
        )
        parser.add_argument(
            "extra_args",
            nargs="*",
            help="Package names, preset names, or npm arguments.",
        )
        parser.add_argument(
            "--force",
            action="store_true",
            help="Overwrite existing files when running `init`.",
        )
        parser.add_argument(
            "--ts",
            "--typescript",
            dest="typescript",
            action="store_true",
            help="Scaffold a TypeScript setup (tsconfig.json, src/index.ts, django-vite-kit.d.ts) when running `init`.",
        )
        parser.add_argument(
            "--use-honcho",
            action="store_true",
            help="Run `honcho start` instead of Vite directly when running `dev`.",
        )
        parser.add_argument(
            "--dev",
            dest="save_dev",
            action="store_true",
            help="Install packages as devDependencies when running `add`.",
        )
        parser.add_argument(
            "--expose",
            default=None,
            help="Expose the added JS package globally on `window.<NAME>` in src/django-vite-kit.plugins.js.",
        )
        parser.add_argument(
            "--css",
            default=None,
            help="Also import a CSS file from the added package (e.g. flatpickr/dist/flatpickr.min.css).",
        )
        parser.add_argument(
            "--namespace",
            action="store_true",
            help="Use `import * as <NAME>` instead of default import when combined with --expose.",
        )
        parser.add_argument(
            "--import-path",
            default=None,
            help="Custom module import path for --expose (e.g. chart.js/auto).",
        )
        parser.add_argument(
            "--list",
            dest="list_presets",
            action="store_true",
            help="List available built-in presets when running `preset`.",
        )
        parser.add_argument(
            "--no-install",
            action="store_true",
            help="Skip running npm install/uninstall during `add`, `remove`, or `preset`.",
        )
        parser.add_argument(
            "--dir",
            dest="frontend_dir",
            default=None,
            help="Override DJANGO_VITE_KIT_FRONTEND_DIR for this invocation.",
        )

    def _get_frontend_dir(self, options: dict[str, Any]) -> Path:
        if options.get("frontend_dir"):
            return Path(options["frontend_dir"]).resolve()
        return Path(get_config("DJANGO_VITE_KIT_FRONTEND_DIR"))

    def handle(self, *args: Any, **options: Any) -> None:
        subcommand = options["subcommand"]
        frontend_dir = self._get_frontend_dir(options)
        extra: list[str] = list(options.get("extra_args") or [])

        if subcommand == "init":
            self._handle_init(
                frontend_dir,
                typescript=bool(options["typescript"]),
                force=bool(options["force"]),
            )
        elif subcommand == "install":
            self._handle_npm(frontend_dir, ["install"])
        elif subcommand == "build":
            self._handle_npm(frontend_dir, ["run", "build"])
        elif subcommand == "dev":
            self._handle_dev(frontend_dir, use_honcho=bool(options["use_honcho"]))
        elif subcommand == "typecheck":
            self._handle_npm(frontend_dir, ["run", "typecheck"])
        elif subcommand == "add":
            self._handle_add(
                frontend_dir,
                extra,
                dev=bool(options["save_dev"]),
                expose=options.get("expose"),
                css=options.get("css"),
                namespace=bool(options["namespace"]),
                import_path=options.get("import_path"),
                no_install=bool(options["no_install"]),
            )
        elif subcommand == "remove":
            self._handle_remove(frontend_dir, extra, no_install=bool(options["no_install"]))
        elif subcommand == "preset":
            self._handle_preset(
                frontend_dir,
                extra,
                show_list=bool(options["list_presets"]),
                no_install=bool(options["no_install"]),
            )
        elif subcommand == "npm":
            if not extra:
                raise CommandError("Provide npm arguments, e.g. `manage.py vite npm install alpinejs`.")
            self._handle_npm(frontend_dir, extra)

    def _handle_init(self, frontend_dir: Path, *, typescript: bool, force: bool) -> None:
        static_url = getattr(settings, "STATIC_URL", "/static/") or "/static/"
        static_prefix = get_config("DJANGO_VITE_KIT_STATIC_URL_PREFIX")
        manifest_path = Path(get_config("DJANGO_VITE_KIT_MANIFEST_PATH"))

        out_abs = (
            manifest_path.parent.parent
            if manifest_path.parent.name == ".vite"
            else manifest_path.parent
        )
        try:
            out_dir = out_abs.relative_to(frontend_dir).as_posix()
        except ValueError:
            try:
                out_dir = Path(os.path.relpath(out_abs, frontend_dir)).as_posix()
            except ValueError:
                out_dir = "../static/dist"

        result = scaffold_frontend(
            frontend_dir,
            static_url=static_url,
            static_prefix=static_prefix,
            out_dir=out_dir,
            typescript=typescript,
            force=force,
        )

        for path in result.created:
            self.stdout.write(self.style.SUCCESS(f"Created {path}"))
        for path in result.skipped:
            self.stdout.write(self.style.WARNING(f"Skipped existing {path} (use --force to overwrite)"))

        lang_label = "TypeScript" if typescript else "JavaScript"
        self.stdout.write(
            self.style.SUCCESS(
                f"\nVite + Tailwind CSS v4 ({lang_label}) scaffolded in {frontend_dir}.\n"
                "Next steps:\n"
                "  1. python manage.py vite install\n"
                "  2. python manage.py vite preset alpine htmx   # optional JS presets\n"
                "  3. python manage.py vite dev"
            )
        )

    def _handle_npm(self, frontend_dir: Path, npm_args: list[str]) -> None:
        npm = NpmManager(cwd=frontend_dir)
        if not npm.is_npm_installed():
            raise CommandError(
                f"npm binary '{npm.npm_bin}' not found. Ensure Node.js and npm are installed."
            )

        ok = npm.run_command(npm_args)
        if not ok:
            raise CommandError(f"Command `npm {' '.join(npm_args)}` failed in '{frontend_dir}'.")

    def _handle_add(
        self,
        frontend_dir: Path,
        packages: list[str],
        *,
        dev: bool,
        expose: str | None,
        css: str | None,
        namespace: bool,
        import_path: str | None,
        no_install: bool,
    ) -> None:
        if not packages:
            raise CommandError("Specify at least one npm package, e.g. `manage.py vite add chart.js --expose Chart`.")

        if (expose or css or import_path) and len(packages) > 1:
            raise CommandError("--expose, --css, and --import-path can only be used with a single package.")

        parsed_specs = []
        for raw_pkg in packages:
            try:
                parsed_specs.append(parse_npm_package_spec(raw_pkg))
            except ValueError as exc:
                raise CommandError(str(exc)) from exc

        if not no_install:
            npm = NpmManager(cwd=frontend_dir)
            if not npm.is_npm_installed():
                raise CommandError(
                    f"npm binary '{npm.npm_bin}' not found. Ensure Node.js and npm are installed."
                )
            raw_to_install = [spec.raw for spec in parsed_specs]
            if not npm.npm_install_packages(raw_to_install, dev=dev):
                raise CommandError(f"Failed to install npm package(s): {', '.join(raw_to_install)}")

        if expose or css or import_path:
            pkg_spec = parsed_specs[0]
            try:
                plugins_path = register_package(
                    frontend_dir,
                    pkg_spec.name,
                    expose=expose,
                    css=css,
                    namespace=namespace,
                    import_path=import_path,
                )
            except ValueError as exc:
                raise CommandError(str(exc)) from exc
            self.stdout.write(
                self.style.SUCCESS(f"Registered '{pkg_spec.name}' in {plugins_path}")
            )
        else:
            names = ", ".join(spec.name for spec in parsed_specs)
            self.stdout.write(
                self.style.SUCCESS(
                    f"Added {names}. Import them directly in your JS modules "
                    "or re-run with `--expose <GlobalName>` to expose on `window`."
                )
            )

    def _handle_remove(
        self,
        frontend_dir: Path,
        items: list[str],
        *,
        no_install: bool,
    ) -> None:
        if not items:
            raise CommandError("Specify at least one package or preset name to remove.")

        registry = load_registry(frontend_dir)
        npm_packages_to_uninstall: list[str] = []
        registry_keys_to_remove: list[str] = []

        for item in items:
            entry = registry.get("plugins", {}).get(item)
            if entry and entry.get("type") == "preset":
                npm_packages_to_uninstall.extend(entry.get("packages", []))
                registry_keys_to_remove.append(item)
            else:
                try:
                    spec = parse_npm_package_spec(item)
                except ValueError as exc:
                    raise CommandError(str(exc)) from exc
                npm_packages_to_uninstall.append(spec.name)
                registry_keys_to_remove.append(spec.name)

        if not no_install and npm_packages_to_uninstall:
            npm = NpmManager(cwd=frontend_dir)
            if not npm.is_npm_installed():
                raise CommandError(
                    f"npm binary '{npm.npm_bin}' not found. Ensure Node.js and npm are installed."
                )
            if not npm.npm_uninstall_packages(npm_packages_to_uninstall):
                raise CommandError(
                    f"Failed to uninstall npm package(s): {', '.join(npm_packages_to_uninstall)}"
                )

        removed_from_registry = [
            key for key in registry_keys_to_remove if unregister_item(frontend_dir, key)
        ]
        if removed_from_registry:
            self.stdout.write(
                self.style.SUCCESS(
                    f"Removed {', '.join(removed_from_registry)} from django-vite-kit plugin registry."
                )
            )
        else:
            self.stdout.write(self.style.SUCCESS(f"Removed {', '.join(items)}."))

    def _handle_preset(
        self,
        frontend_dir: Path,
        preset_names: list[str],
        *,
        show_list: bool,
        no_install: bool,
    ) -> None:
        if show_list or not preset_names:
            self.stdout.write("Available django-vite-kit JavaScript presets:\n")
            for preset in list_presets():
                pkgs = ", ".join(preset.packages)
                self.stdout.write(f"  - {preset.name:<10} {preset.description} [{pkgs}]")
            return

        resolved_presets = []
        packages_to_install: list[str] = []
        for name in preset_names:
            try:
                preset = get_preset(name)
            except KeyError as exc:
                raise CommandError(str(exc)) from exc
            resolved_presets.append(preset)
            for pkg in preset.packages:
                if pkg not in packages_to_install:
                    packages_to_install.append(pkg)

        if not no_install and packages_to_install:
            npm = NpmManager(cwd=frontend_dir)
            if not npm.is_npm_installed():
                raise CommandError(
                    f"npm binary '{npm.npm_bin}' not found. Ensure Node.js and npm are installed."
                )
            if not npm.npm_install_packages(packages_to_install):
                raise CommandError(
                    f"Failed to install preset packages: {', '.join(packages_to_install)}"
                )

        for preset in resolved_presets:
            plugins_path = register_preset(frontend_dir, preset.name)
            self.stdout.write(
                self.style.SUCCESS(f"Enabled preset '{preset.name}' in {plugins_path}")
            )

    def _handle_dev(self, frontend_dir: Path, *, use_honcho: bool) -> None:
        npm = NpmManager(cwd=frontend_dir)
        if not npm.is_npm_installed():
            raise CommandError(
                f"npm binary '{npm.npm_bin}' not found. Ensure Node.js and npm are installed."
            )

        if use_honcho:
            honcho_bin = get_config("DJANGO_VITE_KIT_HONCHO_BIN_PATH")
            if not shutil.which(honcho_bin):
                raise CommandError(
                    f"'{honcho_bin}' is not installed. Install it (e.g. `uv add honcho`) or omit --use-honcho."
                )
            base_dir = Path(getattr(settings, "BASE_DIR", Path.cwd()))
            self.stdout.write(self.style.SUCCESS("Starting Vite and Django with Honcho..."))
            try:
                subprocess.run([honcho_bin, "start"], cwd=base_dir, check=True)
            except KeyboardInterrupt:
                self.stdout.write(self.style.WARNING("\nStopping processes..."))
            except subprocess.CalledProcessError as exc:
                raise CommandError(f"Honcho exited with status {exc.returncode}") from exc
            return

        self.stdout.write(self.style.SUCCESS(f"Starting Vite dev server in {frontend_dir}..."))
        try:
            ok = npm.run_command(["run", "dev"])
            if not ok:
                raise CommandError("Vite dev server exited with an error.")
        except KeyboardInterrupt:
            self.stdout.write(self.style.WARNING("\nVite dev server stopped."))
