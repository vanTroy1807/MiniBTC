import hashlib
from coincurve import PrivateKey, PublicKey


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
        raise ValueError("ts is not a private key")
    key = PrivateKey(private_key)
    return key.public_key.format(compressed=True)

def sign_message(private_key: bytes, message: bytes) -> bytes:
    if len(private_key) != 32:
        raise ValueError("ts is not a private key")
    key = PrivateKey(private_key)
    digest = hash256(message)
    return key.sign(digest, hasher=None) # hasher=None as we already hashed it with sha256

def verify_signature(public_key: bytes, message: bytes, signature: bytes) -> bytes:
    try:
        key = PublicKey(public_key)
        digest = hash256(message)
        return key.verify(signature, digest, hasher=None)
    except ValueError:
        return False

if __name__=="__main__":
    private = gen_private_key()
    public = derive_public_key(private)
    print(len(private))
    print(len(public))
    print(public.hex()) 
    message = b"Alice pays Bob 10 MiniBTC"
    signature = sign_message(private, message)
    print(type(signature))
    print(signature.hex())
    print(len(signature))
    print(verify_signature(public, message, signature))
    print(verify_signature(public, b"Alice pays Bob 20 MiniBTC", signature))