import tempfile
import unittest

from hash_func import diff_bits, sha256_hex
from store import append_pending_record, load_store, mine_and_commit
from tree import MerkleTree
from verify import verify_chain


class BlockchainTests(unittest.TestCase):
    def test_sha256_vectors_and_avalanche(self):
        self.assertEqual(
            sha256_hex(""),
            "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        )
        self.assertEqual(
            sha256_hex("abc"),
            "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
        )
        changed, total, _ = diff_bits(sha256_hex("abc"), sha256_hex("abd"))
        self.assertEqual(total, 256)
        self.assertGreater(changed, 0)

    def test_merkle_roots_and_proof(self):
        t2 = MerkleTree(["a", "b"])
        self.assertEqual(
            t2.root,
            "62af5c3cb8da3e4f25061e829ebeea5c7513c54949115b1acc225930a90154da",
        )
        t3 = MerkleTree(["a", "b", "c"])
        self.assertEqual(
            t3.root,
            "0bdf27bf7ec894ca7cadfe491ec1a3ece840f117989e8c5e9bd7086467bf6c38",
        )
        proof = t3.get_proof(1)
        self.assertTrue(MerkleTree.verify_proof("b", proof, t3.root))
        self.assertFalse(MerkleTree.verify_proof("x", proof, t3.root))

    def test_mine_and_detect_tamper(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = f"{tmp}/chain.json"
            append_pending_record("Alice -> Bob: 30", path=path)
            mine_and_commit("Miner1", path=path, target_prefix="00")

            data = load_store(path=path)
            ok, _ = verify_chain(data, target_prefix="00")
            self.assertTrue(ok)

            data["blocks"][1]["records"][1] = "Alice -> Bob: 999"
            ok, msg = verify_chain(data, target_prefix="00")
            self.assertFalse(ok)
            self.assertIn("Block 1", msg)


if __name__ == "__main__":
    unittest.main()