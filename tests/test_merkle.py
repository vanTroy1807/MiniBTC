from minibtc.crypto import hash256
from minibtc.merkle import merkle_root


def test_merkle_root_three_items():
    a, b, c = [hash256(item) for item in [b"a", b"b", b"c"]]
    left_parent = hash256(a + b)
    right_parent = hash256(c + c)
    expected = hash256(left_parent + right_parent)
    assert merkle_root([b"a", b"b", b"c"]) == expected