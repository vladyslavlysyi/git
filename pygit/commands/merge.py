import argparse
import time
from pathlib import Path
from pygit.core.repository import find_repository
from pygit.core.objects import object_hash, object_read, Commit, Tree, Blob
from pygit.core.index import Index
from pygit.core.exceptions import GitError
from pygit.core.tree_builder import write_tree_from_index
from pygit.core.refs import resolve_ref_or_sha
from pygit.commands.branching import cmd_reset

def find_lca(repo, sha1, sha2):
    visited1 = {sha1}
    queue1 = [sha1]
    visited2 = {sha2}
    queue2 = [sha2]
    
    while queue1 or queue2:
        if queue1:
            curr = queue1.pop(0)
            if curr in visited2: return curr
            commit = object_read(repo, curr)
            if isinstance(commit, Commit):
                for p in commit.parents:
                    psha = p.decode()
                    if psha not in visited1:
                        visited1.add(psha)
                        queue1.append(psha)
                        
        if queue2:
            curr = queue2.pop(0)
            if curr in visited1: return curr
            commit = object_read(repo, curr)
            if isinstance(commit, Commit):
                for p in commit.parents:
                    psha = p.decode()
                    if psha not in visited2:
                        visited2.add(psha)
                        queue2.append(psha)
    return None


def get_tree_paths(repo, tree_sha):
    paths = {}
    tree = object_read(repo, tree_sha)
    def load(t, prefix):
        for item in t.items:
            path_str = item.path.decode()
            full_path = f"{prefix}/{path_str}" if prefix else path_str
            obj = object_read(repo, item.sha)
            if isinstance(obj, Tree):
                load(obj, full_path)
            elif isinstance(obj, Blob):
                paths[full_path] = item.sha
    load(tree, "")
    return paths


def do_3way_merge(repo, head_sha, target_sha, lca_sha, index, target_name):
    head_commit = object_read(repo, head_sha)
    target_commit = object_read(repo, target_sha)
    lca_commit = object_read(repo, lca_sha)
    
    head_paths = get_tree_paths(repo, head_commit.tree.decode())
    target_paths = get_tree_paths(repo, target_commit.tree.decode())
    lca_paths = get_tree_paths(repo, lca_commit.tree.decode())
    
    all_paths = set(head_paths.keys()) | set(target_paths.keys()) | set(lca_paths.keys())
    has_conflicts = False
    
    for path in all_paths:
        h_sha = head_paths.get(path)
        t_sha = target_paths.get(path)
        l_sha = lca_paths.get(path)
        
        if h_sha == t_sha:
            if h_sha: index.add(path, h_sha)
            continue
            
        if h_sha == l_sha and t_sha != l_sha:
            if t_sha:
                index.add(path, t_sha)
                blob = object_read(repo, t_sha)
                full_path = repo.worktree / path
                full_path.parent.mkdir(parents=True, exist_ok=True)
                full_path.write_bytes(blob.blobdata)
            else:
                full_path = repo.worktree / path
                if full_path.exists(): full_path.unlink()
            continue
            
        if t_sha == l_sha and h_sha != l_sha:
            if h_sha: index.add(path, h_sha)
            continue
            
        has_conflicts = True
        print(f"CONFLICT (content): Merge conflict in {path}")
        
        h_blob = object_read(repo, h_sha) if h_sha else None
        t_blob = object_read(repo, t_sha) if t_sha else None
        
        h_text = h_blob.blobdata.decode(errors="replace") if h_blob else ""
        t_text = t_blob.blobdata.decode(errors="replace") if t_blob else ""
        
        conflict_content = f"<<<<<<< HEAD\n{h_text}=======\n{t_text}>>>>>>> {target_name}\n"
        
        full_path = repo.worktree / path
        full_path.parent.mkdir(parents=True, exist_ok=True)
        full_path.write_text(conflict_content)
        
    return has_conflicts


def cmd_merge(args):
    repo = find_repository()
    
    from pygit.core.refs import get_head_ref, update_branch, update_head
    branch, head_sha = get_head_ref(repo)
        
    target_sha = resolve_ref_or_sha(repo, args.branch)
    if not target_sha:
        raise GitError(f"Branch '{args.branch}' not found")
    
    if head_sha == target_sha:
        print("Already up to date.")
        return
        
    lca_sha = find_lca(repo, head_sha, target_sha)
    if not lca_sha:
        raise GitError("Refusing to merge unrelated histories")
        
    if lca_sha == head_sha:
        print("Fast-forward")
        mock_args = argparse.Namespace(soft=False, mixed=False, hard=True, commit=target_sha)
        cmd_reset(mock_args)
        if branch:
            update_branch(repo, branch, target_sha)
        return
        
    if lca_sha == target_sha:
        print("Already up to date.")
        return
        
    index = Index(repo)
    has_conflicts = do_3way_merge(repo, head_sha, target_sha, lca_sha, index, args.branch)
    index.write()
    
    if has_conflicts:
        print("Automatic merge failed; fix conflicts and then commit the result.")
    else:
        tree_sha = write_tree_from_index(repo, index)
        
        commit = Commit()
        commit.tree = tree_sha.encode()
        commit.parents = [head_sha.encode(), target_sha.encode()]
        
        msg = f"Merge branch '{args.branch}'"
        from pygit.commands.config import get_author_info
        author_info = get_author_info(repo)
        commit.author = author_info
        commit.committer = author_info
        commit.message = (msg + "\n").encode()
        
        commit_sha = object_hash(commit.serialize(), b"commit", repo)
        
        if branch:
            update_branch(repo, branch, commit_sha)
        else:
            update_head(repo, commit_sha, is_branch=False)
            
        print(f"Merge successful: {commit_sha[:7]}")


