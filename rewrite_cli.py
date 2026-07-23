import os

def rewrite_cli():
    cli_path = 'c:/Users/vladl/Desktop/work_git/pygit/pygit/cli.py'
    with open(cli_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()
        
    # Find the end of argparse parsing and dispatching (end of main() function)
    # The main function ends after 'sys.exit(1)'
    main_end = 0
    for i, line in enumerate(lines):
        if line.strip() == 'sys.exit(1)':
            main_end = i + 1
            break
            
    # We only keep up to main_end
    kept_lines = lines[:main_end]
    
    new_imports = """import argparse
import sys
from .core.exceptions import GitError
from .commands.plumbing import cmd_cat_file, cmd_hash_object, cmd_init, cmd_ls_tree, cmd_write_tree, cmd_commit_tree, cmd_update_ref
from .commands.commit import cmd_add, cmd_rm, cmd_commit, cmd_status, cmd_mv
from .commands.branching import cmd_branch, cmd_checkout, cmd_switch, cmd_reset
from .commands.history import cmd_log, cmd_diff, cmd_stash, cmd_blame, cmd_bisect
from .commands.network import cmd_remote, cmd_clone, cmd_fetch, cmd_push, cmd_pull
from .commands.merge import cmd_merge, cmd_cherry_pick, cmd_rebase, cmd_revert
from .commands.config import cmd_config

"""
    
    # Replace the old imports (lines 1 to 11) with new imports
    # In original file, imports are from line 1 to 11. main() starts at 13.
    # Let's find 'def main():'
    main_start = 0
    for i, line in enumerate(kept_lines):
        if line.startswith('def main():'):
            main_start = i
            break
            
    final_lines = [new_imports] + kept_lines[main_start:]
    
    with open(cli_path, 'w', encoding='utf-8') as f:
        f.write(''.join(final_lines))
        
if __name__ == '__main__':
    rewrite_cli()
