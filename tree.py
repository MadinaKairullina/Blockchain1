from hash_func import sha256_hex


class MerkleTree:
    def __init__(self, records, hash_fn=sha256_hex):
        if not records:
            raise ValueError("Merkle tree requires at least one record")

        self.records = [str(r) for r in records]
        self.hash_fn = hash_fn
        self.levels = []
        self._build()

    @property
    def root(self):
        return self.levels[-1][0]

    def _combine(self, left, right):
        return self.hash_fn(left.lower() + right.lower()).lower()

    def _build(self):
        current = [self.hash_fn(record).lower() for record in self.records]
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

    def get_proof(self, index):
        if index < 0 or index >= len(self.records):
            raise IndexError("Record index out of range")

        proof = []
        idx = index

        for level in self.levels[:-1]:
            working = list(level)
            if len(working) % 2 == 1:
                working.append(working[-1])

            if idx % 2 == 0:
                sibling_hash = working[idx + 1]
                position = "R"
            else:
                sibling_hash = working[idx - 1]
                position = "L"

            proof.append((sibling_hash, position))
            idx //= 2

        return proof

    @staticmethod
    def verify_proof(record, proof, root, hash_fn=sha256_hex):
        if not isinstance(root, str) or not root:
            return False

        current = hash_fn(str(record)).lower()

        for sibling_hash, position in proof:
            if position == "R":
                current = hash_fn(current + str(sibling_hash).lower()).lower()
            elif position == "L":
                current = hash_fn(str(sibling_hash).lower() + current).lower()
            else:
                raise ValueError(f"Invalid proof position: {position}")

        return current == root.lower()