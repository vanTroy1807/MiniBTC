from minibtc.transaction import (
    MAX_AMOUNT,
    OutPoint,
    Transaction,
    TxOutput,
    transaction_id,
)


UTXOSet = dict[OutPoint, TxOutput]


def lookup_utxo(utxos: UTXOSet, outpoint: OutPoint) -> TxOutput | None:
    return utxos.get(outpoint)


def created_outputs(tx: Transaction) -> UTXOSet:
    txid = transaction_id(tx)
    return {
        OutPoint(txid, index): output
        for index, output in enumerate(tx.outputs)
    }


def preview_utxo_transition(utxos: UTXOSet, tx: Transaction) -> UTXOSet:
    """Return a proposed UTXO state, NOT a fully validated transaction.

    Check availability, outpoint collisions and value conservation without
    modifying the caller's state. Authorization is not checked in Phase 3.1.
    Coinbase cannot be applied until its issuance rules are implemented.
    """
    if not isinstance(tx, Transaction):
        raise ValueError("Expected a Transaction")
    if tx.coinbase_height is not None:
        raise ValueError("Coinbase state transitions are not implemented")

    spent = [txin.outpoint for txin in tx.inputs]

    input_total = 0
    for outpoint in spent:
        output = lookup_utxo(utxos, outpoint)
        if output is None:
            raise ValueError("Missing or spent input")
        if not isinstance(output, TxOutput):
            raise ValueError("Invalid referenced UTXO")
        input_total += output.amount

    if input_total > MAX_AMOUNT:
        raise ValueError("Total input amount exceeds limit")

    output_total = sum(output.amount for output in tx.outputs)
    if output_total > input_total:
        raise ValueError("Transaction outputs exceed input value")

    created = created_outputs(tx)
    if any(outpoint in utxos for outpoint in created):
        raise ValueError("Created outpoint already exists")

    updated = utxos.copy()

    for outpoint in spent:
        del updated[outpoint]

    updated.update(created)
    return updated
