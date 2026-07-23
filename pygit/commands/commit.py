import sys
import time
from pathlib import Path
from pygit.core.repository import find_repository, Repository
from pygit.core.objects import object_hash, object_read, Commit, Blob, Tree
from pygit.core.index import Index
from pygit.core.exceptions import GitError
from pygit.core.tree_builder import write_tree_from_index
from pygit.core.ignore import GitIgnore

def cmd_add(args):
    repo = find_repository()
    index = Index(repo)
    gitignore = GitIgnore(repo)
    
    def add_path(p: Path):
        if gitignore.is_ignored(p, p.is_dir()):
            return
            
        if p.is_file():
            if ".git" in p.parts: return
            with open(p, "rb") as f:
                sha = object_hash(f.read(), b"blob", repo)
            rel_path = p.relative_to(repo.worktree).as_posix()
            index.add(rel_path, sha)
        elif p.is_dir():
            if p.name == ".git": return
            for child in p.iterdir():
                add_path(child)
                
    for arg_path in args.paths:
        path = Path(arg_path).resolve()
        add_path(path)
            
    index.write()


def cmd_rm(args):
    repo = find_repository()
    index = Index(repo)
    
    for arg_path in args.paths:
        path = Path(arg_path).resolve()
        
        try:
            rel_path = path.relative_to(repo.worktree).as_posix()
        except ValueError:
            raise GitError(f"Path '{arg_path}' is outside repository")
            
        # Видаляємо з індексу
        if rel_path in index.entries:
            del index.entries[rel_path]
            print(f"rm '{rel_path}'")
        else:
            print(f"fatal: pathspec '{rel_path}' did not match any files", file=sys.stderr)
            continue
            
        # Видаляємо з диска
        if path.exists():
            path.unlink()
            
    index.write()


def cmd_commit(args):
    repo = find_repository()
    index = Index(repo)
    
    if not index.entries:
        raise GitError("Nothing to commit (index is empty)")
        
    tree_sha = write_tree_from_index(repo, index)
    
    from pygit.core.refs import get_head_ref, update_branch, update_head
    branch, parent = get_head_ref(repo)
            
    commit = Commit()
    commit.tree = tree_sha.encode()
    
    if args.amend:
        if not parent:
            raise GitError("You have nothing to amend.")
        old_commit = object_read(repo, parent)
        commit.parents = old_commit.parents
        commit.author = old_commit.author
        commit.message = (args.message + "\n").encode()
    else:
        if parent:
            commit.parents = [parent.encode()]
        commit.message = (args.message + "\n").encode()
    
    from pygit.commands.config import get_author_info
    author_info = get_author_info(repo)
    
    if not args.amend:
        commit.author = author_info
    commit.committer = author_info
    
    commit_sha = object_hash(commit.serialize(), b"commit", repo)
    
    if branch:
        update_branch(repo, branch, commit_sha)
    else:
        update_head(repo, commit_sha, is_branch=False)
        
    print(f"[{commit_sha[:7]}] {args.message.split(chr(10))[0]}")


def cmd_status(args):
    repo = find_repository()
    index = Index(repo)
    gitignore = GitIgnore(repo)
    
    # 1. Compare HEAD tree to index (Changes to be committed)
    from pygit.core.refs import get_head_sha
    sha = get_head_sha(repo)
    head_tree = {}
    if sha:
            from pygit.core.objects import object_read, Commit, Tree, Blob
            commit = object_read(repo, sha)
            if isinstance(commit, Commit):
                tree = object_read(repo, commit.tree.decode())
                def load_tree(tree_obj, base_path):
                    for item in tree_obj.items:
                        p_str = item.path.decode()
                        full = f"{base_path}/{p_str}" if base_path else p_str
                        obj = object_read(repo, item.sha)
                        if isinstance(obj, Tree):
                            load_tree(obj, full)
                        elif isinstance(obj, Blob):
                            head_tree[full] = item.sha
                load_tree(tree, "")
                
    staged_new = []
    staged_mod = []
    staged_del = []
    
    for path_str, entry in index.entries.items():
        if path_str not in head_tree:
            staged_new.append(path_str)
        elif head_tree[path_str] != entry.sha:
            staged_mod.append(path_str)
            
    for path_str in head_tree:
        if path_str not in index.entries:
            staged_del.append(path_str)
            
    print("Changes to be committed:")
    if not (staged_new or staged_mod or staged_del):
        print("  (none)")
    else:
        for p in staged_new: print(f"  new file:   {p}")
        for p in staged_mod: print(f"  modified:   {p}")
        for p in staged_del: print(f"  deleted:    {p}")
        
    # 2. Compare index to working directory (Changes not staged)
    from pygit.core.objects import object_hash
    unstaged_mod = []
    unstaged_del = []
    
    for path_str, entry in index.entries.items():
        work_path = repo.worktree / path_str
        if not work_path.exists():
            unstaged_del.append(path_str)
        else:
            with open(work_path, "rb") as f:
                work_sha = object_hash(f.read(), b"blob", None)
            if work_sha != entry.sha:
                unstaged_mod.append(path_str)
                
    if unstaged_mod or unstaged_del:
        print("\nChanges not staged for commit:")
        for p in unstaged_mod: print(f"  modified:   {p}")
        for p in unstaged_del: print(f"  deleted:    {p}")
        
    print("\nUntracked files:")
    for path in repo.worktree.rglob("*"):
        if ".git" in path.parts: continue
        if not path.is_file(): continue
        
        is_ignored = False
        for parent in path.parents:
            if parent == repo.worktree: break
            if gitignore.is_ignored(parent, True):
                is_ignored = True
                break
                
        if is_ignored or gitignore.is_ignored(path, False):
            continue
            
        rel_path = path.relative_to(repo.worktree).as_posix()
        if rel_path not in index.entries:
            print(f"  {rel_path}")


def cmd_mv(args):
    repo = find_repository()
    index = Index(repo)
    
    src = Path(args.source).resolve()
    dst = Path(args.destination).resolve()
    
    if not src.exists():
        raise GitError(f"bad source, source={args.source}, destination={args.destination}")
        
    try:
        rel_src = src.relative_to(repo.worktree).as_posix()
        rel_dst = dst.relative_to(repo.worktree).as_posix()
    except ValueError:
        raise GitError("Paths must be inside repository")
        
    if rel_src not in index.entries:
        raise GitError(f"not under version control, source={args.source}, destination={args.destination}")
        
    src.rename(dst)
    
    entry = index.entries[rel_src]
    del index.entries[rel_src]
    
    index.add(rel_dst, entry.sha, entry.mode)
    index.write()
    print(f"Renamed {rel_src} -> {rel_dst}")


