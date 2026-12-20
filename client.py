import sys
from chain_store import SharedChainStore, verify_chain
from merkle_tree import MerkleTree


def print_header(miner, path, block_count, author="Madina Kairullina", interface="automatic"):
    print(f"=== My Blockchain ===  author: {author}  interface: {interface}")
    print(f"Miner: {miner}  file: {path}  blocks: {block_count}")
    print("1. Add a record")
    print("2. Show waiting records")
    print("3. Mine")
    print("4. Verify")
    print("5. Show blocks and block details")
    print("6. Check a record with a Merkle proof")
    print("0. Exit")


def show_blocks(blocks):
    for b in blocks:
        h = b["header"]
        print(f"\nBlock #{h['index']}")
        print(f"  hash:        {b['hash']}")
        print(f"  prev_hash:   {h['prev_hash']}")
        print(f"  merkle_root: {h['merkle_root']}")
        print(f"  miner:       {h['miner']}")
        print(f"  nonce:       {h['nonce']}")
        print(f"  timestamp:   {h['timestamp']}")
        print(f"  records ({len(b['records'])}):")
        for i, rec in enumerate(b["records"]):
            print(f"    [{i}] {rec}")


def check_record_proof(blocks):
    try:
        block_idx = int(input("Block number: ").strip())
        rec_idx = int(input("Record index: ").strip())
    except ValueError:
        print("Invalid number.")
        return

    if not (0 <= block_idx < len(blocks)):
        print("Block not found.")
        return

    block = blocks[block_idx]
    records = block["records"]
    if not (0 <= rec_idx < len(records)):
        print("Record not found.")
        return

    tree = MerkleTree(records)
    proof = tree.proof_for(rec_idx)
    record = records[rec_idx]
    valid = MerkleTree.verify_proof(record, proof, block["header"]["merkle_root"])

    print(f"Record: {record}")
    print(f"Merkle root: {block['header']['merkle_root']}")
    print(f"Proof steps: {len(proof)}")
    for step in proof:
        print(f"  {step.side}: {step.hash_hex}")
    print(f"Proof valid: {valid}")


def main():
    if len(sys.argv) < 2:
        print("Usage: python client.py <miner_name> [chain_file]")
        return

    miner = sys.argv[1]
    path = sys.argv[2] if len(sys.argv) > 2 else "chain.json"
    store = SharedChainStore(path=path)

    while True:
        state = store.load()
        print_header(miner=miner, path=path, block_count=len(state["blocks"]))

        try:
            choice = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            break

        if choice == "0":
            break
        elif choice == "1":
            record = input("Record text: ").strip()
            if record:
                store.add_record(record)
                print("Record added.")
        elif choice == "2":
            pending = state["pending_records"]
            if not pending:
                print("No waiting records.")
            else:
                for i, rec in enumerate(pending):
                    print(f"[{i}] {rec}")
        elif choice == "3":
            block = store.mine_pending(miner=miner, target_prefix="00")
            h = block["header"]
            print(
                f"Mined block #{h['index']} | records={len(block['records'])} | "
                f"merkle_root={h['merkle_root']} | nonce={h['nonce']} | hash={block['hash']}"
            )
        elif choice == "4":
            _, message = verify_chain(state["blocks"], target_prefix="00")
            print(message)
        elif choice == "5":
            show_blocks(state["blocks"])
        elif choice == "6":
            check_record_proof(state["blocks"])
        else:
            print("Unknown option.")


if __name__ == "__main__":
    main()