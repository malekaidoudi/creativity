"""Mission Dossier compiler for Planned Tasks."""
import os
from pathlib import Path
from typing import Optional
from orchestrator.core.atomic_writer import AtomicWriter
from interface.phases_parser import PhasesParser


class MissionManager:
    """Compiles task scope, rules, and skills into a mission-{task_id}.md file."""

    def __init__(self, governance_dir: Path):
        self.gov_dir = governance_dir
        self.missions_dir = governance_dir / "missions"
        self.missions_dir.mkdir(parents=True, exist_ok=True)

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

        # 2. Gather rules
        rules_content = ""
        rules_dir = self.gov_dir / "rules"
        if rules_dir.exists():
            for rule_file in sorted(rules_dir.glob("*.md")):
                rules_content += f"\n### {rule_file.name}\n"
                rules_content += rule_file.read_text(encoding="utf-8") + "\n"
        if not rules_content:
            rules_content = "No project-specific rules defined."

        # 3. Gather skills
        skills_content = ""
        skills_dir = self.gov_dir / "skills"
        if skills_dir.exists():
            for skill_file in sorted(skills_dir.glob("*.md")):
                skills_content += f"\n### {skill_file.name}\n"
                skills_content += skill_file.read_text(encoding="utf-8") + "\n"
        if not skills_content:
            skills_content = "No project-specific skills defined."

        # 4. Compile markdown
        lines = [
            f"# Mission Dossier: {target_task.name} ({target_task.id})",
            "",
            f"**Priority:** {getattr(target_task, 'priority', 'MEDIUM')}",
            f"**Complexity:** {getattr(target_task, 'complexity', 'MEDIUM')}",
            f"**Estimated Duration:** {getattr(target_task, 'duration', 'TBD')}",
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
            ""
        ]

        dest_file = self.missions_dir / f"mission-{task_id}.md"
        AtomicWriter.write_text(dest_file, "\n".join(lines))
        return str(dest_file)
