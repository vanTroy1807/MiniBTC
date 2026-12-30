from minibtc.block import (
    create_block, Block, hash_block, validate_block_structure
)
from minibtc.mining import NETWORK_BITS, verify_pow
GENESIS_NONCE = 364

def create_genesis_block() -> Block:
    return create_block(version=1, prev_hash=bytes(32), timestamp=0, bits=NETWORK_BITS, nonce=GENESIS_NONCE, tx=(b"MiniBTC genesis",))

def validate_chain(blocks: list[Block] | tuple[Block, ...]) -> bool:
    if not blocks:
        return False
    if not validate_block(blocks[0]):
        return False
    if blocks[0] != create_genesis_block():
        return False
    for i in range(1, len(blocks)):
        if not validate_block(blocks[i]):
            return False
        prev_hash = hash_block(blocks[i - 1].header)
        if prev_hash != blocks[i].header.prev_hash:
            return False
    return True

def validate_block(block: Block) -> bool:
    return validate_block_structure(block) and verify_pow(block.header)

class Blockchain:
    def __init__(self):
        self._blocks: list[Block] = [create_genesis_block()]
    @property
    def blocks(self) -> tuple[Block, ...]:
        return tuple(self._blocks)
    @property
    def tip(self) -> Block:
        return self._blocks[-1]
    @property
    def height(self) -> int:
        return len(self._blocks) - 1
    def create_next_block(self, tx, timestamp) -> Block:
        return create_block(version=1, prev_hash=hash_block(self.tip.header), timestamp=timestamp, bits=NETWORK_BITS, nonce=0, tx=tx)
    def append_block(self, block: Block) -> bool:
        if not validate_block(block):
            return False
        if not block.header.prev_hash == hash_block(self.tip.header):
            return False
        self._blocks.append(block)
        return True

