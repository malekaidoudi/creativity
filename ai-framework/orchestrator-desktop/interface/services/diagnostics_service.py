"""Diagnostics & project-launch domain.

Provides environment dependency checks and the "start project" launch plan.
Implemented as a mixin consumed by OrchestratorInterface; methods rely on shared
facade state (self._active_project) and helpers (self._ok / self._err).

LAYER: INTERFACE LAYER
"""
from pathlib import Path
from typing import Optional, List

from interface.contracts import ErrorSeverity, InterfaceResult


class DiagnosticsMixin:
    """Environment diagnostics and project start-plan resolution."""

    def _scan_stack(self, root: Optional[Path]) -> dict:
        """Detect the technology stack of a project by scanning its root and one
        level of immediate (non-hidden) subdirectories (monorepo support).

        Returns a dict of boolean flags plus located directories:
        is_nodejs, pnpm, npm, yarn, docker, unity, fastlane, pkg_dir, compose_dir.
        """
        flags = {
            "is_nodejs": False, "pnpm": False, "npm": False, "yarn": False,
            "docker": False, "unity": False, "fastlane": False,
            "pkg_dir": None, "compose_dir": None,
        }
        if not root:
            return flags

        scan_dirs = [root]
        try:
            scan_dirs += [s for s in root.iterdir() if s.is_dir() and not s.name.startswith(".")]
        except Exception:
            pass

        for d in scan_dirs:
            if (d / "package.json").exists():
                flags["is_nodejs"] = True
                if flags["pkg_dir"] is None:
                    flags["pkg_dir"] = d
            if (d / "pnpm-lock.yaml").exists():
                flags["pnpm"] = True
            if (d / "package-lock.json").exists():
                flags["npm"] = True
            if (d / "yarn.lock").exists():
                flags["yarn"] = True
            for cf in ("docker-compose.yml", "docker-compose.yaml"):
                if (d / cf).exists():
                    flags["docker"] = True
                    if flags["compose_dir"] is None:
                        flags["compose_dir"] = d
            if (d / "Dockerfile").exists():
                flags["docker"] = True
            if (d / "ProjectSettings").is_dir() or (d / "Assets").is_dir():
                flags["unity"] = True
            if (d / "fastlane").is_dir() or (d / "Gemfile").exists():
                flags["fastlane"] = True

        return flags

    def get_start_plan(self, deps: Optional[list] = None) -> InterfaceResult:
        """Build a plan to start/run the active project based on its stack.

        SCHEMA: (deps: Optional[list] = None) -> InterfaceResult(data: dict)
        `deps` may be a previously computed run_diagnostics() result to avoid
        re-scanning; if omitted it is computed internally.
        data = {
            available: bool,        # True only if a command exists AND nothing is missing
            kind: str | None,       # 'node' | 'docker' | 'unity' | None
            command: str | None,    # shell command to execute
            cwd: str,               # working directory
            label: str,             # human-readable description
            missing: List[str],     # required tools that are not installed
            reason: str,            # explanation when not available
        }
        """
        import shutil

        if not self._active_project:
            return self._err("NO_PROJECT", "Aucun projet actif.", ErrorSeverity.WARNING)

        try:
            root = Path(self._active_project.root_path)
        except Exception as e:
            return self._err("NO_PROJECT", f"Chemin projet invalide: {e}", ErrorSeverity.WARNING)

        stack = self._scan_stack(root)

        # Diagnostics give us robust installed-state (esp. for Unity/Docker).
        if deps is None:
            deps = self.run_diagnostics().data or []
        dep_map = {d["name"]: d for d in deps}

        def is_installed(name: str, cmd: str) -> bool:
            if name in dep_map:
                return bool(dep_map[name].get("installed"))
            return shutil.which(cmd) is not None

        kind = None
        command = None
        cwd = str(root)
        label = ""
        missing: List[str] = []
        reason = ""

        # Priority: Node app > Docker > Unity.
        if stack["is_nodejs"] and stack["pkg_dir"]:
            kind = "node"
            pkg_dir = stack["pkg_dir"]
            cwd = str(pkg_dir)

            # Package manager from lockfile (default to npm).
            if stack["pnpm"]:
                pm_name, pm_cmd = "PNPM", "pnpm"
            elif stack["yarn"]:
                pm_name, pm_cmd = "Yarn", "yarn"
            else:
                pm_name, pm_cmd = "NPM", "npm"

            # Pick the best available script from package.json.
            script = None
            try:
                import json
                pkg = json.loads((pkg_dir / "package.json").read_text(encoding="utf-8"))
                scripts = pkg.get("scripts", {}) or {}
                for candidate in ("dev", "start", "serve"):
                    if candidate in scripts:
                        script = candidate
                        break
            except Exception:
                pass

            if script is None:
                reason = "Aucun script 'dev', 'start' ou 'serve' trouvé dans package.json."
            else:
                run_kw = "run " if script not in ("start",) else ""
                command = f"{pm_cmd} install && {pm_cmd} {run_kw}{script}".replace("  ", " ")
                label = f"{pm_cmd} {('run ' + script) if script != 'start' else 'start'}"

            for n, cmd in (("Node.js", "node"), (pm_name, pm_cmd)):
                if not is_installed(n, cmd):
                    missing.append(n)

        elif stack["docker"] and stack["compose_dir"]:
            kind = "docker"
            cwd = str(stack["compose_dir"])
            command = "docker compose up"
            label = "docker compose up"
            if not is_installed("Docker", "docker"):
                missing.append("Docker")

        elif stack["unity"]:
            kind = "unity"
            unity_dep = dep_map.get("Unity Editor", {})
            unity_path = unity_dep.get("path")
            if not unity_dep.get("installed") or not unity_path or unity_path == "N/A":
                missing.append("Unity Editor")
            else:
                command = f'"{unity_path}" -projectPath "{root}"'
                label = f"Ouvrir le projet dans Unity ({unity_dep.get('version', '')})".strip()

        else:
            reason = "Type de projet non reconnu : impossible de déterminer une commande de démarrage."

        available = bool(command) and not missing
        return self._ok({
            "available": available,
            "kind": kind,
            "command": command,
            "cwd": cwd,
            "label": label,
            "missing": missing,
            "reason": reason,
        })

    def run_diagnostics(self) -> InterfaceResult:
        """Runs project-dependent checks for development dependencies.

        Always checks Git and Python 3 (required for every project). The remaining
        tools (Node.js, PNPM, NPM, Yarn, Docker, Unity Editor, Fastlane) are only
        included when the active project's root indicates they are relevant.

        Returns a list of dicts with keys:
        name, type, installed, version, path, install_cmd, doc_url
        """
        import shutil
        import subprocess
        from pathlib import Path

        results = []

        # ── Detect project type from the active project's root ──
        root: Optional[Path] = None
        if self._active_project:
            try:
                root = Path(self._active_project.root_path)
            except Exception:
                root = None

        stack = self._scan_stack(root)
        is_nodejs = stack["is_nodejs"]
        has_pnpm_lock = stack["pnpm"]
        has_npm_lock = stack["npm"]
        has_yarn_lock = stack["yarn"]
        is_docker = stack["docker"]
        is_unity = stack["unity"]
        is_fastlane = stack["fastlane"]

        # Helper to execute command and return output/version
        def get_cmd_version(cmd_list, version_arg="--version"):
            try:
                res = subprocess.run(cmd_list + [version_arg], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=2)
                if res.returncode == 0:
                    out = res.stdout.strip() or res.stderr.strip()
                    for line in out.splitlines():
                        if any(x in line.lower() for x in ["version", "git", "python", "docker", "fastlane"]):
                            return line
                    return out.splitlines()[0] if out else "Unknown"
            except Exception:
                pass
            return "Unknown"

        def check_cmd(name, type_, cmd, version_arg="--version", install_cmd=None, doc_url=None, aliases=None):
            """Resolve a command-line tool and append its diagnostic entry."""
            path = None
            for candidate in [cmd] + (aliases or []):
                path = shutil.which(candidate)
                if path:
                    break
            installed = path is not None
            version = get_cmd_version([path or cmd], version_arg) if installed else "N/A"
            results.append({
                "name": name,
                "type": type_,
                "installed": installed,
                "version": version,
                "path": path or "N/A",
                "install_cmd": install_cmd,
                "doc_url": doc_url,
            })

        # 1. Git (always required)
        check_cmd("Git", "Required", "git",
                  install_cmd="brew install git",
                  doc_url="https://git-scm.com/downloads")

        # 2. Python 3 (always required)
        check_cmd("Python 3", "Required", "python3",
                  install_cmd="brew install python3",
                  doc_url="https://www.python.org/downloads/",
                  aliases=["python"])

        # 3. Node.js ecosystem (only when relevant)
        if is_nodejs:
            check_cmd("Node.js", "Required", "node",
                      install_cmd="brew install node",
                      doc_url="https://nodejs.org/")

            if has_pnpm_lock:
                check_cmd("PNPM", "Required", "pnpm",
                          install_cmd="npm install -g pnpm",
                          doc_url="https://pnpm.io/installation")
            if has_npm_lock:
                check_cmd("NPM", "Required", "npm",
                          install_cmd="brew install node",
                          doc_url="https://docs.npmjs.com/downloading-and-installing-node-js-and-npm")
            if has_yarn_lock:
                check_cmd("Yarn", "Required", "yarn",
                          install_cmd="npm install -g yarn",
                          doc_url="https://yarnpkg.com/getting-started/install")

        # 4. Docker (only when relevant)
        if is_docker:
            check_cmd("Docker", "Required", "docker",
                      install_cmd="brew install --cask docker",
                      doc_url="https://www.docker.com/products/docker-desktop/")

        # 5. Unity Editor (only when relevant)
        if is_unity:
            unity_path = None
            unity_version = "N/A"

            # Candidate editor install roots to scan for "*/Unity.app/.../Unity"
            home = Path.home()
            editor_roots = [
                Path("/Applications/Unity/Hub/Editor"),
                home / "Applications/Unity/Hub/Editor",
            ]

            # Honor Unity Hub's configured secondary install path, if any.
            hub_cfg_dir = home / "Library/Application Support/UnityHub"
            try:
                import json
                sec_file = hub_cfg_dir / "secondaryInstallPath.json"
                if sec_file.exists():
                    raw = sec_file.read_text(encoding="utf-8").strip().strip('"')
                    if raw:
                        editor_roots.append(Path(raw))
            except Exception:
                pass

            # Scan editor roots (newest version first).
            for root_dir in editor_roots:
                if root_dir.exists():
                    editors = sorted(root_dir.glob("*/Unity.app/Contents/MacOS/Unity"), reverse=True)
                    if editors:
                        unity_path = str(editors[0])
                        unity_version = editors[0].parents[3].name
                        break

            # Editors explicitly registered in Unity Hub (custom locations).
            if not unity_path:
                try:
                    import json
                    editors_file = hub_cfg_dir / "editors-v2.json"
                    if editors_file.exists():
                        data = json.loads(editors_file.read_text(encoding="utf-8"))
                        entries = data.values() if isinstance(data, dict) else data
                        for entry in entries:
                            locations = (entry or {}).get("location") or []
                            if isinstance(locations, str):
                                locations = [locations]
                            for loc in locations:
                                cand = Path(loc)
                                if cand.name != "Unity":
                                    cand = cand / "Contents/MacOS/Unity"
                                if cand.exists():
                                    unity_path = str(cand)
                                    unity_version = (entry or {}).get("version", "Unknown")
                                    break
                            if unity_path:
                                break
                except Exception:
                    pass

            # Standalone install / CLI on PATH.
            if not unity_path:
                standalone_path = Path("/Applications/Unity/Unity.app/Contents/MacOS/Unity")
                if standalone_path.exists():
                    unity_path = str(standalone_path)
                    unity_version = "Unknown"
            if not unity_path:
                cli = shutil.which("Unity") or shutil.which("unity")
                if cli:
                    unity_path = cli
                    unity_version = "Installed (CLI available)"

            # Distinguish "only Unity Hub installed" from a real editor.
            hub_only = unity_path is None and (
                Path("/Applications/Unity Hub.app").exists()
                or (home / "Applications/Unity Hub.app").exists()
            )
            if hub_only:
                unity_version = "Unity Hub found — no Editor installed"

            results.append({
                "name": "Unity Editor",
                "type": "Required",
                "installed": unity_path is not None,
                "version": unity_version,
                "path": unity_path or "N/A",
                "install_cmd": None,
                "doc_url": "unityhub://" if hub_only else "https://unity.com/download",
            })

        # 6. Fastlane (only when relevant)
        if is_fastlane:
            fastlane_path = shutil.which("fastlane")
            fastlane_installed = fastlane_path is not None
            fastlane_ver = get_cmd_version(["fastlane"], "version") if fastlane_installed else "N/A"
            if fastlane_ver != "N/A" and "fastlane" in fastlane_ver:
                for line in fastlane_ver.splitlines():
                    if "fastlane" in line:
                        fastlane_ver = line.strip()
                        break
            results.append({
                "name": "Fastlane",
                "type": "Required",
                "installed": fastlane_installed,
                "version": fastlane_ver,
                "path": fastlane_path or "N/A",
                "install_cmd": "brew install fastlane",
                "doc_url": "https://docs.fastlane.tools/",
            })

        return self._ok(results)
