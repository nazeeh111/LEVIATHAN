from pathlib import Path

import numpy as np
import pytest

from leviathan import coast


def records(n):
    rng = np.random.default_rng(1482)
    signals = []
    for _ in (0, 1):
        h = 1 + rng.random(n)
        m = h * (1.3 + rng.random(n))
        z = 4 + rng.random(n)
        p = 7 + rng.random(n)
        d = 360 * rng.random(n)
        signals.append(np.column_stack([h, m, z, p, d]))
    return signals


def test_arrival_orientation_and_opposite_direction():
    loc = np.array([90, 270, 180, 0], float)
    periods = 8 * np.ones(4)
    align, distance, d = coast.travel("northmoretonbay", "caloundra", loc, periods)
    assert 13000 < d < 15000
    assert align[0] > 0 and align[1] < 0 and align[2] > 0 and align[3] < 0
    assert np.all(abs(distance) <= d / 1800 / 4)
    assert distance[0] == pytest.approx(-distance[1])
    assert 0 < distance[0] < 2


def test_clock_purge_and_missing_future():
    a, b = records(151)
    i, x, y = coast.histories(a, b, 6)
    assert np.array_equal(i, np.arange(23, 145))
    a[101:] = np.nan
    b[101:] = np.nan
    ii, xx, yy = coast.histories(a, b, 6)
    assert ii[-1] == 100
    for k, v in zip((ii, xx, yy), (i, x, y), strict=True):
        np.testing.assert_array_equal(k, v[: len(ii)])
    assert np.array_equal(yy[-1], b[77:101])
    z = dict(coast.design(xx, yy, "caloundra", 2))
    yy[:, -1] = 55
    prior = dict(coast.design(xx, yy, "caloundra", 2))
    for key in ("local", "half_hour", "six_hours"):
        np.testing.assert_array_equal(z[key], prior[key])
    assert not np.allclose(z["transport"], prior["transport"])
    yy[:, -12:] = 65
    other = dict(coast.design(xx, yy, "caloundra", 2))
    np.testing.assert_array_equal(other["six_hours"], z["six_hours"])


def test_predictions_never_see_heldout_labels(monkeypatch):
    # Short custom calendar: 240 opportunities per half, no sensitivity to next record.
    sections = [records(300) for _ in range(5)]
    monkeypatch.setattr(coast, "partition", lambda data, site, i: (i * 300, *sections[i]))
    monkeypatch.setattr(coast, "OPTIONS", dict(coast.OPTIONS, max_iter=2, min_samples_leaf=8))
    c, r = coast.issue(None, "caloundra", 2)
    for series in sections[3]:
        series[200:] = np.nan
    other, records2 = coast.issue(None, "caloundra", 2)
    assert other == c
    for k in r:
        np.testing.assert_allclose(
            r[k][r["slot"] < 1100], records2[k][records2["slot"] < 1100], atol=1e-12
        )


@pytest.mark.skipif(
    not all((Path("work/raw") / n).is_file() for n in coast.FILES), reason="fetch coast"
)
def test_real_input_schema_no_future():
    data = coast.read_sites(Path("work/raw"))
    for site in coast.SITES:
        start, here, away = coast.partition(data, site, 3)
        idx, x, y = coast.histories(here, away, 2)
        assert 8000 < len(idx) < 17521
        assert start == coast.slot("2015-01-01")
        assert all(np.isfinite(z).all() for _, z in coast.design(x[:100], y[:100], site, 2))
