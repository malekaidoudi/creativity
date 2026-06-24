"""Workflow execution domain.

Covers the full prompt/response lifecycle: fetching & copying the next prompt,
resolving expected file paths, governance-tree validation, response submission
(with per-PROMPT transitions), workflow advancement, and UI review actions
(approve / reject). Implemented as a mixin consumed by OrchestratorInterface;
relies on shared facade state (self._active_project, self._prompt_engine,
self._workflow, self._validation_engine, self._event_store) and helpers
(self._ok / self._err / self._check_safe / self._enter_safe_mode /
self._validate_str / self.advance_workflow).

LAYER: INTERFACE LAYER
"""
import traceback
from pathlib import Path

from core.status_manager import StatusManager
from core.clipboard_manager import ClipboardManager
from storage.file_manager import FileManager
from models.status import ValidationState
from models.timeline_event import TimelineEvent
from utils.logger import Logger
from interface.contracts import ErrorSeverity, OrchestratorError, InterfaceResult
from interface.dtos import PromptDTO_v1


class WorkflowMixin:
    """Prompt lifecycle, response submission, advancement and review actions."""

    # ── Prompts ──

    def get_next_prompt(self) -> InterfaceResult:
        """SCHEMA: () -> InterfaceResult(data: PromptDTO_v1 | None)"""
        if not self._active_project:
            return self._ok(None)
        try:
            status = StatusManager.parse(self._active_project.status_file)

            # 1. Custom prompt support for Ad-Hoc tasks (AHWI)
            if status.current_context.get("type") == "AD_HOC_TASK":
                ahwi_id = status.current_context.get("id")
                ahwi = self._ahwi_manager.get_by_id(ahwi_id) if self._ahwi_manager else None
                if ahwi and ahwi.custom_prompt:
                    return self._ok(PromptDTO_v1(
                        id=ahwi.id,
                        title=f"Ad-Hoc Task: {ahwi.id}",
                        raw_template=ahwi.custom_prompt,
                        rendered=ahwi.custom_prompt,
                    ))

            prompt_id = status.next_action.get("prompt")
            if prompt_id:
                prompt = self._prompt_engine.get_prompt(prompt_id)
            else:
                prompt = self._prompt_engine.get_next_prompt(status.workflow_step)
            if not prompt:
                return self._ok(None)

            context = self._workflow.get_context_for_prompt(status, self._active_project)

            # 2. Mission Dossier auto-compilation during PROMPT-001 (Task planning)
            dossier_path = None
            if status.workflow_step == "PROMPT-001" and status.task:
                from core.mission_manager import MissionManager
                try:
                    mgr = MissionManager(self._active_project.ai_governance_path)
                    dossier_path = mgr.generate_dossier(status.task)
                    context["mission_dossier_path"] = dossier_path
                    context["mission_dossier_content"] = FileManager.read_text(Path(dossier_path))
                except Exception as e:
                    Logger.error(f"Failed to generate mission dossier: {e}")

            rendered = prompt.render(context)

            if dossier_path:
                rendered += (
                    f"\n\n---\n\n### Dossier de Mission Associé\n"
                    f"Le dossier de mission complet contenant les règles et compétences applicables "
                    f"a été généré avec succès :\n`{dossier_path}`\n"
                )

            return self._ok(PromptDTO_v1(
                id=prompt.id,
                title=prompt.title,
                raw_template=prompt.template,
                rendered=rendered,
            ))
        except Exception as e:
            self._enter_safe_mode(OrchestratorError(
                "PROMPT_FAILURE", f"get_next_prompt failed: {e}",
                ErrorSeverity.CRITICAL, traceback.format_exc().splitlines()[-3:]
            ))
            return self._check_safe()

    def copy_prompt(self) -> InterfaceResult:
        """SCHEMA: () -> InterfaceResult(data: bool)"""
        result = self.get_next_prompt()
        if not result.ok:
            return result
        prompt = result.data
        if not prompt:
            return self._err("NO_PROMPT", "No active prompt", ErrorSeverity.WARNING)
        try:
            ok = ClipboardManager.copy(prompt.rendered)
            return self._ok(ok)
        except Exception as e:
            return self._err("CLIPBOARD_FAILURE", str(e), ErrorSeverity.WARNING)
    def get_expected_file_path(self) -> InterfaceResult:
        """Get the expected file path to watch for the current workflow step."""
        if not self._active_project:
            return self._ok(None)
        try:
            from core.status_manager import StatusManager
            status = StatusManager.parse(self._active_project.status_file)
            step = status.next_action.get("prompt") or status.workflow_step or ""
            task_id = status.task or "task"
            
            if step in ("PROMPT-000", "PROMPT-000_CORRECTION"):
                return self._ok(str(self._active_project.ai_governance_path.resolve()))
            
            candidates = []
            if step in ("PROMPT-001", "PROMPT-001_CORRECTION"):
                candidates = [
                    self._active_project.ai_governance_path / "reports" / "plans" / f"{task_id}-implementation-plan.md",
                    self._active_project.ai_governance_path / "plans" / f"{task_id}_implementation-plan.md",
                    self._active_project.ai_governance_path / "plans" / f"{task_id}-implementation-plan.md",
                    self._active_project.ai_governance_path / "reports" / f"{task_id}_implementation-plan.md",
                    self._active_project.ai_governance_path / "reports" / "plans" / f"{task_id}_implementation-plan.md",
                    self._active_project.ai_governance_path / "reports" / f"{task_id}-implementation-plan.md",
                    self._active_project.ai_governance_path / f"{task_id}_implementation-plan.md",
                    self._active_project.ai_governance_path / f"{task_id}-implementation-plan.md",
                ]
            elif step == "PROMPT-002":
                candidates = [
                    self._active_project.ai_governance_path / "reports" / "reviews" / f"{task_id}-plan-review.md",
                    self._active_project.ai_governance_path / "reviews" / f"{task_id}_plan-review.md",
                    self._active_project.ai_governance_path / "reviews" / f"{task_id}-plan-review.md",
                    self._active_project.ai_governance_path / "plans" / f"{task_id}_plan-review.md",
                    self._active_project.ai_governance_path / "plans" / f"{task_id}-plan-review.md",
                    self._active_project.ai_governance_path / "reports" / f"{task_id}_plan-review.md",
                    self._active_project.ai_governance_path / "reports" / "reviews" / f"{task_id}_plan-review.md",
                    self._active_project.ai_governance_path / "reports" / f"{task_id}-plan-review.md",
                    self._active_project.ai_governance_path / f"{task_id}_plan-review.md",
                    self._active_project.ai_governance_path / f"{task_id}-plan-review.md",
                ]
            elif step in ("PROMPT-003", "PROMPT-003_CORRECTION"):
                candidates = [
                    self._active_project.ai_governance_path / "reports" / "developements" / f"{task_id}-development-report.md",
                    self._active_project.ai_governance_path / "developements" / f"{task_id}_development-report.md",
                    self._active_project.ai_governance_path / "developements" / f"{task_id}-development-report.md",
                    self._active_project.ai_governance_path / "developments" / f"{task_id}_development-report.md",
                    self._active_project.ai_governance_path / "developments" / f"{task_id}-development-report.md",
                    self._active_project.ai_governance_path / "reports" / f"{task_id}_development-report.md",
                    self._active_project.ai_governance_path / "reports" / "developements" / f"{task_id}_development-report.md",
                    self._active_project.ai_governance_path / "reports" / f"{task_id}-development-report.md",
                    self._active_project.ai_governance_path / f"{task_id}_development-report.md",
                    self._active_project.ai_governance_path / f"{task_id}-development-report.md",
                ]
            elif step == "PROMPT-004":
                candidates = [
                    self._active_project.ai_governance_path / "reports" / "reviews" / f"{task_id}-development-review.md",
                    self._active_project.ai_governance_path / "reviews" / f"{task_id}_development-review.md",
                    self._active_project.ai_governance_path / "reviews" / f"{task_id}-development-review.md",
                    self._active_project.ai_governance_path / "reports" / f"{task_id}_development-review.md",
                    self._active_project.ai_governance_path / "reports" / "reviews" / f"{task_id}_development-review.md",
                    self._active_project.ai_governance_path / "reports" / f"{task_id}-development-review.md",
                    self._active_project.ai_governance_path / "developements" / f"{task_id}_development-review.md",
                    self._active_project.ai_governance_path / "developements" / f"{task_id}-development-review.md",
                    self._active_project.ai_governance_path / "developments" / f"{task_id}_development-review.md",
                    self._active_project.ai_governance_path / "developments" / f"{task_id}-development-review.md",
                    self._active_project.ai_governance_path / f"{task_id}_development-review.md",
                    self._active_project.ai_governance_path / f"{task_id}-development-review.md",
                ]
            
            # Return candidate that exists on disk with the most recent modification time (newest)
            existing_candidates = [c for c in candidates if c.exists()]
            if existing_candidates:
                newest = max(existing_candidates, key=lambda p: p.stat().st_mtime)
                return self._ok(str(newest.resolve()))
            
            # Default to standard path if none exist yet
            if candidates:
                return self._ok(str(candidates[0].resolve()))
            
            return self._ok(None)
        except Exception as e:
            return self._err("EXPECTED_PATH_FAILURE", str(e), ErrorSeverity.WARNING)

    def validate_and_get_governance_tree(self) -> InterfaceResult:
        """SCHEMA: () -> InterfaceResult(data: dict)"""
        if not self._active_project:
            return self._err("NO_PROJECT", "No active project", ErrorSeverity.WARNING)
        
        try:
            gov_path = self._active_project.ai_governance_path
            required_files = {
                "status.md": gov_path / "status.md",
                "phases.md": gov_path / "phases.md",
                "architecture.md": gov_path / "architecture.md",
                "decisions.md": gov_path / "decisions.md",
                "project-context.md": gov_path / "project-context.md",
                "rules/rules.md": gov_path / "rules" / "rules.md",
                "skills/skills.md": gov_path / "skills" / "skills.md",
            }
            
            tree_lines = [
                "### Structure de Gouvernance (.ai-governance/)",
                "```",
                ".ai-governance/",
            ]
            
            missing = []
            existing_count = 0
            
            for name, path in required_files.items():
                exists = path.exists() and path.stat().st_size >= 10
                status_symbol = " [OK]" if exists else " [MANQUANT]"
                if exists:
                    existing_count += 1
                else:
                    missing.append(name)
                
                if "/" in name:
                    parts = name.split("/")
                    dir_line = f"├── {parts[0]}/"
                    if dir_line not in tree_lines:
                        tree_lines.append(dir_line)
                    # Find index of dir_line to insert submenu correctly
                    idx = tree_lines.index(dir_line)
                    # We insert after that index
                    # Note: simple tree visualization
                    tree_lines.append(f"│   └── {parts[1]}{status_symbol}")
                else:
                    tree_lines.append(f"├── {name}{status_symbol}")
                    
            tree_lines.append("```")
            tree_lines.append(f"\nFichiers validés : {existing_count} / {len(required_files)}")
            
            if missing:
                tree_lines.append("\n⚠️ Fichiers manquants ou incomplets :")
                for m in missing:
                    tree_lines.append(f"- `{m}`")
            else:
                tree_lines.append("\n✅ Structure de gouvernance complète et valide !")
                
            tree_markdown = "\n".join(tree_lines)
            all_exist = len(missing) == 0
            
            return self._ok({
                "tree_markdown": tree_markdown,
                "all_exist": all_exist,
                "missing": missing
            })
        except Exception as e:
            return self._err("GOVERNANCE_TREE_FAILURE", str(e), ErrorSeverity.WARNING)

    # ── Response Submission ──

    def submit_response(self, text: str) -> InterfaceResult:
        """SCHEMA: (text: str) -> InterfaceResult(data: str)"""
        err = self._validate_str(text, "text", max_len=500_000)
        if err:
            return self._err("INVALID_INPUT", err, ErrorSeverity.WARNING)

        safe = self._check_safe()
        if safe:
            return safe

        if not self._active_project:
            return self._err("NO_PROJECT", "No active project", ErrorSeverity.WARNING)

        try:
            # Resolve file path references in text submission only if the input is short (e.g. less than 300 characters).
            # If the user submits a long text, it is the actual response content (e.g. a report or plan),
            # so we must not overwrite it just because it mentions other markdown files (like README.md).
            resolved_text = text
            if len(text.strip()) < 300:
                import re
                from pathlib import Path
                # Match absolute or relative paths ending in .md
                paths = re.findall(r'(?:[a-zA-Z]:)?[/\\\\\w\.-]+?\.md|[\w\.-]+(?:[/\\][\w\.-]+)+\.md', text)
                for p in paths:
                    clean_p = p.strip().strip('`').strip('"').strip("'")
                    candidate = Path(clean_p)
                    if not candidate.is_absolute() and self._active_project:
                        candidate = self._active_project.root_path / candidate
                    
                    if candidate.exists() and candidate.is_file():
                        try:
                            file_content = candidate.read_text(encoding="utf-8")
                            if len(file_content.strip()) >= 100:
                                resolved_text = file_content
                                from utils.logger import Logger
                                Logger.info(f"Resolved response content from file path: {candidate}")
                                break
                        except Exception as e:
                            pass
            
            text = resolved_text

            status = StatusManager.parse(self._active_project.status_file)
            prompt_id = status.next_action.get("prompt")
            if prompt_id:
                prompt = self._prompt_engine.get_prompt(prompt_id)
            else:
                prompt = self._prompt_engine.get_next_prompt(status.workflow_step)
            if not prompt:
                return self._err("NO_PROMPT", "No active prompt for this project", ErrorSeverity.WARNING)

            # VALIDATION LAYER
            is_valid, errors = self._validation_engine.validate_response(
                text, expected_prompt_id=prompt.id, current_status=status,
            )
            if not is_valid:
                return self._err("VALIDATION_REJECTED", "Response rejected", ErrorSeverity.WARNING, errors)

            if prompt.id in ("PROMPT-000", "PROMPT-000_CORRECTION"):
                gov_path = self._active_project.ai_governance_path
                required_files = {
                    "phases.md": gov_path / "phases.md",
                    "architecture.md": gov_path / "architecture.md",
                    "decisions.md": gov_path / "decisions.md",
                    "project-context.md": gov_path / "project-context.md",
                    "rules/rules.md": gov_path / "rules" / "rules.md",
                    "skills/skills.md": gov_path / "skills" / "skills.md",
                }
                missing = [name for name, path in required_files.items() if not path.exists() or path.stat().st_size < 10]
                
                if missing:
                    next_prompt = self._prompt_engine.get_prompt("PROMPT-000_CORRECTION")
                    status.workflow_step = "PROMPT-000_CORRECTION"
                    status.set_next_prompt("PROMPT-000_CORRECTION", next_prompt.template)
                    status.validation_state = ValidationState.PENDING
                    self._write_status(status)
                    
                    filepath = FileManager.save_response(self._active_project, prompt.id, text)
                                        
                    missing_list = ", ".join(missing)
                    return self._err(
                        "MISSING_FILES", 
                        f"Missing required governance files: {missing_list}. Please generate them using the correction prompt.",
                        ErrorSeverity.WARNING,
                        [f"Missing: {m}" for m in missing]
                    )
                else:
                    # 1. Log TASK_COMPLETED for PRD_ANALYSIS to timeline-events.jsonl
                    self._event_store.append(TimelineEvent.create(
                        event_type="TASK_COMPLETED",
                        task_id="PRD_ANALYSIS",
                        origin="PLANNED"
                    ))
                    
                    # 2. Save response
                    filepath = FileManager.save_response(self._active_project, prompt.id, text)
                    
                    # 3. Automatically advance status
                    status.validation_state = ValidationState.REVIEW_APPROVED
                    self._write_status(status)
                    
                    # Call advance_workflow to transition the status correctly
                    advance_res = self.advance_workflow()
                    if not advance_res.ok:
                        return advance_res
                    
                    return self._ok(str(filepath))
            else:
                # ── Developer & CTO workflow step transitions and loops ──
                gov_relative = ""
                try:
                    gov_relative = str(self._active_project.ai_governance_path.relative_to(self._active_project.root_path))
                except Exception:
                    gov_relative = self._active_project.ai_governance_path.name

                if prompt.id in ("PROMPT-001", "PROMPT-001_CORRECTION"):
                    # Save plan to reports/plans/
                    reports_dir = self._active_project.ai_governance_path / "reports" / "plans"
                    reports_dir.mkdir(parents=True, exist_ok=True)
                    import datetime
                    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                    
                    # Save historical timestamped file
                    plan_file = reports_dir / f"plan-{status.task or 'task'}-{timestamp}.md"
                    plan_file.write_text(text, encoding="utf-8")
                    
                    # Save active file
                    active_plan_file = reports_dir / f"{status.task or 'task'}-implementation-plan.md"
                    active_plan_file.write_text(text, encoding="utf-8")
                    
                    # Save response as standard
                    filepath = FileManager.save_response(self._active_project, prompt.id, text)
                    
                    # Transition workflow step to PROMPT-002
                    status.workflow_step = "PROMPT-002"
                    next_prompt = self._prompt_engine.get_prompt("PROMPT-002")
                    status.set_next_prompt("PROMPT-002", next_prompt.template)
                    status.validation_state = ValidationState.PENDING
                    self._write_status(status)
                    
                    return self._ok(f"{gov_relative}/reports/plans/{status.task or 'task'}-implementation-plan.md")
                
                elif prompt.id == "PROMPT-002":
                    # Save review report to reports/reviews/
                    reports_dir = self._active_project.ai_governance_path / "reports" / "reviews"
                    reports_dir.mkdir(parents=True, exist_ok=True)
                    import datetime
                    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                    
                    # Save historical timestamped review
                    review_file = reports_dir / f"plan-review-{status.task or 'task'}-{timestamp}.md"
                    review_file.write_text(text, encoding="utf-8")
                    
                    # Save active file
                    active_review_file = reports_dir / f"{status.task or 'task'}-plan-review.md"
                    active_review_file.write_text(text, encoding="utf-8")
                    
                    # Save response as standard
                    filepath = FileManager.save_response(self._active_project, prompt.id, text)
                    
                    # Check approval or rejection
                    is_rejection = any(kw in text.upper() for kw in ["REJECTED", "REJETE", "REJETÉ"])
                    
                    if not is_rejection:
                        # APPROVED
                        from core.project_metadata import ProjectMetadataManager
                        metadata = ProjectMetadataManager.load(self._active_project.root_path)
                        if metadata:
                            metadata.plan_iterations[status.task] = 0
                            ProjectMetadataManager.save(self._active_project.root_path, metadata)
                        
                        self._event_store.append(TimelineEvent.create(
                            event_type="TASK_APPROVED",
                            task_id=status.task or "SYSTEM",
                            origin="SYSTEM",
                            details={"message": f"Plan for task {status.task} approved by Architect."}
                        ))
                        
                        # Transition to PROMPT-003
                        status.workflow_step = "PROMPT-003"
                        next_prompt = self._prompt_engine.get_prompt("PROMPT-003")
                        status.set_next_prompt("PROMPT-003", next_prompt.template)
                        status.validation_state = ValidationState.PENDING
                        self._write_status(status)
                    else:
                        # REJECTED
                        from core.project_metadata import ProjectMetadataManager
                        metadata = ProjectMetadataManager.load(self._active_project.root_path)
                        if not metadata:
                            metadata = ProjectMetadataManager.create(self._active_project.root_path, self._active_project.name)
                        count = metadata.plan_iterations.get(status.task, 0) + 1
                        metadata.plan_iterations[status.task] = count
                        ProjectMetadataManager.save(self._active_project.root_path, metadata)
                        
                        self._event_store.append(TimelineEvent.create(
                            event_type="TASK_REJECTED",
                            task_id=status.task or "SYSTEM",
                            origin="SYSTEM",
                            details={"message": f"Plan for task {status.task} rejected by Architect (Attempt {count}/3)."}
                        ))
                        
                        if count >= 3:
                                                        return self._err(
                                "MAX_ITERATIONS_REACHED",
                                f"L'analyse du plan d'implémentation pour {status.task} a été rejetée {count} fois par le CTO. Une intervention de l'utilisateur est requise.",
                                ErrorSeverity.WARNING,
                                [f"Attempt {count}/3 rejected. User intervention required."]
                            )
                        else:
                            # Transition back to PROMPT-001_CORRECTION
                            status.workflow_step = "PROMPT-001_CORRECTION"
                            next_prompt = self._prompt_engine.get_prompt("PROMPT-001_CORRECTION")
                            status.set_next_prompt("PROMPT-001_CORRECTION", next_prompt.template)
                            status.validation_state = ValidationState.PENDING
                            self._write_status(status)
                            
                    return self._ok(f"{gov_relative}/reports/reviews/plan-review-{status.task or 'task'}-{timestamp}.md")
                
                elif prompt.id in ("PROMPT-003", "PROMPT-003_CORRECTION"):
                    # Save development report to reports/developements/
                    reports_dir = self._active_project.ai_governance_path / "reports" / "developements"
                    reports_dir.mkdir(parents=True, exist_ok=True)
                    import datetime
                    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                    
                    # Save historical timestamped dev report
                    dev_file = reports_dir / f"dev-report-{status.task or 'task'}-{timestamp}.md"
                    dev_file.write_text(text, encoding="utf-8")
                    
                    # Save active dev report
                    active_dev_file = reports_dir / f"{status.task or 'task'}-development-report.md"
                    active_dev_file.write_text(text, encoding="utf-8")
                    
                    # Save response as standard
                    filepath = FileManager.save_response(self._active_project, prompt.id, text)
                    
                    # Git commit & push automation for developer
                    if status.task:
                        from core.git_manager import GitManager
                        git = GitManager(self._active_project.root_path)
                        git.commit_changes(status.task, f"feat: developer implementation of {status.task}")
                        
                        # Open Pull Request on GitHub automatically
                        try:
                            from core.github_client import GitHubClient
                            username, token = GitHubClient.load_credentials()
                            clean_url = git.get_clean_remote_url()
                            if token and clean_url:
                                import re
                                # Extract owner/repo from URL
                                m = re.search(r"github\.com/([^/]+)/([^/.]+)", clean_url)
                                if m:
                                    repo_fullname = f"{m.group(1)}/{m.group(2)}"
                                    pr_title = f"PR: {status.task} - Developer implementation"
                                    pr_body = f"Automatic Pull Request generated by AI Orchestrator.\n\n### Task ID: {status.task}\n\n### Development Report:\n{text[:5000]}"
                                    current_branch = git._get_current_branch()
                                    ok_pr, pr_url = GitHubClient.create_pull_request(
                                        token, repo_fullname, pr_title, pr_body, current_branch, "main"
                                    )
                                    if ok_pr:
                                        from utils.logger import Logger
                                        Logger.success(f"GitHub Pull Request created/verified: {pr_url}")
                        except Exception as e:
                            from utils.logger import Logger
                            Logger.warn(f"Failed to create GitHub Pull Request: {e}")

                    
                    # Transition workflow step to PROMPT-004
                    status.workflow_step = "PROMPT-004"
                    next_prompt = self._prompt_engine.get_prompt("PROMPT-004")
                    status.set_next_prompt("PROMPT-004", next_prompt.template)
                    status.validation_state = ValidationState.PENDING
                    self._write_status(status)
                    
                    return self._ok(f"{gov_relative}/reports/developements/{status.task or 'task'}-development-report.md")
                
                elif prompt.id == "PROMPT-004":
                    # Save review report to reports/reviews/
                    reports_dir = self._active_project.ai_governance_path / "reports" / "reviews"
                    reports_dir.mkdir(parents=True, exist_ok=True)
                    import datetime
                    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                    
                    # Save historical timestamped review
                    review_file = reports_dir / f"dev-review-{status.task or 'task'}-{timestamp}.md"
                    review_file.write_text(text, encoding="utf-8")
                    
                    # Save active dev review
                    active_review_file = reports_dir / f"{status.task or 'task'}-development-review.md"
                    active_review_file.write_text(text, encoding="utf-8")
                    
                    # Save response as standard
                    filepath = FileManager.save_response(self._active_project, prompt.id, text)
                    
                    # Check approval or rejection
                    is_rejection = any(kw in text.upper() for kw in ["REJECTED", "REJETE", "REJETÉ"])
                    
                    if not is_rejection:
                        # APPROVED
                        from core.project_metadata import ProjectMetadataManager
                        metadata = ProjectMetadataManager.load(self._active_project.root_path)
                        if metadata:
                            metadata.dev_iterations[status.task] = 0
                            ProjectMetadataManager.save(self._active_project.root_path, metadata)
                        
                        # Git commit automation
                        if status.task:
                            from core.git_manager import GitManager
                            git = GitManager(self._active_project.root_path)
                            git.commit_changes(status.task, f"feat: implement task {status.task}")
                            git.approve_and_merge_to_main(status.task)
                        
                        self._event_store.append(TimelineEvent.create(
                            event_type="TASK_APPROVED",
                            task_id=status.task or "SYSTEM",
                            origin="SYSTEM",
                            details={"message": f"Implementation for task {status.task} approved by Architect."}
                        ))
                        
                        # Transition to PROMPT-005
                        status.workflow_step = "PROMPT-005"
                        status.validation_state = ValidationState.REVIEW_APPROVED
                        self._write_status(status)
                        
                        advance_res = self.advance_workflow()
                        if not advance_res.ok:
                            return advance_res
                    else:
                        # REJECTED
                        from core.project_metadata import ProjectMetadataManager
                        metadata = ProjectMetadataManager.load(self._active_project.root_path)
                        if not metadata:
                            metadata = ProjectMetadataManager.create(self._active_project.root_path, self._active_project.name)
                        count = metadata.dev_iterations.get(status.task, 0) + 1
                        metadata.dev_iterations[status.task] = count
                        ProjectMetadataManager.save(self._active_project.root_path, metadata)
                        
                        self._event_store.append(TimelineEvent.create(
                            event_type="TASK_REJECTED",
                            task_id=status.task or "SYSTEM",
                            origin="SYSTEM",
                            details={"message": f"Implementation for task {status.task} rejected by Architect (Attempt {count}/3)."}
                        ))
                        
                        if count >= 3:
                                                        return self._err(
                                "MAX_ITERATIONS_REACHED",
                                f"L'implémentation de la tâche {status.task} a été rejetée {count} fois par le CTO. Une intervention de l'utilisateur est requise.",
                                ErrorSeverity.WARNING,
                                [f"Attempt {count}/3 rejected. User intervention required."]
                            )
                        else:
                            # Transition back to PROMPT-003_CORRECTION
                            status.workflow_step = "PROMPT-003_CORRECTION"
                            next_prompt = self._prompt_engine.get_prompt("PROMPT-003_CORRECTION")
                            status.set_next_prompt("PROMPT-003_CORRECTION", next_prompt.template)
                            status.validation_state = ValidationState.PENDING
                            self._write_status(status)
                            
                    return self._ok(f"{gov_relative}/reports/reviews/dev-review-{status.task or 'task'}-{timestamp}.md")
                else:
                    filepath = FileManager.save_response(self._active_project, prompt.id, text)
                    status.validation_state = ValidationState.SUBMITTED
                    self._write_status(status)
                    return self._ok(str(filepath))

        except Exception as e:
            self._enter_safe_mode(OrchestratorError(
                "SUBMIT_FAILURE", f"submit_response failed: {e}",
                ErrorSeverity.CRITICAL, traceback.format_exc().splitlines()[-3:]
            ))
            return self._check_safe()

    def _update_rules_with_design_system(self, task_id: str) -> None:
        """Parses the development report of the design milestone task
        and updates rules.md with the visual tokens.
        """
        if not self._active_project or not task_id:
            return

        gov_path = self._active_project.ai_governance_path
        phases_path = gov_path / "phases.md"
        rules_path = gov_path / "rules" / "rules.md"

        if not phases_path.exists() or not rules_path.exists():
            return

        try:
            import re
            # Read phases.md and verify if this task is marked as the design milestone
            phases_content = phases_path.read_text(encoding="utf-8")
            
            # Use regex to find the task block
            pattern = r"(####\s*" + re.escape(task_id) + r"\b.*?)(?=####\s*TASK-|\Z)"
            match = re.search(pattern, phases_content, re.DOTALL | re.IGNORECASE)
            
            is_design = False
            if match:
                block = match.group(1)
                is_design = bool(re.search(r"\*\*Design\s+Milestone\*\*:\s*(TRUE|YES)", block, re.IGNORECASE))
            
            # Fallback to TASK-03-01 if no other task has the Design Milestone tag
            if not is_design and task_id == "TASK-03-01":
                is_design = True
                
            if not is_design:
                return  # Not the design milestone task

            # Find the development report
            dev_dirs = [gov_path / "reports" / "developements", gov_path / "reports" / "development"]
            # Search for latest dev report matching the task_id
            candidates = []
            for d in dev_dirs:
                if d.exists():
                    for f in d.glob(f"*{task_id}*.md"):
                        if f.is_file():
                            candidates.append((f.stat().st_mtime, f))
            if not candidates:
                from utils.logger import Logger
                Logger.warn(f"No development report found for design milestone task {task_id}")
                return
            
            candidates.sort(reverse=True)
            report_file = candidates[0][1]
            report_content = report_file.read_text(encoding="utf-8")

            # Extract sections containing visual specifications (palette, typography, spacing, shaders)
            sections = []
            current_header = None
            current_lines = []
            
            keywords = ["color", "palette", "typography", "font", "spacing", "shader", "visual", "design system", "theme", "layout"]
            
            lines = report_content.splitlines()
            for line in lines:
                if line.strip().startswith("#"):
                    # Save previous section if it matches keywords
                    if current_header and any(kw in current_header.lower() for kw in keywords):
                        sections.append(f"{current_header}\n" + "\n".join(current_lines).strip())
                    current_header = line
                    current_lines = []
                else:
                    if current_header:
                        current_lines.append(line)
            # Append last section
            if current_header and any(kw in current_header.lower() for kw in keywords):
                sections.append(f"{current_header}\n" + "\n".join(current_lines).strip())

            # If no sections matched keywords, fallback to taking the whole report
            if not sections:
                sections = [report_content]

            # Shift headings to be subheadings (at least level 3) so they don't trigger the main section lookahead
            adjusted_sections = []
            for sec in sections:
                sec_lines = []
                for line in sec.splitlines():
                    if line.strip().startswith("#"):
                        # Count the number of leading #
                        num_hashes = len(line) - len(line.lstrip("#"))
                        if num_hashes == 1:
                            line = "### " + line.lstrip("#").strip()
                        elif num_hashes == 2:
                            line = "### " + line.lstrip("#").strip()
                    sec_lines.append(line)
                adjusted_sections.append("\n".join(sec_lines))

            design_system_content = "\n\n".join(adjusted_sections).strip()
            
            # Now update rules.md
            rules_content = rules_path.read_text(encoding="utf-8")
            
            section_header = "## 11. Design System (Approved Reference)"
            new_section = f"\n\n{section_header}\n\n{design_system_content}\n"
            
            if section_header in rules_content:
                # Lookahead checks for any level 1 (# ) or level 2 (## ) header, or end of file
                pattern_replace = r"(## 11\. Design System \(Approved Reference\).*?)(?=\n#\s|\n##\s|\Z)"
                rules_content = re.sub(pattern_replace, f"{section_header}\n\n{design_system_content}\n", rules_content, flags=re.DOTALL)
            else:
                rules_content = rules_content.rstrip() + new_section
                
            rules_path.write_text(rules_content, encoding="utf-8")
            from utils.logger import Logger
            Logger.success(f"Successfully updated rules.md with Design System from {report_file.name}")
                        
        except Exception as e:
            from utils.logger import Logger
            Logger.error(f"Failed to update rules.md with design system: {e}")

    # ── Workflow Advance ──

    def advance_workflow(self) -> InterfaceResult:
        """SCHEMA: () -> InterfaceResult(data: str)"""
        safe = self._check_safe()
        if safe:
            return safe

        if not self._active_project:
            return self._err("NO_PROJECT", "No active project", ErrorSeverity.WARNING)

        try:
            status = StatusManager.parse(self._active_project.status_file)
            if not status.can_advance():
                return self._err(
                    "ADVANCE_BLOCKED",
                    f"Blocked: state={status.validation_state}, need REVIEW_APPROVED or VALIDATED",
                    ErrorSeverity.WARNING,
                )

            # Extract and update design system if this is a design milestone task
            if status.task:
                self._update_rules_with_design_system(status.task)

            new_status = self._workflow.advance(status, self._active_project)
            self._write_status(new_status)
            
            # Auto-create Git branch when transitioning to a new task
            if new_status.task and new_status.task != status.task:
                from core.git_manager import GitManager
                git = GitManager(self._active_project.root_path)
                git.create_branch(new_status.task)

            return self._ok(f"Advanced to {new_status.workflow_step}")
        except Exception as e:
            self._enter_safe_mode(OrchestratorError(
                "ADVANCE_FAILURE", f"advance_workflow failed: {e}",
                ErrorSeverity.CRITICAL, traceback.format_exc().splitlines()[-3:]
            ))
            return self._check_safe()

    # ── Review Actions ──

    def approve_task(self) -> InterfaceResult:
        """SCHEMA: () -> InterfaceResult(data: bool)"""
        if not self._active_project:
            return self._err("NO_ACTIVE_PROJECT", "No active project", ErrorSeverity.WARNING)
        safe = self._check_safe()
        if safe:
            return safe
        try:
            status = StatusManager.parse(self._active_project.status_file)
            
            if status.workflow_step == "PROMPT-002":
                # Reset plan iterations
                from core.project_metadata import ProjectMetadataManager
                metadata = ProjectMetadataManager.load(self._active_project.root_path)
                if metadata:
                    metadata.plan_iterations[status.task] = 0
                    ProjectMetadataManager.save(self._active_project.root_path, metadata)
                
                self._event_store.append(TimelineEvent.create(
                    event_type="TASK_APPROVED",
                    task_id=status.task or "SYSTEM",
                    origin="SYSTEM",
                    details={"message": f"Plan for task {status.task} approved by Architect via UI."}
                ))
                
                # Transition to PROMPT-003
                status.workflow_step = "PROMPT-003"
                next_prompt = self._prompt_engine.get_prompt("PROMPT-003")
                status.set_next_prompt("PROMPT-003", next_prompt.template)
                status.validation_state = ValidationState.PENDING
                self._write_status(status)
                return self._ok(True)
                
            elif status.workflow_step in ("PROMPT-004", "PROMPT-005"):
                # Reset dev iterations
                from core.project_metadata import ProjectMetadataManager
                metadata = ProjectMetadataManager.load(self._active_project.root_path)
                if metadata:
                    metadata.dev_iterations[status.task] = 0
                    ProjectMetadataManager.save(self._active_project.root_path, metadata)
                
                # Git commit automation
                if status.task:
                    from core.git_manager import GitManager
                    git = GitManager(self._active_project.root_path)
                    git.commit_changes(status.task, f"feat: implement task {status.task}")
                    git.approve_and_merge_to_main(status.task)
                
                self._event_store.append(TimelineEvent.create(
                    event_type="TASK_APPROVED",
                    task_id=status.task or "SYSTEM",
                    origin="SYSTEM",
                    details={"message": f"Implementation for task {status.task} approved by Architect via UI."}
                ))
                
                # Transition to PROMPT-005
                status.workflow_step = "PROMPT-005"
                status.validation_state = ValidationState.REVIEW_APPROVED
                self._write_status(status)
                
                # Call advance_workflow to advance task
                advance_res = self.advance_workflow()
                if not advance_res.ok:
                    return advance_res
                return self._ok(True)
            else:
                # Default behavior
                status.validation_state = ValidationState.REVIEW_APPROVED
                self._write_status(status)
                
                if status.task:
                    from core.git_manager import GitManager
                    git = GitManager(self._active_project.root_path)
                    git.commit_changes(status.task, f"feat: implement task {status.task}")
                
                self._event_store.append(TimelineEvent.create(
                    event_type="TASK_APPROVED",
                    task_id=status.task or "SYSTEM",
                    origin="SYSTEM",
                    details={"message": f"Task {status.task} approved via UI."}
                ))
                return self._ok(True)
        except Exception as e:
            return self._err("APPROVE_FAILURE", str(e), ErrorSeverity.WARNING)

    def reject_task(self, feedback: str) -> InterfaceResult:
        """SCHEMA: (feedback: str) -> InterfaceResult(data: bool)"""
        err = self._validate_str(feedback, "feedback", max_len=10000)
        if err:
            return self._err("INVALID_INPUT", err, ErrorSeverity.WARNING)
        if not self._active_project:
            return self._err("NO_ACTIVE_PROJECT", "No active project", ErrorSeverity.WARNING)
        safe = self._check_safe()
        if safe:
            return safe
        try:
            status = StatusManager.parse(self._active_project.status_file)
            
            if status.workflow_step == "PROMPT-002":
                from core.project_metadata import ProjectMetadataManager
                metadata = ProjectMetadataManager.load(self._active_project.root_path)
                if not metadata:
                    metadata = ProjectMetadataManager.create(self._active_project.root_path, self._active_project.name)
                count = metadata.plan_iterations.get(status.task, 0) + 1
                metadata.plan_iterations[status.task] = count
                ProjectMetadataManager.save(self._active_project.root_path, metadata)
                
                # Append rejection event
                self._event_store.append(TimelineEvent.create(
                    event_type="TASK_REJECTED",
                    task_id=status.task or "SYSTEM",
                    origin="SYSTEM",
                    details={"feedback": feedback, "attempt": count}
                ))
                
                # Save rejection report
                reports_dir = self._active_project.ai_governance_path / "reports" / "review"
                reports_dir.mkdir(parents=True, exist_ok=True)
                import datetime
                timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                report_file = reports_dir / f"rejection-{status.task or 'task'}-{timestamp}.md"
                report_file.write_text(
                    f"# Task Rejection Report: {status.task}\n\n"
                    f"**Date:** {datetime.datetime.now().isoformat()}\n\n"
                    f"## Feedback / Required Corrections\n{feedback}\n",
                    encoding="utf-8"
                )
                
                if count >= 3:
                                        return self._err(
                        "MAX_ITERATIONS_REACHED",
                        f"L'analyse du plan d'implémentation pour {status.task} a été rejetée {count} fois par le CTO. Une intervention de l'utilisateur est requise.",
                        ErrorSeverity.WARNING,
                        [f"Attempt {count}/3 rejected. User intervention required."]
                    )
                else:
                    status.workflow_step = "PROMPT-001_CORRECTION"
                    next_prompt = self._prompt_engine.get_prompt("PROMPT-001_CORRECTION")
                    status.set_next_prompt("PROMPT-001_CORRECTION", next_prompt.template)
                    status.validation_state = ValidationState.PENDING
                    self._write_status(status)
                return self._ok(True)
                    
            elif status.workflow_step == "PROMPT-004":
                from core.project_metadata import ProjectMetadataManager
                metadata = ProjectMetadataManager.load(self._active_project.root_path)
                if not metadata:
                    metadata = ProjectMetadataManager.create(self._active_project.root_path, self._active_project.name)
                count = metadata.dev_iterations.get(status.task, 0) + 1
                metadata.dev_iterations[status.task] = count
                ProjectMetadataManager.save(self._active_project.root_path, metadata)
                
                # Append rejection event
                self._event_store.append(TimelineEvent.create(
                    event_type="TASK_REJECTED",
                    task_id=status.task or "SYSTEM",
                    origin="SYSTEM",
                    details={"feedback": feedback, "attempt": count}
                ))
                
                # Save rejection report
                reports_dir = self._active_project.ai_governance_path / "reports" / "review"
                reports_dir.mkdir(parents=True, exist_ok=True)
                import datetime
                timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                report_file = reports_dir / f"rejection-{status.task or 'task'}-{timestamp}.md"
                report_file.write_text(
                    f"# Task Rejection Report: {status.task}\n\n"
                    f"**Date:** {datetime.datetime.now().isoformat()}\n\n"
                    f"## Feedback / Required Corrections\n{feedback}\n",
                    encoding="utf-8"
                )
                
                if count >= 3:
                                        return self._err(
                        "MAX_ITERATIONS_REACHED",
                        f"L'implémentation de la tâche {status.task} a été rejetée {count} fois par le CTO. Une intervention de l'utilisateur est requise.",
                        ErrorSeverity.WARNING,
                        [f"Attempt {count}/3 rejected. User intervention required."]
                    )
                else:
                    status.workflow_step = "PROMPT-003_CORRECTION"
                    next_prompt = self._prompt_engine.get_prompt("PROMPT-003_CORRECTION")
                    status.set_next_prompt("PROMPT-003_CORRECTION", next_prompt.template)
                    status.validation_state = ValidationState.PENDING
                    self._write_status(status)
                return self._ok(True)
            else:
                # Default behavior
                status.validation_state = ValidationState.PENDING
                self._write_status(status)
                
                # Save review/rejection report
                reports_dir = self._active_project.ai_governance_path / "reports" / "review"
                reports_dir.mkdir(parents=True, exist_ok=True)
                import datetime
                timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                report_file = reports_dir / f"rejection-{status.task or 'task'}-{timestamp}.md"
                report_file.write_text(
                    f"# Task Rejection Report: {status.task}\n\n"
                    f"**Date:** {datetime.datetime.now().isoformat()}\n\n"
                    f"## Feedback / Required Corrections\n{feedback}\n",
                    encoding="utf-8"
                )
                                
                self._event_store.append(TimelineEvent.create(
                    event_type="TASK_REJECTED",
                    task_id=status.task or "SYSTEM",
                    origin="SYSTEM",
                    details={"feedback": feedback}
                ))
                return self._ok(True)
        except Exception as e:
            return self._err("REJECT_FAILURE", str(e), ErrorSeverity.WARNING)
