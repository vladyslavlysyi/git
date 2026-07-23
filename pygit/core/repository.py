import os
from pathlib import Path
from pygit.core.exceptions import GitError

class Repository:
    """Represents a Git repository."""
    
    def __init__(self, path: str | Path = ".", force: bool = False):
        self.worktree = Path(path).resolve()
        self.gitdir = self.worktree / ".git"
        
        if not force and not self.gitdir.is_dir():
            raise GitError(f"Not a git repository: {self.worktree}")

    @classmethod
    def create(cls, path: str | Path) -> 'Repository':
        """Create a new repository at path."""
        repo = cls(path, force=True)
        
        # Створюємо базову структуру директорій
        repo.repo_path("objects").mkdir(parents=True, exist_ok=True)
        repo.repo_path("refs", "heads").mkdir(parents=True, exist_ok=True)
        
        # Створюємо файл HEAD (вказує на гілку master за замовчуванням)
        with open(repo.repo_path("HEAD"), "w") as f:
            f.write("ref: refs/heads/master\n")
            
        return repo

    def repo_path(self, *path_parts: str) -> Path:
        """Compute path under .git directory."""
        return self.gitdir.joinpath(*path_parts)

    def __hash__(self):
        return hash(self.gitdir)

    def __eq__(self, other):
        if not isinstance(other, Repository):
            return False
        return self.gitdir == other.gitdir

def find_repository(path: str | Path = ".", required: bool = True) -> Repository | None:
    """Find the root of the Git repository by looking for .git folder."""
    path = Path(path).resolve()
    
    while True:
        if (path / ".git").is_dir():
            return Repository(path)
        
        parent = path.parent
        if parent == path:
            # Reached root
            if required:
                raise GitError("Not a git repository (or any of the parent directories)")
            return None
        path = parent
