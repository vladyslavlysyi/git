import sys
import time
from pathlib import Path
from pygit.core.repository import find_repository, Repository
from pygit.core.objects import object_hash, object_read, Blob, Tree, Commit
from pygit.core.exceptions import GitError
from pygit.core.tree_builder import write_tree_recursive

def cmd_cat_file(args):
    repo = find_repository()
    obj = object_read(repo, args.object)
    
    if args.p:
        if isinstance(obj, Blob):
            sys.stdout.buffer.write(obj.serialize())
        else:
            print(f"Pretty print for {type(obj).__name__} not implemented yet.")
    else:
        print("Use -p to print object content.")

def cmd_hash_object(args):
    repo = find_repository() if args.w else None
    path = Path(args.file)
    with open(path, "rb") as f:
        data = f.read()
    fmt = args.type.encode()
    sha = object_hash(data, fmt, repo)
    print(sha)

def cmd_init(args):
    repo = Repository.create(args.path)
    print(f"Initialized empty Git repository in {Path(args.path).resolve() / '.git'}")

def cmd_ls_tree(args):
    repo = find_repository()
    obj = object_read(repo, args.tree_ish)
    
    if not isinstance(obj, Tree):
        raise GitError(f"Object {args.tree_ish} is not a tree")
        
    for item in obj.items:
        type_str = "tree" if item.mode in (b"40000", b"040000") else "blob"
        mode_str = item.mode.decode().zfill(6)
        print(f"{mode_str} {type_str} {item.sha}\t{item.path.decode()}")

def cmd_write_tree(args):
    repo = find_repository()
    sha = write_tree_recursive(repo, repo.worktree)
    print(sha)

def cmd_commit_tree(args):
    repo = find_repository()
    commit = Commit()
    commit.tree = args.tree.encode()
    commit.parents = [p.encode() for p in args.parent]
    
    from pygit.commands.config import get_author_info
    author_info = get_author_info(repo)
    
    commit.author = author_info
    commit.committer = author_info
    commit.message = (args.message + "\n").encode()
    
    sha = object_hash(commit.serialize(), b"commit", repo)
    print(sha)

def cmd_update_ref(args):
    repo = find_repository()
    ref_path = repo.gitdir / args.ref
    ref_path.parent.mkdir(parents=True, exist_ok=True)
    with open(ref_path, "w") as f:
        f.write(args.newvalue + "\n")
