## Cryptographic Hashing

MiniBTC uses SHA-256 as its foundational hashing algorithm.

The hash_data function accepts bytes and returns a
64-character hexadecimal digest.

Unlike Bitcoin's frequent use of double SHA-256,
this foundational utility performs a single SHA-256 operation.

### Double SHA-256

The hash256 function implements Bitcoin-style double SHA-256.

It accepts bytes and returns a 32-byte digest.
The second SHA-256 operation hashes the raw digest of
the first operation, not its hexadecimal representation.

## Cryptographic Hash Experiments

- Avalanche effect: Across 100 trials, flipping one input
  bit changed an average of 125.71 out of 256 digest bits
  (49.11%), close to the theoretical expectation of 50%.

- Collision experiment: Truncating double SHA-256 to 16 bits
  produced a collision between inputs "400" and "825"
  after 826 attempts, with the truncated digest 7eca.

These experiments demonstrate hash properties and are
separate from the core MiniBTC implementation.

## Public and Private Keys

MiniBTC uses coincurve (libsecp256k1 bindings) for
elliptic curve cryptography.

- Private keys: securely generated 32-byte scalars.
- Public keys: 33-byte compressed secp256k1 points.
- Public key derivation is deterministic.
- Invalid private key lengths and scalar values are rejected.

MiniBTC uses Python 3.13 for compatibility with coincurve.

## Digital Signatures

MiniBTC uses ECDSA over the secp256k1 curve through coincurve.

- Messages are hashed using double SHA-256 before signing.
- Signatures are DER-encoded.
- Secure deterministic nonce generation is handled by coincurve.
- Verification uses the message, public key and signature.
- Additional hashing is disabled using hasher=None.
- Malformed signatures and invalid public keys return False.

## Elliptic Curve Experiment

An educational implementation of the elliptic curve
y² = x³ + 7 (mod 17) is provided in experiments/ecc.py.

It implements point validation, point addition, point
doubling and scalar multiplication using double-and-add
in O(log d) point operations.

This implementation is strictly educational and is not
used for cryptographic operations in the core protocol.
MiniBTC continues to use coincurve and secp256k1.

## Merkle trees

MiniBTC hashes each raw item with `hash256`. Each parent hashes the
concatenation of two raw 32-byte child digests. At any level with an
odd number of nodes, the last digest is duplicated before pairing.
Proofs list sibling digests and their left/right positions from leaf
to root.

Duplicate-last padding makes the root ambiguous with respect to item
count. For example, `[A, B, C]` and `[A, B, C, C]` produce the same
root. Future block validation must check the transaction list against
the block's validation rules in addition to comparing its Merkle root.


## Block Architecture and Serialization

MiniBTC uses an immutable BlockHeader and Block representation.
Block contents are stored as an ordered tuple of byte strings.

### Header Format

| Field       | Size     |
|-------------|----------|
| Version     | 4 bytes  |
| Prev Hash   | 32 bytes |
| Merkle Root | 32 bytes |
| Timestamp   | 4 bytes  |
| Bits        | 4 bytes  |
| Nonce       | 4 bytes  |
| Tx Count    | 4 bytes  |

Total serialized header size: 84 bytes.

- All integers are unsigned 32-bit, little-endian values.
- Hash fields contain raw 32-byte digests without byte reversal.
- Block hashes are calculated using double SHA-256 of the
  serialized header.
- Hashes are computed on demand rather than cached.
- Blocks must contain at least one transaction.
- Body verification independently checks the transaction count
  and recomputes the Merkle root.
- Bits encodes the required network difficulty in compact form.

### Differences from Bitcoin

MiniBTC extends Bitcoin's 80-byte header with a 4-byte
transaction count to address duplicate-last Merkle tree
ambiguity.

MiniBTC also uses an unsigned version field and retains its
existing raw hash representation.

This section describes stateless block structure. Proof-of-work
and blockchain linking are implemented below; transaction-aware
validation is still pending.

## Blockchain Structure and Validation

MiniBTC maintains an ordered chain of immutable blocks.

### Genesis Block

Genesis is the fixed, pre-mined history anchor described in
Integrated Blockchain Validation below. Its deterministic
construction ensures that independent blockchain instances
share the same initial block.

### Chain Validation

- Empty chains are rejected.
- Genesis must match the expected genesis block.
- Every block must pass structural and proof-of-work validation.
- Every non-genesis block must reference its predecessor's hash.
- Invalid blocks are rejected without modifying the accepted chain.
- Genesis has height zero.

