from copy import deepcopy

from pos import (
    apply_tx_to_utxo,
    compute_pos_block_hash,
    get_validator_stakes,
    select_validator,
)
from signature import verify
from transactions import compute_tx_id, validate_transaction
from tree import MerkleTree
from wallet import parse_address


def verify_pos_chain_full(blocks):
    if not blocks:
        return False, "Block 0: chain is empty"

    utxo_set = {}
    starting_validator = None
    faucet_accounts = set()

    for i, block in enumerate(blocks):
        header = block.get("header", {})
        txs = block.get("transactions", [])
        saved_hash = str(block.get("hash", "")).lower()

        if header.get("index") != i:
            return False, f"Block {i}: wrong block index"

        expected_prev = "" if i == 0 else str(blocks[i - 1].get("hash", "")).lower()
        if str(header.get("prev_hash", "")).lower() != expected_prev:
            return False, f"Block {i}: wrong prev_hash"

        if not txs:
            return False, f"Block {i}: missing transactions"

        tx_ids = [tx.get("id") or compute_tx_id(tx) for tx in txs]
        recomputed_root = MerkleTree(tx_ids).root.lower()
        if str(header.get("merkle_root", "")).lower() != recomputed_root:
            return False, f"Block {i}: wrong merkle_root"

        recomputed_hash = compute_pos_block_hash(header).lower()
        if recomputed_hash != saved_hash:
            return False, f"Block {i}: wrong block hash"

        if i == 0:
            if len(txs) != 1 or txs[0].get("type") != "genesis":
                return False, "Block 0: genesis block must contain only one genesis tx"
            outputs = txs[0].get("outputs", [])
            if len(outputs) != 1 or outputs[0].get("amount") != 50 or not outputs[0].get("locked"):
                return False, "Block 0: genesis must give 50 locked coins to one validator"
            starting_validator = outputs[0]["address"]
            apply_tx_to_utxo(txs[0], utxo_set)
            continue

        expected_validator = select_validator(utxo_set, expected_prev, i)
        block_validator = header.get("validator")
        if block_validator != expected_validator:
            return False, f"Block {i}: wrong validator"

        block_sig = header.get("signature")
        if block_sig is None or not verify(saved_hash, block_sig, parse_address(block_validator)):
            return False, f"Block {i}: wrong block signature"

        reward_count = 0
        batch_spent = set()

        for tx in txs:
            tx_type = tx.get("type")

            if tx_type == "genesis":
                return False, f"Block {i}: unexpected genesis transaction"

            if tx_type == "faucet":
                outs = tx.get("outputs", [])
                if tx.get("inputs") or len(outs) != 1 or outs[0].get("amount") != 100 or outs[0].get("locked"):
                    return False, f"Block {i}: invalid faucet transaction"
                recipient = outs[0]["address"]
                if recipient == starting_validator:
                    return False, f"Block {i}: starting validator cannot receive faucet"
                if recipient in faucet_accounts:
                    return False, f"Block {i}: duplicate faucet for account"
                faucet_accounts.add(recipient)
                apply_tx_to_utxo(tx, utxo_set)
                continue

            if tx_type == "reward":
                outs = tx.get("outputs", [])
                if tx.get("inputs") or len(outs) != 1 or outs[0].get("amount") != 10 or outs[0].get("locked"):
                    return False, f"Block {i}: invalid reward transaction"
                if outs[0]["address"] != block_validator:
                    return False, f"Block {i}: reward sent to wrong validator"
                reward_count += 1
                apply_tx_to_utxo(tx, utxo_set)
                continue

            for inp in tx.get("inputs", []):
                key = (inp["tx_id"], inp["index"])
                if key in batch_spent:
                    return False, f"Block {i}: double spend"

            total_locked_after = None
            if tx_type == "unstake":
                sim = deepcopy(utxo_set)
                apply_tx_to_utxo(tx, sim)
                total_locked_after = sum(get_validator_stakes(sim).values())

            sender_addr = None
            if tx.get("inputs"):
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

        if reward_count != 1:
            return False, f"Block {i}: expected exactly 1 reward transaction"

    expected_total = 50 + 100 * len(faucet_accounts) + 10 * (len(blocks) - 1)
    actual_total = sum(int(u["amount"]) for u in utxo_set.values())
    if actual_total != expected_total:
        return False, f"Block {len(blocks) - 1}: total coins mismatch ({actual_total} != {expected_total})"

    return True, "PoS blockchain is valid"