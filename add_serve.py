import os

def add_serve_to_cli():
    cli_path = 'c:/Users/vladl/Desktop/work_git/pygit/pygit/cli.py'
    with open(cli_path, 'r', encoding='utf-8') as f:
        content = f.read()

    # 1. Add import
    if 'cmd_serve' not in content:
        content = content.replace(
            'from pygit.commands.config import cmd_config',
            'from pygit.commands.config import cmd_config\nfrom pygit.commands.serve import cmd_serve'
        )

    # 2. Add parser
    serve_parser = """    # serve
    serve_parser = subparsers.add_parser("serve", help="Start an HTTP server to expose the repository")
    serve_parser.add_argument("--port", type=int, default=8000, help="Port to listen on")
    
    args = parser.parse_args()"""
    
    content = content.replace('    args = parser.parse_args()', serve_parser)

    # 3. Add dispatch
    serve_dispatch = """        elif args.command == "config":
            cmd_config(args)
        elif args.command == "serve":
            cmd_serve(args)"""
            
    content = content.replace(
        '        elif args.command == "config":\n            cmd_config(args)',
        serve_dispatch
    )

    with open(cli_path, 'w', encoding='utf-8') as f:
        f.write(content)

if __name__ == '__main__':
    add_serve_to_cli()
