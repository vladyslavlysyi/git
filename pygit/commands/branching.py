import argparse
import shutil
import os
from pathlib import Path
from pygit.core.repository import find_repository, Repository
from pygit.core.objects import object_read, Commit, Tree, Blob
from pygit.core.index import Index
from pygit.core.exceptions import GitError
from pygit.core.refs import resolve_ref_or_sha

def cmd_branch(args):
    repo = find_repository()
    
    head_path = repo.gitdir / "HEAD"
    current_branch = None
    if head_path.exists():
        with open(head_path, "r") as f:
            ref = f.read().strip()
            if ref.startswith("ref: refs/heads/"):
                current_branch = ref[16:]
                
    heads_dir = repo.gitdir / "refs" / "heads"
    
    if args.d or getattr(args, "D", False):
        if not args.name:
            raise GitError("Branch name required for deletion")
        if args.name == current_branch:
            raise GitError(f"Cannot delete branch '{args.name}' because it's currently checked out")
        branch_path = heads_dir / args.name
        if not branch_path.exists():
            raise GitError(f"Branch '{args.name}' not found.")
            
        if not getattr(args, "D", False):
            from pygit.commands.merge import find_lca
            from pygit.core.refs import get_head_sha
            head_sha = get_head_sha(repo)
            
            if not head_sha:
                raise GitError("Cannot determine HEAD commit. Use -D to force delete.")
                
            branch_sha = branch_path.read_text().strip()
            lca = find_lca(repo, head_sha, branch_sha)
            if lca != branch_sha:
                raise GitError(f"The branch '{args.name}' is not fully merged.\nUse -D to force delete.")
                    
        branch_path.unlink()
        print(f"Deleted branch {args.name}")
        return
    
    if args.name:
        if not current_branch:
            raise GitError("Cannot create branch: HEAD is detached or missing")
        current_sha = (heads_dir / current_branch).read_text().strip()
        new_branch_path = heads_dir / args.name
        if new_branch_path.exists():
            raise GitError(f"A branch named '{args.name}' already exists.")
        new_branch_path.write_text(current_sha + "\n")
        print(f"Created branch {args.name}")
    else:
        if heads_dir.exists():
            for branch_file in heads_dir.iterdir():
                prefix = "* " if branch_file.name == current_branch else "  "
                print(f"{prefix}{branch_file.name}")