### Current Limitations

Hash linking and proof-of-work require a modified history to be
re-mined, but do not by themselves resolve competing valid chains.
Fork choice and consensus are not yet implemented.

## Proof-of-Work and Mining

MiniBTC uses double SHA-256 proof-of-work with a fixed
educational network difficulty.

### Network Parameters

- Network bits: 0x2000ffff
- Maximum target: 65535 << 232
- Expected attempts per block: approximately 256
- Nonce range: 0 to 2^32 - 1

### Compact Target Encoding

The 32-bit compact representation consists of an 8-bit
exponent, a sign bit and a 23-bit coefficient.

Negative, zero, overflowing and above-limit targets
are rejected.

### Proof-of-Work Verification

Raw block hashes are interpreted as little-endian integers.

A proof is valid when:

    hash_integer <= target

The header's bits field must exactly match NETWORK_BITS.

### Mining

Mining sequentially searches the permitted nonce range.
Each attempt constructs a new immutable header while
preserving the existing Merkle root and block contents.

Mining returns:

- Successfully mined block, or None upon exhaustion
- Number of attempts
- Elapsed time
- Hash rate in hashes per second

### Current Limitations

- Network difficulty is fixed.
- Dynamic difficulty adjustment is not implemented.
- Blockchain-level proof-of-work enforcement is active.
- Fork choice and contextual timestamp rules are not implemented.

## Integrated Blockchain Validation

MiniBTC enforces structural integrity, fixed network difficulty,
proof-of-work and previous-hash linkage for every accepted block.

### Genesis Block

- Version: 1
- Previous hash: 32 zero bytes
- Timestamp: 0
- Bits: 0x2000ffff
- Nonce: 364
- Transactions: (b"MiniBTC genesis",)

Genesis is constructed deterministically using a pre-mined nonce.

Raw genesis hash:

a106f79d29f46e0b99e3dc4ef7121bbed1fc6dfad9551f61d339fa52f6012100

### Block Acceptance Rules

Every accepted block must satisfy:

1. Valid header fields and serialization.
2. Non-empty transaction contents.
3. Correct transaction count.
4. Correct Merkle root.
5. No duplicate transaction placeholders within the block.
6. Required network difficulty.
7. Valid proof-of-work.
8. Correct previous-block hash for non-genesis blocks.

Failed append operations leave the blockchain unchanged.

### Duplicate Transaction Policy

Identical byte-string transaction placeholders are rejected
within a single block. Repetition across different blocks is
permitted.

This is an educational policy, not UTXO or double-spend validation.

### Limitations

- Difficulty remains fixed.
- Transaction semantics and UTXOs are pending.
- Networking and competing-chain selection are pending.
- Alternative histories can remain valid if successfully re-mined.
- The blockchain is intended exclusively for local experimentation.

## Transaction Architecture and UTXO Foundations (Phase 3.1)

### Data model

Transactions and their components are frozen dataclasses:

- OutPoint: a raw 32-byte previous transaction ID and an unsigned
  32-bit output index (zero-based).
- TxInput: one outpoint and a byte-string signature field.
- TxOutput: a positive integer amount and a 33-byte compressed
  public-key field. The latter commits to the intended pay-to-public-key
  ownership condition.
- Transaction: an unsigned 32-bit version, ordered immutable tuples
  of inputs and outputs, and an optional coinbase height.

Amounts use indivisible integer units, not floating point. An individual
output amount and the sum of a transaction's outputs are bounded by
2^64 - 1. Normal transaction state previews also enforce this bound on
their total consumed input value. These bounds are educational encoding
and accounting limits, not a defined monetary supply or subsidy schedule.

A normal transaction requires at least one input and one output. A
transaction cannot contain the same input outpoint twice even if the
signature fields differ. Outputs may repeat in amount or ownership;
their positions distinguish their outpoints. A maximum of 10,000 inputs
and 10,000 outputs is allowed per transaction. Boolean values are not
accepted for integer fields.

Public-key fields must contain exactly 33 bytes with prefix 0x02 or
0x03. Phase 3.1 checks this encoding shape, not curve-point validity or
spending authorization. Signatures are opaque byte strings of 0 to 72
bytes; an empty signature is an unsigned construction placeholder.
Full public-key and DER signature validation and ECDSA verification are
Phase 3.2 responsibilities.

