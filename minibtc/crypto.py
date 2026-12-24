import hashlib

def hash_data(data: bytes) -> str:
    h = hashlib.sha256(data)
    # h.digest()
    return h.hexdigest()

print(hash_data(b"Hello"))


def hash256(data: bytes) -> bytes:
    h1 = hashlib.sha256(data).digest()
    h2 = hashlib.sha256(h1)
    return h2.digest()

