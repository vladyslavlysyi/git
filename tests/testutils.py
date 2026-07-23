import tempfile
import os
import shutil
from pathlib import Path
from pygit.core.repository import Repository

def create_mock_repo():
    """Creates a temporary Repository object for testing."""
    temp_dir = tempfile.mkdtemp()
    worktree = Path(temp_dir)
    gitdir = worktree / ".git"
    
    # Initialize basic structure
    gitdir.mkdir()
    (gitdir / "objects").mkdir()
    (gitdir / "refs" / "heads").mkdir(parents=True)
    (gitdir / "refs" / "remotes").mkdir(parents=True)
    (gitdir / "HEAD").write_text("ref: refs/heads/master\n")
    
    return Repository(worktree, gitdir)

def destroy_mock_repo(repo: Repository):
    """Cleans up the temporary repository."""
    if repo.worktree.exists():
        shutil.rmtree(repo.worktree)
