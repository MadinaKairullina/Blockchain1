# Blockchain1 — Assignment 2 (Accounts, Signatures, UTXO & Proof of Stake)

> **Warning (Learning Project Only):** Your keys are small and your code has not been audited. Never use it for real data or real money[cite: 29].
> **AI-assisted / generated modules:** `pos.py`, `transactions.py`, `verify_pos.py`, `pos_cli.py`, and unit tests (`tests/test_rsa.py`, `tests/test_signature.py`, `tests/test_wallet.py`, `tests/test_transactions.py`, `tests/test_pos.py`, `tests/test_verify_pos.py`) contain assistant-drafted lines/scaffolding (see Git history and `PROMPTS.md`; Assignment 1 libraries `hash_func.py` and `tree.py` are imported, not rewritten)[cite: 11, 25, 26, 28, 29].

## Repository & Branch Context

- **Repository:** `https://github.com/MadinaKairullina/Blockchain1.git`[cite: 10, 42]
- **Branch:** `assignment-2` (PoW Assignment 1 remains in `assignment-1`)[cite: 26, 42]
- **Assignment 1 final commit:** `786fb532781e4ff007e8b5d50ae3854efb373e67`
- **Assignment 2 start commit:** `1bcc89ef4126432a6bca5d3ce937f8a18ead38ee`
- **Assignment 2 commit:** `f26c737dcb458faf87a2a09de610662e61b756a0`[cite: 42]

## Project Structure

- `hash_func.py` — custom SHA-256 implementation imported from Assignment 1[cite: 9, 11, 25, 26].
- `tree.py` — `MerkleTree` with `get_proof` and `verify_proof` imported from Assignment 1[cite: 11, 15, 25, 26].
- `crypto_rsa.py` — custom RSA from scratch (512-bit+ modulus, Miller-Rabin primality test, modular exponentiation, extended GCD)[cite: 8, 29].
- `signature.py` — digital signatures (`sign` / `verify`) reusing `hash_func.py` and `crypto_rsa.py`[cite: 12, 29, 30].
- `wallet.py` — account key management (`e:n` addresses, short labels, atomic wallet persistence, UTXO balance calculation)[cite: 17, 27, 30].
- `transactions.py` — transaction types (`genesis`, `faucet`, `reward`, `transfer`, `stake`, `unstake`), canonical signing, and UTXO validation rules[cite: 14, 30, 31].
- `pos.py` — Proof of Stake state (`chain_pos.json`), deterministic stake-weighted validator selection, block signing, and UTXO transitions[cite: 31, 36, 42].
- `verify_pos.py` — full PoS chain replay from an empty UTXO set, signature checks, emission check, and first-error reporting[cite: 32, 37].
- `pos_cli.py` — console client and block/transaction explorer with `View: own work` footer[cite: 32, 42].
- `store.py`, `verify.py`, `cli.py` — retained Assignment 1 PoW modules (`chain.json`)[cite: 6, 7, 11, 13, 16].
- `tests/` — unit tests for RSA, signatures, wallet, transactions, PoS, full verification, and Assignment 1 blockchain[cite: 18, 19, 20, 21, 22, 38, 42].

## Cryptography & Known Limitations

- **Asymmetric algorithm:** RSA implemented from scratch with modulus `>= 512` bits (verified with textbook vector `p=61, q=53, n=3233, e=17, d=2753`, message `65` -> `2790`)[cite: 8, 19, 29].
- **Hash reduction (`h mod n`):** When a SHA-256 digest is larger than or equal to modulus `n`, reducing `h mod n` in both `sign` and `verify` is weaker than full-modulus signing because it shrinks the effective digest space, increases modular collisions/ambiguity on small moduli, and removes proper padding protections (such as PSS/OAEP)[cite: 12, 30].
- **Educational scope:** No network layer, no smart contracts, no audited randomness/side-channel hardening[cite: 25, 29].