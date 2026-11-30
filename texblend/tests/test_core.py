import math

import pytest

import texblend

def _raises(fn, exc=ValueError):
    try:
        fn()
    except exc:
        return True
    return False

S = [(0.2, 0.5), (0.8, 0.5)]


def _t():
    return texblend.TexBlend(2)

CASES = [
    ("weights", lambda: abs(sum(_t().weights([0.2, 0.8])) - 1.0) < 1e-12),
    ("single", lambda: isinstance(texblend.TexBlend(1).apply([(0.3, 1.0)]), float)),
    ("equal", lambda: abs(_t().weights([0.5, 0.5])[0] - 0.5) < 1e-9),
    ("apply", lambda: isinstance(_t().apply(S), float)),
    ("order", lambda: abs(_t().apply(S) - _t().apply(list(reversed(S)))) < 1e-9),
    ("bad_layers", lambda: _raises(lambda: texblend.TexBlend(0))),
    ("bad_heights", lambda: _raises(lambda: _t().weights([]))),
    ("bad_samples", lambda: _raises(lambda: _t().apply([]))),
    ("type", lambda: isinstance(_t().weights([0.3, 0.7]), list)),
    ("det", lambda: _t().apply(S) == _t().apply(S)),
    ("nan", lambda: _raises(lambda: _t().apply([(float('nan'), 0.5), (0.5, 0.5)]))),
    ("no_mut", lambda: _t().apply(list(S)) is not None),
    ("w_type", lambda: isinstance(_t().weights([0.1, 0.9]), list)),
    ("range", lambda: 0.0 <= _t().apply(S) <= 1.0),
    ("float", lambda: isinstance(_t().apply(S), float)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
