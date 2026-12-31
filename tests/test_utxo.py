from dataclasses import replace
import unittest

from minibtc.transaction import (
    MAX_AMOUNT,
    OutPoint,
    Transaction,
    TxInput,
    TxOutput,
    transaction_id,
)
from minibtc.utxo import created_outputs, lookup_utxo, preview_utxo_transition
from tests.test_transaction import KEY_A, KEY_B


class TestUTXO(unittest.TestCase):
    def setUp(self):
        self.first = OutPoint(b"A" * 32, 0)
        self.second = OutPoint(b"B" * 32, 1)
        self.unrelated = OutPoint(b"C" * 32, 0)
        # Explicit test fixtures only; no protocol issuance or genesis funds.
        self.state = {
            self.first: TxOutput(6, KEY_A),
            self.second: TxOutput(9, KEY_A),
            self.unrelated: TxOutput(4, KEY_A),
        }
        self.tx = Transaction(
            1,
            (TxInput(self.first), TxInput(self.second)),
            (TxOutput(12, KEY_B), TxOutput(2, KEY_A)),
        )

    def test_lookup(self):
        self.assertEqual(lookup_utxo(self.state, self.first), TxOutput(6, KEY_A))
        self.assertIsNone(lookup_utxo(self.state, OutPoint(b"X" * 32, 0)))

    def test_created_outputs(self):
        txid = transaction_id(self.tx)
        self.assertEqual(
            created_outputs(self.tx),
            {OutPoint(txid, 0): self.tx.outputs[0], OutPoint(txid, 1): self.tx.outputs[1]},
        )

    def test_consumption_and_creation_without_mutation(self):
        original = self.state.copy()
        updated = preview_utxo_transition(self.state, self.tx)

        self.assertIsNot(updated, self.state)
        self.assertEqual(self.state, original)
        self.assertNotIn(self.first, updated)
        self.assertNotIn(self.second, updated)
        self.assertEqual(updated[self.unrelated], original[self.unrelated])
        self.assertEqual(
            updated[OutPoint(transaction_id(self.tx), 0)], TxOutput(12, KEY_B)
        )
        self.assertEqual(
            updated[OutPoint(transaction_id(self.tx), 1)], TxOutput(2, KEY_A)
        )
        self.assertEqual(len(updated), 3)
        self.assertEqual(sum(output.amount for output in updated.values()), 18)

    def test_missing_input_preserves_state(self):
        original = self.state.copy()
        altered = replace(
            self.tx, inputs=(TxInput(self.first), TxInput(OutPoint(b"X" * 32, 0)))
        )
        with self.assertRaises(ValueError):
            preview_utxo_transition(self.state, altered)
        self.assertEqual(self.state, original)

    def test_double_spending_is_rejected(self):
        updated = preview_utxo_transition(self.state, self.tx)
        original = updated.copy()
        with self.assertRaises(ValueError):
            preview_utxo_transition(updated, self.tx)
        self.assertEqual(updated, original)

    def test_no_overwriting_existing_outpoint(self):
        collision = OutPoint(transaction_id(self.tx), 0)
        self.state[collision] = TxOutput(99, KEY_A)
        original = self.state.copy()
        with self.assertRaises(ValueError):
            preview_utxo_transition(self.state, self.tx)
        self.assertEqual(self.state, original)

    def test_overspending_is_rejected(self):
        original = self.state.copy()
        altered = replace(self.tx, outputs=(TxOutput(16, KEY_B),))
        with self.assertRaises(ValueError):
            preview_utxo_transition(self.state, altered)
        self.assertEqual(self.state, original)

    def test_zero_fee_is_allowed_in_preview(self):
        altered = replace(self.tx, outputs=(TxOutput(15, KEY_B),))
        updated = preview_utxo_transition(self.state, altered)
        self.assertEqual(
            sum(output.amount for output in updated.values()),
            sum(output.amount for output in self.state.values()),
        )

    def test_input_total_bound(self):
        state = {
            self.first: TxOutput(MAX_AMOUNT, KEY_A),
            self.second: TxOutput(1, KEY_A),
        }
        original = state.copy()
        with self.assertRaises(ValueError):
            preview_utxo_transition(state, self.tx)
        self.assertEqual(state, original)

    def test_coinbase_cannot_create_spendable_funds_yet(self):
        coinbase = Transaction(1, (), (TxOutput(50, KEY_A),), 1)
        state = {}
        with self.assertRaises(ValueError):
            preview_utxo_transition(state, coinbase)
        self.assertEqual(state, {})

    def test_preview_is_not_authorization(self):
        # Empty signatures are legal structural fields during construction.
        # The preview succeeding does not authorize this spend.
        updated = preview_utxo_transition(self.state, self.tx)
        self.assertIn(OutPoint(transaction_id(self.tx), 0), updated)

    def test_empty_state_has_no_spendable_outputs(self):
        state = {}
        with self.assertRaises(ValueError):
            preview_utxo_transition(state, self.tx)
        self.assertEqual(state, {})
