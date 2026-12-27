import json
import time

from hash_func import sha256_hex
from signature import sign, verify
from wallet import parse_address

SYSTEM_TX_TYPES = {"genesis", "faucet", "reward"}


def canonical_payload(tx):
    body = {
        "type": tx["type"],
        "inputs": tx["inputs"],
        "outputs": tx["outputs"],
        "note": tx.get("note", ""),
        "timestamp": tx["timestamp"],
    }
    return json.dumps(body, sort_keys=True, separators=(",", ":"))


def compute_tx_id(tx):
    return sha256_hex(canonical_payload(tx))


def sign_transaction(tx, private_key):
    return sign(canonical_payload(tx), private_key)


def verify_transaction_signature(tx, public_key):
    sig = tx.get("signature")
    if sig is None:
        return False
    return verify(canonical_payload(tx), sig, public_key)


def build_faucet_tx(recipient_address, amount=100, note="faucet"):
    tx = {
        "type": "faucet",
        "inputs": [],
        "outputs": [{"address": recipient_address, "amount": amount, "locked": False}],
        "note": note,
        "timestamp": int(time.time()),
        "signature": None,
    }
    tx["id"] = compute_tx_id(tx)
    return tx


def validate_transaction(
    tx,
    utxo_set,
    pending_txs=None,
    sender_address=None,
    sender_public_key=None,
    total_locked_after_check=None,
):
    tx_type = tx.get("type")
    outputs = tx.get("outputs", [])

    for out in outputs:
        amount = out.get("amount")
        if isinstance(amount, bool) or not isinstance(amount, int) or amount <= 0:
            return False, "Invalid output amount"

    if tx_type in SYSTEM_TX_TYPES:
        return True, "OK"

    inputs = tx.get("inputs", [])
    if not inputs:
        return False, "Missing inputs"

    seen_inputs = set()
    pending_spent = set()
    for ptx in pending_txs or []:
        if ptx.get("id") == tx.get("id"):
            continue
        for inp in ptx.get("inputs", []):
            pending_spent.add((inp["tx_id"], inp["index"]))

    input_sum = 0
    for inp in inputs:
        key = (inp["tx_id"], inp["index"])
        if key in seen_inputs:
            return False, f"Duplicate input in tx: {key}"
        seen_inputs.add(key)

        if key in pending_spent:
            return False, f"Input already pending: {key}"

        utxo = utxo_set.get(f"{inp['tx_id']}:{inp['index']}")
        if utxo is None:
            return False, f"Missing or spent UTXO: {key}"

        if sender_address and utxo.get("address") != sender_address:
            return False, f"Input does not belong to sender: {key}"

        if tx_type in {"transfer", "stake"} and utxo.get("locked"):
            return False, f"Cannot spend locked UTXO in {tx_type}: {key}"

        input_sum += utxo["amount"]

    if sender_public_key is None and sender_address:
        sender_public_key = parse_address(sender_address)

    if sender_public_key is None or not verify_transaction_signature(tx, sender_public_key):
        return False, "Invalid transaction signature"

    output_sum = sum(out["amount"] for out in outputs)
    if input_sum != output_sum:
        return False, f"Input/output mismatch: {input_sum} != {output_sum}"

    if tx_type == "unstake" and total_locked_after_check == 0:
        return False, "Unstake would leave zero locked coins"

    return True, "OK"