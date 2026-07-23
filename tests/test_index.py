import unittest
from pygit.core.index import Index
from tests.testutils import create_mock_repo, destroy_mock_repo

class TestIndex(unittest.TestCase):
    def setUp(self):
        self.repo = create_mock_repo()
        
    def tearDown(self):
        destroy_mock_repo(self.repo)
        
    def test_add_and_write(self):
        index = Index(self.repo)
        self.assertEqual(len(index.entries), 0)
        
        index.add("file1.txt", "a" * 40, "100644")
        index.add("dir/file2.txt", "b" * 40, "100644")
        
        self.assertEqual(len(index.entries), 2)
        
        # Write to disk
        index.write()
        
        # Read back
        index2 = Index(self.repo)
        self.assertEqual(len(index2.entries), 2)
        
        self.assertIn("file1.txt", index2.entries)
        self.assertEqual(index2.entries["file1.txt"].sha, "a" * 40)
        self.assertEqual(index2.entries["file1.txt"].mode, "100644")
        
        self.assertIn("dir/file2.txt", index2.entries)
        self.assertEqual(index2.entries["dir/file2.txt"].sha, "b" * 40)

if __name__ == '__main__':
    unittest.main()
