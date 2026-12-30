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
- Bits is reserved for compact difficulty encoding.

### Differences from Bitcoin

MiniBTC extends Bitcoin's 80-byte header with a 4-byte
transaction count to address duplicate-last Merkle tree
ambiguity.

MiniBTC also uses an unsigned version field and retains its
existing raw hash representation.

Real transaction validation, proof-of-work validation and
blockchain linking are not implemented at this stage.

## Blockchain Structure and Validation

MiniBTC maintains an ordered chain of immutable blocks.

### Genesis Block

The genesis block uses fixed parameters:

- Version: 1
- Previous hash: 32 zero bytes
- Timestamp: 0
- Bits: 0
- Nonce: 0
- Transactions: (b"MiniBTC genesis",)

Its deterministic construction ensures that independent
blockchain instances share the same initial block.

### Chain Validation

- Empty chains are rejected.
- Genesis must match the expected genesis block.
- Every block must pass structural validation.
- Every non-genesis block must reference its predecessor's hash.
- Invalid blocks are rejected without modifying the accepted chain.
- Genesis has height zero.

### Current Limitations

Hash linking detects inconsistent historical modifications but
does not prevent history from being rewritten with recomputed
hashes.

Proof-of-work, difficulty validation and consensus are not yet
implemented.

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
- Blockchain-level proof-of-work enforcement is pending.
- The original genesis block still uses placeholder bits
  and nonce values.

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