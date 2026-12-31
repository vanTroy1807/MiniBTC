from dataclasses import FrozenInstanceError, replace
import unittest

from minibtc.block import create_block, hash_block, serialize_header, verify_block_body
from minibtc.blockchain import Blockchain, create_genesis_block
from minibtc.crypto import hash256
from minibtc.merkle import merkle_root
from minibtc.mining import NETWORK_BITS, mine_block, verify_pow
from minibtc.transaction import (
    MAX_AMOUNT,
    MAX_INPUTS,
    MAX_OUTPUTS,
    MAX_SIGNATURE_SIZE,
    MAX_UINT32,
    OutPoint,
    Transaction,
    TxInput,
    TxOutput,
    deserialize_transaction,
    serialize_transaction,
    transaction_id,
)


# Public secp256k1 test points G and -G, not private key material.
KEY_A = bytes.fromhex(
    "0279be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798"
)
KEY_B = b"\x03" + KEY_A[1:]


class TestTransaction(unittest.TestCase):
    def setUp(self):
        self.outpoint = OutPoint(bytes(range(32)), 0x01020304)
        self.txin = TxInput(self.outpoint, b"\xaa\xbb")
        self.txout = TxOutput(0x0102030405060708, KEY_A)
        self.tx = Transaction(1, (self.txin,), (self.txout,))

    def test_wire_vector(self):
        expected = bytes.fromhex(
            "01000000"             # version
            "00"                   # normal transaction
            "01000000"             # one input
            "000102030405060708090a0b0c0d0e0f"
            "101112131415161718191a1b1c1d1e1f"  # raw txid
            "04030201"             # output index, little-endian
            "02aabb"               # signature length and bytes
            "01000000"             # one output
            "0807060504030201"     # amount, little-endian
        ) + KEY_A

        self.assertEqual(serialize_transaction(self.tx), expected)
        self.assertEqual(transaction_id(self.tx), hash256(expected))
        self.assertEqual(
            transaction_id(self.tx).hex(),
            "cba630413a68838d8049d6a6515e6b666723183e3792dc5bbb7faf9459e4e7ba",
        )
        self.assertEqual(len(transaction_id(self.tx)), 32)
        self.assertEqual(deserialize_transaction(expected), self.tx)

    def test_round_trip_and_determinism(self):
        another = Transaction(
            1, (TxInput(OutPoint(bytes(range(32)), 0x01020304), b"\xaa\xbb"),),
            (TxOutput(0x0102030405060708, KEY_A),)
        )
        self.assertIsNot(self.tx, another)
        self.assertEqual(serialize_transaction(self.tx), serialize_transaction(another))
        self.assertEqual(transaction_id(self.tx), transaction_id(another))

        serialized = serialize_transaction(self.tx)
        self.assertEqual(serialize_transaction(deserialize_transaction(serialized)), serialized)

    def test_field_changes_affect_identity(self):
        variants = (
            replace(self.tx, version=2),
            replace(self.tx, inputs=(replace(self.txin, outpoint=OutPoint(bytes(32), 0)),)),
            replace(self.tx, inputs=(replace(self.txin, outpoint=replace(self.outpoint, index=1)),)),
            replace(self.tx, inputs=(replace(self.txin, signature=b"\xaa"),)),
            replace(self.tx, outputs=(replace(self.txout, amount=self.txout.amount + 1),)),
            replace(self.tx, outputs=(replace(self.txout, public_key=KEY_B),)),
        )

        for variant in variants:
            with self.subTest(variant=variant):
                self.assertNotEqual(serialize_transaction(self.tx), serialize_transaction(variant))
                self.assertNotEqual(transaction_id(self.tx), transaction_id(variant))

    def test_input_and_output_order(self):
        second_input = TxInput(OutPoint(bytes(32), 2), b"")
        second_output = TxOutput(7, KEY_B)
        tx = Transaction(
            1, (self.txin, second_input), (self.txout, second_output)
        )
        for other in (
            replace(tx, inputs=tx.inputs[::-1]),
            replace(tx, outputs=tx.outputs[::-1]),
        ):
            with self.subTest(other=other):
                self.assertNotEqual(transaction_id(tx), transaction_id(other))

        self.assertEqual(deserialize_transaction(serialize_transaction(tx)), tx)

    def test_outpoints_are_hashable_and_indexed(self):
        same = OutPoint(self.outpoint.txid, self.outpoint.index)
        different_index = replace(same, index=0)
        different_txid = replace(same, txid=bytes(32))
        mapping = {self.outpoint: "first", different_index: "second"}

        self.assertEqual(mapping[same], "first")
        self.assertEqual(mapping[different_index], "second")
        self.assertNotIn(different_txid, mapping)

    def test_immutable_fields(self):
        for obj, field, value in (
            (self.outpoint, "index", 1),
            (self.txin, "signature", b"changed"),
            (self.txout, "amount", 1),
            (self.tx, "version", 2),
        ):
            with self.subTest(field=field):
                with self.assertRaises(FrozenInstanceError):
                    setattr(obj, field, value)

    def test_invalid_outpoints(self):
        for txid in (bytes(31), bytes(33), "00" * 32, bytearray(32)):
            with self.subTest(txid=txid), self.assertRaises(ValueError):
                OutPoint(txid, 0)

        for index in (-1, MAX_UINT32 + 1, True, 1.5):
            with self.subTest(index=index), self.assertRaises(ValueError):
                OutPoint(bytes(32), index)

        self.assertEqual(OutPoint(bytes(32), MAX_UINT32).index, MAX_UINT32)

    def test_invalid_amounts(self):
        for amount in (-1, 0, True, 1.5, MAX_AMOUNT + 1):
            with self.subTest(amount=amount), self.assertRaises(ValueError):
                TxOutput(amount, KEY_A)

        output = TxOutput(MAX_AMOUNT, KEY_A)
        tx = replace(self.tx, outputs=(output,))
        self.assertEqual(deserialize_transaction(serialize_transaction(tx)), tx)

    def test_invalid_public_key_fields(self):
        for key in (bytes(32), bytes(34), b"\x04" + bytes(32), bytearray(KEY_A), "key"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                TxOutput(1, key)

    def test_invalid_input_fields(self):
        with self.assertRaises(ValueError):
            TxInput("not an outpoint")
        for signature in ("signature", bytearray(b"x"), bytes(MAX_SIGNATURE_SIZE + 1)):
            with self.subTest(signature=signature), self.assertRaises(ValueError):
                TxInput(self.outpoint, signature)

        for signature in (b"", bytes(MAX_SIGNATURE_SIZE)):
            with self.subTest(signature=signature):
                tx = replace(self.tx, inputs=(replace(self.txin, signature=signature),))
                self.assertEqual(deserialize_transaction(serialize_transaction(tx)), tx)

    def test_invalid_transaction_fields(self):
        for fields in (
            {"version": -1},
            {"version": MAX_UINT32 + 1},
            {"version": True},
            {"version": 1.5},
            {"inputs": ()},
            {"outputs": ()},
            {"inputs": [self.txin]},
            {"outputs": [self.txout]},
            {"inputs": ("invalid",)},
            {"outputs": ("invalid",)},
            {"inputs": (self.txin,) * (MAX_INPUTS + 1)},
            {"outputs": (self.txout,) * (MAX_OUTPUTS + 1)},
            {"outputs": (TxOutput(MAX_AMOUNT, KEY_A), TxOutput(1, KEY_A))},
        ):
            with self.subTest(fields=tuple(fields)), self.assertRaises(ValueError):
                replace(self.tx, **fields)

    def test_duplicate_inputs(self):
        second_input = TxInput(self.outpoint, b"different signature")
        with self.assertRaises(ValueError):
            replace(self.tx, inputs=(self.txin, second_input))

    def test_reserved_coinbase_representation(self):
        coinbase = Transaction(1, (), (TxOutput(50, KEY_A),), 1)
        expected = (
            bytes.fromhex("01000000010100000000000000010000003200000000000000")
            + KEY_A
        )
        self.assertEqual(serialize_transaction(coinbase), expected)
        self.assertEqual(deserialize_transaction(expected), coinbase)
        self.assertNotEqual(transaction_id(coinbase), transaction_id(replace(coinbase, coinbase_height=2)))

        for fields in (
            {"coinbase_height": 0},
            {"coinbase_height": -1},
            {"coinbase_height": True},
            {"coinbase_height": MAX_UINT32 + 1},
            {"inputs": (self.txin,)},
        ):
            with self.subTest(fields=fields), self.assertRaises(ValueError):
                replace(coinbase, **fields)

    def test_parser_rejects_truncation_and_trailing_data(self):
        raw = serialize_transaction(self.tx)
        for length in range(len(raw)):
            with self.subTest(length=length), self.assertRaises(ValueError):
                deserialize_transaction(raw[:length])
        with self.assertRaises(ValueError):
            deserialize_transaction(raw + b"\x00")
        with self.assertRaises(ValueError):
            deserialize_transaction(bytearray(raw))

    def test_parser_rejects_invalid_type_counts_and_signature_length(self):
        raw = serialize_transaction(self.tx)
        # Version and type occupy 5 bytes; signature length follows the outpoint.
        for changed in (
            raw[:4] + b"\x02" + raw[5:],
            raw[:5] + bytes(4) + raw[9:],
            raw[:5] + (MAX_INPUTS + 1).to_bytes(4, "little") + raw[9:],
            raw[:45] + bytes([MAX_SIGNATURE_SIZE + 1]) + raw[46:],
            raw[:48] + bytes(4) + raw[52:],
            raw[:48] + (MAX_OUTPUTS + 1).to_bytes(4, "little") + raw[52:],
        ):
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                deserialize_transaction(changed)

    def test_parser_checks_duplicate_inputs_and_output_fields(self):
        raw = serialize_transaction(self.tx)
        # Assemble a malformed payload with two identical input outpoints.
        duplicate = raw[:5] + (2).to_bytes(4, "little") + raw[9:48] * 2 + raw[48:]
        with self.assertRaises(ValueError):
            deserialize_transaction(duplicate)
        with self.assertRaises(ValueError):
            deserialize_transaction(raw[:52] + bytes(8) + raw[60:])
        with self.assertRaises(ValueError):
            deserialize_transaction(raw[:-33] + b"\x04" + KEY_A[1:])

    def test_genesis_unchanged(self):
        genesis = create_genesis_block()
        self.assertEqual(genesis.tx, (b"MiniBTC genesis",))
        self.assertEqual(genesis.header.nonce, 364)
        self.assertEqual(len(serialize_header(genesis.header)), 84)
        self.assertEqual(
            hash_block(genesis.header).hex(),
            "a106f79d29f46e0b99e3dc4ef7121bbed1fc6dfad9551f61d339fa52f6012100",
        )
        self.assertTrue(verify_pow(genesis.header))
        with self.assertRaises(ValueError):
            deserialize_transaction(genesis.tx[0])

    def test_block_merkle_integration(self):
        raw = serialize_transaction(self.tx)
        other = replace(self.tx, version=2)
        other_raw = serialize_transaction(other)
        self.assertEqual(merkle_root([raw]), transaction_id(self.tx))

        block = create_block(1, bytes(32), 100, NETWORK_BITS, 0, (raw, other_raw))
        self.assertEqual(
            block.header.merkle_root,
            hash256(transaction_id(self.tx) + transaction_id(other)),
        )
        self.assertEqual(block.header.tx_cnt, 2)
        self.assertTrue(verify_block_body(block))
        self.assertFalse(verify_block_body(replace(block, tx=(other_raw, raw))))

    def test_serialized_transaction_can_be_mined_structurally(self):
        chain = Blockchain()
        raw = serialize_transaction(self.tx)
        candidate = chain.create_next_block((raw,), 100)
        mined = mine_block(candidate, max_nonce=100_000).block
        self.assertIsNotNone(mined)
        self.assertTrue(chain.append_block(mined))
        self.assertEqual(chain.tip.tx, (raw,))
        self.assertEqual(chain.tip.header.merkle_root, transaction_id(self.tx))
        # This is a Phase 2 structural/PoW check, NOT spending authorization.
