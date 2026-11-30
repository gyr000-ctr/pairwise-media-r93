import math

import pytest

import shadowfade

def _raises(fn, exc=ValueError):
    try:
        fn()
    except exc:
        return True
    return False

def _f():
    return shadowfade.ShadowFade(1.0, 10.0, 0.5)

CASES = [
    ("near_one", lambda: abs(_f().factor(1.0, 1.0) - 1.0) < 1e-9),
    ("far_zero", lambda: abs(_f().factor(10.0, 1.0)) < 1e-12),
    ("monotone", lambda: _f().factor(3.0, 1.0) >= _f().factor(7.0, 1.0)),
    ("angle", lambda: _f().factor(5.0, 0.0) <= _f().factor(5.0, 1.0)),
    ("range", lambda: 0.0 <= _f().factor(5.0, 0.5) <= 1.0),
    ("bad_far", lambda: _raises(lambda: shadowfade.ShadowFade(1.0, 1.0, 0.5))),
    ("bad_angle", lambda: _raises(lambda: shadowfade.ShadowFade(1.0, 10.0, 1.5))),
    ("bad_dist", lambda: _raises(lambda: _f().factor(-1.0, 1.0))),
    ("type", lambda: isinstance(_f().factor(2.0, 0.5), float)),
    ("det", lambda: _f().factor(2.0, 0.5) == _f().factor(2.0, 0.5)),
    ("nan", lambda: _raises(lambda: _f().factor(float('nan'), 1.0))),
    ("no_mut", lambda: _f().fade(2.0, 0.5) is not None),
    ("fade_type", lambda: isinstance(_f().fade(2.0, 0.5), float)),
    ("smooth", lambda: abs(_f().factor(5.0, 1.0) - _f().factor(5.01, 1.0)) < 0.05),
    ("float", lambda: isinstance(_f().fade(3.0, 1.0), float)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
