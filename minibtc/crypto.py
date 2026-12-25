import hashlib
from coincurve import PrivateKey

def hash_data(data: bytes) -> str:
    h = hashlib.sha256(data)
    # h.digest()
    return h.hexdigest()


def hash256(data: bytes) -> bytes:
    h1 = hashlib.sha256(data).digest()
    h2 = hashlib.sha256(h1)
    return h2.digest()

def gen_private_key() -> bytes:
    key = PrivateKey()
    return key.secret

def derive_public_key(private_key: bytes) -> bytes:
    if len(private_key) != 32:
        raise ValueError("Private key must be 32 bytes")
    key = PrivateKey(private_key)
    return key.public_key.format(compressed=True)

if __name__=="__main__":
    private = gen_private_key()
    public = derive_public_key(private)
    print(len(private))
    print(len(public))
    print(public.hex()) 