from minibtc.crypto import hash256

def flip_bit(data: bytes, bit_index: int) -> bytes:
    data = bytearray(data)
    byte_idx = bit_index // 8
    bit_position = bit_index % 8
    data[byte_idx] ^= (1 << bit_position)
    return bytes(data)

def hamming(a: bytes, b: bytes) -> int:
    a = int.from_bytes(a, "big")
    b = int.from_bytes(b, "big")
    dif = a ^ b
    return dif.bit_count()

def exp_loop(n: int = 100):
    tot = 0
    for i in range(n):
        data = str(i).encode()
        modif = flip_bit(data, 0)
        h1 = hash256(data)
        h2 = hash256(modif)
        tot += hamming(h1, h2)
    avg = tot / n
    print(f"Trials: {n}")
    print(f"Average Hamming distance: {avg:.2f}/256")
    print(f"Percentage of changed bits: {avg / 256 * 100:.2f}%")


if __name__ == "__main__":
    exp_loop()