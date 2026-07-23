import unittest
import sys
import os
from pathlib import Path

def main():
    # Ensure pygit is in the path
    repo_root = Path(__file__).parent.resolve()
    if str(repo_root) not in sys.path:
        sys.path.insert(0, str(repo_root))
        
    print(f"Running PyGit tests from: {repo_root}")
    print("-" * 40)
    
    loader = unittest.TestLoader()
    start_dir = repo_root / "tests"
    suite = loader.discover(str(start_dir), pattern="test_*.py")
    
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    if not result.wasSuccessful():
        sys.exit(1)
        
if __name__ == '__main__':
    main()
