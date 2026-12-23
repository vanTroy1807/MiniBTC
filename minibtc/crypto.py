import hashlib

def hash_data(data: bytes) -> str:
    h = hashlib.sha256(data)
    # h.digest()
    return h.hexdigest()

print(hash_data(b"Hello"))
