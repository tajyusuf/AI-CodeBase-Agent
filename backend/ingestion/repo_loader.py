"""
repo_loader.py — Clone a GitHub repo or validate a local path.
Handles both public repos and local directories uniformly.
"""

from __future__ import annotations
import shutil
import logging
from pathlib import Path
from typing import Optional

import git  # gitpython

from backend.config import REPO_CACHE_DIR

logger = logging.getLogger(__name__)


class RepoLoader:
    """Loads a repository (GitHub URL or local path) into a local directory."""

    def load(
        self,
        repo_url: Optional[str] = None,
        local_path: Optional[str] = None,
        branch: str = "main",
    ) -> tuple[Path, str]:
        """
        Returns (local_repo_path, repo_name).
        Exactly one of repo_url / local_path must be provided.
        """
        if repo_url and local_path:
            raise ValueError("Provide either repo_url OR local_path, not both.")
        if not repo_url and not local_path:
            raise ValueError("Provide at least one of repo_url or local_path.")

        if repo_url:
            return self._clone(repo_url, branch)
        else:
            return self._validate_local(local_path)  # type: ignore[arg-type]

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _clone(self, repo_url: str, branch: str) -> tuple[Path, str]:
        """Clone a GitHub repo; re-use cached clone if already present."""
        # Derive a safe directory name from the URL
        repo_name = repo_url.rstrip("/").split("/")[-1].replace(".git", "")
        user_name  = repo_url.rstrip("/").split("/")[-2] if "/" in repo_url else "unknown"
        dest = REPO_CACHE_DIR / f"{user_name}__{repo_name}"

        if dest.exists():
            logger.info("Using cached repo at %s", dest)
            # Pull latest
            try:
                repo = git.Repo(dest)
                origin = repo.remotes.origin
                origin.pull()
                logger.info("Pulled latest changes.")
            except Exception as e:
                logger.warning("Could not pull, using cached: %s", e)
        else:
            logger.info("Cloning %s → %s", repo_url, dest)
            try:
                git.Repo.clone_from(
                    repo_url,
                    dest,
                    branch=branch,
                    depth=1,           # shallow clone for speed
                )
            except git.GitCommandError:
                # Branch may not exist — try without specifying branch
                if dest.exists():
                    shutil.rmtree(dest)
                git.Repo.clone_from(repo_url, dest, depth=1)

        return dest, repo_name

    def _validate_local(self, local_path: str) -> tuple[Path, str]:
        """Validate that local_path is an existing directory."""
        p = Path(local_path).resolve()
        if not p.exists():
            raise FileNotFoundError(f"Local path not found: {p}")
        if not p.is_dir():
            raise NotADirectoryError(f"Expected a directory, got: {p}")
        repo_name = p.name
        return p, repo_name
