# PROMPTS.md

Prompt and request log for Assignment 1 and Assignment 2[cite: 10, 28].

## Assignment 1

1. Asked for a step-by-step action plan and explanations in Python for a blockchain assignment (SHA-256 from scratch, deterministic output, test vectors, avalanche effect, Merkle tree, blocks, PoW mining, verification, and console client)[cite: 10].
2. Asked how to create a GitHub branch, link the local VS Code folder to `https://github.com/MadinaKairullina/Blockchain1.git`, and commit tasks step by step[cite: 10].
3. Asked for logic explanations for Tasks 1–5 (SHA-256 avalanche check, `MerkleTree` with `get_proof` / `verify_proof`, atomic `save_store` and `load_store` validation in `store.py`, mining reward and `00` PoW loop)[cite: 10].
4. Asked to review existing code files (`hash_func.py`, `tree.py`, `store.py`, `verify.py`, `cli.py`, `tests/test_blockchain.py`) against assignment requirements and suggest fixes[cite: 10].
5. Asked for templates for `README.md`, `PROMPTS.md`, and `report/draft.md`, plus a checklist of required screenshots[cite: 10].

## Assignment 2

1. Requested implementation guidance and unit tests for RSA (`crypto_rsa.py`), digital signatures (`signature.py`), and wallet/address handling (`wallet.py`) on top of Assignment 1 libraries[cite: 8, 12, 17, 29, 30].
2. Asked for transaction structures, signing, UTXO validation rules (`transactions.py`), and unit tests covering rejection cases[cite: 14, 21, 30, 31].
3. Requested PoS chain logic (`pos.py`) isolated in `chain_pos.json`, stake-weighted validator selection, block signing (`initial_stake=50`, `reward=10`), and tests[cite: 31, 36, 42].
4. Asked for full PoS chain verification (`verify_pos.py`) with UTXO replay, emission checks, and attack tests (changed amount, double spend, forged signature, wrong validator)[cite: 32, 37, 38].
5. Requested the PoS console client/explorer (`pos_cli.py`) with `View: own work` output, 100-block stake distribution check, and updated `README.md` / `PROMPTS.md`[cite: 32, 42].