def cmd_checkout(args):
    repo = find_repository()
    
    heads_dir = repo.gitdir / "refs" / "heads"
    
    if args.b:
        # Create branch first
        head_path = repo.gitdir / "HEAD"
        current_branch = None
        if head_path.exists():
            with open(head_path, "r") as f:
                ref = f.read().strip()
                if ref.startswith("ref: refs/heads/"):
                    current_branch = ref[16:]
        
        if not current_branch:
            raise GitError("Cannot create branch: HEAD is detached or missing")
            
        current_sha = (heads_dir / current_branch).read_text().strip()
        new_branch_path = heads_dir / args.branch
        if new_branch_path.exists():
            raise GitError(f"A branch named '{args.branch}' already exists.")
        new_branch_path.write_text(current_sha + "\n")
        print(f"Created branch '{args.branch}'")
    
    branch_path = heads_dir / args.branch
    if not branch_path.exists():
        raise GitError(f"Branch '{args.branch}' not found")
        
    commit_sha = branch_path.read_text().strip()
    commit = object_read(repo, commit_sha)
    if not isinstance(commit, Commit):
        raise GitError(f"Object {commit_sha} is not a commit")
    
    tree = object_read(repo, commit.tree.decode())
    if not isinstance(tree, Tree):
        raise GitError(f"Object {commit.tree.decode()} is not a tree")
    
    index = Index(repo)
    
    # Перевірка на незбережені зміни
    from pygit.core.objects import object_hash
    from pygit.commands.merge import get_tree_paths
    from pygit.core.refs import get_head_sha
    
    curr_head_sha = get_head_sha(repo)
    head_tree_paths = {}
    if curr_head_sha:
        head_commit = object_read(repo, curr_head_sha)
        head_tree_paths = get_tree_paths(repo, head_commit.tree.decode())
        
    for path_str, entry in index.entries.items():
        work_path = repo.worktree / path_str
        if not work_path.exists():
            raise GitError(f"Your local changes to the following files would be overwritten by checkout:\n\t{path_str}")
        with open(work_path, "rb") as f:
            work_sha = object_hash(f.read(), b"blob", None)
        if work_sha != entry.sha:
            raise GitError(f"Your local changes to the following files would be overwritten by checkout:\n\t{path_str}")
        if head_tree_paths.get(path_str) != entry.sha:
            raise GitError(f"Your staged changes to the following files would be overwritten by checkout:\n\t{path_str}")
            
    for path_str in head_tree_paths:
        if path_str not in index.entries:
            raise GitError(f"Your staged deletions to the following files would be overwritten by checkout:\n\t{path_str}")

    # Remove currently tracked files from the worktree to clean it up
    for path_str in index.entries:
        p = repo.worktree / path_str
        if p.exists():
            p.unlink()
            
    index.entries.clear()
    
    # Рекурсивна функція для відновлення файлів з дерева
    def checkout_tree(tree_obj: Tree, base_path: Path):
        for item in tree_obj.items:
            path = base_path / item.path.decode()
            obj = object_read(repo, item.sha)
            if isinstance(obj, Tree):
                path.mkdir(exist_ok=True)
                checkout_tree(obj, path)
            elif isinstance(obj, Blob):
                path.parent.mkdir(parents=True, exist_ok=True)
                with open(path, "wb") as f:
                    f.write(obj.blobdata)
                rel_path = path.relative_to(repo.worktree).as_posix()
                index.add(rel_path, item.sha, item.mode.decode())
                    
    # Розпаковуємо файли
    checkout_tree(tree, repo.worktree)
    index.write()
    
    # Перемикаємо HEAD
    with open(repo.gitdir / "HEAD", "w") as f:
        f.write(f"ref: refs/heads/{args.branch}\n")
        
    print(f"Switched to branch '{args.branch}'")


def cmd_switch(args):
    mock_args = argparse.Namespace(b=getattr(args, 'create', False), branch=args.branch)
    cmd_checkout(mock_args)


def cmd_reset(args):
    repo = find_repository()
    
    commit_sha = resolve_ref_or_sha(repo, args.commit)
    if not commit_sha:
        raise GitError(f"commit '{args.commit}' not found")
        
    head_path = repo.gitdir / "HEAD"
    head_ref = head_path.read_text().strip()
    
    if head_ref.startswith("ref: "):
        branch_path = repo.gitdir / head_ref[5:]
        branch_path.parent.mkdir(parents=True, exist_ok=True)
        branch_path.write_text(commit_sha + "\n")
    else:
        head_path.write_text(commit_sha + "\n")
        
    if args.soft:
        return
        
    index = Index(repo)
    if args.mixed or args.hard:
        index.entries.clear()
        commit = object_read(repo, commit_sha)
        tree = object_read(repo, commit.tree.decode())
        
        def reset_tree(tree_obj, base_path):
            for item in tree_obj.items:
                path = base_path / item.path.decode()
                if item.mode == b"40000":
                    sub_tree = object_read(repo, item.sha)
                    reset_tree(sub_tree, path)
                else:
                    rel_path = path.relative_to(repo.worktree).as_posix()
                    index.add(rel_path, item.sha, item.mode.decode())
                    
        reset_tree(tree, repo.worktree)
        index.write()
        
    if args.hard:
        for path in repo.worktree.iterdir():
            if path.name == ".git": continue
            if path.is_file(): path.unlink()
            elif path.is_dir(): shutil.rmtree(path)
            
        commit = object_read(repo, commit_sha)
        tree = object_read(repo, commit.tree.decode())
        
        def checkout_tree(tree_obj, base_path):
            for item in tree_obj.items:
                path = base_path / item.path.decode()
                obj = object_read(repo, item.sha)
                if isinstance(obj, Tree):
                    path.mkdir(exist_ok=True)
                    checkout_tree(obj, path)
                elif isinstance(obj, Blob):
                    path.parent.mkdir(parents=True, exist_ok=True)
                    with open(path, "wb") as f:
                        f.write(obj.blobdata)
                        
        checkout_tree(tree, repo.worktree)


