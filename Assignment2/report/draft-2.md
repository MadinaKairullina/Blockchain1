# Report — Blockchain Technologies 1: Assignment 2

> **Statement of contribution:** I completed Assignment 2 individually as a learning project on top of my Assignment 1 libraries (`hash_func.py` and `tree.py`), with AI assistance used for scaffolding, test drafting, PoS/verification/CLI helpers, and documentation wording as recorded in `PROMPTS.md` and Git commits. Core cryptographic math (`crypto_rsa.py`), signing logic (`signature.py`), and defense explanations are my responsibility.

## 1. Git Repository & Commit Hashes

- **Repository:** `https://github.com/MadinaKairullina/Blockchain1.git`
- **Branch:** `assignment-2` (PoW Assignment 1 remains in `assignment-1`)
- **Assignment 1 final commit:** `786fb532781e4ff007e8b5d50ae3854efb373e67`
- **Assignment 2 start commit:** `1bcc89ef4126432a6bca5d3ce937f8a18ead38ee`
- **Assignment 2 commit prior to final docs/report:** `f26c737dcb458faf87a2a09de610662e61b756a0`
- **Final graded commit (fill after final push and do not rewrite history):** `<FINAL_ASSIGNMENT_2_COMMIT_HASH>`

### Commit History Commands (attach outputs in final PDF)

```powershell
git shortlog -sn
git log --oneline -n 25
```

## 2. Contribution by Task

| Task | Done by me | Done by others / tools | Commits |
| :--- | :--- | :--- | :--- |
| 1. Asymmetric encryption | RSA from scratch (512-bit+, Miller-Rabin, modular exponentiation, extended GCD, chunked encrypt/decrypt) | Test/review assistance in `tests/test_rsa.py` | `1bcc89ef...` .. `f26c737d...` |
| 2. Digital signature | `sign` / `verify` reusing `hash_func.py` and `crypto_rsa.py` | Test/review assistance in `tests/test_signature.py` | `1bcc89ef...` .. `f26c737d...` |
| 3. Accounts and wallets | `e:n` addresses, short labels, wallet persistence, UTXO balance calculation | Scaffolding and test checks in `wallet.py` / `tests/test_wallet.py` | `80e7f05e...` |
| 4. Transactions and UTXO | 6 transaction types (`genesis`, `faucet`, `reward`, `transfer`, `stake`, `unstake`), canonical signing, 8 rejection rules | Scaffolding and test checks in `transactions.py` / `tests/test_transactions.py` | `57bd5ee1...` |
| 5. Proof of Stake | Isolated `chain_pos.json`, stake-weighted validator selection, block signature (`initial_stake=50`, `reward=10`) | Scaffolding and tests in `pos.py` / `tests/test_pos.py` | `87afbf4a...` |
| 6. Full verification | UTXO replay from genesis, emission check, first-error reporting | Verification/attack test scaffolding in `verify_pos.py` / `tests/test_verify_pos.py` | `856ee7e3...` |
| 7. Console client & explorer | CLI integration, explorer views, `View: own work` footer, 100-block run | CLI layout/drafting in `pos_cli.py`, `README.md`, `PROMPTS.md` | `f26c737d...` + final docs commit |

## 3. Screenshots (Real Runs Only)

Attach real, unedited screenshots in the final PDF covering:

1. **Three accounts with available and locked balances** — `Victor` (`available: 30`, `locked: 50`), `Alice` (`available: 70`, `locked: 0`), `Bob` (`available: 30`, `locked: 100`), footer `View: own work`.
   - File: `screenshots/01_accounts_balances.png`
2. **Three transactions between them** — lookup by ID (`confirmed`, block 1, `faucet`) and `Bob` transaction history (`faucet`, `transfer`, `stake`), footer `View: own work`.
   - File: `screenshots/02_transactions_lookup.png`
3. **Blocks opened in the explorer** — block `1` details (index, timestamp, hash, `prev_hash`, Merkle root, validator public key, signature, transactions), footer `View: own work`.
   - File: `screenshots/03_block_explorer.png`
4. **Two clients on the same file, valid verification, and detected attack** — side-by-side terminals on `demo_chain_pos.json`, `PoS blockchain is valid`, and copy-based attack detection (`False Block 3: Invalid transaction signature`).
   - File: `screenshots/04_two_clients_verify_attack.png`
5. **100-block PoS experiment (50 / 30 / 20)** — observed validator block shares `51%`, `30%`, and `19%`.
   - File: `screenshots/05_pos_100_blocks.png`

