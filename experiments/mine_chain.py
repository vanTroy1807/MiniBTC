from minibtc.blockchain import Blockchain, validate_chain
from minibtc.mining import mine_block
from minibtc.block import hash_block


def main():
    chain = Blockchain()
    for i in range(1, 4):
        tx = (f"Transaction {i}".encode(),)
        candidate = chain.create_next_block(tx, i * 100)
        result = mine_block(candidate)
        if result.block is None:
            raise RuntimeError("Mining failed")
        if not chain.append_block(result.block):
            raise RuntimeError("Block rejected")
        print(f"\nBlock {chain.height}")
        print("Hash:", hash_block(result.block.header).hex())
        print("Nonce:", result.block.header.nonce)
        print("Attempts:", result.attempts)
        print(f"Elapsed: {result.elapsed:.6f} seconds")
        print(f"Hash rate: {result.hash_rate:.2f} H/s")
    print("\nChain height:", chain.height)
    print("Valid blockchain:", validate_chain(chain.blocks))

if __name__ == "__main__":
    main()