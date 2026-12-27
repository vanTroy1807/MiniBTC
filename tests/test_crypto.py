from minibtc.crypto import hash_data, hash256, gen_private_key, derive_public_key, verify_signature, sign_message
import pytest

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

def test8_private_len():
    k = gen_private_key()
    assert isinstance(k, bytes)
    assert len(k) == 32

def test9_public_chk():
    private = gen_private_key()
    public = derive_public_key(private)
    assert type(public) == bytes
    assert len(public) == 33
    assert public[0] in (0x02, 0x03)

def test10_determinism_public():
    k = gen_private_key()
    pk1 = derive_public_key(k)
    pk2 = derive_public_key(k)
    assert pk1 == pk2

def test11_invalid_private_key():
    with pytest.raises(ValueError):
        derive_public_key(b"\x00" * 32)
    with pytest.raises(ValueError):
        derive_public_key(b"\xff" * 32)
    with pytest.raises(ValueError):
        derive_public_key(b"invalid")

def test12_valid_signature():
    private = gen_private_key()
    public = derive_public_key(private)
    message = b"Hello"
    signature = sign_message(private, message)
    assert verify_signature(public, message, signature)

def test13_mod_mesg():
    private = gen_private_key()
    public = derive_public_key(private)
    msg = b"Hello"
    mod_msg = b"Hi"
    sign = sign_message(private, msg)
    assert verify_signature(public, mod_msg, sign) == False

def test14_wrong_prv():
    p1 = gen_private_key()
    p2 = gen_private_key()
    pub2 = derive_public_key(p2)
    msg = b"Hellnaw"
    sign = sign_message(p1, msg)
    assert verify_signature(pub2, msg, sign) == False

def test15_malformed_signature():
    private = gen_private_key()
    public = derive_public_key(private)
    assert not verify_signature(public, b"Hello", b"invalid")

def test16_invalid_pubkey():
    private = gen_private_key()
    msg = b"Hello"
    sign = sign_message(private, msg)
    assert not verify_signature(b"\x00" * 33, msg, sign)