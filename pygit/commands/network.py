import argparse
import shutil
import os
import configparser
import urllib.request
import urllib.error
import json
from pathlib import Path
from pygit.core.repository import find_repository
from pygit.core.exceptions import GitError
from pygit.core.refs import resolve_ref_or_sha
from pygit.commands.branching import cmd_reset
from pygit.commands.merge import cmd_rebase, cmd_merge

def cmd_remote(args):
    repo = find_repository()
    config_path = repo.gitdir / "config"
    config = configparser.ConfigParser()
    if config_path.exists():
        config.read(config_path)
        
    if args.remote_command == "add":
        section = f"remote \"{args.name}\""
        if not config.has_section(section):
            config.add_section(section)
        config.set(section, "url", args.url)
        with open(config_path, "w") as f:
            config.write(f)
    elif args.remote_command == "remove":
        section = f"remote \"{args.name}\""
        if config.has_section(section):
            config.remove_section(section)
            with open(config_path, "w") as f:
                config.write(f)
    elif args.remote_command == "-v" or not args.remote_command:
        for section in config.sections():
            if section.startswith("remote "):
                name = section[8:-1]
                url = config.get(section, "url")
                print(f"{name}\t{url} (fetch)")
                print(f"{name}\t{url} (push)")


def cmd_clone(args):
    target = args.directory
    if not target:
        target = args.url.rstrip('/').split('/')[-1]
        target = target.split(':')[-1] # remove port if present
        if target.startswith('//'): target = target[2:]
        if not target: target = "repo"
    
    target_path = Path(target).resolve()
    if target_path.exists():
        raise GitError(f"destination path '{target}' already exists")
        
    target_path.mkdir(parents=True)
    
    # Initialize basic repo manually
    gitdir = target_path / ".git"
    gitdir.mkdir()
    (gitdir / "objects").mkdir()
    (gitdir / "refs" / "heads").mkdir(parents=True)
    (gitdir / "refs" / "remotes").mkdir(parents=True)
    (gitdir / "HEAD").write_text("ref: refs/heads/master\n")
    
    # Set config
    config_path = target_path / ".git" / "config"
    config = configparser.ConfigParser()
    config.add_section('remote "origin"')
    config.set('remote "origin"', "url", args.url)
    with open(config_path, "w") as f:
        config.write(f)
        
    print(f"Cloning into '{target}'...")
    
    orig_cwd = os.getcwd()
    try:
        os.chdir(target_path)
        # Call fetch to download objects
        fetch_args = argparse.Namespace(remote="origin")
        cmd_fetch(fetch_args)
        
        # Detect default branch from fetched remotes
        remotes_dir = gitdir / "refs" / "remotes" / "origin"
        default_branch = "master"
        if remotes_dir.exists():
            branches = [f.name for f in remotes_dir.iterdir() if f.is_file()]
            if "main" in branches:
                default_branch = "main"
            elif "master" in branches:
                default_branch = "master"
            elif branches:
                default_branch = branches[0]
                
        # Update HEAD to the detected branch
        (gitdir / "HEAD").write_text(f"ref: refs/heads/{default_branch}\n")
        
        # Checkout the branch
        mock_reset = argparse.Namespace(soft=False, mixed=False, hard=True, commit="HEAD")
        try:
            cmd_reset(mock_reset)
        except Exception as e:
            print(f"Warning: could not checkout HEAD ({e})")
            pass
    finally:
        os.chdir(orig_cwd)


