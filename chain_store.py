import json
import os
from datetime import datetime, timezone

from hash_engine import sha256_hex
from merkle_tree import MerkleTree


def utc_now_iso():
    return datetime.now(timezone.utc).isoformat()


def header_payload(header):
    ordered = {
        "index": header["index"],
        "timestamp": header["timestamp"],
        "prev_hash": header["prev_hash"],
        "merkle_root": header["merkle_root"],
        "miner": header["miner"],
        "nonce": header["nonce"],
    }
    return json.dumps(ordered, sort_keys=True, separators=(",", ":"))


def compute_block_hash(header):
    return sha256_hex(header_payload(header))


def create_genesis_block(message="Genesis block", miner="system"):
    records = [message]
    tree = MerkleTree(records)
    header = {
        "index": 0,
        "timestamp": utc_now_iso(),
        "prev_hash": "0" * 64,
        "merkle_root": tree.root,
        "miner": miner,
        "nonce": 0,
    }
    return {
        "header": header,
        "hash": compute_block_hash(header),
        "records": records,
    }


def make_block(index, prev_hash, records, miner, nonce=0, timestamp=None):
    if not records:
        raise ValueError("Block must contain at least one record")
    tree = MerkleTree(records)
    header = {
        "index": index,
        "timestamp": timestamp or utc_now_iso(),
        "prev_hash": prev_hash,
        "merkle_root": tree.root,
        "miner": miner,
        "nonce": nonce,
    }
    return {
        "header": header,
        "hash": compute_block_hash(header),
        "records": list(records),
    }


def mine_header_nonce(header, target_prefix="00"):
    nonce = 0
    while True:
        candidate = dict(header)
        candidate["nonce"] = nonce
        block_hash = compute_block_hash(candidate)
        if block_hash.startswith(target_prefix):
            return nonce, block_hash
        nonce += 1


def mine_next_block(prev_block, pending_records, miner, target_prefix="00"):
    records = [f"reward -> {miner}: 50"] + list(pending_records)
    tree = MerkleTree(records)
    header = {
        "index": prev_block["header"]["index"] + 1,
        "timestamp": utc_now_iso(),
        "prev_hash": prev_block["hash"],
        "merkle_root": tree.root,
        "miner": miner,
        "nonce": 0,
    }
    nonce, block_hash = mine_header_nonce(header, target_prefix=target_prefix)
    header["nonce"] = nonce
    return {
        "header": header,
        "hash": block_hash,
        "records": records,
    }

def verify_chain(blocks, target_prefix="00"):
    if not blocks:
        return False, "Block 0: missing genesis block"

    for i, block in enumerate(blocks):
        header = block.get("header", {})
        records = block.get("records", [])

        if header.get("index") != i:
            return False, f"Block {i}: wrong block number"

        if i == 0:
            if header.get("prev_hash") != "0" * 64:
                return False, "Block 0: wrong previous hash"
        else:
            prev_hash = blocks[i - 1].get("hash")
            if header.get("prev_hash") != prev_hash:
                return False, f"Block {i}: wrong previous hash"

        if not records:
            return False, f"Block {i}: empty records"

        expected_root = MerkleTree(records).root
        if header.get("merkle_root") != expected_root:
            return False, f"Block {i}: wrong Merkle root"

        expected_hash = compute_block_hash(header)
        if block.get("hash") != expected_hash:
            return False, f"Block {i}: wrong block hash"

        if i > 0 and not str(block.get("hash", "")).startswith(target_prefix):
            return False, f"Block {i}: hash does not start with {target_prefix}"

    return True, "Blockchain is valid"



class SharedChainStore:
    def __init__(self, path="blockchain.json", genesis_message="Genesis block"):
        self.path = path
        self.genesis_message = genesis_message

    def load(self):
        if not os.path.exists(self.path):
            state = {
                "blocks": [create_genesis_block(self.genesis_message)],
                "pending_records": [],
            }
            self.save(state)
            return state

        with open(self.path, "r", encoding="utf-8") as f:
            return json.load(f)

    def save(self, state):
        tmp_path = f"{self.path}.tmp"
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(state, f, indent=2, ensure_ascii=False)
        os.replace(tmp_path, self.path)

    def add_record(self, record):
        state = self.load()
        state["pending_records"].append(record)
        self.save(state)
        return state

    def append_block(self, records, miner, nonce=0):
        state = self.load()
        prev_block = state["blocks"][-1]
        block = make_block(
            index=prev_block["header"]["index"] + 1,
            prev_hash=prev_block["hash"],
            records=records,
            miner=miner,
            nonce=nonce,
        )
        state["blocks"].append(block)
        self.save(state)
        return block

    def mine_pending(self, miner, target_prefix="00"):
        state = self.load()
        prev_block = state["blocks"][-1]
        block = mine_next_block(
            prev_block=prev_block,
            pending_records=state["pending_records"],
            miner=miner,
            target_prefix=target_prefix,
        )
        state["blocks"].append(block)
        state["pending_records"] = []
        self.save(state)
        return block