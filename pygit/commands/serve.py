import json
import urllib.parse
import os
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path

from pygit.core.repository import find_repository, Repository
from pygit.core.refs import list_branches, get_branch_sha, update_branch
from pygit.core.exceptions import GitError

class PyGitRequestHandler(BaseHTTPRequestHandler):
    
    def get_repo(self) -> Repository:
        return self.server.repo

    def send_json(self, data, status=200):
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(data).encode('utf-8'))

    def send_error_msg(self, message, status=400):
        self.send_json({"error": message}, status)

    def do_GET(self):
        try:
            repo = self.get_repo()
            parsed_path = urllib.parse.urlparse(self.path)
            path = parsed_path.path

            if path == '/refs':
                # GET /refs -> return all branches and their SHAs
                refs = {}
                for branch in list_branches(repo):
                    sha = get_branch_sha(repo, branch)
                    if sha:
                        refs[branch] = sha
                self.send_json(refs)
                return

            elif path == '/objects':
                # GET /objects -> return list of all SHAs
                objects_dir = repo.gitdir / "objects"
                shas = []
                if objects_dir.exists():
                    for obj_dir in objects_dir.iterdir():
                        if obj_dir.is_dir() and len(obj_dir.name) == 2:
                            for obj_file in obj_dir.iterdir():
                                if obj_file.is_file():
                                    shas.append(obj_dir.name + obj_file.name)
                self.send_json(shas)
                return

            elif path.startswith('/objects/'):
                # GET /objects/<sha> -> return binary object file
                sha = path[len('/objects/'):]
                if len(sha) != 40:
                    return self.send_error_msg("Invalid SHA length", 400)
                if not all(c in '0123456789abcdef' for c in sha):
                    return self.send_error_msg("Invalid SHA format", 400)
                    
                obj_path = repo.repo_path("objects", sha[:2], sha[2:])
                if not obj_path.exists():
                    self.send_response(404)
                    self.end_headers()
                    return
                    
                self.send_response(200)
                self.send_header('Content-Type', 'application/octet-stream')
                self.end_headers()
                
                with open(obj_path, 'rb') as f:
                    self.wfile.write(f.read())
                return
                
            self.send_response(404)
            self.end_headers()
            
        except Exception as e:
            self.send_error_msg(str(e), 500)

    def do_POST(self):
        try:
            repo = self.get_repo()
            parsed_path = urllib.parse.urlparse(self.path)
            path = parsed_path.path

            if path.startswith('/objects/'):
                # POST /objects/<sha> -> upload an object
                sha = path[len('/objects/'):]
                if len(sha) != 40:
                    return self.send_error_msg("Invalid SHA length", 400)
                if not all(c in '0123456789abcdef' for c in sha):
                    return self.send_error_msg("Invalid SHA format", 400)
                    
                content_length = int(self.headers.get('Content-Length', 0))
                if content_length == 0:
                    return self.send_error_msg("Empty body", 400)
                if content_length > 50 * 1024 * 1024: # 50 MB limit
                    return self.send_error_msg("Payload too large", 413)
                    
                data = self.rfile.read(content_length)
                
                obj_path = repo.repo_path("objects", sha[:2], sha[2:])
                if not obj_path.exists():
                    obj_path.parent.mkdir(parents=True, exist_ok=True)
                    with open(obj_path, 'wb') as f:
                        f.write(data)
                        
                self.send_json({"status": "ok"})
                return

            elif path.startswith('/refs/'):
                # POST /refs/<branch> -> update branch pointer
                branch = path[len('/refs/'):]
                if not branch or '/' in branch or '\\' in branch or '..' in branch:
                    return self.send_error_msg("Invalid branch name", 400)
                    
                content_length = int(self.headers.get('Content-Length', 0))
                if content_length == 0:
                    return self.send_error_msg("Empty body", 400)
                if content_length > 1024:
                    return self.send_error_msg("Payload too large", 413)
                    
                data = self.rfile.read(content_length).decode('utf-8')
                try:
                    payload = json.loads(data)
                    sha = payload.get("sha")
                except:
                    return self.send_error_msg("Invalid JSON", 400)
                    
                if not sha or len(sha) != 40:
                    return self.send_error_msg("Invalid SHA", 400)
                    
                update_branch(repo, branch, sha)
                self.send_json({"status": "ok"})
                return
                
            self.send_response(404)
            self.end_headers()
            
        except Exception as e:
            self.send_error_msg(str(e), 500)


def cmd_serve(args):
    port = args.port
    print(f"Starting PyGit server on port {port}...")
    server_address = ('', port)
    httpd = HTTPServer(server_address, PyGitRequestHandler)
    httpd.repo = find_repository()
    print("Ready to accept connections. Press Ctrl+C to stop.")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping server...")
        httpd.server_close()
