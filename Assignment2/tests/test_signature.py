import unittest

from crypto_rsa import generate_keys
from signature import sign, verify


class SignatureTests(unittest.TestCase):
    def test_valid_signature(self):
        pub, priv = generate_keys(512)
        message = "Alice -> Bob: 30"
        sig = sign(message, priv)
        self.assertTrue(verify(message, sig, pub))

    def test_tampered_message_fails(self):
        pub, priv = generate_keys(512)
        message = "Alice -> Bob: 30"
        sig = sign(message, priv)
        self.assertFalse(verify("Alice -> Bob: 300", sig, pub))

    def test_wrong_public_key_fails(self):
        _, priv_alice = generate_keys(512)
        pub_bob, _ = generate_keys(512)
        message = "Alice -> Bob: 30"
        sig = sign(message, priv_alice)
        self.assertFalse(verify(message, sig, pub_bob))

    def test_corrupted_signature_fails(self):
        pub, priv = generate_keys(512)
        message = "Alice -> Bob: 30"
        sig = sign(message, priv)
        self.assertFalse(verify(message, sig ^ 1, pub))


if __name__ == "__main__":
    unittest.main()