import unittest
from pygit.core.objects import Blob, Tree, Commit, TreeLeaf, object_hash

class TestGitObjects(unittest.TestCase):
    def test_blob_serialization(self):
        content = b"Hello, World!"
        blob = Blob(content)
        self.assertEqual(blob.serialize(), content)
        
        blob2 = Blob()
        blob2.deserialize(content)
        self.assertEqual(blob2.blobdata, content)

    def test_tree_serialization(self):
        tree = Tree()
        tree.items.append(TreeLeaf(b"100644", b"test.txt", "a" * 40))
        tree.items.append(TreeLeaf(b"40000", b"folder", "b" * 40))
        
        serialized = tree.serialize()
        
        # Parse back
        tree2 = Tree()
        tree2.deserialize(serialized)
        
        self.assertEqual(len(tree2.items), 2)
        self.assertEqual(tree2.items[0].mode, b"100644")
        self.assertEqual(tree2.items[0].path, b"test.txt")
        self.assertEqual(tree2.items[0].sha, "a" * 40)
        
        self.assertEqual(tree2.items[1].mode, b"40000")
        self.assertEqual(tree2.items[1].path, b"folder")
        self.assertEqual(tree2.items[1].sha, "b" * 40)

    def test_commit_parsing(self):
        commit_data = (
            b"tree " + b"a" * 40 + b"\n"
            b"parent " + b"b" * 40 + b"\n"
            b"author Test Author <test@example.com> 1234567890 +0000\n"
            b"committer Test Author <test@example.com> 1234567890 +0000\n"
            b"\n"
            b"Initial commit\n"
            b"with multiline message"
        )
        
        commit = Commit()
        commit.deserialize(commit_data)
        
        self.assertEqual(commit.tree, b"a" * 40)
        self.assertEqual(commit.parents, [b"b" * 40])
        self.assertEqual(commit.author, b"Test Author <test@example.com> 1234567890 +0000")
        self.assertEqual(commit.message, b"Initial commit\nwith multiline message")
        
        # Serialize and check
        serialized = commit.serialize()
        self.assertEqual(serialized, commit_data)

    def test_object_hash(self):
        content = b"test content"
        # We don't pass repo, so it only computes hash without writing
        sha = object_hash(content, b"blob", None)
        
        # Format: "blob 12\0test content"
        import hashlib
        store = b"blob 12\0test content"
        expected_sha = hashlib.sha1(store).hexdigest()
        
        self.assertEqual(sha, expected_sha)

if __name__ == '__main__':
    unittest.main()
