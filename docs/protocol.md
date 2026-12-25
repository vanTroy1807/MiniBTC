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