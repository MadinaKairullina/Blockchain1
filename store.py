import json
from datetime import datetime, timezone

from hash_func import sha256_hex
from tree import MerkleTree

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