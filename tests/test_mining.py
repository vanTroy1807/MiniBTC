import pytest
from dataclasses import replace
from minibtc.block import create_block, hash_block
from minibtc.blockchain import create_genesis_block
from minibtc.mining import (
    NETWORK_BITS,
    POW_LIMIT,
    MAX_NONCE,
    bits_to_target,
    meets_pow,
    verify_pow,
    mine_block
)


@pytest.fixture
def candidate():
    genesis = create_block(1, bytes(32), 0, 0, 0, (b"MiniBTC genesis",))
    return create_block(
        1,
        hash_block(genesis.header),
        100,
        NETWORK_BITS,
        0,
        (b"A",)
    )

@pytest.mark.parametrize("bits,expected", [
    (0x2000ffff, 65535 << 232),
    (0x1d00ffff, 65535 << 208),
    (0x03012345, 0x12345),
    (0x02012300, 0x123),
    (0x01010000, 1)
])
def test_bits_to_target(bits, expected):
    assert bits_to_target(bits) == expected

@pytest.mark.parametrize("bits", [
    -1,
    2**32,
    True,
    1.5,
    0x00000000,
    0x01000001,
    0x01810000,
    0x23010000,
    0x207fffff
])
def test_invalid_bits(bits):
    with pytest.raises(ValueError):
        bits_to_target(bits)

def test_target_boundary():
    target = 1000
    assert meets_pow((999).to_bytes(32, "little"), target)
    assert meets_pow((1000).to_bytes(32, "little"), target)
    assert not meets_pow((1001).to_bytes(32, "little"), target)


def test_invalid_digest():
    assert not meets_pow(bytes(31), POW_LIMIT)
    assert not meets_pow(bytes(33), POW_LIMIT)
    assert not meets_pow("invalid", POW_LIMIT)

def test_invalid_target():
    assert not meets_pow(bytes(32), 0)
    assert not meets_pow(bytes(32), -1)
    assert not meets_pow(bytes(32), POW_LIMIT + 1)
    assert not meets_pow(bytes(32), True)

def test_successful_mining(candidate):
    result = mine_block(candidate)
    assert result.block is not None
    assert result.attempts == 98
    assert result.block.header.nonce == 97
    assert verify_pow(result.block.header)

def test_invalid_pow(candidate):
    assert not verify_pow(candidate.header)

def test_mining_statistics(candidate):
    result = mine_block(candidate)
    assert result.attempts > 0
    assert result.elapsed >= 0
    assert result.hash_rate >= 0
    if result.elapsed > 0:
        assert result.hash_rate == pytest.approx(
            result.attempts / result.elapsed
        )

def test_nonce_exhaustion(candidate):
    result = mine_block(candidate, max_nonce=96)
    assert result.block is None
    assert result.attempts == 97


def test_nonce_boundary(candidate):
    result = mine_block(candidate, max_nonce=97)
    assert result.block is not None
    assert result.attempts == 98


def test_zero_nonce_limit(candidate):
    result = mine_block(candidate, max_nonce=0)
    assert result.block is None
    assert result.attempts == 1


@pytest.mark.parametrize("limit", [
    -1,
    MAX_NONCE + 1,
    True,
    1.5
])
def test_invalid_nonce_limit(candidate, limit):
    with pytest.raises(ValueError):
        mine_block(candidate, limit)

def test_incorrect_difficulty(candidate):
    header = replace(
        candidate.header,
        bits=0x2000fffe,
        nonce=337
    )
    target = bits_to_target(header.bits)
    assert meets_pow(hash_block(header), target)
    assert not verify_pow(header)
    with pytest.raises(ValueError):
        mine_block(replace(candidate, header=header))

def test_invalid_block_body(candidate):
    modified = replace(candidate, tx=(b"tampered",))
    with pytest.raises(ValueError):
        mine_block(modified)


def test_mining_immutability(candidate):
    original_header = candidate.header
    result = mine_block(candidate)
    assert candidate.header == original_header
    assert candidate.header.nonce == 0
    assert result.block is not None
    assert result.block.tx == candidate.tx
    assert result.block.header.merkle_root == candidate.header.merkle_root
    assert replace(
        result.block.header, nonce=0
    ) == original_header