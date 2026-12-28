import pytest
from dataclasses import replace
from minibtc.block import (BlockHeader, Block, serialize_header, hash_block, create_block, verify_block_body)
from minibtc.crypto import hash256
from minibtc.merkle import merkle_root

@pytest.fixture
def header():
    return BlockHeader(
        0x01020304,
        bytes(range(32)),
        bytes(range(32, 64)),
        0x12345678,
        0x1D00FFFF,
        0x0A0B0C0D,
        3
    )


@pytest.fixture
def block():
    return create_block(
        1, bytes(32), 1234567890, 0, 0,
        (b"A", b"B", b"C")
    )


def test_serialization(header):
    expected = (
        bytes.fromhex("04030201")
        + bytes(range(32))
        + bytes(range(32, 64))
        + bytes.fromhex("78563412")
        + bytes.fromhex("ffff001d")
        + bytes.fromhex("0d0c0b0a")
        + bytes.fromhex("03000000")
    )

    serialized = serialize_header(header)

    assert isinstance(serialized, bytes)
    assert len(serialized) == 84
    assert serialized == expected
    assert serialize_header(replace(header)) == serialized


def test_hash_block(header):
    digest = hash_block(header)

    assert isinstance(digest, bytes)
    assert len(digest) == 32
    assert digest == hash256(serialize_header(header))
    assert digest == hash_block(replace(header))


@pytest.mark.parametrize("field,value", [
    ("version", 2),
    ("prev_hash", bytes(32)),
    ("merkle_root", bytes(32)),
    ("timestamp", 100),
    ("bits", 100),
    ("nonce", 100),
    ("tx_cnt", 4)
])
def test_header_modification(header, field, value):
    modified = replace(header, **{field: value})

    assert serialize_header(modified) != serialize_header(header)
    assert hash_block(modified) != hash_block(header)


def test_create_block(block):
    assert isinstance(block, Block)
    assert isinstance(block.header, BlockHeader)
    assert block.header.tx_cnt == 3
    assert block.header.merkle_root == merkle_root(list(block.tx))
    assert verify_block_body(block)


def test_modified_transaction(block):
    modified = replace(block, tx=(b"A", b"B", b"X"))

    assert hash_block(modified.header) == hash_block(block.header)
    assert not verify_block_body(modified)


def test_duplicate_last_ambiguity(block):
    modified = replace(block, tx=(b"A", b"B", b"C", b"C"))

    assert merkle_root(list(modified.tx)) == block.header.merkle_root
    assert not verify_block_body(modified)


@pytest.mark.parametrize("field,value", [
    ("prev_hash", bytes(31)),
    ("prev_hash", bytes(33)),
    ("merkle_root", bytes(31)),
    ("merkle_root", bytes(33)),
    ("tx_cnt", 0)
])
def test_invalid_header(header, field, value):
    with pytest.raises(ValueError):
        serialize_header(replace(header, **{field: value}))


@pytest.mark.parametrize("field", [
    "version", "timestamp", "bits", "nonce", "tx_cnt"
])
@pytest.mark.parametrize("value", [-1, 2**32, True, 1.5])
def test_invalid_integer(header, field, value):
    with pytest.raises(ValueError):
        serialize_header(replace(header, **{field: value}))


@pytest.mark.parametrize("tx", [
    (),
    [b"A"],
    ("A",)
])
def test_invalid_transactions(tx):
    with pytest.raises(ValueError):
        create_block(1, bytes(32), 100, 0, 0, tx)


def test_invalid_block_body(block):
    assert not verify_block_body(replace(block, tx=()))
    assert not verify_block_body(replace(block, tx=[b"A"]))
    assert not verify_block_body(replace(block, tx=("A",)))


def test_invalid_block_creation():
    with pytest.raises(ValueError):
        create_block(1, bytes(31), 100, 0, 0, (b"A",))