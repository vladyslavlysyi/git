import os

def fix_imports():
    base_dir = 'c:/Users/vladl/Desktop/work_git/pygit/pygit'
    
    # Files in core/
    core_dir = os.path.join(base_dir, 'core')
    for fname in os.listdir(core_dir):
        if not fname.endswith('.py'): continue
        path = os.path.join(core_dir, fname)
        with open(path, 'r', encoding='utf-8') as f:
            content = f.read()
            
        content = content.replace('from .exceptions', 'from pygit.core.exceptions')
        content = content.replace('from .repository', 'from pygit.core.repository')
        content = content.replace('from .index', 'from pygit.core.index')
        content = content.replace('from .objects', 'from pygit.core.objects')
        
        with open(path, 'w', encoding='utf-8') as f:
            f.write(content)

    # Files in commands/
    cmd_dir = os.path.join(base_dir, 'commands')
    for fname in os.listdir(cmd_dir):
        if not fname.endswith('.py'): continue
        path = os.path.join(cmd_dir, fname)
        with open(path, 'r', encoding='utf-8') as f:
            content = f.read()
            
        content = content.replace('from ..core', 'from pygit.core')
        content = content.replace('from .branching', 'from pygit.commands.branching')
        content = content.replace('from .network', 'from pygit.commands.network')
        content = content.replace('from .merge', 'from pygit.commands.merge')
        
        with open(path, 'w', encoding='utf-8') as f:
            f.write(content)

    # cli.py
    cli_path = os.path.join(base_dir, 'cli.py')
    if os.path.exists(cli_path):
        with open(cli_path, 'r', encoding='utf-8') as f:
            content = f.read()
            
        content = content.replace('from .core', 'from pygit.core')
        content = content.replace('from .commands', 'from pygit.commands')
        
        with open(cli_path, 'w', encoding='utf-8') as f:
            f.write(content)

if __name__ == '__main__':
    fix_imports()
