from minibtc.crypto import hash_data, hash256

def test1_determinism():
    assert hash_data(b"Hello") == hash_data(b"Hello")

def test2_fixedlen():
    assert len(hash_data(b"Hello")) == 64

def test3_empty():
    assert hash_data(b"") == "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"

def test4_inputsenstivity():
    assert hash_data(b"hello") != hash_data(b"Hello")

def test5_hash256_vector():
    assert hash256(b"").hex() == "5df6e0e2761359d30a8275058e299fcc0381534545f55cf43e41983f5d4c9456"

def test6_hash256_determinism():
    assert hash256(b"hi") == hash256(b"hi")

def test7_hash256_typelen():
    res = hash256(b"Hi")
    assert isinstance(res, bytes) and len(res) == 32