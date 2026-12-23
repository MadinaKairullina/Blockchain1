import json
import os
import sys
import tempfile
from datetime import datetime, timezone

from hash_func import sha256_hex
from tree import MerkleTree

DEFAULT_CHAIN_PATH = "chain.json"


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


def make_genesis_block(message="Genesis block", miner="genesis"):
    return make_block(
        index=0,
        prev_hash="",
        records=[message],
        miner=miner,
        nonce=0,
    )


def save_store(data, path=DEFAULT_CHAIN_PATH):
    abs_path = os.path.abspath(path)
    directory = os.path.dirname(abs_path)
    os.makedirs(directory, exist_ok=True)
    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=directory,
            prefix=f".{os.path.basename(abs_path)}.",
            suffix=".tmp",
            delete=False,
        ) as f:
            tmp_path = f.name
            json.dump(data, f, indent=2, ensure_ascii=False)
        os.replace(tmp_path, abs_path)
    except Exception:
        if tmp_path and os.path.exists(tmp_path):
            os.remove(tmp_path)
        raise


def load_store(path=DEFAULT_CHAIN_PATH, genesis_message="Genesis block"):
    if not os.path.exists(path):
        data = {
            "blocks": [make_genesis_block(message=genesis_message)],
            "pending_records": [],
        }
        save_store(data, path=path)
        return data

    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError as exc:
        print(
            f"Warning: {path} is corrupted ({exc}). Not overwriting file.",
            file=sys.stderr,
        )
        return {"blocks": [], "pending_records": []}
    except OSError as exc:
        print(f"Warning: cannot read {path} ({exc}).", file=sys.stderr)
        return {"blocks": [], "pending_records": []}

    if not isinstance(data, dict):
        data = {}

    blocks = data.get("blocks")
    if not isinstance(blocks, list) or len(blocks) == 0:
        blocks = [make_genesis_block(message=genesis_message)]
        data["blocks"] = blocks
        data["pending_records"] = (
            list(data["pending_records"])
            if isinstance(data.get("pending_records"), list)
            else []
        )
        save_store(data, path=path)
        return data

    if not isinstance(data.get("pending_records"), list):
        data["pending_records"] = []

    return data


def append_pending_record(record, path=DEFAULT_CHAIN_PATH, genesis_message="Genesis block"):
    data = load_store(path=path, genesis_message=genesis_message)
    if not isinstance(data.get("pending_records"), list):
        data["pending_records"] = []
    data["pending_records"].append(str(record))
    save_store(data, path=path)
    return data


def mine_header_nonce(header, target_prefix="00"):
    prefix = target_prefix.lower()
    nonce = 0
    while True:
        candidate = dict(header)
        candidate["nonce"] = nonce
        block_hash = compute_block_hash(candidate).lower()
        if block_hash.startswith(prefix):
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


def mine_and_commit(
    miner,
    path=DEFAULT_CHAIN_PATH,
    genesis_message="Genesis block",
    target_prefix="00",
):
    data = load_store(path=path, genesis_message=genesis_message)
    blocks = data.get("blocks", [])
    if not blocks:
        raise RuntimeError(f"Cannot mine: {path} has no valid blocks.")

    prev_block = blocks[-1]
    pending = list(data.get("pending_records", []))

    block = mine_next_block(
        prev_block=prev_block,
        pending_records=pending,
        miner=miner,
        target_prefix=target_prefix,
    )

    blocks.append(block)
    data["blocks"] = blocks
    data["pending_records"] = []
    save_store(data, path=path)

    header = block["header"]
    print(f"Block: {header['index']}")
    print(f"Records: {len(block['records'])}")
    print(f"Merkle root: {header['merkle_root']}")
    print(f"Nonce: {header['nonce']}")
    print(f"Hash: {block['hash']}")
    return block
