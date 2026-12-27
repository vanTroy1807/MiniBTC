MOD = 17
G = (1, 5)

def on_curve(point) -> bool:
    if point is None:
        return True
    x, y = point
    return (y ** 2) % MOD == ((x ** 3) + 7) % MOD


def point_add(P, Q):
    if P is None:
        return Q
    if Q is None:
        return P
    # case 1
    x1, y1 = P
    x2, y2 = Q
    if x1 == x2 and (y1 + y2) % MOD == 0:
        return None
    # case 2
    if P == Q:
        m = (3 * pow(x1, 2, MOD) * pow(2 * y1, -1, MOD)) % MOD
    # case 3
    else:
        m = ((y2 - y1) % MOD) * pow(x2 - x1, -1, MOD)
    # case 4
    x3 = (m ** 2 - x1 - x2) % MOD
    y3 = (m * (x1 - x3) - y1) % MOD
    return (x3, y3)


def scalar_multiply(d: int, G):
    res = None
    current = G
    while d > 0:
        if d & 1:
            res = point_add(res, current)
        current = point_add(current, current)
        d >>= 1
    return res

assert on_curve((1, 5))
assert on_curve((2, 10))
assert on_curve((5, 9))
assert on_curve(None)
assert not on_curve((1, 1))
assert point_add(G, None) == G
assert point_add(None, G) == G
assert point_add(G, (1, 12)) is None
assert point_add(G, G) == (2, 10)
assert point_add(G, (2, 10)) == (5, 9)
assert scalar_multiply(0, G) is None
assert scalar_multiply(1, G) == (1, 5)
assert scalar_multiply(2, G) == (2, 10)
assert scalar_multiply(3, G) == (5, 9)
for d in range(100):
    assert on_curve(scalar_multiply(d, G))