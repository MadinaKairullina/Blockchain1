from copy import deepcopy
import unittest

from crypto_rsa import generate_keys
from pos import compute_pos_block_hash, create_genesis_state, produce_block
from signature import sign
from transactions import build_faucet_tx, compute_tx_id, sign_transaction
from tree import MerkleTree
from verify_pos import verify_pos_chain_full
from wallet import format_address


def _resign_block(block, validator_priv):
    tx_ids = [tx["id"] for tx in block["transactions"]]
    block["header"]["merkle_root"] = MerkleTree(tx_ids).root
    block["hash"] = compute_pos_block_hash(block["header"])
    block["header"]["signature"] = sign(block["hash"], validator_priv)


class VerifyPosFullTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.v_pub, cls.v_priv = generate_keys(512)
        cls.a_pub, cls.a_priv = generate_keys(512)
        cls.b_pub, cls.b_priv = generate_keys(512)
        cls.v_addr = format_address(cls.v_pub)
        cls.a_addr = format_address(cls.a_pub)
        cls.b_addr = format_address(cls.b_pub)

    def _build_sample_chain(self):
        state = create_genesis_state(self.v_addr, initial_stake=50)

        faucet_a = build_faucet_tx(self.a_addr, amount=100)
        faucet_b = build_faucet_tx(self.b_addr, amount=100)
        state["pending_txs"].extend([faucet_a, faucet_b])
        b1, _ = produce_block(state, reward=10, timestamp=1700000010)
        b1["header"]["signature"] = sign(b1["hash"], self.v_priv)

        tx = {
            "type": "transfer",
            "inputs": [{"tx_id": faucet_a["id"], "index": 0}],
            "outputs": [
                {"address": self.b_addr, "amount": 30, "locked": False},
                {"address": self.a_addr, "amount": 70, "locked": False},
            ],
            "note": "lunch",
            "timestamp": 1700000020,
            "signature": None,
        }
        tx["id"] = compute_tx_id(tx)
        tx["signature"] = sign_transaction(tx, self.a_priv)
        state["pending_txs"].append(tx)
        b2, _ = produce_block(state, reward=10, timestamp=1700000030)
        b2["header"]["signature"] = sign(b2["hash"], self.v_priv)
        return state

    def test_valid_full_chain(self):
        state = self._build_sample_chain()
        ok, msg = verify_pos_chain_full(state["blocks"])
        self.assertTrue(ok, msg)

    def test_attack_changed_amount(self):
        state = self._build_sample_chain()
        tampered = deepcopy(state["blocks"])
        tampered[2]["transactions"][0]["outputs"][0]["amount"] = 999
        ok, msg = verify_pos_chain_full(tampered)
        self.assertFalse(ok)
        self.assertIn("Block 2", msg)

    def test_attack_double_spend(self):
        state = self._build_sample_chain()
        tampered = deepcopy(state["blocks"])
        first_tx = tampered[2]["transactions"][0]
        dup_tx = deepcopy(first_tx)
        dup_tx["note"] = "dup"
        dup_tx["id"] = compute_tx_id(dup_tx)
        dup_tx["signature"] = sign_transaction(dup_tx, self.a_priv)
        tampered[2]["transactions"].insert(1, dup_tx)
        _resign_block(tampered[2], self.v_priv)

        ok, msg = verify_pos_chain_full(tampered)
        self.assertFalse(ok)
        self.assertIn("Block 2", msg)

    def test_attack_forged_signature(self):
        state = self._build_sample_chain()
        tampered = deepcopy(state["blocks"])
        tampered[2]["transactions"][0]["signature"] ^= 1
        _resign_block(tampered[2], self.v_priv)

        ok, msg = verify_pos_chain_full(tampered)
        self.assertFalse(ok)
        self.assertIn("Block 2", msg)

    def test_attack_wrong_validator(self):
        state = self._build_sample_chain()
        tampered = deepcopy(state["blocks"])
        tampered[2]["header"]["validator"] = self.b_addr
        _resign_block(tampered[2], self.b_priv)

        ok, msg = verify_pos_chain_full(tampered)
        self.assertFalse(ok)
        self.assertIn("wrong validator", msg)


if __name__ == "__main__":
    unittest.main()