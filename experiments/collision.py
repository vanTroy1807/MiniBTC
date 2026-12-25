from minibtc.crypto import hash256

def find_collision():
    seen = {}
    n = 0
    while True:
        data = str(n).encode()
        h = hash256(data)[:2]
        if h in seen:
            return seen[h], data, h, n + 1
        seen[h] = data
        n += 1

if __name__ == "__main__":
    f, s, h, att = find_collision()

    assert f != s
    assert hash256(f)[:2] == hash256(s)[:2]
    assert hash256(f) != hash256(s)

    print("First input:", f)
    print("Second input:", s)
    print("Collision hash:", h.hex())
    print("Attempts:", att)
    print("Birthday bound:", 256)
    