from pathlib import Path
from typing import Optional

from pygit.core.repository import Repository
from pygit.core.index import Index
from pygit.core.objects import object_hash, Tree, TreeLeaf

def write_tree_recursive(repo: Repository, directory: Path) -> str:
    """Recursively hash and create Tree objects from a directory."""
    entries = []
    # Sort paths by name (Git requirement)
    for path in sorted(directory.iterdir(), key=lambda p: p.name):
        if path.name == ".git":
            continue
            
        if path.is_file():
            # Hash Blob
            with open(path, "rb") as f:
                sha = object_hash(f.read(), b"blob", repo)
            mode = b"100644"  # Default file mode
            entries.append(TreeLeaf(mode, path.name.encode(), sha))
        elif path.is_dir():
            # Recursively hash subdirectory
            sha = write_tree_recursive(repo, path)
            mode = b"40000"  # Directory mode
            entries.append(TreeLeaf(mode, path.name.encode(), sha))
            
    tree = Tree()
    tree.items = entries
    tree_data = tree.serialize()
    return object_hash(tree_data, b"tree", repo)

def write_tree_from_index(repo: Repository, index: Index) -> str:
    """Builds a tree object from the current index."""
    root = {}
    for path_str, entry in index.entries.items():
        parts = Path(path_str).parts
        current = root
        for part in parts[:-1]:
            if part not in current:
                current[part] = {}
            current = current[part]
        current[parts[-1]] = entry
        
    def write_dict_as_tree(d) -> str:
        tree_items = []
        for name, content in sorted(d.items()):
            if isinstance(content, dict):
                sha = write_dict_as_tree(content)
                tree_items.append(TreeLeaf(b"40000", name.encode(), sha))
            else:
                tree_items.append(TreeLeaf(content.mode.encode(), name.encode(), content.sha))
                
        tree = Tree()
        tree.items = tree_items
        return object_hash(tree.serialize(), b"tree", repo)
        
    return write_dict_as_tree(root)
