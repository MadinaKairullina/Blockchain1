import secrets

DEFAULT_RSA_BITS = 512
DEFAULT_PUBLIC_EXPONENT = 65537

_SMALL_PRIMES = (
    2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53,
    59, 61, 67, 71, 73, 79, 83, 89, 97, 101, 103, 107, 109, 113, 127,
)


def mod_exp(base, exp, mod):
    if mod <= 0:
        raise ValueError("Modulus must be positive")
    if exp < 0:
        raise ValueError("Exponent must be non-negative")

    result = 1
    current = base % mod
    rem = exp

    while rem > 0:
        if rem & 1:
            result = (result * current) % mod
        current = (current * current) % mod
        rem >>= 1

    return result


def egcd(a, b):
    old_r, r = a, b
    old_s, s = 1, 0
    old_t, t = 0, 1

    while r != 0:
        q = old_r // r
        old_r, r = r, old_r - q * r
        old_s, s = s, old_s - q * s
        old_t, t = t, old_t - q * t

    return old_r, old_s, old_t


def mod_inverse(e, phi):
    g, x, _ = egcd(e, phi)
    if g != 1:
        raise ValueError("Modular inverse does not exist")
    return x % phi


def is_probable_prime(n, rounds=32):
    if n < 2:
        return False
    for p in _SMALL_PRIMES:
        if n == p:
            return True
        if n % p == 0:
            return False

    d = n - 1
    r = 0
    while (d & 1) == 0:
        d >>= 1
        r += 1

    for _ in range(rounds):
        a = secrets.randbelow(n - 3) + 2
        x = mod_exp(a, d, n)
        if x == 1 or x == n - 1:
            continue

        composite = True
        for _ in range(r - 1):
            x = mod_exp(x, 2, n)
            if x == n - 1:
                composite = False
                break
        if composite:
            return False

    return True


def generate_prime(bits):
    if bits < 16:
        raise ValueError("Prime bit length must be at least 16")

    while True:
        candidate = secrets.randbits(bits)
        candidate |= (1 << (bits - 1)) | 1
        if is_probable_prime(candidate):
            return candidate


def generate_keys(bits=DEFAULT_RSA_BITS):
    if bits < 512:
        raise ValueError("RSA modulus must be at least 512 bits for Python")

    half = bits // 2
    other = bits - half

    while True:
        p = generate_prime(half)
        q = generate_prime(other)
        if p == q:
            continue

        n = p * q
        if n.bit_length() < bits:
            continue

        phi = (p - 1) * (q - 1)
        e = DEFAULT_PUBLIC_EXPONENT
        if egcd(e, phi)[0] != 1:
            continue

        d = mod_inverse(e, phi)
        return (e, n), (d, n)


def encrypt_int(m, public_key):
    e, n = public_key
    if not (0 <= m < n):
        raise ValueError("Message integer must satisfy 0 <= m < n")
    return mod_exp(m, e, n)


def decrypt_int(c, private_key):
    d, n = private_key
    if not (0 <= c < n):
        raise ValueError("Cipher integer must satisfy 0 <= c < n")
    return mod_exp(c, d, n)


def encrypt(message, public_key):
    e, n = public_key
    data = message.encode("utf-8") if isinstance(message, str) else bytes(message)
    chunk_size = max(1, (n.bit_length() - 1) // 8)

    chunks = []
    for offset in range(0, len(data), chunk_size):
        part = data[offset:offset + chunk_size]
        value = int.from_bytes(part, "big")
        cipher_val = mod_exp(value, e, n)
        chunks.append({"len": len(part), "c": cipher_val})

    return {"n_bits": n.bit_length(), "chunks": chunks}


def decrypt(ciphertext, private_key, as_text=True):
    d, n = private_key
    chunks = ciphertext["chunks"]
    out = bytearray()

    for item in chunks:
        size = item["len"]
        cipher_val = item["c"]
        plain_val = mod_exp(cipher_val, d, n)
        if plain_val >= (1 << (size * 8)):
            return None if as_text else bytes(out)
        out.extend(plain_val.to_bytes(size, "big"))

    raw = bytes(out)
    if not as_text:
        return raw
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return None


if __name__ == "__main__":
    assert encrypt_int(65, (17, 3233)) == 2790
    assert decrypt_int(2790, (2753, 3233)) == 65

    pub1, priv1 = generate_keys(512)
    pub2, priv2 = generate_keys(512)
    assert pub1 != pub2

    text = "Hello RSA " * 40
    enc = encrypt(text, pub1)
    assert decrypt(enc, priv1) == text
    assert decrypt(enc, priv2) != text
    print("OK: RSA checks passed")