"""Parse project phases.md into structured phase/task data."""

from pathlib import Path
import re
import sys

# Add orchestrator to path for model imports
_orchestrator_root = Path(__file__).resolve().parent.parent.parent / "orchestrator"
if str(_orchestrator_root) not in sys.path:
    sys.path.insert(0, str(_orchestrator_root))

from models.phase import PhaseDTO_v1, PhaseTaskDTO_v1


class PhasesParser:
    """Reads ai-governance/phases.md and extracts phases + tasks."""

    @staticmethod
    def parse(phases_path: Path) -> list[PhaseDTO_v1]:
        if not phases_path.exists():
            return []

        raw = phases_path.read_text(encoding="utf-8")
        return PhasesParser._parse_text(raw)

    @staticmethod
    def _parse_text(raw: str) -> list[PhaseDTO_v1]:
        phases: list[PhaseDTO_v1] = []
        current_phase: PhaseDTO_v1 | None = None
        current_task: PhaseTaskDTO_v1 | None = None
        in_scope = False
        scope_lines: list[str] = []
        in_ac = False

        for line in raw.splitlines():
            # Major Phase header: # PHASE I: Name or # PHASE 1: Name or # PHASE-I: Name
            major_phase_match = re.match(r"^#\s+(PHASE[\s-](?:[IVX]+|\d+)):\s*(.+)$", line, re.IGNORECASE)
            
            # Sub-Phase header: ## PHASE-01: Name
            sub_phase_match = re.match(r"^##\s+(PHASE-\d+):\s*(.+)$", line)
            
            phase_match = major_phase_match or sub_phase_match
            if phase_match:
                if current_task:
                    current_task.scope = "\n".join(scope_lines).strip()
                    scope_lines = []
                    in_scope = False
                    if current_phase:
                        current_phase.tasks.append(current_task)
                    current_task = None
                if current_phase:
                    phases.append(current_phase)
                
                raw_id = phase_match.group(1).upper().replace(" ", "-")
                raw_name = phase_match.group(2).strip()
                
                # Determine status
                status = "PENDING"
                if "LOCKED" in raw_name.upper():
                    status = "LOCKED"
                    
                current_phase = PhaseDTO_v1(
                    id=raw_id,
                    name=raw_name,
                    status=status,
                )
                continue

            # Objective under a phase
            if current_phase and not current_task:
                obj_match = re.match(r"^###\s*Objective\s*$", line, re.IGNORECASE)
                if obj_match:
                    continue  # next lines are objective text
                if current_phase.objective == "":
                    # Read lines until next header
                    stripped = line.strip()
                    if stripped:
                        if stripped.startswith("#") or stripped.startswith("|"):
                            pass
                        else:
                            current_phase.objective = stripped
                            continue

            # Duration under a phase
            dur_match = re.match(r"^###\s*Duration\s*$", line, re.IGNORECASE)
            if dur_match and current_phase:
                continue
            if current_phase and not current_task and re.match(r"^\*\*Duration.*?:\s*(.+)$", line):
                m = re.match(r"^\*\*Duration.*?:\s*(.+)$", line)
                if m:
                    current_phase.duration = m.group(1).strip()
                continue

            # Task header: #### TASK-01-01: Name
            task_match = re.match(r"^####\s+(TASK-\d+-\d+):\s*(.+)$", line)
            if task_match:
                if current_task:
                    current_task.scope = "\n".join(scope_lines).strip()
                    scope_lines = []
                    in_scope = False
                    if current_phase:
                        current_phase.tasks.append(current_task)
                current_task = PhaseTaskDTO_v1(
                    id=task_match.group(1),
                    name=task_match.group(2).strip(),
                )
                continue

            # Task metadata
            if current_task:
                priority_match = re.match(r"^\*\*Priority:\*\*\s*(.+)$", line)
                if priority_match:
                    current_task.priority = priority_match.group(1).strip()
                    continue
                complexity_match = re.match(r"^\*\*Complexity:\*\*\s*(.+)$", line)
                if complexity_match:
                    current_task.complexity = complexity_match.group(1).strip()
                    continue
                est_match = re.match(r"^\*\*Estimated Duration:\*\*\s*(.+)$", line)
                if est_match:
                    current_task.duration = est_match.group(1).strip()
                    continue
                bv_match = re.match(r"^\*\*Business Value:\*\*\s*(.+)$", line)
                if bv_match:
                    current_task.business_value = bv_match.group(1).strip()
                    continue
                er_match = re.match(r"^\*\*Expected Result:\*\*\s*(.+)$", line)
                if er_match:
                    current_task.expected_result = er_match.group(1).strip()
                    continue
                tags_match = re.match(r"^\*\*Tags:\*\*\s*(.+)$", line)
                if tags_match:
                    current_task.tags = [t.strip() for t in tags_match.group(1).split(",") if t.strip()]
                    continue
                ac_match = re.match(r"^\*\*Acceptance Criteria:\*\*$", line)
                if ac_match:
                    in_ac = True
                    current_task.acceptance_criteria = []
                    continue
                if in_ac:
                    if line.strip().startswith("-"):
                        current_task.acceptance_criteria.append(line.strip()[1:].strip())
                        continue
                    elif line.strip().startswith("**"):
                        in_ac = False
                    else:
                        continue

                # Scope block
                scope_header = re.match(r"^\*\*Scope:\*\*$", line)
                if scope_header:
                    in_scope = True
                    scope_lines = []
                    continue
                if in_scope:
                    if line.strip().startswith("**Deliverables:**"):
                        in_scope = False
                        current_task.scope = "\n".join(scope_lines).strip()
                        scope_lines = []
                        continue
                    scope_lines.append(line)

        # Flush remaining
        if current_task:
            current_task.scope = "\n".join(scope_lines).strip()
            if current_phase:
                current_phase.tasks.append(current_task)
        if current_phase:
            phases.append(current_phase)

        return phases
