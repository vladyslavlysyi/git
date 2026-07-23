import hashlib
import zlib
import functools
from pathlib import Path
from typing import Optional
from dataclasses import dataclass
from pygit.core.repository import Repository
from pygit.core.exceptions import GitError

class GitObject:
    """Base class for all Git objects."""
    
    fmt: bytes = b""
    
    def __init__(self, data: Optional[bytes] = None):
        if data is not None:
            self.deserialize(data)
        else:
            self.init_empty()
            
    def serialize(self) -> bytes:
        """Serialize the object into a byte string."""
        raise NotImplementedError
        
    def deserialize(self, data: bytes) -> None:
        """Deserialize the object from a byte string."""
        raise NotImplementedError
        
    def init_empty(self) -> None:
        pass

class Blob(GitObject):
    """A Blob object represents file content."""
    
    fmt = b"blob"
    
    def serialize(self) -> bytes:
        return self.blobdata
        
    def deserialize(self, data: bytes) -> None:
        self.blobdata = data
        
    def init_empty(self) -> None:
        self.blobdata = b""

@dataclass
class TreeLeaf:
    mode: bytes
    path: bytes
    sha: str

class Tree(GitObject):
    """A Tree object represents a directory, containing pointers to blobs and other trees."""
    
    fmt = b"tree"
    
    def serialize(self) -> bytes:
        # Формат кожного запису: [mode] [path]\0[20_byte_sha]
        return b"".join(
            leaf.mode + b" " + leaf.path + b"\0" + bytes.fromhex(leaf.sha)
            for leaf in self.items
        )
        
    def deserialize(self, data: bytes) -> None:
        self.items = []
        pos = 0
        while pos < len(data):
            # Знаходимо пробіл після mode
            space_idx = data.find(b" ", pos)
            if space_idx < 0:
                raise GitError("Invalid tree: missing space")
            mode = data[pos:space_idx]
            
            # Знаходимо нуль-байт після path
            null_idx = data.find(b"\0", space_idx)
            if null_idx < 0:
                raise GitError("Invalid tree: missing null byte")
            path = data[space_idx+1:null_idx]
            
            # Читаємо 20 байт бінарного хешу
            sha_bytes = data[null_idx+1:null_idx+21]
            sha = sha_bytes.hex()
            
            self.items.append(TreeLeaf(mode, path, sha))
            pos = null_idx + 21
            
    def init_empty(self) -> None:
        self.items = []

class Commit(GitObject):
    """A Commit object links a tree to a history (parents), author, and message."""
    
    fmt = b"commit"
    
    def serialize(self) -> bytes:
        ret = b""
        ret += b"tree " + self.tree + b"\n"
        for parent in self.parents:
            ret += b"parent " + parent + b"\n"
        ret += b"author " + self.author + b"\n"
        ret += b"committer " + self.committer + b"\n"
        ret += b"\n"
        ret += self.message
        return ret
        
    def deserialize(self, data: bytes) -> None:
        self.parents = []
        lines = data.split(b"\n")
        msg_start = 0
        
        # Парсимо заголовки коміту до першого порожнього рядка
        for i, line in enumerate(lines):
            if line == b"":
                msg_start = i + 1
                break
                
            parts = line.split(b" ", 1)
            key = parts[0]
            val = parts[1] if len(parts) > 1 else b""
            
            if key == b"tree":
                self.tree = val
            elif key == b"parent":
                self.parents.append(val)
            elif key == b"author":
                self.author = val
            elif key == b"committer":
                self.committer = val
                
        # Все що після порожнього рядка - це повідомлення
        self.message = b"\n".join(lines[msg_start:])
        
    def init_empty(self) -> None:
        self.tree = b""
        self.parents = []
        self.author = b""
        self.committer = b""
        self.message = b""

def object_hash(fd: bytes, fmt: bytes, repo: Optional[Repository] = None) -> str:
    """
    Hash object, optionally writing it to the repository.
    This replicates how real Git creates objects.
    """
    data = fd
    # Header: format space size null-byte
    header = fmt + b" " + str(len(data)).encode() + b"\0"
    store = header + data
    
    sha = hashlib.sha1(store).hexdigest()
    
    if repo:
        # Path: .git/objects/xx/yyyy...
        path = repo.repo_path("objects", sha[0:2], sha[2:])
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            with open(path, "wb") as f:
                # Git compresses objects with zlib
                f.write(zlib.compress(store))
                
    return sha

@functools.lru_cache(maxsize=2048)
def object_read(repo: Repository, sha: str) -> GitObject:
    """Read an object from the repository by its SHA-1 hash."""
    path = repo.repo_path("objects", sha[0:2], sha[2:])
    
    if not path.is_file():
        raise GitError(f"Object {sha} not found in repository")
        
    with open(path, "rb") as f:
        raw = zlib.decompress(f.read())
        
    # Find the null byte that separates header from content
    null_idx = raw.find(b"\0")
    if null_idx < 0:
        raise GitError(f"Corrupt object {sha}: no null byte found")
        
    header = raw[:null_idx]
    fmt_str, size_str = header.split(b" ")
    size = int(size_str)
    
    data = raw[null_idx + 1:]
    if len(data) != size:
        raise GitError(f"Corrupt object {sha}: size mismatch (expected {size}, got {len(data)})")
        
    if fmt_str == b"blob":
        return Blob(data)
    elif fmt_str == b"tree":
        return Tree(data)
    elif fmt_str == b"commit":
        return Commit(data)
    else:
        raise GitError(f"Unknown object type: {fmt_str.decode('ascii')}")
