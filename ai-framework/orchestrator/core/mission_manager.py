"""Mission Dossier compiler for Planned Tasks."""
import os
import re
from pathlib import Path
from typing import Optional
from orchestrator.core.atomic_writer import AtomicWriter
from interface.phases_parser import PhasesParser
from utils.logger import Logger


class MissionManager:
    """Compiles task scope, rules, and skills into a mission-{task_id}.md file."""

    # Role tags that can appear in phases.md task metadata
    _ROLE_TAGS = {"backend", "frontend", "mobile", "ui", "api"}

    def __init__(self, governance_dir: Path):
        self.gov_dir = governance_dir
        self.missions_dir = governance_dir / "missions"
        self.missions_dir.mkdir(parents=True, exist_ok=True)

    def _latest_mtime(self, directory: Path) -> float:
        """Return the latest modification time among all files in directory."""
        latest = 0.0
        if directory.exists():
            for f in directory.rglob("*"):
                if f.is_file():
                    latest = max(latest, f.stat().st_mtime)
        return latest

    def is_dossier_stale(self, task_id: str) -> bool:
        """Return True if rules/ or skills/ have been modified since the dossier was generated."""
        dossier = self.missions_dir / f"mission-{task_id}.md"
        if not dossier.exists():
            return True
        dossier_mtime = dossier.stat().st_mtime

        rules_dir = self.gov_dir / "rules"
        skills_dir = self.gov_dir / "skills"
        team_path = self.gov_dir / "team.md"

        if self._latest_mtime(rules_dir) > dossier_mtime:
            return True
        if self._latest_mtime(skills_dir) > dossier_mtime:
            return True
        if team_path.exists() and team_path.stat().st_mtime > dossier_mtime:
            return True
        return False

    def _detect_task_role(self, task_id: str, target_task) -> Optional[str]:
        """Detect the primary role for a task.

        Priority:
        1. ``assignments.md`` table (task_id → Primary Profile)
        2. Task tags from ``phases.md`` (backend/frontend/mobile/ui/api)
        """
        # 1. Try assignments.md
        assignments_path = self.gov_dir / "assignments.md"
        if assignments_path.exists():
            text = assignments_path.read_text(encoding="utf-8")
            for line in text.splitlines():
                if not line.startswith("|") or "---" in line:
                    continue
                parts = [p.strip() for p in line.split("|")]
                # | Task ID | Task Name | Primary Profile | Reviewer Profile | Status |
                # parts = ['', 'Task ID', 'Task Name', 'Primary Profile', ...]
                if len(parts) >= 4:
                    row_task_id = parts[1]
                    primary_profile = parts[3].lower()
                    if row_task_id == task_id and primary_profile:
                        # Map profile name to role key
                        role = primary_profile.replace(" agent", "").strip()
                        if role in ("backend", "frontend", "mobile", "devops", "architect", "qa"):
                            return role

        # 2. Fallback to task tags
        tags = getattr(target_task, "tags", []) or []
        for tag in tags:
            tag_lower = tag.lower()
            if tag_lower in self._ROLE_TAGS:
                # Map ui → frontend, api → backend
                if tag_lower == "ui":
                    return "frontend"
                if tag_lower == "api":
                    return "backend"
                return tag_lower

        return None

    def _read_governance_file(self, directory: Path, file_name: str) -> Optional[str]:
        """Safely read a governance file, returning None if missing."""
        path = directory / file_name
        if path.exists():
            return path.read_text(encoding="utf-8")
        return None

    def generate_dossier(self, task_id: str) -> str:
        """Parse phases.md to find the task, fetch rules/skills, and write the dossier."""
        phases_path = self.gov_dir / "phases.md"
        if not phases_path.exists():
            raise FileNotFoundError(f"phases.md not found at {phases_path}")

        # 1. Parse phases.md
        phases = PhasesParser.parse(phases_path)
        target_task = None
        for phase in phases:
            for task in phase.tasks:
                if task.id == task_id:
                    target_task = task
                    break
            if target_task:
                break

        if not target_task:
            raise ValueError(f"Task '{task_id}' not found in phases.md")

        # 2. Detect role
        detected_role = self._detect_task_role(task_id, target_task)

        # 3. Gather rules — base + local delta + role-specific (v3.4.2 base+delta)
        rules_dir = self.gov_dir / "rules"
        rules_content = ""

        base_rules = self._read_governance_file(rules_dir, "rules.md")
        local_rules = self._read_governance_file(rules_dir, "rules.local.md")
        if base_rules or local_rules:
            rules_content += "\n### Base Rules (Global)\n"
            rules_content += base_rules or ""
            if local_rules:
                rules_content += f"\n\n### Local Delta\n{local_rules}\n"
        else:
            rules_content = "No project-specific rules defined."

        if detected_role:
            role_file = f"rules.{detected_role}.md"
            role_rules = self._read_governance_file(rules_dir, role_file)
            if role_rules:
                rules_content += f"\n### {role_file} ({detected_role.title()})\n{role_rules}\n"
            else:
                Logger.warn(
                    f"Role-specific rules '{role_file}' not found for task {task_id}. "
                    "Falling back to common rules only."
                )

        # 4. Gather skills — base + local delta + role-specific (v3.4.2 base+delta)
        skills_dir = self.gov_dir / "skills"
        skills_content = ""

        base_skills = self._read_governance_file(skills_dir, "skills.md")
        local_skills = self._read_governance_file(skills_dir, "skills.local.md")
        if base_skills or local_skills:
            skills_content += "\n### Base Skills (Global)\n"
            skills_content += base_skills or ""
            if local_skills:
                skills_content += f"\n\n### Local Delta\n{local_skills}\n"
        else:
            skills_content = "No project-specific skills defined."

        if detected_role:
            role_skill_file = f"skills.{detected_role}.md"
            role_skills = self._read_governance_file(skills_dir, role_skill_file)
            if role_skills:
                skills_content += f"\n### {role_skill_file} ({detected_role.title()})\n{role_skills}\n"
            else:
                Logger.warn(
                    f"Role-specific skills '{role_skill_file}' not found for task {task_id}. "
                    "Falling back to common skills only."
                )

        # 5. Gather team profiles
        team_content = ""
        team_path = self.gov_dir / "team.md"
        if team_path.exists():
            team_content = team_path.read_text(encoding="utf-8")
        else:
            team_content = "No team profiles available."

        # 6. Compile markdown
        lines = [
            f"# Mission Dossier: {target_task.name} ({target_task.id})",
            "",
            f"**Priority:** {getattr(target_task, 'priority', 'MEDIUM')}",
            f"**Complexity:** {getattr(target_task, 'complexity', 'MEDIUM')}",
            f"**Estimated Duration:** {getattr(target_task, 'duration', 'TBD')}",
            f"**Detected Role:** {detected_role or 'unspecified'}",
            "",
            "---",
            "",
            "## 1. Functional Objective & Scope",
            target_task.scope or "No scope defined in phases.md",
            "",
            "---",
            "",
            "## 2. Technical & Architecture Constraints",
            "Please align all changes strictly with the system architecture.",
            "Avoid over-engineering. Do not modify scopes or design architectures without approval.",
            "",
            "---",
            "",
            "## 3. Mandatory Development Rules",
            rules_content,
            "",
            "---",
            "",
            "## 4. Required Skills & Guidelines",
            skills_content,
            "",
            "---",
            "",
            "## 5. Assigned Team Profiles",
            team_content,
            ""
        ]

        dest_file = self.missions_dir / f"mission-{task_id}.md"
        AtomicWriter.write_text(dest_file, "\n".join(lines))
        return str(dest_file)
