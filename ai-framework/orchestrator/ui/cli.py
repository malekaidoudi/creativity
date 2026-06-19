"""Command-line interface for the orchestrator SYSTEM LAYER.

LAYER SEPARATION:
- This CLI is part of the SYSTEM LAYER (ai-framework/orchestrator/)
- Projects are external PRODUCT LAYER entities (Projects/{name}/)
- The CLI interacts with projects as RUNTIME CONTEXT only
- It NEVER treats projects as part of the orchestrator
- It NEVER stores project logic or application code

RULES:
- NO hidden logic
- NO implicit behavior
- NO silent overrides
- Every action is explicit and traceable
"""
from typing import Optional

from orchestrator.models.project import Project
from orchestrator.models.status import Status, ValidationState
from orchestrator.core.project_loader import ProjectLoader
from orchestrator.core.status_manager import StatusManager
from orchestrator.core.prompt_engine import PromptEngine
from orchestrator.core.validation_engine import ValidationEngine
from orchestrator.core.workflow_engine import WorkflowEngine
from orchestrator.core.clipboard_manager import ClipboardManager
from orchestrator.storage.file_manager import FileManager
from orchestrator.config.settings import Settings
from orchestrator.utils.logger import Logger


class CLI:
    """Interactive CLI for the orchestrator SYSTEM LAYER.

    Projects are EXTERNAL runtime contexts selected at startup.
    The orchestrator governs workflow but does NOT contain projects.
    """

    def __init__(self):
        self.settings = Settings()
        self.project_loader = ProjectLoader(self.settings)
        # active_project is RUNTIME CONTEXT — an external product instance
        self.active_project: Optional[Project] = None

        # SYSTEM LAYER: prompt-catalog.md is the ONLY workflow authority
        self.prompt_engine = PromptEngine()

        # SYSTEM LAYER: validation enforces governance on external responses
        self.validation_engine = ValidationEngine(self.prompt_engine)

        # SYSTEM LAYER: state machine controls transitions
        self.workflow = WorkflowEngine(self.prompt_engine, self.validation_engine)

    def run(self) -> None:
        Logger.info("=== AI Orchestrator ===")
        Logger.info("System Layer: ai-framework/")
        Logger.info("Product Layer: Projects/")
        self._select_project()
        if not self.active_project:
            Logger.error("No project selected. Exiting.")
            return
        self._main_loop()

    def _select_project(self) -> None:
        """Select a project from the PRODUCT LAYER as runtime context."""
        projects = self.project_loader.list_projects()
        if not projects:
            Logger.error("No projects found in creativity/Projects/")
            return

        Logger.info("Available projects (external runtime contexts):")
        for i, p in enumerate(projects, 1):
            print(f"  {i}. {p}")

        choice = input("\nSelect runtime context (number or name): ").strip()
        selected = None
        if choice.isdigit():
            idx = int(choice) - 1
            if 0 <= idx < len(projects):
                selected = projects[idx]
        else:
            selected = choice if choice in projects else None

        if not selected:
            Logger.error("Invalid selection.")
            return

        self.active_project = self.project_loader.load(selected)
        valid, errors = self.project_loader.validate(self.active_project)
        if not valid:
            for e in errors:
                Logger.error(e)
            self.active_project = None
        else:
            Logger.success(f"Runtime context '{selected}' loaded from Projects/.")

    def _main_loop(self) -> None:
        while True:
            print()
            print("Commands:")
            print("  [s]tatus     Show current status")
            print("  [n]ext       Show next prompt")
            print("  [c]opy       Copy prompt to clipboard")
            print("  [r]esponse   Submit AI response")
            print("  [a]dvance    Advance workflow after validation")
            print("  [p]rd        Show PRD info")
            print("  [q]uit       Exit")
            print()

            cmd = input("> ").strip().lower()

            if cmd in ("s", "status"):
                self._show_status()
            elif cmd in ("n", "next"):
                self._show_next_prompt()
            elif cmd in ("c", "copy"):
                self._copy_prompt()
            elif cmd in ("r", "response"):
                self._submit_response()
            elif cmd in ("a", "advance"):
                self._advance_workflow()
            elif cmd in ("p", "prd"):
                self._show_prd()
            elif cmd in ("q", "quit"):
                Logger.info("Goodbye.")
                break
            else:
                Logger.warn("Unknown command.")

    def _show_status(self) -> None:
        if not self.active_project:
            return
        status = StatusManager.parse(self.active_project.status_file)
        print()
        print("=" * 40)
        print(f"  Phase:    {status.phase}")
        print(f"  Task:     {status.task}")
        print(f"  Step:     {status.workflow_step}")
        print(f"  Next:     {status.next_action.get('prompt', 'N/A')}")
        print(f"  Valid:    {status.validation_state}")
        print("=" * 40)

    def _show_next_prompt(self) -> None:
        if not self.active_project:
            return
        status = StatusManager.parse(self.active_project.status_file)
        prompt = self.prompt_engine.get_next_prompt(status.workflow_step)

        if not prompt:
            Logger.info("No next prompt. Workflow may be complete.")
            return

        context = self.workflow.get_context_for_prompt(status, self.active_project)
        rendered = prompt.render(context)

        print()
        print(f"--- {prompt.id}: {prompt.title} ---")
        print(rendered)
        print("-" * 40)

    def _copy_prompt(self) -> None:
        if not self.active_project:
            return
        status = StatusManager.parse(self.active_project.status_file)
        prompt = self.prompt_engine.get_next_prompt(status.workflow_step)

        if not prompt:
            Logger.info("No prompt to copy.")
            return

        context = self.workflow.get_context_for_prompt(status, self.active_project)
        rendered = prompt.render(context)

        if ClipboardManager.copy(rendered):
            Logger.success(f"Prompt {prompt.id} copied to clipboard.")
        else:
            Logger.error("Clipboard failed. Copy manually:")
            print(rendered)

    def _submit_response(self) -> None:
        """Submit AI response with VALIDATION before storage.

        RULES:
        - Response is validated by ValidationEngine
        - Invalid responses are REJECTED (not stored)
        - Only validated responses update status.md
        """
        if not self.active_project:
            return
        status = StatusManager.parse(self.active_project.status_file)
        prompt = self.prompt_engine.get_next_prompt(status.workflow_step)

        if not prompt:
            Logger.info("No active prompt.")
            return

        print("Paste AI response below. Press Ctrl+D (or Ctrl+Z then Enter) when done:")
        print("-" * 40)
        lines = []
        try:
            while True:
                line = input()
                lines.append(line)
        except EOFError:
            pass

        response_text = "\n".join(lines)
        if not response_text.strip():
            Logger.warn("Empty response. Nothing saved.")
            return

        # VALIDATION LAYER — reject invalid responses
        is_valid, errors = self.validation_engine.validate_response(
            response_text,
            expected_prompt_id=prompt.id,
            current_status=status,
        )

        if not is_valid:
            Logger.error("Response REJECTED by validation layer.")
            for e in errors:
                Logger.error(f"  - {e}")
            Logger.info("Fix the response and resubmit with [r]esponse.")
            return

        # Only store after passing validation
        filepath = FileManager.save_response(self.active_project, prompt.id, response_text)
        Logger.success(f"Response validated and saved to {filepath}")

        # Update status — response is now SUBMITTED (requires review/approval to advance)
        status.validation_state = ValidationState.SUBMITTED
        StatusManager.write(self.active_project.status_file, status)
        Logger.info("Status updated to SUBMITTED. Review with [a]dvance when ready.")

    def _advance_workflow(self) -> None:
        """Advance workflow ONLY if validation state permits.

        RULES:
        - advance is ONLY allowed if status.can_advance() is True
        - Required states: REVIEW_APPROVED or VALIDATED
        - SUBMITTED alone is NOT sufficient
        """
        if not self.active_project:
            return
        status = StatusManager.parse(self.active_project.status_file)

        # EXPLICIT validation check
        if not status.can_advance():
            Logger.error(
                f"ADVANCE BLOCKED: validation_state is '{status.validation_state}'."
            )
            Logger.error(
                "Required: REVIEW_APPROVED or VALIDATED."
            )
            Logger.info(
                "Use external review to approve, then update status.md to REVIEW_APPROVED."
            )
            return

        try:
            status = self.workflow.advance(status)
            StatusManager.write(self.active_project.status_file, status)
            Logger.success(f"Workflow advanced to {status.workflow_step}")
        except RuntimeError as e:
            Logger.error(f"Advance failed: {e}")

    def _show_prd(self) -> None:
        if not self.active_project:
            return
        prd = self.active_project.prd_file
        if prd:
            print(f"\nPRD: {prd}")
            print("-" * 40)
            content = FileManager.read_text(prd)
            print(content[:500] + "..." if len(content) > 500 else content)
        else:
            Logger.warn("No PRD found.")
