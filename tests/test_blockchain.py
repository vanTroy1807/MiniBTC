import pytest
from dataclasses import replace

from minibtc.block import create_block, hash_block, verify_block_body
from minibtc.blockchain import (
    Blockchain,
    create_genesis_block,
    validate_block_structure,
    validate_block,
    validate_chain
)
from minibtc.mining import (
    NETWORK_BITS,
    bits_to_target,
    meets_pow,
    verify_pow,
    mine_block
)
def mine(candidate):
    result = mine_block(candidate, max_nonce=100_000)
    assert result.block is not None
    return result.block

def solve_header(header):
    target = bits_to_target(header.bits)
    for nonce in range(100_000):
        modified = replace(header, nonce=nonce)
        if meets_pow(hash_block(modified), target):
            return modified
    pytest.fail("Could not find valid nonce")


def invalid_pow_header(header):
    for nonce in range(1000):
        modified = replace(header, nonce=nonce)
        if not verify_pow(modified):
            return modified
    pytest.fail("Could not find invalid proof")


def assert_rejected(chain, block):
    original = chain.blocks
    assert not chain.append_block(block)
    assert chain.blocks == original
    assert chain.height == len(original) - 1
    assert chain.tip == original[-1]
    assert not validate_chain(original + (block,))


@pytest.fixture
def chain():
    chain = Blockchain()
    for i in range(1, 4):
        candidate = chain.create_next_block(
            (str(i).encode(),), i * 100
        )
        assert chain.append_block(mine(candidate))
    return chain


def test_genesis():
    g1 = create_genesis_block()
    g2 = create_genesis_block()
    assert g1 == g2
    assert g1.header.nonce == 364
    assert g1.header.bits == NETWORK_BITS
    assert g1.header.prev_hash == bytes(32)
    assert validate_block(g1)
    assert hash_block(g1.header).hex() == (
        "a106f79d29f46e0b99e3dc4ef7121bbed"
        "1fc6dfad9551f61d339fa52f6012100"
    )

def test_initialization():
    chain = Blockchain()
    assert chain.height == 0
    assert chain.tip == create_genesis_block()
    assert validate_chain(chain.blocks)

def test_linking(chain):
    assert chain.height == 3
    assert validate_chain(chain.blocks)
    for i in range(len(chain.blocks)):
        assert validate_block(chain.blocks[i])
        if i > 0:
            assert chain.blocks[i].header.prev_hash == hash_block(
                chain.blocks[i - 1].header
            )

def test_empty_chain():
    assert not validate_chain([])

def test_invalid_genesis():
    alternative = mine(
        create_block(
            1, bytes(32), 1, NETWORK_BITS, 0,
            (b"MiniBTC genesis",)
        )
    )
    assert validate_block(alternative)
    assert not validate_chain([alternative])


def test_candidate_creation(chain):
    original = chain.blocks
    candidate = chain.create_next_block((b"A",), 400)
    assert chain.blocks == original
    assert candidate.header.bits == NETWORK_BITS
    assert candidate.header.prev_hash == hash_block(chain.tip.header)


def test_invalid_pow(chain):
    candidate = chain.create_next_block((b"A",), 400)
    block = replace(
        candidate,
        header=invalid_pow_header(candidate.header)
    )
    assert validate_block_structure(block)
    assert not verify_pow(block.header)
    assert_rejected(chain, block)


def test_invalid_difficulty(chain):
    candidate = chain.create_next_block((b"A",), 400)
    header = solve_header(
        replace(candidate.header, bits=0x2000fffe)
    )
    block = replace(candidate, header=header)
    assert meets_pow(
        hash_block(header),
        bits_to_target(header.bits)
    )
    assert not verify_pow(header)
    assert_rejected(chain, block)


def test_incorrect_previous_hash(chain):
    candidate = create_block(
        1, bytes(32), 400, NETWORK_BITS, 0, (b"A",)
    )
    block = mine(candidate)
    assert validate_block(block)
    assert_rejected(chain, block)


def test_modified_transaction(chain):
    block = mine(chain.create_next_block((b"A",), 400))
    modified = replace(block, tx=(b"tampered",))
    assert verify_pow(modified.header)
    assert not verify_block_body(modified)
    assert_rejected(chain, modified)


@pytest.mark.parametrize("field,value", [
    ("merkle_root", bytes(32)),
    ("tx_cnt", 2)
])
def test_invalid_commitment(chain, field, value):
    candidate = chain.create_next_block((b"A",), 400)
    header = solve_header(
        replace(candidate.header, **{field: value})
    )
    block = replace(candidate, header=header)
    assert verify_pow(header)
    assert not verify_block_body(block)
    assert_rejected(chain, block)


def test_duplicate_transactions(chain):
    candidate = chain.create_next_block((b"A", b"B", b"A"), 400)
    assert verify_block_body(candidate)
    assert not validate_block_structure(candidate)
    with pytest.raises(ValueError):
        mine_block(candidate)
    block = replace(
        candidate, header=solve_header(candidate.header)
    )
    assert verify_pow(block.header)
    assert_rejected(chain, block)


def test_repeated_transactions_across_blocks():
    chain = Blockchain()
    for i in range(1, 3):
        block = mine(
            chain.create_next_block((b"A",), i * 100)
        )
        assert chain.append_block(block)
    assert validate_chain(chain.blocks)


def test_modified_historical_block(chain):
    blocks = list(chain.blocks)
    modified = replace(
        blocks[1],
        header=replace(blocks[1].header, timestamp=999)
    )
    blocks[1] = mine(modified)
    assert validate_block(blocks[1])
    assert not validate_chain(blocks)


def test_rewritten_chain_without_pow(chain):
    rewritten = [chain.blocks[0]]
    for i, block in enumerate(chain.blocks[1:], 1):
        tx = (b"rewritten history",) if i == 1 else block.tx
        candidate = create_block(
            1,
            hash_block(rewritten[-1].header),
            block.header.timestamp,
            NETWORK_BITS,
            0,
            tx
        )
        candidate = replace(
            candidate,
            header=invalid_pow_header(candidate.header)
        )
        assert validate_block_structure(candidate)
        rewritten.append(candidate)
    assert not validate_chain(rewritten)