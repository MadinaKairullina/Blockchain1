import tempfile
import unittest
from pathlib import Path

from wallet import (
    compute_balance,
    create_account,
    load_wallet,
    parse_address,
    short_label,
)


class WalletTests(unittest.TestCase):
    def test_create_accounts_and_persist_keys(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            wallet_path = Path(tmpdir) / "wallet.json"

            alice = create_account(wallet_path, "Alice", bits=512)
            bob = create_account(wallet_path, "Bob", bits=512)

            self.assertNotEqual(alice["address"], bob["address"])
            self.assertEqual(parse_address(alice["address"]), tuple(alice["public_key"]))
            self.assertEqual(parse_address(bob["address"]), tuple(bob["public_key"]))

            loaded = load_wallet(wallet_path)
            self.assertEqual(loaded["accounts"]["Alice"]["private_key"], alice["private_key"])
            self.assertEqual(loaded["accounts"]["Bob"]["private_key"], bob["private_key"])

            with self.assertRaises(ValueError):
                create_account(wallet_path, "Alice", bits=512)

    def test_short_label_format(self):
        addr = "65537:12345678901234567890"
        label = short_label("Alice", addr)
        self.assertTrue(label.startswith("Alice ("))
        self.assertIn("...", label)
        self.assertTrue(label.endswith(")"))

    def test_compute_balance_available_and_locked(self):
        alice_addr = "65537:111111"
        bob_addr = "65537:222222"

        utxo_set = {
            "tx1:0": {"address": alice_addr, "amount": 100, "locked": False},
            "tx2:0": {"address": alice_addr, "amount": 30, "locked": False},
            "tx3:0": {"address": alice_addr, "amount": 50, "locked": True},
            "tx4:0": {"address": bob_addr, "amount": 100, "locked": False},
        }

        alice_bal = compute_balance(alice_addr, utxo_set)
        self.assertEqual(alice_bal, {"available": 130, "locked": 50})

        bob_bal = compute_balance(bob_addr, utxo_set)
        self.assertEqual(bob_bal, {"available": 100, "locked": 0})


if __name__ == "__main__":
    unittest.main()