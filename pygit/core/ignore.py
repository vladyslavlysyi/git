import fnmatch
from pathlib import Path
from pygit.core.repository import Repository

class GitIgnore:
    """A simplified .gitignore parser using fnmatch."""
    def __init__(self, repo: Repository):
        self.repo = repo
        self.patterns = []
        
        gitignore_path = repo.worktree / ".gitignore"
        if gitignore_path.exists():
            with open(gitignore_path, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith('#'):
                        continue
                        
                    dir_only = False
                    if line.endswith('/'):
                        dir_only = True
                        line = line[:-1]
                        
                    if line.startswith('/'):
                        line = line[1:]
                        is_absolute = True
                    else:
                        is_absolute = '/' in line
                        
                    self.patterns.append({
                        "pattern": line,
                        "dir_only": dir_only,
                        "is_absolute": is_absolute
                    })

    def is_ignored(self, path: Path, is_dir: bool = False) -> bool:
        """Checks if a given path should be ignored."""
        if ".git" in path.parts:
            return True
            
        try:
            rel_path = path.relative_to(self.repo.worktree).as_posix()
        except ValueError:
            return False
            
        name = path.name
        
        for p in self.patterns:
            if p["dir_only"] and not is_dir:
                continue
                
            if p["is_absolute"]:
                # Matches relative to root
                if fnmatch.fnmatch(rel_path, p["pattern"]) or fnmatch.fnmatch(rel_path, p["pattern"] + "/*"):
                    return True
            else:
                # Matches anywhere (basename or relative path)
                if fnmatch.fnmatch(name, p["pattern"]) or fnmatch.fnmatch(rel_path, p["pattern"]):
                    return True
                    
        return False
