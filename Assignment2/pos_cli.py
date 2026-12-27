import argparse
from copy import deepcopy
from pathlib import Path
import time

from pos import (
    DEFAULT_POS_PATH,
    create_genesis_state,
    get_validator_stakes,
    load_pos_store,
    produce_block,
    save_pos_store,
    select_validator,
)
from signature import sign
from transactions import build_faucet_tx, compute_tx_id, sign_transaction, validate_transaction
from verify_pos import verify_pos_chain_full
from wallet import compute_balance, create_account, load_wallet, parse_address, short_label


def _footer():
    print("View: own work")


def _find_account_name_by_address(wallet_data, address):
    for name, acc in wallet_data.get("accounts", {}).items():
        if acc.get("address") == address:
            return name
    return None


def _ensure_state(chain_path, wallet_path, genesis_validator="Victor"):
    p = Path(chain_path)
    if p.exists():
        return load_pos_store(chain_path)

    wallet_data = load_wallet(wallet_path)
    accounts = wallet_data.setdefault("accounts", {})
    if genesis_validator not in accounts:
        acc = create_account(wallet_path, genesis_validator, bits=512)
    else:
        acc = accounts[genesis_validator]

    state = create_genesis_state(acc["address"], initial_stake=50)
    save_pos_store(state, chain_path)
    return state


def _show_accounts(wallet_data, utxo_set):
    accounts = wallet_data.get("accounts", {})
    if not accounts:
        print("No accounts in wallet.")
        _footer()
        return

    for name, acc in accounts.items():
        addr = acc["address"]
        bal = compute_balance(addr, utxo_set)
        print(f"- {short_label(name, addr)} | available: {bal['available']} | locked: {bal['locked']}")
    _footer()


def _show_account_txs(address, blocks, pending_txs):
    found = []
    for block in blocks:
        b_idx = block["header"]["index"]
        for tx in block.get("transactions", []):
            involved = any(inp.get("address") == address for inp in tx.get("inputs", [])) or any(
                out.get("address") == address for out in tx.get("outputs", [])
            )
            if involved:
                found.append(("confirmed", b_idx, tx))
    for tx in pending_txs:
        involved = any(out.get("address") == address for out in tx.get("outputs", []))
        if involved:
            found.append(("waiting", None, tx))

    if not found:
        print("No transactions for this account.")
    for status, b_idx, tx in found:
        print(f"[{status}] block={b_idx} id={tx.get('id')} type={tx.get('type')} note={tx.get('note', '')}")
    _footer()


def _show_block(blocks, index):
    if index < 0 or index >= len(blocks):
        print("Block index out of range.")
        _footer()
        return
    block = blocks[index]
    h = block["header"]
    print(f"Index:       {h.get('index')}")
    print(f"Timestamp:   {h.get('timestamp')}")
    print(f"Hash:        {block.get('hash')}")
    print(f"Prev hash:   {h.get('prev_hash')}")
    print(f"Merkle root: {h.get('merkle_root')}")
    print(f"Validator:   {h.get('validator')}")
    print(f"Signature:   {h.get('signature')}")
    print(f"Txs ({len(block.get('transactions', []))}):")
    for tx in block.get("transactions", []):
        print(f"  - {tx.get('id')} ({tx.get('type')}) outputs={len(tx.get('outputs', []))}")
    _footer()


def _find_tx(blocks, pending_txs, tx_id):
    for block in blocks:
        for tx in block.get("transactions", []):
            if tx.get("id") == tx_id:
                print(f"Status: confirmed | Block: {block['header']['index']} | Type: {tx.get('type')}")
                print(f"Inputs:  {tx.get('inputs')}")
                print(f"Outputs: {tx.get('outputs')}")
                _footer()
                return
    for tx in pending_txs:
        if tx.get("id") == tx_id:
            print(f"Status: waiting | Type: {tx.get('type')}")
            print(f"Inputs:  {tx.get('inputs')}")
            print(f"Outputs: {tx.get('outputs')}")
            _footer()
            return
    print("Transaction not found.")
    _footer()


def _collect_inputs(utxo_set, pending_txs, sender_addr, needed_amount, allow_locked=False):
    pending_spent = {
        (inp["tx_id"], inp["index"])
        for tx in pending_txs
        for inp in tx.get("inputs", [])
    }
    selected = []
    total = 0
    for key, utxo in utxo_set.items():
        if utxo.get("address") != sender_addr:
            continue
        if not allow_locked and utxo.get("locked"):
            continue
        tx_id, idx_str = key.rsplit(":", 1)
        idx = int(idx_str)
        if (tx_id, idx) in pending_spent:
            continue
        selected.append((tx_id, idx, utxo))
        total += int(utxo["amount"])
        if total >= needed_amount:
            break
    return selected, total


