import json
from pathlib import Path
from pygit.core.repository import Repository

class IndexEntry:
    def __init__(self, path: str, sha: str, mode: str = "100644"):
        self.path = path
        self.sha = sha
        self.mode = mode

class Index:
    """Represents the staging area (Index) stored in .git/index.
    We use a simplified JSON format instead of Git's complex binary format."""
    
    def __init__(self, repo: Repository):
        self.repo = repo
        self.index_path = repo.gitdir / "index"
        self.entries = {}
        self.read()

    def read(self):
        if not self.index_path.exists():
            return
        try:
            with open(self.index_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                for item in data.get("entries", []):
                    self.entries[item["path"]] = IndexEntry(**item)
        except Exception:
            # If it's a real git binary index, we just ignore it or it will fail
            pass

    def write(self):
        data = {"entries": [vars(e) for e in self.entries.values()]}
        with open(self.index_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    def add(self, path: str, sha: str, mode: str = "100644"):
        self.entries[path] = IndexEntry(path, sha, mode)
