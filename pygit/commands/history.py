import argparse
import sys
import time
import difflib
from pathlib import Path
from pygit.core.repository import find_repository
from pygit.core.objects import object_hash, object_read, Commit, Tree, Blob
from pygit.core.index import Index
from pygit.core.exceptions import GitError
from pygit.core.tree_builder import write_tree_from_index
from pygit.commands.branching import cmd_reset
from pygit.core.refs import resolve_ref_or_sha, get_head_sha
from pygit.commands.merge import get_tree_paths

def cmd_log(args):
    repo = find_repository()
    
    curr_sha = get_head_sha(repo)
            
    if not curr_sha:
        return
        
    if not args.graph:
        count = 0
        while curr_sha:
            if args.n and count >= args.n:
                break
                
            commit = object_read(repo, curr_sha)
            msg = commit.message.decode().strip()
            
            if args.oneline:
                print(f"{curr_sha[:7]} {msg.split(chr(10))[0]}")
            else:
                print(f"commit {curr_sha}")
                print(f"Author: {commit.author.decode()}")
                print(f"\n    {msg}\n")
                
            if commit.parents:
                curr_sha = commit.parents[0].decode()
            else:
                curr_sha = None
            count += 1
    else:
        count = 0
        queue = [(curr_sha, 0)]
        visited = set()
        
        while queue:
            if args.n and count >= args.n:
                break
                
            curr_sha, col = queue.pop(0)
            if curr_sha in visited: continue
            visited.add(curr_sha)
            
            commit = object_read(repo, curr_sha)
            msg = commit.message.decode().strip().split(chr(10))[0]
            
            prefix = "| " * col + "* "
            if args.oneline:
                print(f"{prefix}{curr_sha[:7]} {msg}")
            else:
                print(f"{prefix}commit {curr_sha}")
                print(f"{'| ' * col}  Author: {commit.author.decode()}")
                print(f"{'| ' * col}  {msg}")
                
            parents = commit.parents
            if len(parents) > 1:
                print("| " * col + "|\\")
                
            for i, p in enumerate(parents):
                p_sha = p.decode()
                if p_sha not in visited:
                    queue.append((p_sha, col + i))
                    
            count += 1


def cmd_diff(args):
    repo = find_repository()
    index = Index(repo)
    
    if args.staged or args.cached:
        # Порівнюємо HEAD tree з index
        sha = get_head_sha(repo)
        head_tree = {}
        if sha:
            commit = object_read(repo, sha)
            if isinstance(commit, Commit):
                tree = object_read(repo, commit.tree.decode())
                def load_tree(tree_obj: Tree, base_path: str):
                    for item in tree_obj.items:
                        path_str = item.path.decode()
                        full_path = f"{base_path}/{path_str}" if base_path else path_str
                        obj = object_read(repo, item.sha)
                        if isinstance(obj, Tree):
                            load_tree(obj, full_path)
                        elif isinstance(obj, Blob):
                            head_tree[full_path] = item.sha
                load_tree(tree, "")
                    
        for path_str, entry in index.entries.items():
            head_sha = head_tree.get(path_str)
            if head_sha != entry.sha:
                index_blob = object_read(repo, entry.sha)
                b_lines = index_blob.blobdata.decode(errors="replace").splitlines(keepends=True)
                
                if head_sha:
                    head_blob = object_read(repo, head_sha)
                    a_lines = head_blob.blobdata.decode(errors="replace").splitlines(keepends=True)
                else:
                    a_lines = []
                    
                print(f"diff --git a/{path_str} b/{path_str}")
                sys.stdout.writelines(difflib.unified_diff(
                    a_lines, b_lines, 
                    fromfile=f"a/{path_str}", tofile=f"b/{path_str}"
                ))
    else:
        # Порівнюємо робочу директорію з index
        for path_str, entry in index.entries.items():
            work_path = repo.worktree / path_str
            if not work_path.exists():
                print(f"deleted: {path_str}")
                continue
                
            with open(work_path, "rb") as f:
                work_data = f.read()
                
            work_sha = object_hash(work_data, b"blob", None)
            
            if work_sha != entry.sha:
                blob = object_read(repo, entry.sha)
                a_lines = blob.blobdata.decode(errors="replace").splitlines(keepends=True)
                b_lines = work_data.decode(errors="replace").splitlines(keepends=True)
                
                print(f"diff --git a/{path_str} b/{path_str}")
                sys.stdout.writelines(difflib.unified_diff(
                    a_lines, b_lines, 
                    fromfile=f"a/{path_str}", tofile=f"b/{path_str}"
                ))


