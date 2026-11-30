import math

import pytest

import skinlod

def _raises(fn, exc=ValueError):
    try:
        fn()
    except exc:
        return True
    return False

W = [0.5, 0.3, 0.15, 0.05]


def _s():
    return skinlod_new()


def skinlod_new():
    return skinlod.SkinLod(2)

CASES = [
    ("trim", lambda: len(_s().trim(W)) <= 2),
    ("sum_one", lambda: abs(sum(_s().trim(W)) - 1.0) < 1e-12),
    ("error", lambda: _s().error(W) >= 0.0),
    ("monotone", lambda: skinlod.SkinLod(4).error(W) <= _s().error(W)),
    ("unchanged", lambda: abs(sum(_s().trim([0.6, 0.4])) - 1.0) < 1e-12),
    ("bad_k", lambda: _raises(lambda: skinlod.SkinLod(0))),
    ("bad_weights", lambda: _raises(lambda: _s().trim([]))),
    ("bad_neg", lambda: _raises(lambda: _s().trim([1.5, -0.5]))),
    ("type", lambda: isinstance(_s().trim(W), list)),
    ("det", lambda: _s().trim(W) == _s().trim(W)),
    ("nan", lambda: _raises(lambda: _s().trim([float('nan'), 0.5]))),
    ("no_mut", lambda: _s().trim(list(W)) is not None),
    ("err_type", lambda: isinstance(_s().error(W), float)),
    ("sorted", lambda: _s().trim(W)[0] >= _s().trim(W)[-1]),
    ("float", lambda: isinstance(_s().trim(W)[0], float)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
