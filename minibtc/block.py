from dataclasses import dataclass
from minibtc.crypto import hash256
from minibtc.merkle import merkle_root

@dataclass(frozen=True)
class BlockHeader:
    version: int
    prev_hash: bytes
    merkle_root: bytes
    timestamp: int
    bits: int
    nonce: int
    tx_cnt: int

@dataclass(frozen=True)
class Block:
    header: BlockHeader
    tx: tuple[bytes, ...]

def serialize_header(header: BlockHeader) -> bytes:
    if header.tx_cnt == 0:
        raise ValueError("at least one transaction")
    hashes = (header.prev_hash, header.merkle_root)
    if not all(isinstance(h, bytes) and len(h) == 32 for h in hashes):
        raise ValueError()
    inte = (header.version, header.timestamp, header.bits, header.nonce, header.tx_cnt)
    if not all(type(i) is int and 0 <= i < 2**32 for i in inte):
        raise ValueError()
    # conversion
    version = header.version.to_bytes(4, "little")
    timestamp = header.timestamp.to_bytes(4, "little")
    bits = header.bits.to_bytes(4, "little")
    nonce = header.nonce.to_bytes(4, "little")
    tx_cnt = header.tx_cnt.to_bytes(4, "little")
    return (version + header.prev_hash + header.merkle_root + timestamp + bits + nonce + tx_cnt)

def hash_block(header: BlockHeader) -> bytes:
    serialized = serialize_header(header)
    return hash256(serialized)

def create_block(version: int, prev_hash: bytes, timestamp: int, bits: int, nonce: int, tx: tuple[bytes, ...]) -> Block:
    if not isinstance(tx, tuple) or not tx:
        raise ValueError("Expected a non-empty transaction tuple")
    if not all(isinstance(t, bytes) for t in tx):
        raise ValueError("Transactions must be bytes")
    txc = len(tx)
    mr = merkle_root(list(tx))
    header = BlockHeader(version, prev_hash, mr, timestamp, bits, nonce, txc)
    serialize_header(header)
    block = Block(header, tx)
    return block

def verify_block_body(block: Block) -> bool:
    tx = block.tx
    if not isinstance(tx, tuple) or not tx:
        return False
    if not all(isinstance(t, bytes) for t in tx):
        return False
    if len(tx) != block.header.tx_cnt:
        return False
    return merkle_root(list(tx)) == block.header.merkle_root

# from blockchain.py, shifted for phase 2 last task
def validate_block_structure(block: Block) -> bool:
    if not isinstance(block, Block):
        return False
    if not isinstance(block.header, BlockHeader):
        return False
    try:
        serialize_header(block.header)
    except ValueError:
        return False
    if not verify_block_body(block):
        return False
    return len(set(block.tx)) == len(block.tx)