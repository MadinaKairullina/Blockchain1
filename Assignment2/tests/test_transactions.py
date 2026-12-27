import unittest

from crypto_rsa import generate_keys
from transactions import (
    build_faucet_tx,
    compute_tx_id,
    sign_transaction,
    validate_transaction,
)
from wallet import format_address


class TransactionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.alice_pub, cls.alice_priv = generate_keys(512)
        cls.bob_pub, cls.bob_priv = generate_keys(512)
        cls.alice_addr = format_address(cls.alice_pub)
        cls.bob_addr = format_address(cls.bob_pub)

    def _make_transfer(
        self,
        inputs,
        outputs,
        tx_type="transfer",
        signer_priv=None,
        note="tx",
        timestamp=1700000000,
        tamper_sig=False,
    ):
        tx = {
            "type": tx_type,
            "inputs": inputs,
            "outputs": outputs,
            "note": note,
            "timestamp": timestamp,
            "signature": None,
        }
        tx["id"] = compute_tx_id(tx)
        priv = self.alice_priv if signer_priv is None else signer_priv
        sig = sign_transaction(tx, priv)
        if tamper_sig:
            sig ^= 1
        tx["signature"] = sig
        return tx

    def test_valid_faucet_and_transfer(self):
        faucet_tx = build_faucet_tx(self.alice_addr, amount=100)
        ok, reason = validate_transaction(faucet_tx, utxo_set={})
        self.assertTrue(ok, reason)

        utxo_key = f"{faucet_tx['id']}:0"
        utxo_set = {
            utxo_key: {"address": self.alice_addr, "amount": 100, "locked": False}
        }

        tx = self._make_transfer(
            inputs=[{"tx_id": faucet_tx["id"], "index": 0}],
            outputs=[
                {"address": self.bob_addr, "amount": 40, "locked": False},
                {"address": self.alice_addr, "amount": 60, "locked": False},
            ],
        )
        ok, reason = validate_transaction(
            tx,
            utxo_set=utxo_set,
            sender_address=self.alice_addr,
            sender_public_key=self.alice_pub,
        )
        self.assertTrue(ok, reason)

    def test_reject_missing_or_spent_utxo(self):
        tx = self._make_transfer(
            inputs=[{"tx_id": "missing_tx", "index": 0}],
            outputs=[{"address": self.bob_addr, "amount": 50, "locked": False}],
        )
        ok, reason = validate_transaction(
            tx,
            utxo_set={},
            sender_address=self.alice_addr,
            sender_public_key=self.alice_pub,
        )
        self.assertFalse(ok)
        self.assertIn("Missing or spent UTXO", reason)

    def test_reject_duplicate_and_pending_conflict(self):
        utxo_set = {
            "tx1:0": {"address": self.alice_addr, "amount": 100, "locked": False},
            "tx2:0": {"address": self.alice_addr, "amount": 100, "locked": False},
        }

        dup_tx = self._make_transfer(
            inputs=[
                {"tx_id": "tx1", "index": 0},
                {"tx_id": "tx1", "index": 0},
            ],
            outputs=[{"address": self.bob_addr, "amount": 200, "locked": False}],
        )
        ok, reason = validate_transaction(
            dup_tx,
            utxo_set=utxo_set,
            sender_address=self.alice_addr,
            sender_public_key=self.alice_pub,
        )
        self.assertFalse(ok)
        self.assertIn("Duplicate input", reason)

        pending_tx = {
            "id": "pending_1",
            "inputs": [{"tx_id": "tx1", "index": 0}],
        }
        conflict_tx = self._make_transfer(
            inputs=[{"tx_id": "tx1", "index": 0}],
            outputs=[{"address": self.bob_addr, "amount": 100, "locked": False}],
        )
        ok, reason = validate_transaction(
            conflict_tx,
            utxo_set=utxo_set,
            pending_txs=[pending_tx],
            sender_address=self.alice_addr,
            sender_public_key=self.alice_pub,
        )
        self.assertFalse(ok)
        self.assertIn("already pending", reason)

    def test_reject_foreign_input_owner(self):
        utxo_set = {
            "tx1:0": {"address": self.bob_addr, "amount": 100, "locked": False},
        }
        tx = self._make_transfer(
            inputs=[{"tx_id": "tx1", "index": 0}],
            outputs=[{"address": self.alice_addr, "amount": 100, "locked": False}],
        )
        ok, reason = validate_transaction(
            tx,
            utxo_set=utxo_set,
            sender_address=self.alice_addr,
            sender_public_key=self.alice_pub,
        )
        self.assertFalse(ok)
        self.assertIn("does not belong to sender", reason)

    def test_reject_invalid_signature(self):
        utxo_set = {
            "tx1:0": {"address": self.alice_addr, "amount": 100, "locked": False},
        }
        tx = self._make_transfer(
            inputs=[{"tx_id": "tx1", "index": 0}],
            outputs=[{"address": self.bob_addr, "amount": 100, "locked": False}],
            tamper_sig=True,
        )
        ok, reason = validate_transaction(
            tx,
            utxo_set=utxo_set,
            sender_address=self.alice_addr,
            sender_public_key=self.alice_pub,
        )
        self.assertFalse(ok)
        self.assertIn("Invalid transaction signature", reason)

    def test_reject_invalid_output_amount(self):
        utxo_set = {
            "tx1:0": {"address": self.alice_addr, "amount": 100, "locked": False},
        }
        for bad_amount in (0, -10, 5.5, True):
            tx = self._make_transfer(
                inputs=[{"tx_id": "tx1", "index": 0}],
                outputs=[{"address": self.bob_addr, "amount": bad_amount, "locked": False}],
            )
            ok, reason = validate_transaction(
                tx,
                utxo_set=utxo_set,
                sender_address=self.alice_addr,
                sender_public_key=self.alice_pub,
            )
            self.assertFalse(ok)
            self.assertIn("Invalid output amount", reason)

    def test_reject_input_output_mismatch(self):
        utxo_set = {
            "tx1:0": {"address": self.alice_addr, "amount": 100, "locked": False},
        }
        tx = self._make_transfer(
            inputs=[{"tx_id": "tx1", "index": 0}],
            outputs=[{"address": self.bob_addr, "amount": 90, "locked": False}],
        )
        ok, reason = validate_transaction(
            tx,
            utxo_set=utxo_set,
            sender_address=self.alice_addr,
            sender_public_key=self.alice_pub,
        )
        self.assertFalse(ok)
        self.assertIn("Input/output mismatch", reason)

    def test_reject_locked_utxo_in_transfer_or_stake(self):
        utxo_set = {
            "stake1:0": {"address": self.alice_addr, "amount": 100, "locked": True},
        }
        for tx_type in ("transfer", "stake"):
            tx = self._make_transfer(
                inputs=[{"tx_id": "stake1", "index": 0}],
                outputs=[{"address": self.alice_addr, "amount": 100, "locked": False}],
                tx_type=tx_type,
            )
            ok, reason = validate_transaction(
                tx,
                utxo_set=utxo_set,
                sender_address=self.alice_addr,
                sender_public_key=self.alice_pub,
            )
            self.assertFalse(ok)
            self.assertIn("locked UTXO", reason)

    def test_reject_unstake_leaving_zero_locked(self):
        utxo_set = {
            "stake1:0": {"address": self.alice_addr, "amount": 100, "locked": True},
        }
        tx = self._make_transfer(
            inputs=[{"tx_id": "stake1", "index": 0}],
            outputs=[{"address": self.alice_addr, "amount": 100, "locked": False}],
            tx_type="unstake",
        )
        ok, reason = validate_transaction(
            tx,
            utxo_set=utxo_set,
            sender_address=self.alice_addr,
            sender_public_key=self.alice_pub,
            total_locked_after_check=0,
        )
        self.assertFalse(ok)
        self.assertIn("zero locked coins", reason)


if __name__ == "__main__":
    unittest.main()