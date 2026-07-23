import argparse
import sys
from pygit.core.exceptions import GitError
from pygit.commands.plumbing import cmd_cat_file, cmd_hash_object, cmd_init, cmd_ls_tree, cmd_write_tree, cmd_commit_tree, cmd_update_ref
from pygit.commands.commit import cmd_add, cmd_rm, cmd_commit, cmd_status, cmd_mv
from pygit.commands.branching import cmd_branch, cmd_checkout, cmd_switch, cmd_reset
from pygit.commands.history import cmd_log, cmd_diff, cmd_stash, cmd_blame, cmd_bisect
from pygit.commands.network import cmd_remote, cmd_clone, cmd_fetch, cmd_push, cmd_pull
from pygit.commands.merge import cmd_merge, cmd_cherry_pick, cmd_rebase, cmd_revert
from pygit.commands.config import cmd_config
from pygit.commands.serve import cmd_serve

def main():
    parser = argparse.ArgumentParser(description="A pure Python Git implementation.")
    subparsers = parser.add_subparsers(dest="command", required=True)
    
    # cat-file
    cat_parser = subparsers.add_parser("cat-file", help="Provide content or type and size information for repository objects")
    cat_parser.add_argument("type", choices=["blob", "tree", "commit", "tag"], help="Specify the type")
    cat_parser.add_argument("object", help="The object hash to display")
    cat_parser.add_argument("-p", action="store_true", help="Pretty-print the object's content")
    
    # hash-object
    hash_parser = subparsers.add_parser("hash-object", help="Compute object ID and optionally creates a blob from a file")
    hash_parser.add_argument("-w", action="store_true", help="Actually write the object into the object database")
    hash_parser.add_argument("type", metavar="type", choices=["blob", "tree", "commit", "tag"], nargs="?", default="blob", help="Object type")
    hash_parser.add_argument("file", help="File to read from")
    
    # init
    init_parser = subparsers.add_parser("init", help="Initialize a new, empty repository.")
    init_parser.add_argument("path", metavar="directory", nargs="?", default=".", help="Where to create the repository.")
    
    # ls-tree
    ls_tree_parser = subparsers.add_parser("ls-tree", help="List the contents of a tree object.")
    ls_tree_parser.add_argument("tree_ish", help="The tree to list.")
    
    # write-tree
    write_tree_parser = subparsers.add_parser("write-tree", help="Create a tree object from the current directory.")
    
    # commit-tree
    commit_tree_parser = subparsers.add_parser("commit-tree", help="Create a new commit object")
    commit_tree_parser.add_argument("tree", help="The tree object to commit")
    commit_tree_parser.add_argument("-p", "--parent", action="append", default=[], help="Parent commit object(s)")
    commit_tree_parser.add_argument("-m", "--message", required=True, help="Commit message")
    
    # update-ref
    update_ref_parser = subparsers.add_parser("update-ref", help="Update the object name stored in a ref safely")
    update_ref_parser.add_argument("ref", help="The ref to update (e.g. refs/heads/master)")
    update_ref_parser.add_argument("newvalue", help="The new SHA-1 value")
    
    # rm
    rm_parser = subparsers.add_parser("rm", help="Remove files from the working tree and from the index")
    rm_parser.add_argument("paths", nargs="+", help="Files to remove")
    
    # add
    add_parser = subparsers.add_parser("add", help="Add file contents to the index")
    add_parser.add_argument("paths", nargs="+", help="Files to add")
    
    # commit
    commit_parser = subparsers.add_parser("commit", help="Record changes to the repository")
    commit_parser.add_argument("-m", "--message", required=True, help="Commit message")
    commit_parser.add_argument("--amend", action="store_true", help="Amend previous commit")
    
    # log
    log_parser = subparsers.add_parser("log", help="Show commit logs")
    log_parser.add_argument("--oneline", action="store_true", help="Compact output")
    log_parser.add_argument("--graph", action="store_true", help="Show graph")
    log_parser.add_argument("-n", type=int, help="Limit number of commits")
    
    # status
    status_parser = subparsers.add_parser("status", help="Show the working tree status")
    
    # branch
    branch_parser = subparsers.add_parser("branch", help="List, create, or delete branches")
    branch_parser.add_argument("-d", action="store_true", help="Delete a branch")
    branch_parser.add_argument("-D", action="store_true", help="Force delete a branch")
    branch_parser.add_argument("name", nargs="?", help="Name of the branch")
    
    # checkout
    checkout_parser = subparsers.add_parser("checkout", help="Switch branches or restore working tree files")
    checkout_parser.add_argument("-b", action="store_true", help="Create and checkout a new branch")
    checkout_parser.add_argument("branch", help="Branch to checkout")
    
    # reset
    reset_parser = subparsers.add_parser("reset", help="Reset current HEAD to the specified state")
    reset_parser.add_argument("--soft", action="store_true", help="Does not touch the index file or the working tree at all")
    reset_parser.add_argument("--mixed", action="store_true", help="Resets the index but not the working tree")
    reset_parser.add_argument("--hard", action="store_true", help="Resets the index and working tree")
    reset_parser.add_argument("commit", help="Commit to reset to (e.g. branch name or hash)")
    
    # diff
    diff_parser = subparsers.add_parser("diff", help="Show changes between commits, commit and working tree, etc")
    diff_parser.add_argument("--staged", action="store_true", help="Show changes staged for commit")
    diff_parser.add_argument("--cached", action="store_true", help="Synonym for --staged")
    
    # switch
    switch_parser = subparsers.add_parser("switch", help="Switch branches")
    switch_parser.add_argument("-c", "--create", action="store_true", help="Create a new branch and switch to it")
    switch_parser.add_argument("branch", help="Branch to switch to")
    
    # mv
    mv_parser = subparsers.add_parser("mv", help="Move or rename a file, a directory, or a symlink")
    mv_parser.add_argument("source", help="Source file")
    mv_parser.add_argument("destination", help="Destination file")
    
    # revert
    revert_parser = subparsers.add_parser("revert", help="Revert some existing commits")
    revert_parser.add_argument("commit", help="Commit to revert")
    
    # bisect
    bisect_parser = subparsers.add_parser("bisect", help="Use binary search to find the commit that introduced a bug")
    bisect_parser.add_argument("subcommand", choices=["start", "good", "bad", "reset"])
    bisect_parser.add_argument("commit", nargs="?", help="Commit to mark as good/bad")
    
    # remote
    remote_parser = subparsers.add_parser("remote", help="Manage set of tracked repositories")
    remote_subparsers = remote_parser.add_subparsers(dest="remote_command")
    
    remote_add = remote_subparsers.add_parser("add", help="Add a remote")
    remote_add.add_argument("name", help="Remote name")
    remote_add.add_argument("url", help="Remote URL (local path)")
    
    remote_remove = remote_subparsers.add_parser("remove", help="Remove a remote")
    remote_remove.add_argument("name", help="Remote name")
    
    remote_v = remote_subparsers.add_parser("-v", help="Verbose list")
    
    # clone
    clone_parser = subparsers.add_parser("clone", help="Clone a repository into a new directory")
    clone_parser.add_argument("url", help="URL (local path) to clone from")
    clone_parser.add_argument("directory", nargs="?", help="Target directory")
    
    # fetch
    fetch_parser = subparsers.add_parser("fetch", help="Download objects and refs from another repository")
    fetch_parser.add_argument("remote", nargs="?", default="origin", help="Remote to fetch from")
    
    # push
    push_parser = subparsers.add_parser("push", help="Update remote refs along with associated objects")
    push_parser.add_argument("remote", nargs="?", default="origin", help="Remote to push to")
    push_parser.add_argument("branch", help="Branch to push")
    
    # pull
    pull_parser = subparsers.add_parser("pull", help="Fetch from and integrate with another repository or a local branch")
    pull_parser.add_argument("remote", nargs="?", default="origin", help="Remote to pull from")
    pull_parser.add_argument("branch", help="Branch to pull")
    pull_parser.add_argument("--rebase", action="store_true", help="Rebase instead of merge")
    
    # stash
    stash_parser = subparsers.add_parser("stash", help="Stash the changes in a dirty working directory away")
    stash_parser.add_argument("action", nargs="?", default="push", choices=["push", "pop", "list"], help="Stash action")
    stash_parser.add_argument("-m", "--message", help="Stash message")
    
    # merge
    merge_parser = subparsers.add_parser("merge", help="Join two or more development histories together")
    merge_parser.add_argument("branch", help="Branch to merge into HEAD")
    
    # cherry-pick
    cherry_parser = subparsers.add_parser("cherry-pick", help="Apply the changes introduced by some existing commits")
    cherry_parser.add_argument("commit", help="Commit to cherry-pick")
    
    # rebase
    rebase_parser = subparsers.add_parser("rebase", help="Reapply commits on top of another base tip")
    rebase_parser.add_argument("branch", help="Branch to rebase onto")
    
    # blame
    blame_parser = subparsers.add_parser("blame", help="Show what revision and author last modified each line of a file")
    blame_parser.add_argument("file", help="File to blame")
    
    # config
    config_parser = subparsers.add_parser("config", help="Get and set repository options")
    config_parser.add_argument("key", help="Config key (e.g., user.name)")
    config_parser.add_argument("value", nargs="?", help="Config value (if setting)")
    
    # serve
    serve_parser = subparsers.add_parser("serve", help="Start an HTTP server to expose the repository")
    serve_parser.add_argument("--port", type=int, default=8000, help="Port to listen on")
    
    args = parser.parse_args()
    
    try:
        dispatch = {
            "cat-file": cmd_cat_file,
            "hash-object": cmd_hash_object,
            "init": cmd_init,
            "ls-tree": cmd_ls_tree,
            "write-tree": cmd_write_tree,
            "commit-tree": cmd_commit_tree,
            "update-ref": cmd_update_ref,
            "rm": cmd_rm,
            "add": cmd_add,
            "commit": cmd_commit,
            "log": cmd_log,
            "status": cmd_status,
            "branch": cmd_branch,
            "checkout": cmd_checkout,
            "switch": cmd_switch,
            "reset": cmd_reset,
            "diff": cmd_diff,
            "mv": cmd_mv,
            "stash": cmd_stash,
            "merge": cmd_merge,
            "cherry-pick": cmd_cherry_pick,
            "rebase": cmd_rebase,
            "blame": cmd_blame,
            "revert": cmd_revert,
            "bisect": cmd_bisect,
            "remote": cmd_remote,
            "clone": cmd_clone,
            "fetch": cmd_fetch,
            "push": cmd_push,
            "pull": cmd_pull,
            "config": cmd_config,
            "serve": cmd_serve
        }
        
        if args.command in dispatch:
            dispatch[args.command](args)
        elif args.command:
            parser.print_help()
    except GitError as e:
        print(f"fatal: {e}", file=sys.stderr)
        sys.exit(1)
