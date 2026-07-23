from pathlib import Path
from typing import Optional, Tuple
from pygit.core.repository import Repository
from pygit.core.exceptions import GitError

def get_head_ref(repo: Repository) -> Tuple[Optional[str], Optional[str]]:
    """Returns (branch_name, commit_sha) for HEAD."""
    head_path = repo.gitdir / "HEAD"
    if not head_path.exists():
        return None, None
        
    head_ref = head_path.read_text().strip()
    if head_ref.startswith("ref: "):
        # e.g., ref: refs/heads/master
        ref_rel_path = head_ref[5:]
        branch_name = ref_rel_path.split("/")[-1]
        ref_path = repo.gitdir / ref_rel_path
        if ref_path.exists():
            return branch_name, ref_path.read_text().strip()
        return branch_name, None
    else:
        # detached HEAD
        return None, head_ref

def get_head_sha(repo: Repository) -> Optional[str]:
    """Get the commit SHA that HEAD points to (either directly or via branch)."""
    _, sha = get_head_ref(repo)
    return sha

def update_head(repo: Repository, ref_or_sha: str, is_branch: bool = False):
    """Update HEAD to point to a branch or a detached SHA."""
    head_path = repo.gitdir / "HEAD"
    if is_branch:
        head_path.write_text(f"ref: refs/heads/{ref_or_sha}\n")
    else:
        head_path.write_text(f"{ref_or_sha}\n")

def get_branch_sha(repo: Repository, branch: str) -> Optional[str]:
    """Get the commit SHA a branch points to."""
    branch_path = repo.gitdir / "refs" / "heads" / branch
    if branch_path.exists():
        return branch_path.read_text().strip()
    return None

def update_branch(repo: Repository, branch: str, sha: str):
    """Update a branch to point to a specific commit SHA."""
    branch_path = repo.gitdir / "refs" / "heads" / branch
    branch_path.parent.mkdir(parents=True, exist_ok=True)
    branch_path.write_text(f"{sha}\n")

def delete_branch(repo: Repository, branch: str):
    """Delete a branch."""
    branch_path = repo.gitdir / "refs" / "heads" / branch
    if not branch_path.exists():
        raise GitError(f"Branch '{branch}' not found.")
    branch_path.unlink()

def list_branches(repo: Repository) -> list[str]:
    """List all local branches."""
    heads_dir = repo.gitdir / "refs" / "heads"
    if not heads_dir.exists():
        return []
    return [p.name for p in heads_dir.iterdir() if p.is_file()]

def resolve_ref_or_sha(repo, string):
    if len(string) == 40:
        return string
    
    paths_to_check = [
        repo.gitdir / string,
        repo.gitdir / "refs" / string,
        repo.gitdir / "refs" / "heads" / string,
        repo.gitdir / "refs" / "remotes" / string,
    ]
    for p in paths_to_check:
        if p.exists():
            content = p.read_text().strip()
            if content.startswith("ref: "):
                return resolve_ref_or_sha(repo, content[5:])
            return content
            
    # Try abbreviated SHA
    objects = repo.gitdir / "objects"
    if len(string) >= 4:
        dir_name = string[:2]
        if (objects / dir_name).exists():
            for f in (objects / dir_name).iterdir():
                if f.name.startswith(string[2:]):
                    return dir_name + f.name
    return None



