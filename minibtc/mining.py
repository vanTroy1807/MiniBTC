from minibtc.block import Block, BlockHeader, hash_block
from minibtc.blockchain import validate_block_structure
from dataclasses import dataclass, replace
from time import perf_counter
NETWORK_BITS = 0x2000ffff
POW_LIMIT = 65535 << 232
MAX_NONCE = 2**32 - 1

@dataclass(frozen=True)
class MiningResult:
    block: Block | None
    attempts: int
    elapsed: float
    hash_rate: float


def bits_to_target(bits: int) -> int:
    if type(bits) is not int or not 0 <= bits < 2**32:
        raise ValueError("Invalid bits")
    exp = bits >> 24
    coeff = bits & 0x007fffff
    sign = bits & 0x00800000
    if sign:
        raise ValueError("Negative target")
    if exp > 3:
        t = coeff << (8 * (exp - 3))
    else:
        t = coeff >> (8 * (3 - exp))
    if t == 0 or (t >= 2 ** 256 or t > POW_LIMIT):
        raise ValueError("Invalid target") 
    return t


def meets_pow(digest: bytes, target: int) -> bool:
    if not isinstance(digest, bytes) or len(digest) != 32:
        return False
    if type(target) is not int or not 0 < target <= POW_LIMIT:
        return False
    return int.from_bytes(digest, "little") <= target

def verify_pow(header: BlockHeader) -> bool:
    try:
        if header.bits != NETWORK_BITS:
            return False
        target = bits_to_target(header.bits)
        header_hash = hash_block(header)
        return meets_pow(header_hash, target)
    except ValueError:
        return False

def mine_block(block: Block, max_nonce: int = MAX_NONCE) -> MiningResult:
    if type(max_nonce) is not int or not 0 <= max_nonce <= MAX_NONCE:
        raise ValueError("Invalid nonce limit")
    if not validate_block_structure(block):
        raise ValueError("Invalid block structure")
    if block.header.bits != NETWORK_BITS:
        raise ValueError("Incorrect network difficulty")
    target = bits_to_target(block.header.bits)
    start = perf_counter()
    attempts = 0
    mined_block = None
    for nonce in range(max_nonce + 1):
        header = replace(block.header, nonce=nonce)
        header_hash = hash_block(header)
        attempts += 1
        if meets_pow(header_hash, target):
            mined_block = replace(block, header=header)
            break
    elapsed = perf_counter() - start
    hash_rate = attempts / elapsed if elapsed > 0 else 0.0
    return MiningResult(mined_block, attempts, elapsed, hash_rate)


# mining first block
if __name__ == "__main__":
    from minibtc.blockchain import create_genesis_block
    from minibtc.block import create_block

    genesis = create_genesis_block()

    candidate = create_block(
        1,
        hash_block(genesis.header),
        100,
        NETWORK_BITS,
        0,
        (b"A",)
    )

    result = mine_block(candidate)

    print("Attempts:", result.attempts)
    print("Elapsed:", result.elapsed)
    print("Hash rate:", result.hash_rate, "H/s")

    if result.block is not None:
        header = result.block.header
        print("Nonce:", header.nonce)
        print("Block hash:", hash_block(header).hex())
        print("Valid PoW:", verify_pow(header))
        print("actual: ", hash_block(header)[::-1].hex())