def fetch_http(repo, url, remote_name):
    print(f"Fetching from {url}...")
    try:
        req = urllib.request.Request(f"{url}/objects")
        with urllib.request.urlopen(req) as response:
            remote_shas = set(json.loads(response.read().decode('utf-8')))
    except Exception as e:
        raise GitError(f"Failed to fetch objects list from {url}: {e}")
        
    # Get local SHAs
    local_shas = set()
    objects_dir = repo.gitdir / "objects"
    if objects_dir.exists():
        for obj_dir in objects_dir.iterdir():
            if obj_dir.is_dir() and len(obj_dir.name) == 2:
                for obj_file in obj_dir.iterdir():
                    if obj_file.is_file():
                        local_shas.add(obj_dir.name + obj_file.name)
                        
    missing_shas = remote_shas - local_shas
    
    count = 0
    for sha in missing_shas:
        try:
            req = urllib.request.Request(f"{url}/objects/{sha}")
            with urllib.request.urlopen(req) as response:
                data = response.read()
                
            obj_path = repo.repo_path("objects", sha[:2], sha[2:])
            obj_path.parent.mkdir(parents=True, exist_ok=True)
            with open(obj_path, 'wb') as f:
                f.write(data)
            count += 1
        except Exception as e:
            print(f"Warning: Failed to download object {sha}: {e}")
            
    # Fetch refs
    try:
        req = urllib.request.Request(f"{url}/refs")
        with urllib.request.urlopen(req) as response:
            refs = json.loads(response.read().decode('utf-8'))
            
        dst_remotes = repo.gitdir / "refs" / "remotes" / remote_name
        dst_remotes.mkdir(parents=True, exist_ok=True)
        for branch, sha in refs.items():
            (dst_remotes / branch).write_text(f"{sha}\n")
            
    except Exception as e:
        raise GitError(f"Failed to fetch refs from {url}: {e}")
        
    print(f"Fetched {count} new objects from {remote_name}")


def push_http(repo, url, remote_name, branch):
    print(f"Pushing to {url}...")
    
    branch_path = repo.gitdir / "refs" / "heads" / branch
    if not branch_path.exists():
        raise GitError(f"src refspec {branch} does not match any")
    branch_sha = branch_path.read_text().strip()
    
    try:
        req = urllib.request.Request(f"{url}/objects")
        with urllib.request.urlopen(req) as response:
            remote_shas = set(json.loads(response.read().decode('utf-8')))
    except Exception as e:
        raise GitError(f"Failed to fetch objects list from {url}: {e}")
        
    # Get local SHAs
    local_shas = set()
    objects_dir = repo.gitdir / "objects"
    if objects_dir.exists():
        for obj_dir in objects_dir.iterdir():
            if obj_dir.is_dir() and len(obj_dir.name) == 2:
                for obj_file in obj_dir.iterdir():
                    if obj_file.is_file():
                        local_shas.add(obj_dir.name + obj_file.name)
                        
    missing_shas = local_shas - remote_shas
    
    count = 0
    for sha in missing_shas:
        try:
            obj_path = repo.repo_path("objects", sha[:2], sha[2:])
            with open(obj_path, 'rb') as f:
                data = f.read()
            req = urllib.request.Request(f"{url}/objects/{sha}", data=data, method='POST')
            req.add_header('Content-Type', 'application/octet-stream')
            with urllib.request.urlopen(req) as response:
                pass
            count += 1
        except Exception as e:
            print(f"Warning: Failed to upload object {sha}: {e}")
            
    # Push refs
    try:
        payload = json.dumps({"sha": branch_sha}).encode('utf-8')
        req = urllib.request.Request(f"{url}/refs/{branch}", data=payload, method='POST')
        req.add_header('Content-Type', 'application/json')
        with urllib.request.urlopen(req) as response:
            pass
            
        tracking = repo.gitdir / "refs" / "remotes" / remote_name / branch
        tracking.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(branch_path, tracking)
        
    except Exception as e:
        raise GitError(f"Failed to push ref {branch} to {url}: {e}")
        
    print(f"Pushed {count} objects to {remote_name}/{branch}")


