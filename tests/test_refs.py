import unittest
from pygit.core.refs import get_head_ref, update_head, update_branch, get_branch_sha, resolve_ref_or_sha
from tests.testutils import create_mock_repo, destroy_mock_repo

class TestRefs(unittest.TestCase):
    def setUp(self):
        self.repo = create_mock_repo()
        
    def tearDown(self):
        destroy_mock_repo(self.repo)
        
    def test_head_read_write(self):
        # Initial head is refs/heads/master but master doesn't exist
        branch, sha = get_head_ref(self.repo)
        self.assertEqual(branch, "master")
        self.assertIsNone(sha)
        
        # Update branch
        test_sha = "a" * 40
        update_branch(self.repo, "master", test_sha)
        
        branch, sha = get_head_ref(self.repo)
        self.assertEqual(branch, "master")
        self.assertEqual(sha, test_sha)
        
        # Check get_branch_sha
        self.assertEqual(get_branch_sha(self.repo, "master"), test_sha)
        
    def test_detached_head(self):
        test_sha = "b" * 40
        update_head(self.repo, test_sha, is_branch=False)
        
        branch, sha = get_head_ref(self.repo)
        self.assertIsNone(branch)
        self.assertEqual(sha, test_sha)
        
    def test_resolve_ref_or_sha(self):
        test_sha = "c" * 40
        update_branch(self.repo, "feature", test_sha)
        
        # Resolve by full branch name
        self.assertEqual(resolve_ref_or_sha(self.repo, "feature"), test_sha)
        
        # Resolve by full SHA
        self.assertEqual(resolve_ref_or_sha(self.repo, test_sha), test_sha)
        
        # Resolve by non-existent
        self.assertIsNone(resolve_ref_or_sha(self.repo, "non-existent"))

if __name__ == '__main__':
    unittest.main()
