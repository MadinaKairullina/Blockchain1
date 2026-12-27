# Blockchain1 — Assignment 1

> **Warning (Learning Project Only):** This code is simplified and has not been audited. Never use it for real data or real money.

Files that contain machine-assisted/generated lines: `store.py`, `cli.py`, `tests/test_blockchain.py` (see Git history and `PROMPTS.md` for details).

## Project Structure

- `hash_func.py` — custom SHA-256 implementation from scratch (no cryptographic libraries). Handles `str`, `bytes`, and `bytearray`, includes published test vectors and an avalanche effect check.
- `tree.py` — `MerkleTree` class built on top of `hash_func.sha256_hex`. Implements tree construction (duplicating the last hash on odd levels), `get_proof`, and `verify_proof`.
- `store.py` — block header/body creation, genesis block, atomic JSON persistence (`save_store` with `tempfile.NamedTemporaryFile` + `os.replace`, `load_store` with corruption warning), pending records queue, and Proof of Work mining (`00` hex prefix, reward `50`).
- `verify.py` — full chain verification from the genesis block: sequential indexes, `prev_hash` linkage, Merkle root recalculation, block hash recalculation, and `00` prefix check for mined blocks.
- `cli.py` — console client supporting multiple simultaneous instances sharing the same `chain.json` file.
- `tests/test_blockchain.py` — unit tests for SHA-256 vectors and avalanche effect, Merkle tree roots and proofs, mining, and tamper detection.
- `PROMPTS.md` — log of prompts/requests used while working on the assignment.
- `report/draft.md` — draft of the report explanations.

*Authorship of `MerkleTree` (`tree.py`):* designed and written as a separate module importing `sha256_hex` from `hash_func.py` (with no external libraries).

## Chosen Hash Algorithm

- **SHA-256** implemented manually in `hash_func.py` and imported by all other modules.
- Verified against published vectors:
  - `""` -> `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`
  - `"abc"` -> `ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad`
- Avalanche effect (`"abc"` -> `"abd"`): 122/256 bits changed (47.66%).

## How to Run

Start one or more console clients in separate terminals using the same chain file:

```powershell
python cli.py --miner Miner1 --author "Kairullina Madina" --file chain.json
python cli.py --miner Miner2 --author "Kairullina Madina" --file chain.json