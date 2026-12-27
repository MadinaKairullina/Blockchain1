import json
import os
import tempfile
import time
from copy import deepcopy

from hash_func import sha256_hex
from transactions import compute_tx_id, validate_transaction
from tree import MerkleTree

DEFAULT_POS_PATH = "chain_pos.json"


def _canonical_header_payload(header):
    ordered = {
        "index": header["index"],
        "timestamp": header["timestamp"],
        "prev_hash": header["prev_hash"],
        "merkle_root": header["merkle_root"],
        "validator": header["validator"],
        "tx_count": header["tx_count"],
    }
    return json.dumps(ordered, sort_keys=True, separators=(",", ":"))


def compute_pos_block_hash(header):
    return sha256_hex(_canonical_header_payload(header))


def get_validator_stakes(utxo_set):
    stakes = {}
    for utxo in utxo_set.values():
        if not utxo.get("locked"):
            continue
        addr = utxo["address"]
        stakes[addr] = stakes.get(addr, 0) + int(utxo["amount"])
    return {addr: amt for addr, amt in stakes.items() if amt > 0}


def select_validator(utxo_set, prev_hash, index):
    stakes = get_validator_stakes(utxo_set)
    if not stakes:
        raise ValueError("No active validators with locked stake")

    ordered = sorted(stakes.items(), key=lambda item: item[0])
    total = sum(amount for _, amount in ordered)
    seed_payload = json.dumps(
        {"prev_hash": prev_hash, "index": index, "stakes": ordered},
        sort_keys=True,
        separators=(",", ":"),
    )
    seed_int = int(sha256_hex(seed_payload), 16)
    ticket = seed_int % total

    acc = 0
    for addr, amount in ordered:
        acc += amount
        if ticket < acc:
            return addr
    return ordered[-1][0]


def apply_tx_to_utxo(tx, utxo_set):
    tx_type = tx.get("type")
    for inp in tx.get("inputs", []):
        utxo_set.pop(f"{inp['tx_id']}:{inp['index']}", None)

    tx_id = tx.get("id") or compute_tx_id(tx)
    for idx, out in enumerate(tx.get("outputs", [])):
        locked = bool(out.get("locked", False))
        if tx_type == "stake":
            locked = True
        elif tx_type in {"faucet", "reward", "transfer", "unstake"}:
            locked = bool(out.get("locked", False)) if tx_type == "unstake" else False
        utxo_set[f"{tx_id}:{idx}"] = {
            "address": out["address"],
            "amount": int(out["amount"]),
            "locked": locked,
        }


def create_genesis_state(validator_address, initial_stake=100, timestamp=1700000000):
    if initial_stake <= 0:
        raise ValueError("Initial stake must be positive")

    genesis_tx = {
        "type": "genesis",
        "inputs": [],
        "outputs": [{"address": validator_address, "amount": initial_stake, "locked": True}],
        "note": "genesis stake",
        "timestamp": timestamp,
        "signature": None,
    }
    genesis_tx["id"] = compute_tx_id(genesis_tx)

    utxo_set = {}
    apply_tx_to_utxo(genesis_tx, utxo_set)

    tx_ids = [genesis_tx["id"]]
    merkle_root = MerkleTree(tx_ids).root
    header = {
        "index": 0,
        "timestamp": timestamp,
        "prev_hash": "",
        "merkle_root": merkle_root,
        "validator": validator_address,
        "tx_count": 1,
    }
    genesis_block = {
        "header": header,
        "hash": compute_pos_block_hash(header),
        "validator": validator_address,
        "transactions": [genesis_tx],
    }
    return {
        "blocks": [genesis_block],
        "pending_txs": [],
        "utxo_set": utxo_set,
    }


def save_pos_store(state, path=DEFAULT_POS_PATH):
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
        ) as handle:
            tmp_path = handle.name
            json.dump(state, handle, indent=2)
        os.replace(tmp_path, abs_path)
    except Exception:
        if tmp_path and os.path.exists(tmp_path):
            os.remove(tmp_path)
        raise


