import unittest

from crypto_rsa import (
    decrypt,
    decrypt_int,
    encrypt,
    encrypt_int,
    generate_keys,
)


class RsaTests(unittest.TestCase):
    def test_textbook_vector(self):
        pub = (17, 3233)
        priv = (2753, 3233)
        cipher = encrypt_int(65, pub)
        self.assertEqual(cipher, 2790)
        self.assertEqual(decrypt_int(cipher, priv), 65)

    def test_key_uniqueness_and_size(self):
        pub1, priv1 = generate_keys(512)
        pub2, priv2 = generate_keys(512)
        self.assertNotEqual(pub1, pub2)
        self.assertNotEqual(priv1, priv2)
        self.assertGreaterEqual(pub1[1].bit_length(), 512)

    def test_long_message_roundtrip(self):
        pub, priv = generate_keys(512)
        message = "Blockchain Assignment 2 RSA block test. " * 25
        cipher = encrypt(message, pub)
        self.assertGreater(len(cipher["chunks"]), 1)
        self.assertEqual(decrypt(cipher, priv), message)

    def test_wrong_key_does_not_decrypt(self):
        pub1, priv1 = generate_keys(512)
        _, priv2 = generate_keys(512)
        message = "Secret message for wrong key check"
        cipher = encrypt(message, pub1)
        self.assertEqual(decrypt(cipher, priv1), message)
        self.assertNotEqual(decrypt(cipher, priv2), message)


if __name__ == "__main__":
    unittest.main()