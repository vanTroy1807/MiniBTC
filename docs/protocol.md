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