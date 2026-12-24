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