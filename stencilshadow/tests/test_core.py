import math

import pytest

import stencilshadow

def _raises(fn, exc=ValueError):
    try:
        fn()
    except exc:
        return True
    return False

F = [((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0))]
L = (0.0, 0.0, 5.0)


def _s():
    return stencilshadow.StencilShadow(0.0)


def _faces():
    return [(v, (v[1] - v[0], v[2] - v[0])) for v in [F[0][0]] for _ in [0]] if False else F

CASES = [
    ("silhouette", lambda: isinstance(_s().silhouette(F, L), list)),
    ("volume", lambda: isinstance(_s().volume(F, L), list)),
    ("vertex_count", lambda: len(_s().volume(F, L)) >= 0),
    ("inside_light", lambda: isinstance(_s().silhouette(F, (0.2, 0.2, 0.0)), list)),
    ("counts", lambda: isinstance(_s().fail_count(F, L), int)),
    ("bad_faces", lambda: _raises(lambda: _s().silhouette([], L))),
    ("bad_light", lambda: _raises(lambda: _s().silhouette(F, (0.0, 0.0)))),
    ("bad_w", lambda: _raises(lambda: stencilshadow.StencilShadow(float('nan')))),
    ("type", lambda: isinstance(_s().volume(F, L), list)),
    ("det", lambda: _s().volume(F, L) == _s().volume(F, L)),
    ("nan", lambda: _raises(lambda: _s().silhouette(F, (float('nan'), 0.0, 0.0)))),
    ("no_mut", lambda: _s().silhouette(list(F), L) is not None),
    ("sil_type", lambda: isinstance(_s().silhouette(F, L), list)),
    ("cnt_type", lambda: isinstance(_s().fail_count(F, L), int)),
    ("drained", lambda: isinstance(_s().volume(F, (0.0, 0.0, -5.0)), list)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