def cmd_stash(args):
    repo = find_repository()
    stash_file = repo.gitdir / "refs" / "stash"
    stash_file.parent.mkdir(parents=True, exist_ok=True)
    
    if args.action == "push":
        # Зберігаємо всі файли з робочої папки у новий тимчасовий індекс
        from pygit.core.ignore import GitIgnore
        gitignore = GitIgnore(repo)
        temp_index = Index(repo)
        temp_index.entries.clear()
        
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
            
            with open(path, "rb") as f:
                sha = object_hash(f.read(), b"blob", repo)
            temp_index.add(rel_path, sha)
            
        tree_sha = write_tree_from_index(repo, temp_index)
        
        # Створюємо коміт (без прив'язки до гілки)
        parent = get_head_sha(repo)
            
        commit = Commit()
        commit.tree = tree_sha.encode()
        if parent: commit.parents = [parent.encode()]
            
        msg = args.message if args.message else "WIP on stash"
        from pygit.commands.config import get_author_info
        author_info = get_author_info(repo)
        commit.author = author_info
        commit.committer = author_info
        commit.message = (msg + "\n").encode()
        
        commit_sha = object_hash(commit.serialize(), b"commit", repo)
        
        # Дописуємо у файл stash
        with open(stash_file, "a") as f:
            f.write(f"{commit_sha} {msg}\n")
            
        print("Saved working directory and index state")
        
        # Робимо hard reset, щоб відкотити робочу директорію
        if parent:
            mock_args = argparse.Namespace(soft=False, mixed=False, hard=True, commit=parent)
            cmd_reset(mock_args)
            
    elif args.action == "list":
        if not stash_file.exists():
            print("No stashes found.")
            return
        with open(stash_file, "r") as f:
            lines = f.readlines()
        for i, line in enumerate(reversed(lines)):
            print(f"stash@{{{i}}}: {line.strip()}")
            
    elif args.action == "pop":
        if not stash_file.exists():
            print("No stash entries found.")
            return
        with open(stash_file, "r") as f:
            lines = f.readlines()
        if not lines:
            print("No stash entries found.")
            return
            
        last_stash = lines[-1].strip()
        stash_sha = last_stash.split(" ", 1)[0]
        
        # Відновлюємо файли з коміту
        commit = object_read(repo, stash_sha)
        tree = object_read(repo, commit.tree.decode())
        
        index = Index(repo)
        
        def checkout_tree_to_worktree(tree_obj: Tree, base_path: Path):
            for item in tree_obj.items:
                path = base_path / item.path.decode()
                obj = object_read(repo, item.sha)
                if isinstance(obj, Tree):
                    path.mkdir(exist_ok=True)
                    checkout_tree_to_worktree(obj, path)
                elif isinstance(obj, Blob):
                    path.parent.mkdir(parents=True, exist_ok=True)
                    with open(path, "wb") as f:
                        f.write(obj.blobdata)
                    rel_path = path.relative_to(repo.worktree).as_posix()
                    index.add(rel_path, item.sha, item.mode.decode())
                    
        checkout_tree_to_worktree(tree, repo.worktree)
        index.write()
        
        # Видаляємо застосований запис
        with open(stash_file, "w") as f:
            f.writelines(lines[:-1])
            
        print(f"Dropped refs/stash@{{0}} ({stash_sha})")


