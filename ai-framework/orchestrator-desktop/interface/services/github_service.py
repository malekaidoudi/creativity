"""Git remote & GitHub integration domain.

Handles the active project's git remote plus GitHub credentials, repository
listing, creation and cloning/onboarding. Implemented as a mixin consumed by
OrchestratorInterface; methods rely on shared facade state (self._active_project,
self._settings) and helpers (self._ok / self._err).

LAYER: INTERFACE LAYER
"""
from interface.contracts import ErrorSeverity, InterfaceResult


class GitHubMixin:
    """Git remote and GitHub repository operations."""

    def get_project_git_remote(self) -> InterfaceResult:
        """SCHEMA: () -> InterfaceResult(data: str)"""
        if not self._active_project:
            return self._ok("")
        try:
            from core.git_manager import GitManager
            git = GitManager(self._active_project.root_path)
            url = git.get_clean_remote_url()
            return self._ok(url)
        except Exception as e:
            return self._err("GIT_REMOTE_FAILURE", str(e), ErrorSeverity.WARNING)

    def set_project_git_remote(self, url: str) -> InterfaceResult:
        """SCHEMA: (url: str) -> InterfaceResult(data: bool)"""
        if not self._active_project:
            return self._err("NO_PROJECT", "No active project", ErrorSeverity.WARNING)
        try:
            from core.git_manager import GitManager
            git = GitManager(self._active_project.root_path)
            ok = git.set_remote_url(url)
            return self._ok(ok)
        except Exception as e:
            return self._err("GIT_REMOTE_FAILURE", str(e), ErrorSeverity.WARNING)

    def get_github_credentials(self) -> InterfaceResult:
        """SCHEMA: () -> InterfaceResult(data: dict)"""
        try:
            from core.github_client import GitHubClient
            username, token = GitHubClient.load_credentials()
            return self._ok({"username": username, "token": token})
        except Exception as e:
            return self._err("CREDENTIALS_FAILURE", str(e), ErrorSeverity.WARNING)

    def set_github_credentials(self, username: str, token: str) -> InterfaceResult:
        """SCHEMA: (username: str, token: str) -> InterfaceResult(data: str)"""
        try:
            from core.github_client import GitHubClient
            # Validate credentials against GitHub API
            ok, login = GitHubClient.validate_credentials(username, token)
            if not ok:
                return self._err("CREDENTIALS_INVALID", login, ErrorSeverity.WARNING)
            
            # Save credentials
            save_ok = GitHubClient.save_credentials(login, token)
            if not save_ok:
                return self._err("CREDENTIALS_SAVE_FAILED", "Failed to save credentials file", ErrorSeverity.WARNING)
            
            # Sync active project credentials if a project is loaded
            if self._active_project:
                from core.git_manager import GitManager
                git = GitManager(self._active_project.root_path)
                git._sync_remote_credentials()

            return self._ok(login)
        except Exception as e:
            return self._err("CREDENTIALS_FAILURE", str(e), ErrorSeverity.WARNING)

    def list_github_repositories(self) -> InterfaceResult:
        """SCHEMA: () -> InterfaceResult(data: list)"""
        try:
            from core.github_client import GitHubClient
            username, token = GitHubClient.load_credentials()
            if not token:
                return self._ok([])
            repos = GitHubClient.list_repositories(token)
            return self._ok(repos)
        except Exception as e:
            return self._err("GITHUB_API_ERROR", str(e), ErrorSeverity.WARNING)

    def create_github_repository(self, name: str, description: str, is_private: bool) -> InterfaceResult:
        """SCHEMA: (name: str, description: str, is_private: bool) -> InterfaceResult(data: bool)"""
        if not self._active_project:
            return self._err("NO_PROJECT", "No active project", ErrorSeverity.WARNING)
        
        try:
            from core.github_client import GitHubClient
            username, token = GitHubClient.load_credentials()
            if not token:
                return self._err("NOT_AUTHENTICATED", "Please configure GitHub token first", ErrorSeverity.WARNING)

            success, clone_url_or_error = GitHubClient.create_repository(token, name, description, is_private)
            if not success:
                return self._err("GITHUB_API_ERROR", f"Failed to create repository: {clone_url_or_error}", ErrorSeverity.WARNING)

            # Set remote origin URL for the active project
            from core.git_manager import GitManager
            git = GitManager(self._active_project.root_path)
            set_ok = git.set_remote_url(clone_url_or_error)
            if not set_ok:
                return self._err("GIT_REMOTE_FAILURE", "Failed to configure git remote origin", ErrorSeverity.WARNING)

            # Initial push: push both main and developer branches
            git._run(["push", "-u", "origin", "main"])
            git._run(["push", "-u", "origin", "developer"])
            
            return self._ok(True)
        except Exception as e:
            return self._err("GITHUB_CREATE_FAILURE", str(e), ErrorSeverity.WARNING)

    def get_last_commit_info(self) -> InterfaceResult:
        """SCHEMA: () -> InterfaceResult(data: dict)"""
        if not self._active_project:
            return self._ok({"hash": "", "message": "", "author": "", "date": "", "pushed": False})
        try:
            from core.git_manager import GitManager
            git = GitManager(self._active_project.root_path)
            info = git.get_last_commit_info()
            return self._ok(info)
        except Exception as e:
            return self._err("GIT_COMMIT_INFO_FAILURE", str(e), ErrorSeverity.WARNING)

    def push_changes(self) -> InterfaceResult:
        """SCHEMA: () -> InterfaceResult(data: bool)"""
        if not self._active_project:
            return self._err("NO_PROJECT", "No active project", ErrorSeverity.WARNING)
        safe = self._check_safe()
        if safe:
            return safe
        try:
            from core.git_manager import GitManager
            git = GitManager(self._active_project.root_path)
            branch = git._get_current_branch()
            ok, out = git._run(["push", "-u", "origin", branch])
            if ok:
                return self._ok(True)
            return self._err("GIT_PUSH_FAILURE", out, ErrorSeverity.WARNING)
        except Exception as e:
            return self._err("GIT_PUSH_FAILURE", str(e), ErrorSeverity.WARNING)

    def clone_github_repository(self, clone_url: str, project_name: str) -> InterfaceResult:
        """SCHEMA: (clone_url: str, project_name: str) -> InterfaceResult(data: bool)"""
        if not clone_url or not project_name:
            return self._err("INVALID_INPUT", "Clone URL and Project Name are required", ErrorSeverity.WARNING)
        
        # Name validation: alphanumeric + hyphen only
        import re
        if not re.match(r"^[a-zA-Z0-9-]+$", project_name):
            return self._err(
                "INVALID_NAME",
                "Project name must be alphanumeric with hyphens only",
                ErrorSeverity.WARNING,
            )

        dest_path = self._settings.projects_dir / project_name
        if dest_path.exists():
            return self._err("DUPLICATE_NAME", f"Project folder '{project_name}' already exists", ErrorSeverity.WARNING)

        try:
            # Inject credentials
            from core.github_client import GitHubClient
            username, token = GitHubClient.load_credentials()
            target_url = clone_url
            if token:
                clean_url = clone_url
                m = re.match(r"^https?://[^@]+@(github\.com/.+)$", clone_url)
                if m:
                    clean_url = f"https://{m.group(1)}"
                
                if clean_url.startswith("https://github.com/"):
                    path = clean_url[len("https://github.com/"):]
                    target_url = f"https://{username}:{token}@github.com/{path}"
                elif clean_url.startswith("git@github.com:"):
                    path = clean_url[len("git@github.com:"):]
                    target_url = f"https://{username}:{token}@github.com/{path}"

            import subprocess
            self._settings.projects_dir.mkdir(parents=True, exist_ok=True)
            res = subprocess.run(["git", "clone", target_url, str(dest_path)], capture_output=True, text=True)
            if res.returncode != 0:
                return self._err("CLONE_FAILED", f"Git clone failed: {res.stderr.strip()}", ErrorSeverity.WARNING)

            # Check if project contains governance
            gov_dir = dest_path / ".ai-governance"
            if not gov_dir.exists():
                gov_dir = dest_path / "ai-governance"

            if not gov_dir.exists():
                # Onboard existing project: initialize governance!
                gov_dir = dest_path / ".ai-governance"
                req_dir = gov_dir / "requirements"
                gov_dir.mkdir(parents=True, exist_ok=True)
                req_dir.mkdir(parents=True, exist_ok=True)

                rules_dir = gov_dir / "rules"
                skills_dir = gov_dir / "skills"
                rules_dir.mkdir(parents=True, exist_ok=True)
                skills_dir.mkdir(parents=True, exist_ok=True)

                # Find any markdown files in the project to copy as initial PRD
                prd_file_path = req_dir / "PRD.md"
                found_prd = False
                for f in dest_path.glob("*.md"):
                    if "prd" in f.name.lower() or "requirement" in f.name.lower() or "readme" in f.name.lower():
                        try:
                            prd_file_path.write_text(f.read_text(encoding="utf-8"), encoding="utf-8")
                            found_prd = True
                            break
                        except Exception:
                            pass
                
                if not found_prd:
                    # Write blank PRD
                    prd_file_path.write_text("# Project PRD\n\nInitialize requirements here.", encoding="utf-8")

                # Create .gitignore in project root or append if exists (excluding local environments, tracking governance)
                gitignore_path = dest_path / ".gitignore"
                gitignore_content = "\n# Local env and caches\nvenv/\n.venv/\n__pycache__/\n*.pyc\n.DS_Store\n"
                if gitignore_path.exists():
                    try:
                        content = gitignore_path.read_text(encoding="utf-8")
                        if "venv/" not in content:
                            gitignore_path.write_text(content + gitignore_content, encoding="utf-8")
                    except Exception:
                        pass
                else:
                    try:
                        gitignore_path.write_text(gitignore_content, encoding="utf-8")
                    except Exception:
                        pass

                # Create .dockerignore to exclude AI governance from build/deployment
                dockerignore_path = dest_path / ".dockerignore"
                dockerignore_content = ".ai-governance/\nai-governance/\n"
                if dockerignore_path.exists():
                    try:
                        content = dockerignore_path.read_text(encoding="utf-8")
                        if ".ai-governance" not in content:
                            dockerignore_path.write_text(content + "\n" + dockerignore_content, encoding="utf-8")
                    except Exception:
                        pass
                else:
                    try:
                        dockerignore_path.write_text(dockerignore_content, encoding="utf-8")
                    except Exception:
                        pass

                # Write status.md
                from models.status import Status, ValidationState
                status = Status(
                    phase="INITIALIZATION",
                    workflow_step="",
                    validation_state=ValidationState.PENDING,
                )
                status.set_current_context("PLANNED_TASK", "PRD_ANALYSIS")
                status.set_next_prompt("PROMPT-000", "Initialize project governance")
                status_path = gov_dir / "status.md"
                from core.status_manager import StatusManager
                StatusManager.write(status_path, status)

                # Initialize metadata
                from core.project_metadata import AgentConfig, ProjectMetadataManager
                metadata = ProjectMetadataManager.create(dest_path, project_name)
                metadata.agents = {
                    "architect": AgentConfig(name="Claude", role="Architect Agent"),
                    "developer": AgentConfig(name="Antigravity", role="Developer Agent")
                }
                ProjectMetadataManager.save(dest_path, metadata)

                # Log project creation/onboard event
                from core.timeline_event_store import TimelineEventStore
                from models.timeline_event import TimelineEvent
                event_store = TimelineEventStore(gov_dir)
                event_store.append(TimelineEvent.create(
                    event_type="PROJECT_INITIALIZED",
                    task_id="SYSTEM",
                    origin="SYSTEM",
                    details={"description": "Project onboarded from existing Git repository."}
                ))
                # Seed the authoritative checkpoint snapshot (journal = source of
                # truth, status.md = cache).
                from core.checkpoint_projector import CheckpointProjector
                event_store.append(TimelineEvent.create(
                    event_type=CheckpointProjector.CHECKPOINT_EVENT_TYPE,
                    task_id=status.current_context.get("id", "") or "SYSTEM",
                    origin="SYSTEM",
                    details=CheckpointProjector.build_details(status),
                ))

            # Initialize branches if not existing
            from core.git_manager import GitManager
            git = GitManager(dest_path)
            # Fetch remote url and set authenticated url
            git.set_remote_url(clone_url)
            git.init_repo_if_needed()

            return self._ok(True)
        except Exception as e:
            import traceback
            return self._err("CLONE_FAILED", f"Onboarding failed: {e}", ErrorSeverity.WARNING, traceback.format_exc().splitlines()[-3:])
