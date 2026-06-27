"""Git manager for automated workflow branch & commit operations."""
import subprocess
from pathlib import Path
from utils.logger import Logger


class GitManager:
    """Invokes Git command-line subprocesses on the project workspace root."""

    def __init__(self, project_root: Path):
        self.root = project_root

    def _get_current_branch(self) -> str:
        """Get the currently checked out git branch name."""
        ok, out = self._run(["rev-parse", "--abbrev-ref", "HEAD"])
        if ok and out:
            return out.strip()
        return "developer"

    def _run(self, args: list[str]) -> tuple[bool, str]:
        try:
            res = subprocess.run(
                ["git"] + args,
                cwd=str(self.root),
                capture_output=True,
                text=True,
                check=False
            )
            ok = res.returncode == 0
            output = res.stdout if ok else res.stderr
            return ok, output.strip()
        except Exception as e:
            return False, str(e)

    def init_repo_if_needed(self) -> bool:
        """Initialize Git repo at project root if it doesn't exist."""
        if not (self.root / ".git").exists():
            Logger.info(f"Git repo not found. Initializing at {self.root}...")
            ok, out = self._run(["init"])
            if ok:
                Logger.success("Git repository initialized.")
                # Configure placeholder identity if not set to prevent commit issues
                self._run(["config", "user.name", "AI Orchestrator"])
                self._run(["config", "user.email", "orchestrator@ai.local"])
                # Add all files initially and commit
                self._run(["add", "."])
                self._run(["commit", "-m", "chore: initial project layout"])
                # Ensure main branch is the default branch
                self._run(["branch", "-M", "main"])
                # Create developer branch
                self._run(["checkout", "-b", "developer"])
                return True
            else:
                Logger.error(f"Failed to initialize Git: {out}")
                return False
        else:
            # Ensure developer branch exists
            ok, _ = self._run(["show-ref", "--verify", "refs/heads/developer"])
            if not ok:
                self._run(["branch", "developer"])
        return True

    def create_branch(self, task_id: str) -> bool:
        """Switch to or create a branch for the development task."""
        self.init_repo_if_needed()
        
        # 1. Search for existing local branch for this task
        ok, out = self._run(["branch", "--list", f"*feature/{task_id}*"])
        target_branch = None
        if ok and out:
            branches = [b.strip().replace("*", "").strip() for b in out.splitlines() if b.strip()]
            if branches:
                target_branch = branches[0]
                
        # 2. If not found, use f"feature/{task_id}" as default
        if not target_branch:
            target_branch = f"feature/{task_id}"
            
        Logger.info(f"Switching to task branch '{target_branch}'...")
        ok, out = self._run(["checkout", target_branch])
        if ok:
            Logger.success(f"Switched to branch '{target_branch}'")
            return True
        else:
            # Create branch if it doesn't exist
            ok, out = self._run(["checkout", "-b", target_branch])
            if ok:
                Logger.success(f"Created and switched to branch '{target_branch}'")
                return True
            else:
                # Fallback to developer branch if feature branch creation fails
                Logger.warn(f"Failed to checkout branch '{target_branch}' ({out}). Falling back to 'developer' branch.")
                ok, out = self._run(["checkout", "developer"])
                if ok:
                    return True
                else:
                    ok, out = self._run(["checkout", "-b", "developer"])
                    return ok

    def commit_changes(self, task_id: str, message: str = "") -> bool:
        """Add all untracked changes, commit, and push active branch to origin."""
        self.init_repo_if_needed()
        self._sync_remote_credentials()
        if not message:
            message = f"feat(task): implementation of {task_id}"

        # Determine active branch dynamically
        branch = self._get_current_branch()
        if branch == "main":
            branch = "developer"

        # 1. Add all changed files (respecting .gitignore)
        ok, out = self._run(["add", "."])
        if not ok:
            Logger.error(f"Git add failed: {out}")
            return False

        # 2. Check if there are changes to commit
        ok, out = self._run(["status", "--porcelain"])
        if not ok:
            Logger.error(f"Git status failed: {out}")
            return False
        if not out.strip():
            Logger.info("No modifications to commit.")
        else:
            # 3. Commit changes
            ok, out = self._run(["commit", "-m", message])
            if not ok:
                Logger.error(f"Git commit failed: {out}")
                return False
            Logger.success(f"Git committed changes: {message}")

        # 4. Push active branch to origin (if origin is configured)
        ok_remote, remotes = self._run(["remote"])
        if ok_remote and "origin" in remotes:
            Logger.info(f"Pushing '{branch}' branch to origin...")
            ok_push, push_out = self._run(["push", "-u", "origin", branch])
            if ok_push:
                Logger.success(f"Pushed '{branch}' branch to origin.")
            else:
                Logger.warn(f"Failed to push to origin: {push_out}")
        return True

    def approve_and_merge_to_main(self, task_id: str) -> bool:
        """Merge active branch into main and push main to origin."""
        self.init_repo_if_needed()
        self._sync_remote_credentials()
        
        branch_to_merge = self._get_current_branch()
        if branch_to_merge == "main":
            # Already on main, nothing to merge
            return True

        Logger.info(f"Merging '{branch_to_merge}' branch into 'main' for task {task_id}...")

        # 1. Checkout main
        ok, out = self._run(["checkout", "main"])
        if not ok:
            Logger.error(f"Failed to checkout main branch: {out}")
            return False

        # 2. Merge active branch into main
        ok, out = self._run(["merge", branch_to_merge, "-m", f"chore(merge): merge branch {branch_to_merge} for task {task_id}"])
        if not ok:
            Logger.error(f"Failed to merge {branch_to_merge} into main: {out}")
            self._run(["merge", "--abort"])
            # Switch back to active branch
            self._run(["checkout", branch_to_merge])
            return False
        Logger.success(f"Merged '{branch_to_merge}' branch into 'main'.")

        # 3. Switch back to active branch
        self._run(["checkout", branch_to_merge])

        # 4. Push main branch to origin (if origin is configured)
        ok_remote, remotes = self._run(["remote"])
        if ok_remote and "origin" in remotes:
            Logger.info("Pushing 'main' branch to origin...")
            ok_push, push_out = self._run(["push", "-u", "origin", "main"])
            if ok_push:
                Logger.success("Pushed 'main' branch to origin.")
            else:
                Logger.warn(f"Failed to push main to origin: {push_out}")
        return True

    def _sync_remote_credentials(self) -> None:
        """Ensure current remote URL has the latest credentials configured."""
        clean_url = self.get_clean_remote_url()
        if clean_url:
            self.set_remote_url(clean_url)

    def get_remote_url(self) -> str:
        """Get the URL of the remote origin, if configured."""
        # Check if the folder has a .git directory before querying, to avoid infinite loop
        if not (self.root / ".git").exists():
            return ""
        ok, out = self._run(["remote", "get-url", "origin"])
        if ok:
            return out.strip()
        # Fallback to checking config
        ok, out = self._run(["config", "--get", "remote.origin.url"])
        if ok:
            return out.strip()
        return ""

    def get_clean_remote_url(self) -> str:
        """Get remote origin URL without embedded credentials."""
        url = self.get_remote_url()
        if not url:
            return ""
        import re
        m = re.match(r"^https?://[^@]+@(github\.com/.+)$", url)
        if m:
            return f"https://{m.group(1)}"
        return url

    def get_last_commit_info(self) -> dict:
        """Return latest commit hash, message, author, and date."""
        info = {"hash": "", "message": "", "author": "", "date": "", "pushed": False}
        if not (self.root / ".git").exists():
            return info
        ok, out = self._run(["log", "-1", "--format=%H%n%s%n%an%n%ai"])
        if ok and out:
            parts = out.strip().split("\n")
            if len(parts) >= 4:
                info["hash"] = parts[0][:8]
                info["message"] = parts[1]
                info["author"] = parts[2]
                info["date"] = parts[3]
        # Check if local HEAD matches remote HEAD
        ok_remote, remote_out = self._run(["rev-parse", "@{u}"])
        ok_local, local_out = self._run(["rev-parse", "HEAD"])
        if ok_remote and ok_local:
            info["pushed"] = remote_out.strip() == local_out.strip()
        return info

    def set_remote_url(self, url: str) -> bool:
        """Set the URL of the remote origin, injecting credentials if available."""
        # Check if the folder has a .git directory before querying, to avoid infinite loop
        if not (self.root / ".git").exists():
            # If not initialized, initialize first
            if not self.init_repo_if_needed():
                return False

        url = url.strip()
        if not url:
            # Remove remote origin
            self._run(["remote", "remove", "origin"])
            return True

        # Inject credentials if it's a GitHub URL
        from core.github_client import GitHubClient
        username, token = GitHubClient.load_credentials()
        target_url = url
        if token:
            import re
            # Strip existing creds first if any
            clean_url = url
            m = re.match(r"^https?://[^@]+@(github\.com/.+)$", url)
            if m:
                clean_url = f"https://{m.group(1)}"
            
            if clean_url.startswith("https://github.com/"):
                path = clean_url[len("https://github.com/"):]
                target_url = f"https://{username}:{token}@github.com/{path}"
            elif clean_url.startswith("git@github.com:"):
                path = clean_url[len("git@github.com:"):]
                target_url = f"https://{username}:{token}@github.com/{path}"
            
        ok_remote, remotes = self._run(["remote"])
        if ok_remote and "origin" in remotes:
            ok, out = self._run(["remote", "set-url", "origin", target_url])
        else:
            ok, out = self._run(["remote", "add", "origin", target_url])
        
        if ok:
            Logger.success(f"Git remote origin set.")
            return True
        else:
            Logger.error(f"Failed to set remote origin: {out}")
            return False
