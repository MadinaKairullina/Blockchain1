from crypto_rsa import decrypt_int, encrypt_int
from hash_func import sha256_hex


def _message_hash_int(message, modulus):
    digest = sha256_hex(message)
    h = int(digest, 16)
    if modulus <= 0:
        raise ValueError("Modulus must be positive")
    if h >= modulus:
        h %= modulus
    return h


def sign(message, private_key):
    _, modulus = private_key
    h = _message_hash_int(message, modulus)
    return decrypt_int(h, private_key)


def verify(message, signature, public_key):
    _, modulus = public_key
    if not (0 <= signature < modulus):
        return False
    h = _message_hash_int(message, modulus)
    return encrypt_int(signature, public_key) == h