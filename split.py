import os

def split_cli():
    with open('c:/Users/vladl/Desktop/work_git/pygit/pygit/cli.py', 'r', encoding='utf-8') as f:
        lines = f.readlines()
        
    funcs = {}
    current_func = None
    func_lines = []
    
    for line in lines:
        if line.startswith('def '):
            if current_func:
                funcs[current_func] = ''.join(func_lines)
            current_func = line[4:].split('(')[0]
            func_lines = [line]
        elif current_func:
            if line.strip() == '' or line.startswith(' ') or line.startswith('\t') or line.startswith('#'):
                func_lines.append(line)
            elif not line.startswith(' '):
                # End of function
                funcs[current_func] = ''.join(func_lines)
                current_func = None
                func_lines = []
                
    if current_func:
        funcs[current_func] = ''.join(func_lines)
        
    mapping = {
        'commit.py': ['cmd_add', 'cmd_rm', 'cmd_commit', 'cmd_status', 'cmd_mv'],
        'branching.py': ['cmd_branch', 'cmd_checkout', 'cmd_switch', 'cmd_reset'],
        'history.py': ['cmd_log', 'cmd_diff', 'cmd_stash', 'cmd_blame', 'cmd_bisect'],
        'network.py': ['cmd_remote', 'cmd_clone', 'cmd_fetch', 'cmd_push', 'cmd_pull', 'resolve_ref_or_sha'],
        'merge.py': ['find_lca', 'get_tree_paths', 'do_3way_merge', 'cmd_merge', 'cmd_cherry_pick', 'cmd_rebase', 'cmd_revert'],
        'config.py': ['cmd_config']
    }
    
    imports_commit = """import sys
import time
from pathlib import Path
from ..core.repository import find_repository, Repository
from ..core.objects import object_hash, object_read, Commit, Blob, Tree
from ..core.index import Index
from ..core.exceptions import GitError
from ..core.tree_builder import write_tree_from_index

"""
    imports_branching = """import argparse
import shutil
import os
from pathlib import Path
from ..core.repository import find_repository, Repository
from ..core.objects import object_read, Commit, Tree, Blob
from ..core.index import Index
from ..core.exceptions import GitError
from .network import resolve_ref_or_sha

"""
    imports_history = """import argparse
import sys
import time
import difflib
from pathlib import Path
from ..core.repository import find_repository
from ..core.objects import object_hash, object_read, Commit, Tree, Blob
from ..core.index import Index
from ..core.exceptions import GitError
from ..core.tree_builder import write_tree_from_index
from .branching import cmd_reset
from .network import resolve_ref_or_sha
from .merge import get_tree_paths

"""
    imports_network = """import argparse
import shutil
import os
import configparser
from pathlib import Path
from ..core.repository import find_repository
from ..core.exceptions import GitError
from .branching import cmd_reset
from .merge import cmd_rebase, cmd_merge

"""
    imports_merge = """import argparse
import time
from pathlib import Path
from ..core.repository import find_repository
from ..core.objects import object_hash, object_read, Commit, Tree, Blob
from ..core.index import Index
from ..core.exceptions import GitError
from ..core.tree_builder import write_tree_from_index
from .network import resolve_ref_or_sha
from .branching import cmd_reset

"""
    imports_config = """import configparser
from pathlib import Path
from ..core.repository import find_repository
from ..core.exceptions import GitError

"""
    
    base_dir = 'c:/Users/vladl/Desktop/work_git/pygit/pygit/commands'
    
    # Write files
    for fname, func_names in mapping.items():
        if fname == 'commit.py': imp = imports_commit
        elif fname == 'branching.py': imp = imports_branching
        elif fname == 'history.py': imp = imports_history
        elif fname == 'network.py': imp = imports_network
        elif fname == 'merge.py': imp = imports_merge
        elif fname == 'config.py': imp = imports_config
        else: imp = ""
        
        with open(os.path.join(base_dir, fname), 'w', encoding='utf-8') as f:
            f.write(imp)
            for fn in func_names:
                if fn in funcs:
                    f.write(funcs[fn])
                    f.write("\n")

if __name__ == '__main__':
    split_cli()
