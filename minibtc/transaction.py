from dataclasses import dataclass

from minibtc.crypto import hash256


MAX_UINT32 = 2**32 - 1
MAX_AMOUNT = 2**64 - 1
MAX_INPUTS = 10_000
MAX_OUTPUTS = 10_000
MAX_SIGNATURE_SIZE = 72

NORMAL_TRANSACTION = 0
COINBASE_TRANSACTION = 1


def _check_uint(value: int, maximum: int, field: str) -> None:
    if type(value) is not int or not 0 <= value <= maximum:
        raise ValueError(f"Invalid {field}")


@dataclass(frozen=True)
class OutPoint:
    txid: bytes
    index: int

    def __post_init__(self):
        if type(self.txid) is not bytes or len(self.txid) != 32:
            raise ValueError("Transaction ID must be 32 raw bytes")
        _check_uint(self.index, MAX_UINT32, "output index")


@dataclass(frozen=True)
class TxInput:
    outpoint: OutPoint
    signature: bytes = b""

    def __post_init__(self):
        if not isinstance(self.outpoint, OutPoint):
            raise ValueError("Invalid outpoint")
        if type(self.signature) is not bytes or len(self.signature) > MAX_SIGNATURE_SIZE:
            raise ValueError("Invalid signature field")


@dataclass(frozen=True)
class TxOutput:
    amount: int
    public_key: bytes

    def __post_init__(self):
        _check_uint(self.amount, MAX_AMOUNT, "output amount")
        if self.amount == 0:
            raise ValueError("Output amount must be positive")
        if (
            type(self.public_key) is not bytes
            or len(self.public_key) != 33
            or self.public_key[0] not in (2, 3)
        ):
            raise ValueError("Expected a compressed public key")


@dataclass(frozen=True)
class Transaction:
    version: int
    inputs: tuple[TxInput, ...]
    outputs: tuple[TxOutput, ...]
    coinbase_height: int | None = None

    def __post_init__(self):
        _check_uint(self.version, MAX_UINT32, "transaction version")

        if (
            type(self.inputs) is not tuple
            or len(self.inputs) > MAX_INPUTS
            or not all(isinstance(txin, TxInput) for txin in self.inputs)
        ):
            raise ValueError("Invalid transaction inputs")

        if (
            type(self.outputs) is not tuple
            or not 1 <= len(self.outputs) <= MAX_OUTPUTS
            or not all(isinstance(txout, TxOutput) for txout in self.outputs)
        ):
            raise ValueError("Invalid transaction outputs")

        if self.coinbase_height is None:
            if not self.inputs:
                raise ValueError("Normal transactions require inputs")
        else:
            _check_uint(self.coinbase_height, MAX_UINT32, "coinbase height")
            if self.coinbase_height == 0 or self.inputs:
                raise ValueError("Coinbase representation requires positive height and no inputs")

        outpoints = {txin.outpoint for txin in self.inputs}
        if len(outpoints) != len(self.inputs):
            raise ValueError("Duplicate input outpoint")

        if sum(txout.amount for txout in self.outputs) > MAX_AMOUNT:
            raise ValueError("Total output amount exceeds limit")


def serialize_transaction(tx: Transaction) -> bytes:
    if not isinstance(tx, Transaction):
        raise ValueError("Expected a Transaction")

    data = bytearray(tx.version.to_bytes(4, "little"))

    if tx.coinbase_height is None:
        data.append(NORMAL_TRANSACTION)
    else:
        data.append(COINBASE_TRANSACTION)
        data.extend(tx.coinbase_height.to_bytes(4, "little"))

    data.extend(len(tx.inputs).to_bytes(4, "little"))

    for txin in tx.inputs:
        data.extend(txin.outpoint.txid)
        data.extend(txin.outpoint.index.to_bytes(4, "little"))
        data.append(len(txin.signature))
        data.extend(txin.signature)

    data.extend(len(tx.outputs).to_bytes(4, "little"))

    for txout in tx.outputs:
        data.extend(txout.amount.to_bytes(8, "little"))
        data.extend(txout.public_key)

    return bytes(data)


def deserialize_transaction(data: bytes) -> Transaction:
    if type(data) is not bytes:
        raise ValueError("Expected transaction bytes")

    offset = 0

    def take(size: int) -> bytes:
        nonlocal offset
        end = offset + size
        if end > len(data):
            raise ValueError("Truncated transaction")
        result = data[offset:end]
        offset = end
        return result

    def read_uint(size: int) -> int:
        return int.from_bytes(take(size), "little")

    version = read_uint(4)
    kind = read_uint(1)

    if kind == NORMAL_TRANSACTION:
        coinbase_height = None
    elif kind == COINBASE_TRANSACTION:
        coinbase_height = read_uint(4)
    else:
        raise ValueError("Unknown transaction type")

    input_count = read_uint(4)
    if input_count > MAX_INPUTS:
        raise ValueError("Too many inputs")
    if (input_count == 0) != (coinbase_height is not None):
        raise ValueError("Invalid input count for transaction type")

    inputs = []
    for _ in range(input_count):
        txid = take(32)
        index = read_uint(4)
        size = read_uint(1)
        if size > MAX_SIGNATURE_SIZE:
            raise ValueError("Signature too large")
        signature = take(size)
        inputs.append(TxInput(OutPoint(txid, index), signature))

    output_count = read_uint(4)
    if not 1 <= output_count <= MAX_OUTPUTS:
        raise ValueError("Invalid output count")

    outputs = []
    for _ in range(output_count):
        amount = read_uint(8)
        public_key = take(33)
        outputs.append(TxOutput(amount, public_key))

    if offset != len(data):
        raise ValueError("Trailing transaction bytes")

    return Transaction(version, tuple(inputs), tuple(outputs), coinbase_height)


def transaction_id(tx: Transaction) -> bytes:
    return hash256(serialize_transaction(tx))
