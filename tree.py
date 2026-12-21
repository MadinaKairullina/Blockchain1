from hash_func import sha256_hex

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