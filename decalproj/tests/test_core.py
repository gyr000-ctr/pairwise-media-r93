import math

import pytest

import decalproj

def _raises(fn, exc=ValueError):
    try:
        fn()
    except exc:
        return True
    return False

def _d():
    return decalproj.DecalProj(((0.0, 0.0, 0.0), (1.0, 1.0, 1.0)))

CASES = [
    ("project", lambda: len(_d().project((0.5, 0.5, 0.5))) == 3),
    ("inside", lambda: _d().inside((0.5, 0.5, 0.5)) is True),
    ("outside", lambda: _d().inside((2.0, 0.5, 0.5)) is False),
    ("clip", lambda: isinstance(_d().coverage((2.0, 0.5, 0.5)), float)),
    ("zero_out", lambda: abs(_d().coverage((2.0, 0.5, 0.5))) < 1e-12),
    ("bad_box", lambda: _raises(lambda: decalproj.DecalProj(((0.0, 0.0, 0.0), (0.0, 1.0, 1.0))))),
    ("bad_p", lambda: _raises(lambda: _d().project((0.5, 0.5)))),
    ("bad_nan", lambda: _raises(lambda: _d().project((float('nan'), 0.0, 0.0)))),
    ("type", lambda: isinstance(_d().inside((0.5, 0.5, 0.5)), bool)),
    ("det", lambda: _d().project((0.5, 0.5, 0.5)) == _d().project((0.5, 0.5, 0.5))),
    ("no_mut", lambda: _d().project((0.2, 0.2, 0.2)) is not None),
    ("proj_type", lambda: isinstance(_d().project((0.5, 0.5, 0.5)), tuple)),
    ("area", lambda: isinstance(_d().area(), float)),
    ("cov_type", lambda: isinstance(_d().coverage((0.5, 0.5, 0.5)), float)),
    ("float", lambda: isinstance(_d().project((0.1, 0.1, 0.1))[0], float)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