def cmd_fetch(args):
    repo = find_repository()
    config_path = repo.gitdir / "config"
    config = configparser.ConfigParser()
    if config_path.exists(): config.read(config_path)
    
    section = f"remote \"{args.remote}\""
    if not config.has_section(section):
        raise GitError(f"'{args.remote}' does not appear to be a git repository")
        
    url = config.get(section, "url")
    
    if url.startswith("http://") or url.startswith("https://"):
        return fetch_http(repo, url, args.remote)
        
    # Local Protocol Fallback
    src_path = Path(url).resolve()
    if not (src_path / ".git").exists():
        raise GitError(f"fatal: repository '{url}' does not exist")
        
    src_objects = src_path / ".git" / "objects"
    dst_objects = repo.gitdir / "objects"
    
    count = 0
    for obj_dir in src_objects.iterdir():
        if obj_dir.is_dir() and len(obj_dir.name) == 2:
            dst_dir = dst_objects / obj_dir.name
            dst_dir.mkdir(exist_ok=True)
            for obj_file in obj_dir.iterdir():
                if obj_file.is_file():
                    dst_file = dst_dir / obj_file.name
                    if not dst_file.exists():
                        shutil.copy2(obj_file, dst_file)
                        count += 1
                        
    src_heads = src_path / ".git" / "refs" / "heads"
    dst_remotes = repo.gitdir / "refs" / "remotes" / args.remote
    dst_remotes.mkdir(parents=True, exist_ok=True)
    
    if src_heads.exists():
        for head in src_heads.iterdir():
            if head.is_file():
                shutil.copy2(head, dst_remotes / head.name)
                
    print(f"Fetched {count} new objects from {args.remote}")


def cmd_push(args):
    repo = find_repository()
    config_path = repo.gitdir / "config"
    config = configparser.ConfigParser()
    if config_path.exists(): config.read(config_path)
    
    section = f"remote \"{args.remote}\""
    if not config.has_section(section):
        raise GitError(f"'{args.remote}' does not appear to be a git repository")
        
    url = config.get(section, "url")
    branch_path = repo.gitdir / "refs" / "heads" / args.branch
    if not branch_path.exists():
        raise GitError(f"src refspec {args.branch} does not match any")
        
    if url.startswith("http://") or url.startswith("https://"):
        return push_http(repo, url, args.remote, args.branch)
        
    # Local Protocol
    dst_path = Path(url).resolve()
    if not (dst_path / ".git").exists():
        raise GitError(f"fatal: repository '{url}' does not exist")
        
    src_objects = repo.gitdir / "objects"
    dst_objects = dst_path / ".git" / "objects"
    
    count = 0
    for obj_dir in src_objects.iterdir():
        if obj_dir.is_dir() and len(obj_dir.name) == 2:
            dst_dir = dst_objects / obj_dir.name
            dst_dir.mkdir(exist_ok=True)
            for obj_file in obj_dir.iterdir():
                if obj_file.is_file():
                    dst_file = dst_dir / obj_file.name
                    if not dst_file.exists():
                        shutil.copy2(obj_file, dst_file)
                        count += 1
                        
    dst_branch = dst_path / ".git" / "refs" / "heads" / args.branch
    dst_branch.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(branch_path, dst_branch)
    
    tracking = repo.gitdir / "refs" / "remotes" / args.remote / args.branch
    tracking.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(branch_path, tracking)
    
    print(f"Pushed {count} objects to {args.remote}/{args.branch}")


def cmd_pull(args):
    fetch_args = argparse.Namespace(remote=args.remote)
    cmd_fetch(fetch_args)
    
    repo = find_repository()
    tracking_ref = f"refs/remotes/{args.remote}/{args.branch}"
    if not (repo.gitdir / tracking_ref).exists():
        raise GitError(f"Couldn't find remote ref {args.branch}")
        
    if args.rebase:
        mock_args = argparse.Namespace(branch=tracking_ref)
        cmd_rebase(mock_args)
    else:
        mock_args = argparse.Namespace(branch=tracking_ref)
        cmd_merge(mock_args)
