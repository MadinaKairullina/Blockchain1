import tempfile
import unittest
from pathlib import Path

from crypto_rsa import generate_keys
from pos import (
    create_genesis_state,
    get_validator_stakes,
    load_pos_store,
    produce_block,
    save_pos_store,
    select_validator,
    verify_pos_chain,
)
from transactions import compute_tx_id, sign_transaction
from wallet import format_address


class PosTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.v1_pub, cls.v1_priv = generate_keys(512)
        cls.v2_pub, cls.v2_priv = generate_keys(512)
        cls.v1_addr = format_address(cls.v1_pub)
        cls.v2_addr = format_address(cls.v2_pub)

    def test_genesis_stake_selection_and_persistence(self):
        state = create_genesis_state(self.v1_addr, initial_stake=100)
        ok, reason = verify_pos_chain(state["blocks"])
        self.assertTrue(ok, reason)

        validator = select_validator(state["utxo_set"], state["blocks"][-1]["hash"], 1)
        self.assertEqual(validator, self.v1_addr)

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "chain_pos.json"
            save_pos_store(state, path)
            loaded = load_pos_store(path)
            ok, _ = verify_pos_chain(loaded["blocks"])
            self.assertTrue(ok)

    def test_stake_lock_and_reject_unstake_to_zero(self):
        state = create_genesis_state(self.v1_addr, initial_stake=100)
        genesis_tx_id = state["blocks"][0]["transactions"][0]["id"]

        unstake_tx = {
            "type": "unstake",
            "inputs": [{"tx_id": genesis_tx_id, "index": 0}],
            "outputs": [{"address": self.v1_addr, "amount": 100, "locked": False}],
            "note": "unstake all",
            "timestamp": 1700000001,
            "signature": None,
        }
        unstake_tx["id"] = compute_tx_id(unstake_tx)
        unstake_tx["signature"] = sign_transaction(unstake_tx, self.v1_priv)
        state["pending_txs"].append(unstake_tx)

        block, rejected = produce_block(state, reward=0, timestamp=1700000002)
        self.assertEqual(len(block["transactions"]), 0)
        self.assertEqual(len(rejected), 1)
        self.assertIn("zero locked coins", rejected[0][1])
        self.assertEqual(get_validator_stakes(state["utxo_set"]), {self.v1_addr: 100})


    def test_tamper_detection_in_pos_chain(self):
        state = create_genesis_state(self.v1_addr, initial_stake=100)
        produce_block(state, reward=10, timestamp=1700000010)
        ok, _ = verify_pos_chain(state["blocks"])
        self.assertTrue(ok)

        state["blocks"][1]["header"]["validator"] = self.v2_addr
        ok, msg = verify_pos_chain(state["blocks"])
        self.assertFalse(ok)
        self.assertIn("Block 1", msg)


if __name__ == "__main__":
    unittest.main()