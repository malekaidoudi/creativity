#!/usr/bin/env python3
"""Migrate an existing project from Workflow V2 to Workflow V3.

Usage:
    python scripts/migrate_project_v3.py <project_path> [--dry-run]

This script:
1. Backs up the old status.md
2. Creates project-metadata.yaml
3. Creates ai-governance/ad-hoc/ and ai-governance/snapshots/
4. Creates timeline-events.jsonl with a migration event
5. Rewrites status.md in the new lightweight checkpoint format
6. Creates an empty workflow.lock (ready for use)
"""

import argparse
import json
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path


def parse_old_status(raw: str) -> dict:
    """Extract fields from legacy status.md (v1 or v2)."""
    data = {
        "phase": "init",
        "workflow_step": "",
        "task": "",
        "validation_state": "PENDING",
        "next_prompt": "",
    }

    # Phase
    m = re.search(r"(?:phase|Phase):\s*(\S+)", raw)
    if m:
        data["phase"] = m.group(1).strip()

    # Workflow step / current prompt
    m = re.search(r"(?:current_prompt|Current Prompt|workflow_step|step_name):\s*(\S+)", raw, re.IGNORECASE)
    if m:
        data["workflow_step"] = m.group(1).strip()

    # Task
    m = re.search(r"(?:task_id|task|Task):\s*(\S+)", raw)
    if m:
        data["task"] = m.group(1).strip()

    # Validation state
    m = re.search(r"(?:State|state|validation_state):\s*(\w+)", raw)
    if m:
        val = m.group(1).strip().upper()
        valid = {"PENDING", "SUBMITTED", "REVIEW_APPROVED", "VALIDATED", "COMPLETE"}
        data["validation_state"] = val if val in valid else "PENDING"

    # Next action prompt
    m = re.search(r"(?:prompt|next_prompt|Prompt):\s*(\S+)", raw)
    if m:
        data["next_prompt"] = m.group(1).strip()

    return data


def generate_metadata(project_path: Path, old_status: dict) -> str:
    """Generate project-metadata.yaml content."""
    now = datetime.now(timezone.utc).isoformat()
    project_name = project_path.name
    return f"""name: {project_name}
created_at: {now}
project_type: SaaS

agents:
  architect:
    name: Claude
    role: CTO
    model: claude-sonnet-4
  developer:
    name: Antigravity
    role: Developer
    model: claude-sonnet-4

workflow_version: "3.0"
status: ACTIVE

last_checkpoint: {now}
active_context:
  type: PLANNED_TASK
  id: {old_status.get("task", "TASK-01-01")}
"""


def generate_new_status(old_status: dict) -> str:
    """Generate lightweight status.md (v3 checkpoint format)."""
    ctx_type = "PLANNED_TASK" if old_status.get("task") else "IDLE"
    ctx_id = old_status.get("task", "")
    prompt = old_status.get("next_prompt", old_status.get("workflow_step", "PROMPT-000"))
    return f"""# Status

## Phase
- Current: {old_status["phase"]}

## Workflow Step
- Current: {old_status["workflow_step"]}

## Current Context
- type: {ctx_type}
- id: {ctx_id}

## Next Action
- Prompt: {prompt}

## Validation
- State: {old_status["validation_state"]}
"""


def migrate(project_path: Path, dry_run: bool = False) -> None:
    gov_dir = project_path / "ai-governance"
    if not gov_dir.exists():
        print(f"ERROR: No ai-governance directory found in {project_path}")
        sys.exit(1)

    status_path = gov_dir / "status.md"
    if not status_path.exists():
        print(f"ERROR: status.md not found in {gov_dir}")
        sys.exit(1)

    raw = status_path.read_text(encoding="utf-8")
    old_status = parse_old_status(raw)

    print(f"Migrating project: {project_path.name}")
    print(f"  Phase: {old_status['phase']}")
    print(f"  Workflow Step: {old_status['workflow_step']}")
    print(f"  Task: {old_status['task']}")
    print(f"  Validation: {old_status['validation_state']}")

    if dry_run:
        print("  [DRY RUN] No changes written.")
        return

    # 1. Backup old status
    backup = gov_dir / f"status.md.v2-backup.{datetime.now(timezone.utc):%Y%m%d%H%M%S}"
    shutil.copy2(status_path, backup)
    print(f"  Backed up old status -> {backup.name}")

    # 2. Write new status.md
    new_status = generate_new_status(old_status)
    status_path.write_text(new_status, encoding="utf-8")
    print("  Written new lightweight status.md")

    # 3. Create project-metadata.yaml
    meta_path = project_path / "project-metadata.yaml"
    if meta_path.exists():
        meta_backup = project_path / f"project-metadata.yaml.v2-backup.{datetime.now(timezone.utc):%Y%m%d%H%M%S}"
        shutil.copy2(meta_path, meta_backup)
    meta_path.write_text(generate_metadata(project_path, old_status), encoding="utf-8")
    print("  Written project-metadata.yaml")

    # 4. Create directories
    (gov_dir / "ad-hoc").mkdir(exist_ok=True)
    (gov_dir / "snapshots").mkdir(exist_ok=True)
    print("  Created ad-hoc/ and snapshots/")

    # 5. Create timeline-events.jsonl (append if exists)
    event = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "event_type": "MIGRATION",
        "task_id": "PROJECT_MIGRATED",
        "origin": "SYSTEM",
        "details": {"from_version": "2.0", "to_version": "3.0"},
    }
    events_path = gov_dir / "timeline-events.jsonl"
    with events_path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(event) + "\n")
    print("  Appended migration event to timeline-events.jsonl")

    # 6. Create empty workflow.lock
    lock_path = gov_dir / "workflow.lock"
    lock_path.write_text("", encoding="utf-8")
    print("  Created workflow.lock")

    print("  DONE.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Migrate project to Workflow V3")
    parser.add_argument("project_path", help="Path to project root")
    parser.add_argument("--dry-run", action="store_true", help="Preview without writing")
    args = parser.parse_args()

    path = Path(args.project_path).expanduser().resolve()
    migrate(path, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