def cmd_blame(args):
    repo = find_repository()
    
    file_path = args.file
    try:
        rel_path = Path(file_path).resolve().relative_to(repo.worktree).as_posix()
    except ValueError:
        raise GitError(f"Path '{file_path}' is outside repository")
    
    curr_sha = get_head_sha(repo)
    if not curr_sha:
        raise GitError("No commits yet")
        
    curr_commit = object_read(repo, curr_sha)
    tree_paths = get_tree_paths(repo, curr_commit.tree.decode())
    blob_sha = tree_paths.get(rel_path)
    
    if not blob_sha:
        print(f"fatal: no such path '{rel_path}' in HEAD")
        return
        
    blob = object_read(repo, blob_sha)
    lines = blob.blobdata.decode(errors="replace").splitlines()
    
    blame_res = [None] * len(lines)
    unblamed = len(lines)
    
    # Map from line index in current blob -> original line index
    tracked_lines = {i: [i] for i in range(len(lines))}
    
    curr = curr_sha
    c_lines = lines
    
    while curr and unblamed > 0:
        commit = object_read(repo, curr)
        author = commit.author.decode().split(" <")[0]
        
        parent_sha = commit.parents[0].decode() if commit.parents else None
        parent_blob_sha = None
        if parent_sha:
            parent_commit = object_read(repo, parent_sha)
            ptree = get_tree_paths(repo, parent_commit.tree.decode())
            parent_blob_sha = ptree.get(rel_path)
            
        if blob_sha != parent_blob_sha:
            p_lines = []
            if parent_blob_sha:
                p_blob = object_read(repo, parent_blob_sha)
                p_lines = p_blob.blobdata.decode(errors="replace").splitlines()
                
            sm = difflib.SequenceMatcher(None, p_lines, c_lines)
            new_tracked = {}
            
            for tag, i1, i2, j1, j2 in sm.get_opcodes():
                if tag == 'equal':
                    # These lines existed in parent. Map j (in c_lines) to i (in p_lines)
                    for j in range(j1, j2):
                        i = i1 + (j - j1)
                        if j in tracked_lines:
                            new_tracked[i] = tracked_lines[j]
                else:
                    # These lines in c_lines don't match p_lines, so they were modified/inserted in curr
                    for j in range(j1, j2):
                        if j in tracked_lines:
                            for orig_idx in tracked_lines[j]:
                                if blame_res[orig_idx] is None:
                                    blame_res[orig_idx] = (curr[:7], author)
                                    unblamed -= 1
                            
            c_lines = p_lines
            tracked_lines = new_tracked
            blob_sha = parent_blob_sha
            
        curr = parent_sha
        
    for i in range(len(lines)):
        if blame_res[i] is None:
            # If still unblamed, it means they were present in the root commit we reached
            # But the root commit loop above should have assigned them when parent_blob_sha=None.
            # Just in case:
            blame_res[i] = ("0000000", "Unknown")
            
    for i, line in enumerate(lines):
        sha, author = blame_res[i]
        print(f"{sha} ({author[:10]:10} {i+1:3}) {line}")


def cmd_bisect(args):
    repo = find_repository()
    bisect_dir = repo.gitdir / "refs" / "bisect"
    
    if args.subcommand == "start":
        import shutil
        if bisect_dir.exists():
            shutil.rmtree(bisect_dir)
        bisect_dir.mkdir(parents=True, exist_ok=True)
        
        head_path = repo.gitdir / "HEAD"
        head_ref = head_path.read_text().strip()
        (repo.gitdir / "BISECT_START").write_text(head_ref + "\n")
        print("Bisect started.")
        
    elif args.subcommand == "reset":
        if not (repo.gitdir / "BISECT_START").exists():
            raise GitError("No bisect in progress.")
        orig_head = (repo.gitdir / "BISECT_START").read_text().strip()
        
        if orig_head.startswith("ref: "):
            branch = orig_head[5:].split("/")[-1]
            mock_args = argparse.Namespace(b=False, branch=branch)
            from pygit.commands.branching import cmd_checkout
            cmd_checkout(mock_args)
        else:
            mock_args = argparse.Namespace(soft=False, mixed=False, hard=True, commit=orig_head)
            cmd_reset(mock_args)
            
        import shutil
        shutil.rmtree(bisect_dir)
        (repo.gitdir / "BISECT_START").unlink()
        print("Bisect reset.")
        
    elif args.subcommand in ["good", "bad"]:
        if not (repo.gitdir / "BISECT_START").exists():
            raise GitError("You need to start by 'pygit bisect start'")
            
        commit_sha = resolve_ref_or_sha(repo, args.commit) if args.commit else get_head_sha(repo)
        if not commit_sha:
            return
                
        (bisect_dir / f"{args.subcommand}-{commit_sha}").write_text(commit_sha)
        
        good_shas = [f.read_text().strip() for f in bisect_dir.glob("good-*")]
        bad_shas = [f.read_text().strip() for f in bisect_dir.glob("bad-*")]
        
        if not good_shas or not bad_shas:
            print("Waiting for both good and bad commits...")
            return
            
        bad = bad_shas[0]
        visited = set()
        queue = [bad]
        commits_to_check = []
        
        while queue:
            curr = queue.pop(0)
            if curr in visited: continue
            visited.add(curr)
            
            if curr in good_shas: continue
            commits_to_check.append(curr)
            
            c = object_read(repo, curr)
            if isinstance(c, Commit):
                for p in c.parents:
                    queue.append(p.decode())
                    
        if len(commits_to_check) <= 1:
            print(f"{bad} is the first bad commit")
            return
            
        mid = len(commits_to_check) // 2
        next_test = commits_to_check[mid]
        
        steps = len(commits_to_check).bit_length() - 1
        print(f"Bisecting: {len(commits_to_check)-1} revisions left to test after this (roughly {steps} steps)")
        print(f"Testing commit {next_test[:7]}")
        
        mock_args = argparse.Namespace(soft=False, mixed=False, hard=True, commit=next_test)
        cmd_reset(mock_args)


