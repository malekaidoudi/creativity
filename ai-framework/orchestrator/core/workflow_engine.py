"""Workflow state machine and transitions.

LAYER SEPARATION:
- SYSTEM LAYER module (ai-framework/orchestrator/)
- Controls workflow execution for external PRODUCT LAYER projects
- Reads/writes project status.md but NEVER contains project logic.
NOTE: timeline-events.jsonl is the single source of truth (append-only journal).
status.md is a regenerable cache mirroring the latest CHECKPOINT_SAVED event.

RULES:
- ADVANCE is ONLY allowed if status.can_advance() is True
- NO jumping steps, NO skipping prompts
- Transitions are EXPLICITLY defined in PromptEngine.VALID_TRANSITIONS
"""
from orchestrator.models.status import Status, ValidationState
from orchestrator.models.prompt import Prompt
from orchestrator.core.prompt_engine import PromptEngine
from orchestrator.core.validation_engine import ValidationEngine
from orchestrator.storage.file_manager import FileManager
from orchestrator.utils.logger import Logger


class WorkflowEngine:
    """Deterministic state machine for prompt workflow.

    ENFORCEMENT:
    - Every transition is validated against VALID_TRANSITIONS
    - advance() is blocked unless status.can_advance() returns True
    - No implicit behavior, no silent overrides
    """

    def __init__(self, prompt_engine: PromptEngine, validation_engine: ValidationEngine):
        self.prompt_engine = prompt_engine
        self.validation_engine = validation_engine

    def advance(self, status: Status, project=None) -> Status:
        """Advance workflow to next step.

        PRECONDITIONS:
        - status.can_advance() must be True
        - next transition must exist in VALID_TRANSITIONS

        POSTCONDITIONS:
        - workflow_step updated to next prompt
        - validation_state reset to PENDING
        - next_action updated
        """
        # 1. Validate preconditions
        can_advance, errors = self.validation_engine.validate_before_advance(status)
        if not can_advance:
            for e in errors:
                Logger.error(e)
            raise RuntimeError("Workflow advance blocked by validation.")

        # 2. Check for missing files during initialization step
        is_initializing = status.workflow_step in ("", "PROMPT-000", "PROMPT-000_CORRECTION")
        
        if is_initializing and project:
            gov_path = project.ai_governance_path
            required_files = [
                gov_path / "phases.md",
                gov_path / "architecture.md",
                gov_path / "decisions.md",
                gov_path / "project-context.md",
                gov_path / "rules" / "rules.md",
                gov_path / "skills" / "skills.md",
            ]
            missing = [f for f in required_files if not f.exists() or f.stat().st_size < 10]
            if missing:
                # Redirect to correction prompt
                next_prompt = self.prompt_engine.get_prompt("PROMPT-000_CORRECTION")
                status.workflow_step = "PROMPT-000_CORRECTION"
                status.set_next_prompt("PROMPT-000_CORRECTION", next_prompt.template)
                status.validation_state = ValidationState.PENDING
                Logger.warn(f"Missing governance files: {[f.name for f in missing]}. Redirecting to correction prompt.")
                return status
            else:
                # Everything is present! Move to PROMPT-001
                next_prompt = self.prompt_engine.get_prompt("PROMPT-001")
                status.workflow_step = "PROMPT-001"
                status.set_next_prompt("PROMPT-001", next_prompt.template)
                status.validation_state = ValidationState.PENDING
                
                # Update context to the first task of phases.md
                first_task = "TASK-01-01"
                if project:
                    gov_path = project.ai_governance_path
                    phases_path = gov_path / "phases.md"
                    if phases_path.exists():
                        try:
                            from interface.phases_parser import PhasesParser
                            phases_data = PhasesParser.parse(phases_path)
                            for phase in phases_data:
                                if phase.tasks:
                                    first_task = phase.tasks[0].id
                                    break
                        except Exception as e:
                            Logger.error(f"Failed to parse phases.md for first task: {e}")
                status.set_current_context("PLANNED_TASK", first_task)
                
                Logger.success("All governance files present. Proceeding to PROMPT-001.")
                return status


        # Default transition logic
        next_prompt = self.prompt_engine.get_next_prompt(status.workflow_step)

        if next_prompt is None:
            # If we completed the validation/correction loop of a task (PROMPT-005),
            # check if there is a next task in the phases roadmap.
            if status.workflow_step == "PROMPT-005" and project:
                next_task = None
                gov_path = project.ai_governance_path
                phases_path = gov_path / "phases.md"
                if phases_path.exists():
                    try:
                        from interface.phases_parser import PhasesParser
                        phases_data = PhasesParser.parse(phases_path)
                        all_tasks = []
                        for phase in phases_data:
                            for task in phase.tasks:
                                all_tasks.append(task.id)
                        
                        current_task_id = status.task
                        if current_task_id in all_tasks:
                            idx = all_tasks.index(current_task_id)
                            if idx + 1 < len(all_tasks):
                                next_task = all_tasks[idx + 1]
                    except Exception as e:
                        Logger.error(f"Failed to find next task in advance: {e}")
                
                if next_task:
                    # Transition to PROMPT-001 of the next task!
                    next_prompt = self.prompt_engine.get_prompt("PROMPT-001")
                    status.workflow_step = "PROMPT-001"
                    status.set_next_prompt("PROMPT-001", next_prompt.template)
                    status.set_current_context("PLANNED_TASK", next_task)
                    status.validation_state = ValidationState.PENDING
                    Logger.success(f"Task {current_task_id} completed. Transitioning to next task {next_task} under PROMPT-001.")
                    return status

            # Otherwise, workflow is indeed complete
            status.validation_state = ValidationState.COMPLETE
            status.set_next_prompt("", "")
            Logger.success("Workflow complete. No more prompts.")
            return status

        # 3. Validate transition explicitly
        if not self.prompt_engine.is_valid_transition(
            status.workflow_step, next_prompt.id
        ):
            raise RuntimeError(
                f"Invalid transition: {status.workflow_step} → {next_prompt.id}"
            )

        # 4. Apply transition
        status.workflow_step = next_prompt.id
        future_prompt = self.prompt_engine.get_next_prompt(next_prompt.id)
        if future_prompt:
            status.set_next_prompt(future_prompt.id, future_prompt.template)
        else:
            status.set_next_prompt("", "")
        status.validation_state = ValidationState.PENDING

        Logger.success(f"Advanced to {next_prompt.id}")
        return status

    def _extract_task_block(self, phases_content: str, task_id: str) -> str:
        if not task_id:
            return ""
        lines = phases_content.splitlines()
        task_start_idx = -1
        for idx, line in enumerate(lines):
            if line.strip().startswith("####") and task_id in line:
                task_start_idx = idx
                break
        
        if task_start_idx == -1:
            return ""
        
        task_lines = []
        task_lines.append(lines[task_start_idx])
        for line in lines[task_start_idx + 1:]:
            stripped = line.strip()
            if stripped.startswith("#") or stripped.startswith("---"):
                break
            task_lines.append(line)
            
        return "\n".join(task_lines).strip()

    def _find_latest_file(self, base_dirs: list, pattern: str) -> str:
        from pathlib import Path
        candidates = []
        for d in base_dirs:
            if d.exists():
                for f in d.glob(pattern):
                    if f.is_file():
                        candidates.append((f.stat().st_mtime, f))
        if candidates:
            candidates.sort(reverse=True)
            return str(candidates[0][1].resolve())
        return "N/A"

    def get_context_for_prompt(self, status: Status, project) -> dict[str, str]:
        """Build context dict for prompt template rendering."""
        from pathlib import Path
        
        # Calculate relative project path (e.g. Projects/test)
        relative_project = f"Projects/{project.name}"
        try:
            p_path = Path(project.root_path)
            if p_path.parent.name == "Projects":
                relative_project = f"Projects/{p_path.name}"
            else:
                try:
                    relative_project = str(p_path.relative_to(Path.cwd()))
                except Exception:
                    relative_project = f"Projects/{project.name}"
        except Exception:
            pass

        context = {
            "project_name": project.name,
            "project_path": relative_project,
            "current_phase": status.phase,
            "current_task": status.task,
        }

        # Task details extraction
        task_details = ""
        gov_path = project.ai_governance_path
        phases_path = gov_path / "phases.md"
        if phases_path.exists():
            try:
                phases_content = FileManager.read_text(phases_path)
                task_details = self._extract_task_block(phases_content, status.task)
            except Exception as e:
                Logger.error(f"Failed to extract task details: {e}")
        context["task_details"] = task_details if task_details else f"Task: {status.task}"

        # Gov relative path
        relative_gov = ""
        try:
            relative_gov = str(project.ai_governance_path.relative_to(project.root_path))
        except Exception:
            relative_gov = project.ai_governance_path.name
        context["gov_path"] = relative_gov

        # Find previous plan and dev report paths
        plan_dirs = [
            project.ai_governance_path / "reports" / "plans"
        ]
        context["previous_plan_path"] = self._find_latest_file(plan_dirs, f"*{status.task}*.md")

        dev_dirs = [
            project.ai_governance_path / "reports" / "developements",
            project.ai_governance_path / "reports" / "development"
        ]
        context["previous_dev_report_path"] = self._find_latest_file(dev_dirs, f"*{status.task}*.md")

        prd = project.prd_file
        if prd:
            context["prd_content"] = FileManager.read_text(prd)
            # Try to get the original source path from metadata, fallback to internal path
            source_path = None
            try:
                from orchestrator.core.project_metadata import ProjectMetadataManager
                metadata = ProjectMetadataManager.load(project.root_path)
                if metadata and getattr(metadata, "source_prd_path", None):
                    source_path = metadata.source_prd_path
            except Exception:
                pass
            context["prd_path"] = source_path if source_path else str(prd.resolve())
        else:
            context["prd_content"] = ""
            context["prd_path"] = "N/A"

        # Add missing files list for correction prompt context
        required_files = {
            "phases.md": gov_path / "phases.md",
            "architecture.md": gov_path / "architecture.md",
            "decisions.md": gov_path / "decisions.md",
            "project-context.md": gov_path / "project-context.md",
            "rules/rules.md": gov_path / "rules" / "rules.md",
            "skills/skills.md": gov_path / "skills" / "skills.md",
        }
        missing = []
        for name, path in required_files.items():
            if not path.exists() or path.stat().st_size < 10:
                missing.append(name)
        context["missing_files"] = "\n".join([f"- {m}" for m in missing]) if missing else "- Aucun (tous les fichiers sont présents)"

        # Fetch latest review feedback if in correction step
        latest_feedback = "Aucun feedback trouvé."
        try:
            review_dirs = [
                project.ai_governance_path / "reports" / "reviews",
                project.ai_governance_path / "reports" / "review"
            ]
            review_file_str = self._find_latest_file(review_dirs, f"*{status.task}*.md")
            if review_file_str != "N/A":
                latest_feedback = FileManager.read_text(Path(review_file_str))
        except Exception as e:
            Logger.error(f"Failed to find latest review feedback: {e}")
        context["latest_review_feedback"] = latest_feedback

        return context
