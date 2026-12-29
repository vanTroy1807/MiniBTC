from minibtc.block import create_block, Block, BlockHeader, serialize_header, verify_block_body, hash_block

def create_genesis_block() -> Block:
    return create_block(version=1, prev_hash=bytes(32), timestamp=0, bits=0, nonce=0, tx=(b"MiniBTC genesis",))

def validate_block_structure(block: Block) -> bool:
    if not isinstance(block, Block):
        return False
    if not isinstance(block.header, BlockHeader):
        return False
    try:
        serialize_header(block.header)
    except ValueError:
        return False
    return verify_block_body(block)

def validate_chain(blocks: list[Block] | tuple[Block, ...]) -> bool:
    if not blocks:
        return False
    if not validate_block_structure(blocks[0]):
        return False
    if blocks[0] != create_genesis_block():
        return False
    for i in range(1, len(blocks)):
        if not validate_block_structure(blocks[i]):
            return False
        prev_hash = hash_block(blocks[i - 1].header)
        if prev_hash != blocks[i].header.prev_hash:
            return False
    return True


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
        return create_block(version=1, prev_hash=hash_block(self.tip.header), timestamp=timestamp, bits=0, nonce=0, tx=tx)
    def append_block(self, block: Block) -> bool:
        if not validate_block_structure(block):
            return False
        if not block.header.prev_hash == hash_block(self.tip.header):
            return False
        self._blocks.append(block)
        return True


chain = Blockchain()

block = chain.create_next_block((b"A", b"B"), 100)

print(chain.append_block(block))     # True
print(chain.height)                  # 1
print(validate_chain(chain.blocks))  # True