The coinbase representation reserves a distinct type tag and a positive
unsigned 32-bit block height, with zero inputs and at least one output.
The height distinguishes otherwise identical coinbase transactions.
This is only a wire-format reservation: Phase 3.1 does not validate
coinbase issuance or allow it to change the UTXO state.

### Canonical binary encoding

All integer fields are unsigned little-endian. A raw hash is stored
without reversal. Fields are encoded consecutively, in this exact order:

| Field | Size |
|---|---:|
| Version | 4 bytes |
| Type tag (0 = normal, 1 = reserved coinbase) | 1 byte |
| Coinbase height (only for type 1) | 4 bytes |
| Input count | 4 bytes |
| Inputs, in order | Variable |
| Output count | 4 bytes |
| Outputs, in order | 41 bytes each |

Each input consists of:

| Field | Size |
|---|---:|
| Referenced transaction ID | 32 raw bytes |
| Referenced output index | 4 bytes |
| Signature length | 1 byte |
| Signature bytes | Specified length |

Each output consists of:

| Field | Size |
|---|---:|
| Amount | 8 bytes |
| Compressed public-key field | 33 bytes |

The deterministic serializer and strict decoder preserve input and
output ordering. The decoder rejects invalid field values, unsupported
type tags, excessive counts or signature lengths, missing bytes,
duplicate inputs, and trailing bytes. Fixed-width fields and explicit
lengths avoid ambiguous concatenation.

The transaction ID is the raw 32-byte digest

    transaction_id(tx) = hash256(serialize_transaction(tx))

It commits to all serialized fields including the signature bytes.
Consequently an unsigned construction transaction and its signed
version have different IDs. Signing will use a separate deterministic
preimage in Phase 3.2; it must not sign the final ID containing the
signature itself.

### UTXO representation and staged state transitions

The UTXO set is a dictionary mapping OutPoint to TxOutput. A lookup
returns the output or None if it is absent. Each output of a transaction
has the identity (transaction_id(tx), output index), using its order in
the final serialized transaction.

created_outputs(tx) derives these outpoint/output pairs without
inserting them into authoritative state. preview_utxo_transition(utxos,
tx) stages a normal transaction's changes in a new dictionary:

1. Resolve every input outpoint in the pre-transition UTXO set.
2. Enforce the input-value limit and that output value does not exceed
   input value.
3. Derive the new outpoints and reject any collision with an existing
   outpoint, including an outpoint that would otherwise be consumed.
4. Copy the state, remove consumed outputs, and add the new outputs.
5. Return the proposed dictionary. The original state remains unchanged
   on success and on failure.

A nonnegative input/output difference is permitted but fee accounting
is deferred. Reusing a consumed input against the proposed state fails.
This helper does NOT establish that a transaction is authorized, and
must not be used alone for accepted-chain state. In particular it
deliberately does not check signatures or prove ownership. It rejects
all coinbase transitions while issuance rules are pending.

No authoritative UTXO state is installed in Blockchain in this
milestone. Test fixtures may contain explicit synthetic outputs to
exercise the state-transition algorithm, but the eventual accepted
UTXO state starts empty. There is no implicit monetary issuance.

### Integration with the existing block engine

Block.tx remains tuple[bytes, ...]. For a genuine transaction, store
serialize_transaction(tx) in the tuple, not transaction_id(tx).
The Merkle implementation already applies hash256 to each raw item,
so the transaction ID is exactly the corresponding Merkle leaf.
Passing a transaction ID as the raw item would hash it again.

The 84-byte header, fixed proof-of-work parameters, deterministic genesis
body and genesis hash remain unchanged. Genesis is a historical anchor,
not a serialized normal or coinbase transaction, and creates no spendable
outputs. Do not attempt to decode its placeholder as a transaction.

Phase 2 structural and PoW acceptance still allows byte placeholders.
It does not yet enforce transaction semantics. In Phase 3.3,
transaction-aware acceptance must decode canonical non-genesis bodies,
validate their transactions against staged state, enforce coinbase and
fee rules, and commit the chain and UTXO state only after all checks pass.
Previously accepted placeholder demonstration chains are not guaranteed
to be valid under those future rules.

### Intentional differences from Bitcoin

MiniBTC uses fixed-width length/count fields and a dedicated transaction
type tag, positive uint64 amounts, and a restricted pay-to-public-key
representation rather than Bitcoin's full transaction wire format and
script system. There are no script opcodes, SegWit, sequence numbers or
locktime in this milestone. Signature preimage details, full
authorization, wallet behavior, coinbase monetary policy, fees, mempool
and transaction-aware chain acceptance remain pending.
