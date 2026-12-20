# Blockchain1

> **Warning (Learning project only):** This code is simplified and has not been audited. Never use it for real data or real money.

## Project Structure

- `hash_engine.py` — from-scratch SHA-256 implementation (`sha256_bytes`, `sha256_hex`, `diff_bits`), imported by the other modules.
- `merkle_tree.py` — Merkle tree construction, Merkle root calculation, proof generation (`proof_for`), and proof verification (`verify_proof`).
- `chain_store.py` — block structure, genesis block creation, shared JSON file storage (`SharedChainStore`), Proof-of-Work mining (`mine_header_nonce`, `mine_next_block`), and full-chain verification (`verify_chain`).
- `client.py` — interactive console client supporting multiple windows sharing one file.
- `test_blockchain.py` — unit tests covering hashing, Merkle tree, mining, and verification.
- `PROMPTS.md` — log of prompts/requests made during development.

## Algorithm and Known Limits

- **Hash algorithm:** SHA-256 (implemented manually without cryptographic libraries).
- **Proof of Work target:** block hash prefix `"00"` (two hexadecimal zeros) for blocks with index `> 0`.
- **Known limits:**
  - Transactions are plain text records with no digital signatures, keys, or balance checks.
  - No peer-to-peer networking; clients synchronize by reading/writing a shared JSON file on the same machine.
  - Simultaneous mining from two windows at the exact same moment is not handled (no distributed conflict resolution).
  - Do not use SHA-256 directly for password storage in real systems.

## How to Run

Start one or more clients sharing the same file:

```bash
python client.py Miner1 chain.json
python client.py Miner2 chain.json