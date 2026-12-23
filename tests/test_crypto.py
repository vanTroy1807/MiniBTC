from minibtc.crypto import hash_data

def test1_determinism():
    assert hash_data(b"Hello") == hash_data(b"Hello")

def test2_fixedlen():
    assert len(hash_data(b"Hello")) == 64

def test3_empty():
    assert hash_data(b"") == "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"

def test4_inputsenstivity():
    assert hash_data(b"hello") != hash_data(b"Hello")