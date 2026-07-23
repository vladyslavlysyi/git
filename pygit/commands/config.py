import configparser
from pathlib import Path
from pygit.core.repository import find_repository
from pygit.core.exceptions import GitError

def cmd_config(args):
    repo = find_repository()
    config_path = repo.gitdir / "config"
    
    config = configparser.ConfigParser()
    if config_path.exists():
        config.read(config_path)
        
    parts = args.key.split(".")
    if len(parts) != 2:
        raise GitError("Config key must be in format 'section.key' (e.g., user.name)")
    section, key = parts[0], parts[1]
    
    if args.value is not None:
        if not config.has_section(section):
            config.add_section(section)
        config.set(section, key, args.value)
        with open(config_path, "w") as f:
            config.write(f)
    else:
        if config.has_option(section, key):
            print(config.get(section, key))

def get_author_info(repo) -> bytes:
    import time
    config_path = repo.gitdir / "config"
    config = configparser.ConfigParser()
    if config_path.exists():
        config.read(config_path)
        
    name = config.get("user", "name", fallback="PyGit User")
    email = config.get("user", "email", fallback="user@example.com")
    
    timestamp = int(time.time())
    timezone = time.strftime("%z")
    if not timezone:
        timezone = "+0000"
    return f"{name} <{email}> {timestamp} {timezone}".encode()
