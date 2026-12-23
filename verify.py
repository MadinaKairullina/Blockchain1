from hash_func import sha256_hex
from store import compute_block_hash, load_store
from tree import MerkleTree


def verify_chain(data, target_prefix="00"):
    blocks = data.get("blocks", [])
    if not blocks:
        return False, "Chain is empty"

    prefix = str(target_prefix).lower()

    for i, block in enumerate(blocks):
        header = block.get("header", {})
        records = block.get("records", [])
        saved_hash = str(block.get("hash", "")).lower()

        if header.get("index") != i:
            return False, f"Block {i}: wrong block index"

        if i == 0:
            if header.get("prev_hash", "") != "":
                return False, f"Block {i}: invalid genesis previous hash"
        else:
            prev_hash = blocks[i - 1].get("hash", "")
            if header.get("prev_hash") != prev_hash:
                return False, f"Block {i}: wrong previous block hash"

        if not records:
            return False, f"Block {i}: missing records"

        recomputed_root = MerkleTree(records, hash_fn=sha256_hex).root.lower()
        if str(header.get("merkle_root", "")).lower() != recomputed_root:
            return False, f"Block {i}: wrong Merkle root"

        recomputed_hash = compute_block_hash(header).lower()
        if recomputed_hash != saved_hash:
            return False, f"Block {i}: wrong block hash"

        if i > 0 and not saved_hash.startswith(prefix):
            return False, f"Block {i}: hash does not start with {prefix}"

    return True, "Blockchain is valid"


def verify_store(path="chain.json", genesis_message="Genesis block", target_prefix="00"):
    data = load_store(path=path, genesis_message=genesis_message)
    ok, message = verify_chain(data, target_prefix=target_prefix)
    print(message)
    return ok, message