def cmd_cherry_pick(args):
    repo = find_repository()
    
    target_sha = resolve_ref_or_sha(repo, args.commit)
    if not target_sha:
        raise GitError(f"Commit '{args.commit}' not found")
        
    target_commit = object_read(repo, target_sha)
    if not isinstance(target_commit, Commit):
        raise GitError(f"Object {target_sha} is not a commit")
        
    if not target_commit.parents:
        raise GitError(f"Cannot cherry-pick root commit {target_sha}")
        
    lca_sha = target_commit.parents[0].decode()
    
    from pygit.core.refs import get_head_ref, update_branch, update_head
    branch, head_sha = get_head_ref(repo)
        
    index = Index(repo)
    has_conflicts = do_3way_merge(repo, head_sha, target_sha, lca_sha, index, target_sha[:7])
    index.write()
    
    if has_conflicts:
        print(f"Automatic cherry-pick failed for {target_sha[:7]}; fix conflicts and commit.")
    else:
        tree_sha = write_tree_from_index(repo, index)
        commit = Commit()
        commit.tree = tree_sha.encode()
        commit.parents = [head_sha.encode()]
        commit.author = target_commit.author
        commit.committer = target_commit.committer
        commit.message = target_commit.message
        
        commit_sha = object_hash(commit.serialize(), b"commit", repo)
        
        if branch:
            update_branch(repo, branch, commit_sha)
        else:
            update_head(repo, commit_sha, is_branch=False)
            
        print(f"[{commit_sha[:7]}] {commit.message.decode().strip().split(chr(10))[0]}")


def cmd_rebase(args):
    repo = find_repository()
    
    target_sha = resolve_ref_or_sha(repo, args.branch)
    if not target_sha:
        raise GitError(f"Branch '{args.branch}' not found")
    
    from pygit.core.refs import get_head_ref, update_branch
    branch, head_sha = get_head_ref(repo)
    if not branch:
        raise GitError("Cannot rebase detached HEAD")
    
    lca_sha = find_lca(repo, head_sha, target_sha)
    if not lca_sha:
        raise GitError("Refusing to rebase unrelated histories")
        
    if lca_sha == head_sha:
        print("Fast-forwarding...")
        mock_args = argparse.Namespace(soft=False, mixed=False, hard=True, commit=target_sha)
        cmd_reset(mock_args)
        update_branch(repo, branch, target_sha)
        return
        
    # Збираємо коміти від LCA до HEAD
    commits_to_pick = []
    curr = head_sha
    while curr and curr != lca_sha:
        c = object_read(repo, curr)
        if len(c.parents) <= 1:
            commits_to_pick.append(curr)
        if not c.parents:
            break
        curr = c.parents[0].decode()
        
    commits_to_pick.reverse()
    
    print(f"Rebasing {len(commits_to_pick)} commits onto {target_sha[:7]}...")
    
    # Reset HEAD to target branch
    mock_args = argparse.Namespace(soft=False, mixed=False, hard=True, commit=target_sha)
    cmd_reset(mock_args)
    update_branch(repo, branch, target_sha)
    
    for c_sha in commits_to_pick:
        print(f"Applying: {c_sha[:7]}")
        mock_args = argparse.Namespace(commit=c_sha)
        cmd_cherry_pick(mock_args)
        
    print("Rebase complete.")


def cmd_revert(args):
    repo = find_repository()
    
    target_sha = resolve_ref_or_sha(repo, args.commit)
    if not target_sha:
        raise GitError(f"Commit '{args.commit}' not found")
        
    target_commit = object_read(repo, target_sha)
    if not isinstance(target_commit, Commit):
        raise GitError(f"Object {target_sha} is not a commit")
        
    if not target_commit.parents:
        raise GitError(f"Cannot revert root commit {target_sha}")
        
    parent_sha = target_commit.parents[0].decode()
    
    from pygit.core.refs import get_head_ref, update_branch, update_head
    branch, head_sha = get_head_ref(repo)
        
    index = Index(repo)
    has_conflicts = do_3way_merge(repo, head_sha, parent_sha, target_sha, index, f"revert-{target_sha[:7]}")
    index.write()
    
    if has_conflicts:
        print(f"Automatic revert failed for {target_sha[:7]}; fix conflicts and commit.")
    else:
        tree_sha = write_tree_from_index(repo, index)
        commit = Commit()
        commit.tree = tree_sha.encode()
        commit.parents = [head_sha.encode()]
        
        from pygit.commands.config import get_author_info
        author_info = get_author_info(repo)
        commit.author = author_info
        commit.committer = author_info
        
        orig_msg = target_commit.message.decode().strip()
        msg = f"Revert \"{orig_msg.split(chr(10))[0]}\"\n\nThis reverts commit {target_sha}.\n"
        commit.message = msg.encode()
        
        commit_sha = object_hash(commit.serialize(), b"commit", repo)
        
        if branch:
            update_branch(repo, branch, commit_sha)
        else:
            update_head(repo, commit_sha, is_branch=False)
            
        print(f"[{commit_sha[:7]}] {msg.split(chr(10))[0]}")