def load_pos_store(path=DEFAULT_POS_PATH):
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def produce_block(state, validator_address=None, reward=0, timestamp=None):
    blocks = state.get("blocks", [])
    if not blocks:
        raise ValueError("Chain has no genesis block")

    prev_block = blocks[-1]
    next_index = prev_block["header"]["index"] + 1
    prev_hash = prev_block["hash"]

    utxo_copy = deepcopy(state.get("utxo_set", {}))
    chosen_validator = validator_address or select_validator(utxo_copy, prev_hash, next_index)

    accepted_txs = []
    rejected = []
    batch_spent = set()

    for tx in state.get("pending_txs", []):
        tx_type = tx.get("type")
        conflict = any(
            (inp["tx_id"], inp["index"]) in batch_spent
            for inp in tx.get("inputs", [])
        )
        if conflict:
            rejected.append((tx.get("id"), "Intra-block double spend"))
            continue

        total_locked_after = None
        if tx_type == "unstake":
            sim_utxo = deepcopy(utxo_copy)
            apply_tx_to_utxo(tx, sim_utxo)
            total_locked_after = sum(get_validator_stakes(sim_utxo).values())

        sender_addr = None
        if tx_type not in {"genesis", "faucet", "reward"} and tx.get("inputs"):
            first_inp = tx["inputs"][0]
            first_utxo = utxo_copy.get(f"{first_inp['tx_id']}:{first_inp['index']}")
            if first_utxo:
                sender_addr = first_utxo["address"]

        ok, reason = validate_transaction(
            tx,
            utxo_set=utxo_copy,
            pending_txs=[],
            sender_address=sender_addr,
            total_locked_after_check=total_locked_after,
        )
        if not ok:
            rejected.append((tx.get("id"), reason))
            continue

        for inp in tx.get("inputs", []):
            batch_spent.add((inp["tx_id"], inp["index"]))
        apply_tx_to_utxo(tx, utxo_copy)
        accepted_txs.append(tx)

    if reward and reward > 0:
        reward_tx = {
            "type": "reward",
            "inputs": [],
            "outputs": [{"address": chosen_validator, "amount": int(reward), "locked": False}],
            "note": "block reward",
            "timestamp": int(time.time()) if timestamp is None else timestamp,
            "signature": None,
        }
        reward_tx["id"] = compute_tx_id(reward_tx)
        apply_tx_to_utxo(reward_tx, utxo_copy)
        accepted_txs.append(reward_tx)

    tx_ids = [tx["id"] for tx in accepted_txs] if accepted_txs else [compute_tx_id({
        "type": "empty",
        "inputs": [],
        "outputs": [],
        "note": f"block-{next_index}",
        "timestamp": int(time.time()) if timestamp is None else timestamp,
    })]
    merkle_root = MerkleTree(tx_ids).root
    ts = int(time.time()) if timestamp is None else timestamp
    header = {
        "index": next_index,
        "timestamp": ts,
        "prev_hash": prev_hash,
        "merkle_root": merkle_root,
        "validator": chosen_validator,
        "tx_count": len(accepted_txs),
    }
    block = {
        "header": header,
        "hash": compute_pos_block_hash(header),
        "validator": chosen_validator,
        "transactions": accepted_txs,
    }

    state["blocks"].append(block)
    state["utxo_set"] = utxo_copy
    state["pending_txs"] = []
    return block, rejected


def verify_pos_chain(blocks):
    if not blocks:
        return False, "PoS chain is empty"

    utxo_set = {}
    for i, block in enumerate(blocks):
        header = block.get("header", {})
        txs = block.get("transactions", [])
        if header.get("index") != i:
            return False, f"Block {i}: wrong index"

        expected_prev = "" if i == 0 else blocks[i - 1]["hash"]
        if header.get("prev_hash") != expected_prev:
            return False, f"Block {i}: wrong prev_hash"

        if i > 0:
            expected_validator = select_validator(utxo_set, expected_prev, i)
            if header.get("validator") != expected_validator:
                return False, f"Block {i}: unexpected validator"

        if i == 0:
            for tx in txs:
                apply_tx_to_utxo(tx, utxo_set)
        else:
            batch_spent = set()
            for tx in txs:
                tx_type = tx.get("type")
                if any((inp["tx_id"], inp["index"]) in batch_spent for inp in tx.get("inputs", [])):
                    return False, f"Block {i}: double spend"
                total_locked_after = None
                if tx_type == "unstake":
                    sim = deepcopy(utxo_set)
                    apply_tx_to_utxo(tx, sim)
                    total_locked_after = sum(get_validator_stakes(sim).values())
                sender_addr = None
                if tx_type not in {"genesis", "faucet", "reward"} and tx.get("inputs"):
                    first_inp = tx["inputs"][0]
                    first_utxo = utxo_set.get(f"{first_inp['tx_id']}:{first_inp['index']}")
                    if first_utxo:
                        sender_addr = first_utxo["address"]
                ok, reason = validate_transaction(
                    tx,
                    utxo_set=utxo_set,
                    pending_txs=[],
                    sender_address=sender_addr,
                    total_locked_after_check=total_locked_after,
                )
                if not ok:
                    return False, f"Block {i}: {reason}"
                for inp in tx.get("inputs", []):
                    batch_spent.add((inp["tx_id"], inp["index"]))
                apply_tx_to_utxo(tx, utxo_set)

        tx_ids = [tx["id"] for tx in txs] if txs else [compute_tx_id({
            "type": "empty",
            "inputs": [],
            "outputs": [],
            "note": f"block-{i}",
            "timestamp": header.get("timestamp", 0),
        })]
        if MerkleTree(tx_ids).root != header.get("merkle_root"):
            return False, f"Block {i}: wrong merkle_root"

        if compute_pos_block_hash(header) != block.get("hash"):
            return False, f"Block {i}: wrong block hash"

    return True, "PoS chain is valid"