def main():
    parser = argparse.ArgumentParser(description="PoS console client and explorer")
    parser.add_argument("--file", default=DEFAULT_POS_PATH, help="PoS chain JSON file")
    parser.add_argument("--wallet", default="wallets/wallet.json", help="Local wallet JSON file")
    parser.add_argument("--validator", default="Victor", help="Starting validator name")
    args = parser.parse_args()

    while True:
        state = _ensure_state(args.file, args.wallet, args.validator)
        wallet_data = load_wallet(args.wallet)
        blocks = state.get("blocks", [])
        pending = state.get("pending_txs", [])
        utxo_set = state.get("utxo_set", {})

        print("\n=== PoS Blockchain Explorer ===")
        print(f"Blocks: {len(blocks)} | Pending: {len(pending)} | File: {args.file}")
        print("1. Create account (+100 faucet)")
        print("2. Show accounts and balances")
        print("3. Send coins (transfer)")
        print("4. Stake coins")
        print("5. Unstake coins")
        print("6. Create block")
        print("7. Show block details")
        print("8. Find transaction by ID")
        print("9. Show account transactions")
        print("10. Full verification")
        print("0. Exit")
        _footer()

        choice = input("> ").strip()

        if choice == "1":
            name = input("Account name: ").strip()
            if not name:
                print("Name cannot be empty.")
                continue
            acc = create_account(args.wallet, name, bits=512)
            faucet_tx = build_faucet_tx(acc["address"], amount=100, note=f"faucet {name}")
            state["pending_txs"].append(faucet_tx)
            save_pos_store(state, args.file)
            print(f"Created {short_label(name, acc['address'])} and queued faucet.")
        elif choice == "2":
            _show_accounts(wallet_data, utxo_set)
        elif choice in {"3", "4", "5"}:
            tx_type = {"3": "transfer", "4": "stake", "5": "unstake"}[choice]
            sender_name = input("Sender name: ").strip()
            receiver_name = input("Receiver name (enter for self): ").strip() or sender_name
            amount = int(input("Amount: ").strip())
            note = input("Note: ").strip() or tx_type

            accounts = wallet_data.get("accounts", {})
            if sender_name not in accounts or receiver_name not in accounts:
                print("Unknown account.")
                continue

            sender = accounts[sender_name]
            receiver = accounts[receiver_name]
            allow_locked = tx_type == "unstake"
            selected, total = _collect_inputs(utxo_set, pending, sender["address"], amount, allow_locked=allow_locked)
            inputs = [{"tx_id": t, "index": i} for t, i, _ in selected]

            outputs = [{"address": receiver["address"], "amount": amount, "locked": tx_type == "stake"}]
            if total > amount:
                outputs.append({"address": sender["address"], "amount": total - amount, "locked": tx_type == "stake" and allow_locked})

            tx = {
                "type": tx_type,
                "inputs": inputs,
                "outputs": outputs,
                "note": note,
                "timestamp": int(time.time()),
                "signature": None,
            }
            tx["id"] = compute_tx_id(tx)
            tx["signature"] = sign_transaction(tx, tuple(sender["private_key"]))

            total_locked_after = None
            if tx_type == "unstake":
                current_locked = sum(get_validator_stakes(utxo_set).values())
                total_locked_after = max(0, current_locked - amount)

            ok, reason = validate_transaction(
                tx,
                utxo_set=utxo_set,
                pending_txs=pending,
                sender_address=sender["address"],
                sender_public_key=tuple(sender["public_key"]),
                total_locked_after_check=total_locked_after,
            )
            if not ok:
                print(f"Rejected: {reason}")
                _footer()
                continue

            state["pending_txs"].append(tx)
            save_pos_store(state, args.file)
            print(f"Queued {tx_type}: {tx['id']}")
        elif choice == "6":
            next_idx = blocks[-1]["header"]["index"] + 1
            prev_hash = blocks[-1]["hash"]
            validator_addr = select_validator(utxo_set, prev_hash, next_idx)
            v_name = _find_account_name_by_address(wallet_data, validator_addr) or "unknown"
            acc = wallet_data.get("accounts", {}).get(v_name)
            if not acc or "private_key" not in acc:
                print(f"Turn belongs to {short_label(v_name, validator_addr)}; private key not in this wallet.")
                _footer()
                continue

            block, rejected = produce_block(
                state,
                validator_address=validator_addr,
                validator_private_key=tuple(acc["private_key"]),
                reward=10,
            )
            save_pos_store(state, args.file)
            print(f"Created block {block['header']['index']} by {short_label(v_name, validator_addr)}")
            for tx_id, reason in rejected:
                print(f"Rejected tx {tx_id}: {reason}")
        elif choice == "7":
            _show_block(blocks, int(input("Block index: ").strip()))
        elif choice == "8":
            _find_tx(blocks, pending, input("Transaction ID: ").strip())
        elif choice == "9":
            name = input("Account name: ").strip()
            acc = wallet_data.get("accounts", {}).get(name)
            if not acc:
                print("Unknown account.")
                continue
            _show_account_txs(acc["address"], blocks, pending)
        elif choice == "10":
            ok, msg = verify_pos_chain_full(blocks)
            print(msg)
            _footer()
        elif choice == "0":
            break
        else:
            print("Unknown option.")


if __name__ == "__main__":
    main()