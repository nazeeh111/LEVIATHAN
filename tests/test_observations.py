from collections import Counter

import numpy as np
import pytest

from leviathan.archive import verify
from leviathan.evidence import load_bundle
from leviathan.field import issue
from leviathan.gauges import HORIZONS, causal_filters, ranges, windows
from leviathan.grammar import predict
from leviathan.metrics import (
    blocked_interval,
    budget_thresholds,
    decision,
    episode_score,
    losses,
    scores,
)
from leviathan.observations import (
    custom_history,
    examples,
    parse_stamp,
    past_windows,
    read_table,
)
from leviathan.orbital import compass
from leviathan.records import digest
from leviathan.response import Plant, simulate


def test_archived_clocks_units_and_column_order(tmp_path):
    assert parse_stamp("1/13/2017 0:00") == parse_stamp("2017-01-13T00:00")
    assert parse_stamp("3-10-2017 0:00") == parse_stamp("2017-03-10T00:00")
    assert parse_stamp("2017-01-01T00:38:00Z") is None
    with pytest.raises(ValueError):
        parse_stamp("2021-01-01T00:00:00+02:00")
    path = tmp_path / "wave.csv"
    path.write_text("Date/Time,Hs,Hmax,Tp,Tz\n2017-01-01 00:30,1,1.4,12,5\n")
    assert list(read_table(path, "queensland", Counter()))[0][1] == (1.0, 1.4, 5.0, 12.0)
    path.write_text(
        "time,PeakPeriod,UpcrossPeriod,Hmax,SignificantWaveHeight\nUTC,s,s,cm,cm\n2021-09-01T00:00Z,12,5,140,100\n"
    )
    assert list(read_table(path, "ireland", Counter()))[0][1] == (1.0, 1.4, 5.0, 12.0)
    path.write_text(path.read_text().replace("cm,cm", "m,m"))
    with pytest.raises(ValueError):
        list(read_table(path, "ireland", Counter()))


def test_boundary_gaps_and_future_denominator():
    slots = parse_stamp("2017-12-31T16:00") + np.arange(50)
    values = np.tile([2.0, 3.0, 6.0, 10.0], (len(slots), 1))
    values[13, :2] = [1.0, 2.0]
    values[13, 2:] = np.nan
    samples = examples({"brisbane": (slots, values)}, 2)
    assert samples.slot[0] == slots[11] and samples.labels()[0]
    assert samples.past[0, -1, 0] == 2.0
    assert set(slots[13:27]).isdisjoint(samples.slot)
    assert np.all(samples.mask("later"))
    missing = np.delete(slots, 30)
    j = past_windows(missing, np.delete(values, 30, axis=0))
    assert set(missing[j]).isdisjoint(slots[30:42])
    with pytest.raises(ValueError):
        examples({"brisbane": (slots, values)}, 0)


def test_custom_history(tmp_path):
    p = tmp_path / "input.csv"
    p.write_text(
        "time,hs_m,hmax_m,tz_s,tp_s\n"
        + "".join(f"2024-11-11T{i // 2:02d}:{(i % 2) * 30:02d},1,2,7,9\n" for i in range(12))
    )
    good = p.read_text()
    history, slot = custom_history(p)
    assert history.shape == (1, 12, 4)
    assert slot == parse_stamp("2024-11-11T05:30")
    for bad in ["04:30", "06:00", "05:32"]:
        p.write_text(good.replace("05:30", bad))
        with pytest.raises(ValueError):
            custom_history(p)
    for values in ["1,-99,7", "1,2,NaN"]:
        p.write_text(good.replace("1,2,7", values))
        with pytest.raises(ValueError):
            custom_history(p)


def test_change_only_future_cannot_change_forecast():
    slots = parse_stamp("2017-05-01T00:00") + np.arange(100)
    values = np.tile([2.0, 3.0, 6.0, 10.0], (100, 1))
    before = examples({"caloundra": (slots, values)}, 2)
    values[32:, :] = [6, 14, 10, 17]
    after = examples({"caloundra": (slots, values)}, 2)
    mask = before.slot < slots[32]
    assert np.any(before.labels()[mask] != after.labels()[mask])
    law = load_bundle()["results"]["primary"]["model"]["law"]
    np.testing.assert_array_equal(
        predict(before.past[mask], law), predict(after.past[mask], law)
    )


