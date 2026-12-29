import pytest
from dataclasses import replace
from minibtc.block import create_block, hash_block
from minibtc.blockchain import (
    Blockchain,
    create_genesis_block,
    validate_block_structure,
    validate_chain
)

@pytest.fixture
def chain():
    chain = Blockchain()
    for i in range(1, 4):
        block = chain.create_next_block((str(i).encode(),), i * 100)
        assert chain.append_block(block)
    return chain

def test_genesis():
    g1 = create_genesis_block()
    g2 = create_genesis_block()
    assert g1 == g2
    assert hash_block(g1.header) == hash_block(g2.header)
    assert g1.header.prev_hash == bytes(32)
    assert validate_block_structure(g1)


def test_initialization():
    chain = Blockchain()
    assert chain.height == 0
    assert len(chain.blocks) == 1
    assert chain.tip == create_genesis_block()
    assert validate_chain(chain.blocks)


def test_linking(chain):
    assert chain.height == 3
    assert validate_chain(chain.blocks)
    for i in range(1, len(chain.blocks)):
        assert chain.blocks[i].header.prev_hash == hash_block(
            chain.blocks[i - 1].header
        )

def test_empty_chain():
    assert not validate_chain([])

def test_invalid_genesis():
    genesis = create_genesis_block()
    modified = replace(
        genesis,
        header=replace(genesis.header, timestamp=1)
    )
    assert validate_block_structure(modified)
    assert not validate_chain([modified])

def test_invalid_blocks(chain):
    candidate = chain.create_next_block((b"valid",), 400)
    invalid_blocks = [
        replace(candidate, header=replace(candidate.header, prev_hash=bytes(32))),
        replace(candidate, tx=(b"tampered",)),
        replace(candidate, header=replace(candidate.header, merkle_root=bytes(32))),
        replace(candidate, header=replace(candidate.header, tx_cnt=2)),
        replace(candidate, header=replace(candidate.header, timestamp=-1))
    ]
    original = chain.blocks
    for block in invalid_blocks:
        assert not chain.append_block(block)
        assert chain.blocks == original
        assert not validate_chain(original + (block,))

def test_candidate_creation(chain):
    original = chain.blocks
    candidate = chain.create_next_block((b"candidate",), 400)
    assert chain.blocks == original
    assert candidate.header.prev_hash == hash_block(chain.tip.header)


def test_modified_historical_header(chain):
    blocks = list(chain.blocks)
    blocks[1] = replace(
        blocks[1],
        header=replace(blocks[1].header, timestamp=999)
    )
    assert validate_block_structure(blocks[1])
    assert not validate_chain(blocks)

def test_rewritten_chain(chain):
    rewritten = [chain.blocks[0]]
    rewritten.append(
        create_block(
            1,
            hash_block(rewritten[-1].header),
            100,
            0,
            0,
            (b"rewritten history",)
        )
    )
    for block in chain.blocks[2:]:
        header = replace(
            block.header,
            prev_hash=hash_block(rewritten[-1].header)
        )
        rewritten.append(replace(block, header=header))
    assert validate_chain(chain.blocks)
    assert validate_chain(rewritten)
    assert hash_block(chain.tip.header) != hash_block(rewritten[-1].header)