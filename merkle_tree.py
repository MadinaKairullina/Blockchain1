from hash_engine import sha256_hex


class ProofStep:
    def __init__(self, side, hash_hex):
        self.side = side
        self.hash_hex = hash_hex

    def __repr__(self):
        return f"ProofStep(side={self.side!r}, hash_hex={self.hash_hex!r})"


class MerkleTree:
    def __init__(self, records, hash_fn=sha256_hex):
        if not records:
            raise ValueError("Merkle tree requires at least one record")

        self.records = list(records)
        self.hash_fn = hash_fn
        self.levels = []
        self._build()

    def _combine(self, left, right):
        return self.hash_fn((left.lower() + right.lower()).encode("utf-8"))

    def _build(self):
        current = [self.hash_fn(record) for record in self.records]
        self.levels.append(current)

        while len(current) > 1:
            level = list(current)
            if len(level) % 2 == 1:
                level.append(level[-1])

            next_level = []
            for i in range(0, len(level), 2):
                next_level.append(self._combine(level[i], level[i + 1]))

            self.levels.append(next_level)
            current = next_level

    @property
    def root(self):
        return self.levels[-1][0]

    def proof_for(self, index):
        if not (0 <= index < len(self.records)):
            raise IndexError("Record index out of range")

        proof = []
        idx = index

        for level in self.levels[:-1]:
            padded = list(level)
            if len(padded) % 2 == 1:
                padded.append(padded[-1])

            if idx % 2 == 0:
                proof.append(ProofStep("right", padded[idx + 1]))
            else:
                proof.append(ProofStep("left", padded[idx - 1]))

            idx //= 2

        return proof

    @staticmethod
    def verify_proof(record, proof, expected_root, hash_fn=sha256_hex):
        current = hash_fn(record)
        for step in proof:
            if step.side == "left":
                current = hash_fn((step.hash_hex.lower() + current.lower()).encode("utf-8"))
            elif step.side == "right":
                current = hash_fn((current.lower() + step.hash_hex.lower()).encode("utf-8"))
            else:
                raise ValueError(f"Unknown proof side: {step.side}")
        return current.lower() == expected_root.lower()


if __name__ == "__main__":
    tree_ab = MerkleTree(["a", "b"])
    assert tree_ab.root == "62af5c3cb8da3e4f25061e829ebeea5c7513c54949115b1acc225930a90154da"
    print("OK [a, b]:", tree_ab.root)

    tree_abc = MerkleTree(["a", "b", "c"])
    assert tree_abc.root == "0bdf27bf7ec894ca7cadfe491ec1a3ece840f117989e8c5e9bd7086467bf6c38"
    print("OK [a, b, c]:", tree_abc.root)

    single = MerkleTree(["only_one"])
    assert single.root == sha256_hex("only_one")
    assert single.proof_for(0) == []
    assert MerkleTree.verify_proof("only_one", [], single.root)

    proof_b = tree_abc.proof_for(1)
    assert MerkleTree.verify_proof("b", proof_b, tree_abc.root)
    assert not MerkleTree.verify_proof("tampered", proof_b, tree_abc.root)
    print("OK proof for 'b':", proof_b)