def test_real_examples():
    r = load_bundle()["results"]
    for trial in ("primary", "absolute", "strict", "three", "six"):
        for test in r[trial]["tests"].values():
            ex = test["replay"]
            result = issue(np.asarray([ex["past"]]), r[trial]["model"])
            assert result["probability"] == pytest.approx(ex["p"]["equation"])
            for b, flag in result["alerts"].items():
                assert flag == (
                    result["probability"]
                    > test["methods"]["equation"]["alerts"][b]["threshold"]
                )


def test_station_time_blocks_and_warning_counts():
    y = np.array(([True] + [False] * 47) * 14)
    p = np.tile(np.linspace(0.999, 0.1, 48), 14)
    m = scores(y, p, budget_thresholds(y, p))
    assert m["alerts"]["7"]["false"] == 0
    assert m["alerts"]["7"]["hits"] == 14
    assert m["events"] == sum(r["events"] for r in m["reliability"])
    zero = decision(y, p, 1.0)
    assert zero["precision"] is None and zero["misses"] == 14
    delta = losses(y, p) - losses(y, p)
    b = blocked_interval(np.r_[delta, delta], np.tile(np.arange(len(y)), 2))
    assert b["blocks"] == 2 and b["lower"] == b["upper"] == 0.0
    result = episode_score(
        np.array([0, 0, 0, 0, 1, 1]),
        np.array([1, 2, 3, 16, 2, 3]),
        np.ones(6, dtype=bool),
        np.array([0, 1, 0, 1, 0, 0], dtype=bool),
    )
    assert result["episodes"] == 3 and result["hit_episodes"] == 2 and result["onset_hits"] == 1


def test_trailing_compass_ignores_future_and_rotation():
    data = np.random.default_rng(301).normal(size=(4200, 3))
    q = compass(data)
    data[:, 1:] = data[:, [2, 1]]
    np.testing.assert_allclose(compass(data), q, atol=1e-13)
    data[2501:] = 42
    np.testing.assert_allclose(compass(data)[:2501], q[:2501], atol=1e-13)


def test_streaming_array_forecast_never_uses_next_sample():
    data = np.random.default_rng(330).normal(size=(14000, 3))
    w = windows(data)
    _, _, t = ranges(w)
    cutoff = w.index[np.flatnonzero(t)[200]]
    data[cutoff + 1 :] = 100 * np.random.default_rng(71).normal(size=data[cutoff + 1 :].shape)
    other = windows(data)
    first = causal_filters(w, 1)[1]
    second = causal_filters(other, 1)[1]
    np.testing.assert_allclose(
        first[w.index <= cutoff], second[w.index <= cutoff], atol=1.0e-12
    )
    assert np.any(w.y[w.index == cutoff] != other.y[w.index == cutoff])
    assert w.y.shape[1] == len(HORIZONS)


def test_force_limits_delay_and_equilibrium():
    p = Plant()
    x = np.ones(440)
    f = {k: np.ones((len(x), 6)) for k in ("local", "array")}
    solution = simulate(x, f, p, 1.0, 2)
    assert solution["passive"][-1, 0] == pytest.approx(1.0, abs=1.0e-8)
    for s in solution.values():
        assert np.max(abs(s[:, 2])) <= p.max_force
        assert np.max(abs(s[:, 3] - s[:, 2])) <= p.max_rate + 1e-12
        assert np.all(s[:2, 3] == 0)
        np.testing.assert_array_equal(s[:-1, 3], s[1:, 2])
    np.testing.assert_array_equal(solution["persistence"], solution["array"])


def test_bad_input_is_preserved(tmp_path):
    p = tmp_path / "raw"
    p.write_bytes(b"good")
    entry = {"bytes": 4, "sha256": digest(p)}
    assert verify(p, entry) == p
    p.write_bytes(b"oops")
    with pytest.raises(ValueError):
        verify(p, entry)
    assert p.read_bytes() == b"oops"
