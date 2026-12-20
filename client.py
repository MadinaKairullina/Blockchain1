import sys
from chain_store import SharedChainStore, verify_chain


def main():
    if len(sys.argv) < 2:
        print("Usage: python client.py <miner_name> [chain_file]")
        return

    miner = sys.argv[1]
    path = sys.argv[2] if len(sys.argv) > 2 else "blockchain.json"
    store = SharedChainStore(path=path)

    print(f"Miner: {miner} | File: {path}")
    print("Commands: tx <text> | pending | mine | verify | chain | quit")

    while True:
        try:
            raw = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            break

        if not raw:
            continue

        if raw == "quit":
            break

        state = store.load()

        if raw.startswith("tx "):
            record = raw[3:].strip()
            if record:
                store.add_record(record)
                print("Added to pending.")
        elif raw == "pending":
            for i, rec in enumerate(state["pending_records"]):
                print(f"{i}: {rec}")
        elif raw == "mine":
            block = store.mine_pending(miner=miner, target_prefix="00")
            header = block["header"]
            print(
                f"Block #{header['index']} | "
                f"records={len(block['records'])} | "
                f"merkle_root={header['merkle_root']} | "
                f"nonce={header['nonce']} | "
                f"hash={block['hash']}"
            )
        elif raw == "verify":
            ok, message = verify_chain(state["blocks"], target_prefix="00")
            print(message)
        elif raw == "chain":
            for b in state["blocks"]:
                h = b["header"]
                print(
                    f"#{h['index']} hash={b['hash'][:12]}... "
                    f"prev={h['prev_hash'][:12]}... root={h['merkle_root'][:12]}... "
                    f"miner={h['miner']} nonce={h['nonce']} tx={len(b['records'])}"
                )
        else:
            print("Unknown command.")


if __name__ == "__main__":
    main()