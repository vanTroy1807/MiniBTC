from minibtc.crypto import hash256

def merkle_root(items: list[bytes]) -> bytes:
    if not items:
        raise ValueError("Merkle tree requires at least one item")
    level = [hash256(item) for item in items]
    while len(level) > 1:
        if len(level) % 2 == 1:
            level.append(level[-1])
        par = []
        for i in range(0, len(level), 2):
            l = level[i]
            r = level[i + 1]
            par.append(hash256(l + r))
        level = par
    return level[0]

def merkle_proof(items: list[bytes], index: int) -> list[tuple[str, bytes]]:
    if not items:
        raise ValueError("Merkle tree requires at least one item")
    if not 0 <= index < len(items):
        raise IndexError("Merkle proof index out of range")
    level = [hash256(item) for item in items]
    proof = []
    while len(level) > 1:
        if len(level) % 2 == 1:
            level.append(level[-1])
        if index % 2 == 0:
            side = "right"
            sibling_digest = level[index + 1]
        else:
            side = "left"
            sibling_digest = level[index - 1]
        proof.append((side, sibling_digest))
        par = []
        for i in range(0, len(level), 2):
            par.append(hash256(level[i] + level[i + 1]))
        level = par
        index //= 2
    return proof

def verify_merkle_proof(
    item: bytes, proof: list[tuple[str, bytes]], root: bytes) -> bool:
    current = hash256(item)
    for side, sibling in proof:
        if len(sibling) != 32:
            return False
        if side == "left":
            current = hash256(sibling + current)
        elif side == "right":
            current = hash256(current + sibling)
        else:
            return False
    return current == root

assert merkle_root([b"a"]) == hash256(b"a")
assert merkle_proof([b"a", b"b", b"c"], 2)

items = [b"a", b"b", b"c"]
root = merkle_root(items)
proof = merkle_proof(items, 2)
assert verify_merkle_proof(b"c", proof, root)
assert not verify_merkle_proof(b"changed", proof, root)
assert not verify_merkle_proof(b"c", [("up", proof[0][1]), *proof[1:]], root)
assert verify_merkle_proof(b"a", [], merkle_root([b"a"]))