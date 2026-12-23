import argparse
from store import (
    DEFAULT_CHAIN_PATH,
    append_pending_record,
    load_store,
    mine_and_commit,
)
from tree import MerkleTree
from verify import verify_chain


def print_menu(miner, author, path, blocks_count, interface_mode="handmade"):
    print("=== My Blockchain ===")
    print(f"Miner: {miner}")
    print("1. Add a record")
    print("2. Show waiting records")
    print("3. Mine")
    print("4. Verify")
    print(f"author: {author}")
    print(f"file: {path}")
    print("5. Show blocks and block details")
    print("6. Check a record with a Merkle proof")
    print("0. Exit")
    print(f"interface: {interface_mode}")
    print(f"blocks: {blocks_count}")


def show_blocks(blocks):
    for block in blocks:
        header = block.get("header", {})
        records = block.get("records", [])
        print("-" * 50)
        print(f"Index:       {header.get('index')}")
        print(f"Timestamp:   {header.get('timestamp')}")
        print(f"Miner:       {header.get('miner')}")
        print(f"Nonce:       {header.get('nonce')}")
        print(f"Prev hash:   {header.get('prev_hash')}")
        print(f"Merkle root: {header.get('merkle_root')}")
        print(f"Hash:        {block.get('hash')}")
        print(f"Records ({len(records)}):")
        for idx, rec in enumerate(records):
            print(f"  [{idx}] {rec}")


def check_merkle_proof(blocks):
    try:
        block_idx = int(input("Block index: ").strip())
        rec_idx = int(input("Record index: ").strip())
    except ValueError:
        print("Invalid numbers.")
        return

    if block_idx < 0 or block_idx >= len(blocks):
        print("Block index out of range.")
        return

    block = blocks[block_idx]
    records = block.get("records", [])
    if rec_idx < 0 or rec_idx >= len(records):
        print("Record index out of range.")
        return

    tree = MerkleTree(records)
    proof = tree.get_proof(rec_idx)
    record = records[rec_idx]
    root = block["header"]["merkle_root"]
    valid = MerkleTree.verify_proof(record, proof, root)

    print(f"Record: {record}")
    print(f"Proof:  {proof}")
    print(f"Root:   {root}")
    print(f"Valid:  {valid}")


def main():
    parser = argparse.ArgumentParser(description="Console blockchain client")
    parser.add_argument("--miner", required=True, help="Miner name")
    parser.add_argument("--author", default="Kairullina Madina", help="Author name")
    parser.add_argument("--file", default=DEFAULT_CHAIN_PATH, help="Shared chain file")
    parser.add_argument("--prefix", default="00", help="PoW target hex prefix")
    args = parser.parse_args()

    while True:
        data = load_store(path=args.file)
        blocks = data.get("blocks", [])
        pending = data.get("pending_records", [])

        print_menu(
            miner=args.miner,
            author=args.author,
            path=args.file,
            blocks_count=len(blocks),
            interface_mode="handmade",
        )
        choice = input("> ").strip()

        if choice == "1":
            record = input("Record (e.g. Alice -> Bob: 30): ").strip()
            if record:
                append_pending_record(record, path=args.file)
                print("Record added.")
            else:
                print("Empty record ignored.")
        elif choice == "2":
            if not pending:
                print("No waiting records.")
            else:
                for i, rec in enumerate(pending):
                    print(f"  [{i}] {rec}")
        elif choice == "3":
            mine_and_commit(miner=args.miner, path=args.file, target_prefix=args.prefix)
        elif choice == "4":
            ok, msg = verify_chain(data, target_prefix=args.prefix)
            print(msg)
        elif choice == "5":
            show_blocks(blocks)
        elif choice == "6":
            check_merkle_proof(blocks)
        elif choice == "0":
            break
        else:
            print("Unknown option.")


if __name__ == "__main__":
    main()