## 4. Feature Breakdowns

### Task 1. Asymmetric encryption
- **Code snippet:** `crypto_rsa.py` (lines `<start>-<end>`: `generate_keys`, `mod_exp`, `is_probable_prime`, `encrypt`, `decrypt`).
- **Written by:** Me (with AI review/tests).
- **Use of tools:** Asked for RSA verification checks and unit test structure.
- **Explanation:** Implements RSA key generation, modular exponentiation, Miller-Rabin primality testing, and chunked encryption/decryption without external cryptographic libraries. It serves as the cryptographic base reused by digital signatures and account addresses.

### Task 2. Digital signature
- **Code snippet:** `signature.py` (lines `1-25`: `_message_hash_int`, `sign`, `verify`).
- **Written by:** Me (with AI review/tests).
- **Use of tools:** Asked for signature edge-case tests (`tests/test_signature.py`).
- **Explanation:** Hashes messages with the Assignment 1 SHA-256 library and applies RSA private/public operations. When a digest is larger than or equal to modulus `n`, reducing `h mod n` in both functions is weaker than full-modulus signing because it shrinks the digest space and removes padding protections.

### Task 3. Accounts and wallets
- **Code snippet:** `wallet.py` (lines `<start>-<end>`: `format_address`, `create_account`, `compute_balance`).
- **Written by:** Both (AI scaffolding + my adjustments).
- **Use of tools:** Asked for atomic wallet saving and UTXO balance helper structure.
- **Explanation:** Keeps private keys in a separate wallet file while deriving public addresses and computing `available` and `locked` balances directly from UTXOs. This avoids storing mutable balance fields inside the shared blockchain file.

### Task 4. Transactions and UTXO
- **Code snippet:** `transactions.py` (lines `<start>-<end>`: `canonical_payload`, `compute_tx_id`, `validate_transaction`).
- **Written by:** Both (AI scaffolding + my validation rules).
- **Use of tools:** Asked for canonical payload signing and rejection-case unit tests.
- **Explanation:** Signs the full transaction payload (`type`, inputs, outputs, `note`, `timestamp`) and checks UTXO ownership, double-spending, positive integer amounts, lock constraints, and non-zero remaining stake on `unstake`. Rejecting invalid transactions before block inclusion protects the pending queue.

### Task 5. Proof of Stake
- **Code snippet:** `pos.py` (lines `<start>-<end>`: `select_validator`, `produce_block`, `create_genesis_state`).
- **Written by:** Both (AI scaffolding + PoS parameters `initial_stake=50`, `reward=10`, block signing).
- **Use of tools:** Asked for deterministic stake-weighted selection and `chain_pos.json` persistence.
- **Explanation:** Replaces PoW mining with deterministic stake-weighted validator selection computed from `prev_hash` and the block index, then signs the block hash with the validator key. In the 100-block `50 / 30 / 20` experiment, validator shares were `51%`, `30%`, and `19%`.

### Task 6. Full verification
- **Code snippet:** `verify_pos.py` (lines `<start>-<end>`: `verify_pos_chain_full`).
- **Written by:** Both (AI scaffolding + attack test suite).
- **Use of tools:** Asked for full PoS replay checks and copy-based attack tests.
- **Explanation:** Starts from an empty UTXO set and replays every block from genesis, validating indices, previous hashes, Merkle roots, block hashes, validator turns, block signatures, faucet/reward counts, and total coin emission. On tampering, it reports the first failing block and reason.

### Task 7. Console client and explorer
- **Code snippet:** `pos_cli.py` (lines `<start>-<end>`: main menu, tx lookup, `View: own work` footer).
- **Written by:** Both (AI CLI structure + integration with wallet/PoS modules).
- **Use of tools:** Asked for CLI explorer commands and status footer formatting.
- **Explanation:** Provides account creation with faucet queuing, balances, transfers, staking, unstaking, block creation, block inspection, transaction lookup (`waiting` / `confirmed`), and full verification over a shared chain file. Every screen ends with `View: own work`.

## 5. Statement of Contribution (Repeat)

> **Statement of contribution:** I completed Assignment 2 individually as a learning project on top of my Assignment 1 libraries (`hash_func.py` and `tree.py`), with AI assistance used for scaffolding, test drafting, PoS/verification/CLI helpers, and documentation wording as recorded in `PROMPTS.md` and Git commits. Core cryptographic math (`crypto_rsa.py`), signing logic (`signature.py`), and defense explanations are my responsibility.