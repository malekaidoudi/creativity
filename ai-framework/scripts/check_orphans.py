#!/usr/bin/env python3
"""Check which orchestrator/ modules are true orphans (not used even transitively)."""
import ast
from pathlib import Path

ORCH_ROOT = Path(__file__).resolve().parent.parent / "orchestrator"
DESKTOP_ROOT = Path(__file__).resolve().parent.parent / "orchestrator-desktop"

# All modules under orchestrator/
ORCH_MODULES = set()
for py in ORCH_ROOT.rglob("*.py"):
    if py.name == "__init__.py" or "venv" in str(py):
        continue
    rel = py.relative_to(ORCH_ROOT).with_suffix("").as_posix()
    ORCH_MODULES.add(rel.replace("/", "."))

def _normalize(mod):
    if mod and mod.startswith("orchestrator."):
        return mod[len("orchestrator."):]
    return mod

def collect_imports(root_dir):
    imports = set()
    for py in root_dir.rglob("*.py"):
        if "__pycache__" in str(py) or "venv" in str(py):
            continue
        try:
            tree = ast.parse(py.read_text(encoding="utf-8"))
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                mod = _normalize(node.module)
                if mod:
                    for m in ORCH_MODULES:
                        if mod == m or mod.startswith(m + "."):
                            imports.add(m)
    return imports

# Step 1: direct imports from desktop
direct = collect_imports(DESKTOP_ROOT)

# Step 2: transitive imports within orchestrator/
all_used = set(direct)
changed = True
while changed:
    changed = False
    for mod in list(all_used):
        mod_path = ORCH_ROOT / "/".join(mod.split("."))
        mod_path = mod_path.with_suffix(".py")
        if not mod_path.exists():
            continue
        try:
            tree = ast.parse(mod_path.read_text(encoding="utf-8"))
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                imported = _normalize(node.module)
                if imported:
                    for m in ORCH_MODULES:
                        if (imported == m or imported.startswith(m + ".")) and m not in all_used:
                            all_used.add(m)
                            changed = True

print("=== ORCHESTRATOR MODULES USED (direct or transitive) ===")
for m in sorted(all_used):
    print(m)

print("\n=== ORCHESTRATOR MODULES NOT USED (true orphans) ===")
orphans = ORCH_MODULES - all_used
if orphans:
    for m in sorted(orphans):
        print(m)
        parts = m.split(".")
        path = ORCH_ROOT / "/".join(parts)
        path = path.with_suffix(".py")
        print(f"   rm {path.relative_to(ORCH_ROOT.parent)}")
else:
    print("No orphans found — all modules are needed.")
