import os
import tempfile
import unittest

from chain_store import SharedChainStore, compute_block_hash, create_genesis_block, mine_next_block, verify_chain
from hash_engine import diff_bits, sha256_hex
from merkle_tree import MerkleTree


class TestHashEngine(unittest.TestCase):
    def test_vectors_and_determinism(self):
        vectors = {
            "": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
            "abc": "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
        }
        for text, expected in vectors.items():
            self.assertEqual(sha256_hex(text), expected)
            self.assertEqual(sha256_hex(text), sha256_hex(text))

    def test_bytes_input(self):
        self.assertEqual(sha256_hex(b"abc"), sha256_hex("abc"))

    def test_avalanche_effect(self):
        changed, total, _ = diff_bits(sha256_hex("abc"), sha256_hex("abd"))
        self.assertEqual(total, 256)
        self.assertGreater(changed, 64)
        self.assertLess(changed, 192)


class TestMerkleTree(unittest.TestCase):
    def test_reference_roots(self):
        self.assertEqual(
            MerkleTree(["a", "b"]).root,
            "62af5c3cb8da3e4f25061e829ebeea5c7513c54949115b1acc225930a90154da",
        )
        self.assertEqual(
            MerkleTree(["a", "b", "c"]).root,
            "0bdf27bf7ec894ca7cadfe491ec1a3ece840f117989e8c5e9bd7086467bf6c38",
        )

    def test_single_record_root(self):
        tree = MerkleTree(["only_one"])
        self.assertEqual(tree.root, sha256_hex("only_one"))
        self.assertEqual(tree.proof_for(0), [])
        self.assertTrue(MerkleTree.verify_proof("only_one", [], tree.root))

    def test_merkle_proof_valid_and_tampered(self):
        tree = MerkleTree(["a", "b", "c"])
        proof = tree.proof_for(1)
        self.assertTrue(MerkleTree.verify_proof("b", proof, tree.root))
        self.assertFalse(MerkleTree.verify_proof("x", proof, tree.root))


class TestMiningAndVerification(unittest.TestCase):
    def test_mine_block_with_reward_first(self):
        genesis = create_genesis_block("Genesis")
        block = mine_next_block(genesis, ["Alice -> Bob: 10"], miner="Miner1", target_prefix="00")
        self.assertEqual(block["header"]["index"], 1)
        self.assertEqual(block["header"]["prev_hash"], genesis["hash"])
        self.assertEqual(block["records"][0], "reward -> Miner1: 50")
        self.assertTrue(block["hash"].startswith("00"))
        self.assertEqual(block["hash"], compute_block_hash(block["header"]))

    def test_mine_empty_pending_still_has_reward(self):
        genesis = create_genesis_block("Genesis")
        block = mine_next_block(genesis, [], miner="Miner2", target_prefix="00")
        self.assertEqual(block["records"], ["reward -> Miner2: 50"])
        self.assertTrue(block["hash"].startswith("00"))

    def test_verify_valid_and_tampered_chain(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "chain.json")
            store = SharedChainStore(path=path, genesis_message="Genesis")
            store.add_record("Alice -> Bob: 10")
            store.mine_pending(miner="Miner1", target_prefix="00")
            store.add_record("Bob -> Carol: 5")
            store.mine_pending(miner="Miner2", target_prefix="00")

            state = store.load()
            ok, msg = verify_chain(state["blocks"], target_prefix="00")
            self.assertTrue(ok)
            self.assertEqual(msg, "Blockchain is valid")

            state["blocks"][1]["records"][1] = "Alice -> Bob: 999"
            ok, msg = verify_chain(state["blocks"], target_prefix="00")
            self.assertFalse(ok)
            self.assertIn("Block 1", msg)
            self.assertIn("Merkle root", msg)


if __name__ == "__main__":
    unittest.main()