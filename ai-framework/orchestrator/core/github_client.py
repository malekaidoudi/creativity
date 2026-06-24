"""GitHub REST API client using standard libraries."""
import json
import os
import urllib.request
import urllib.error
from pathlib import Path
from utils.logger import Logger

CREDENTIALS_FILE = Path.home() / ".orchestrator_github.json"


class GitHubClient:
    """Interfaces with GitHub API without external dependencies."""

    @staticmethod
    def load_credentials() -> tuple[str, str]:
        """Load username and token from user home directory config."""
        if CREDENTIALS_FILE.exists():
            try:
                data = json.loads(CREDENTIALS_FILE.read_text(encoding="utf-8"))
                return data.get("username", ""), data.get("token", "")
            except Exception as e:
                Logger.error(f"Failed to read GitHub credentials: {e}")
        return "", ""

    @staticmethod
    def save_credentials(username: str, token: str) -> bool:
        """Save username and token to user home directory config."""
        try:
            CREDENTIALS_FILE.write_text(
                json.dumps({"username": username.strip(), "token": token.strip()}, indent=2),
                encoding="utf-8"
            )
            # Restrict file permissions to user read/write only
            try:
                os.chmod(str(CREDENTIALS_FILE), 0o600)
            except Exception:
                pass
            return True
        except Exception as e:
            Logger.error(f"Failed to write GitHub credentials: {e}")
            return False

    @staticmethod
    def clear_credentials() -> bool:
        """Remove saved credentials."""
        try:
            if CREDENTIALS_FILE.exists():
                CREDENTIALS_FILE.unlink()
            return True
        except Exception as e:
            Logger.error(f"Failed to remove GitHub credentials: {e}")
            return False

    @staticmethod
    def _request(method: str, url: str, token: str, data: dict = None) -> tuple[int, dict, str]:
        """Perform HTTP request to GitHub API. Returns (status_code, response_dict, error_message)."""
        req_data = None
        if data is not None:
            req_data = json.dumps(data).encode("utf-8")

        req = urllib.request.Request(
            url,
            data=req_data,
            headers={
                "Authorization": f"token {token}",
                "Accept": "application/vnd.github+json",
                "User-Agent": "AI-Orchestrator-Desktop",
                "Content-Type": "application/json"
            },
            method=method
        )

        try:
            with urllib.request.urlopen(req, timeout=10) as response:
                status = response.status
                resp_data = response.read().decode("utf-8")
                try:
                    resp_json = json.loads(resp_data) if resp_data else {}
                except Exception:
                    resp_json = {"raw": resp_data}
                return status, resp_json, ""
        except urllib.error.HTTPError as e:
            err_data = e.read().decode("utf-8")
            try:
                err_json = json.loads(err_data)
                err_msg = err_json.get("message", err_data)
            except Exception:
                err_msg = err_data
            return e.code, {}, err_msg
        except Exception as e:
            return 500, {}, str(e)

    @classmethod
    def validate_credentials(cls, username: str, token: str) -> tuple[bool, str]:
        """Verify token and ensure it matches the username."""
        username = username.strip()
        token = token.strip()
        if not token:
            return False, "Token cannot be empty"

        status, data, err = cls._request("GET", "https://api.github.com/user", token)
        if status != 200:
            return False, f"Authentication failed (HTTP {status}): {err or 'Invalid token'}"

        login = data.get("login", "")
        if username and login.lower() != username.lower():
            return False, f"Token belongs to user '{login}', but username is configured as '{username}'"

        return True, login

    @classmethod
    def list_repositories(cls, token: str) -> list[dict]:
        """List repositories owned by the authenticated user."""
        token = token.strip()
        if not token:
            return []

        status, data, err = cls._request("GET", "https://api.github.com/user/repos?per_page=100&type=owner", token)
        if status == 200 and isinstance(data, list):
            repos = []
            for item in data:
                repos.append({
                    "name": item.get("name", ""),
                    "full_name": item.get("full_name", ""),
                    "clone_url": item.get("clone_url", ""),
                    "html_url": item.get("html_url", ""),
                    "private": item.get("private", False),
                    "description": item.get("description", "")
                })
            return repos
        else:
            Logger.error(f"Failed to list repositories (HTTP {status}): {err}")
            return []

    @classmethod
    def create_repository(cls, token: str, name: str, description: str, is_private: bool) -> tuple[bool, str]:
        """Create a new repository for the user. Returns (success, clone_url_or_error)."""
        token = token.strip()
        name = name.strip()
        if not token or not name:
            return False, "Missing token or repository name"

        body = {
            "name": name,
            "description": description,
            "private": is_private,
            "auto_init": False
        }

        status, data, err = cls._request("POST", "https://api.github.com/user/repos", token, body)
        if status in (200, 201):
            clone_url = data.get("clone_url", "")
            return True, clone_url
        else:
            return False, f"HTTP {status}: {err}"

    @classmethod
    def create_pull_request(
        cls, token: str, repo_fullname: str, title: str, body: str, head: str, base: str
    ) -> tuple[bool, str]:
        """Open a pull request on the repository. Returns (success, html_url_or_error)."""
        token = token.strip()
        if not token or not repo_fullname:
            return False, "Missing token or repository identification"

        payload = {
            "title": title,
            "body": body,
            "head": head,
            "base": base
        }

        url = f"https://api.github.com/repos/{repo_fullname}/pulls"
        status, data, err = cls._request("POST", url, token, payload)
        if status in (200, 201):
            html_url = data.get("html_url", "")
            return True, html_url
        else:
            # Handle cases where the PR already exists
            if "already exists" in err.lower():
                return True, "Pull Request already exists."
            return False, f"HTTP {status}: {err}"
