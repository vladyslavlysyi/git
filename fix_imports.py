import os

def fix_imports():
    base_dir = 'c:/Users/vladl/Desktop/work_git/pygit/pygit'
    
    # 1. Read network.py
    network_path = os.path.join(base_dir, 'commands', 'network.py')
    with open(network_path, 'r', encoding='utf-8') as f:
        network_content = f.read()
        
    # Extract resolve_ref_or_sha
    func_lines = []
    lines = network_content.split('\n')
    in_func = False
    new_network_lines = []
    
    for line in lines:
        if line.startswith('def resolve_ref_or_sha('):
            in_func = True
            func_lines.append(line)
        elif in_func:
            if line.strip() == '' or line.startswith(' ') or line.startswith('\t') or line.startswith('#'):
                func_lines.append(line)
            elif not line.startswith(' '):
                in_func = False
                new_network_lines.append(line)
        else:
            new_network_lines.append(line)
            
    func_str = '\n'.join(func_lines) + '\n'
    
    # 2. Append to core/refs.py
    refs_path = os.path.join(base_dir, 'core', 'refs.py')
    with open(refs_path, 'a', encoding='utf-8') as f:
        f.write('\n')
        f.write(func_str)
        
    # 3. Fix imports in commands
    def replace_in_file(fname, old_imp, new_imp):
        path = os.path.join(base_dir, 'commands', fname)
        with open(path, 'r', encoding='utf-8') as f:
            content = f.read()
        content = content.replace(old_imp, new_imp)
        with open(path, 'w', encoding='utf-8') as f:
            f.write(content)
            
    # network.py: remove the old definition, add the import
    network_fixed = '\n'.join(new_network_lines)
    # Add import at the top
    network_fixed = network_fixed.replace('from ..core.exceptions import GitError', 'from ..core.exceptions import GitError\nfrom ..core.refs import resolve_ref_or_sha')
    with open(network_path, 'w', encoding='utf-8') as f:
        f.write(network_fixed)
        
    replace_in_file('branching.py', 'from .network import resolve_ref_or_sha', 'from ..core.refs import resolve_ref_or_sha')
    replace_in_file('history.py', 'from .network import resolve_ref_or_sha', 'from ..core.refs import resolve_ref_or_sha')
    replace_in_file('merge.py', 'from .network import resolve_ref_or_sha', 'from ..core.refs import resolve_ref_or_sha')
    
if __name__ == '__main__':
    fix_imports()
