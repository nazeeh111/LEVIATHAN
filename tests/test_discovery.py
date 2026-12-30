import numpy as np
import pytest

from leviathan.envelope import Medium, evolve, grid, pulses
from leviathan.experiment import example, learn, load
from leviathan.interrogate import inverse_estimate, transfer, weights
from leviathan.scientist import investigate


def test_split_step_mass_plane_wave_and_time_reversal():
    x = grid(128)
    z = pulses(x, 3, 163)
    for med in [Medium(), Medium(cubic=-1), Medium(quintic=-0.1)]:
        solution = evolve(x, z, med, 0.01, 9)
        np.testing.assert_allclose(
            np.sum(abs(solution[-1]) ** 2, axis=1), np.sum(abs(z) ** 2, axis=1), rtol=1.0e-11
        )
        back = evolve(x, solution[-1].conj(), med, 0.01, 9)
        np.testing.assert_allclose(back[-1].conj(), z, atol=1.0e-10)
    plane = evolve(x, np.full(len(x), 0.75), Medium(), 0.05, 11)
    np.testing.assert_allclose(plane[-1], 0.75 * np.exp(0.5j * 0.75**2), atol=1.0e-12)


def test_blind_competing_cubic_and_quintic_predictions():
    r = investigate(progress=lambda s: None)
    assert r["candidates"] == 80
    assert len(r["contenders"]) == 4
    assert r["priorities"][0]["utility"] > r["priorities"][-1]["utility"]
    assert r["tests"]["unseen"]["relative"] < 0.001
    assert r["tests"]["refined"]["relative"] < r["tests"]["unseen"]["relative"]
    assert r["tests"]["defocusing"]["fitted_slope"] < -0.999
    assert r["tests"]["phase_error"]["relative"] > 0.1
    assert len(r["revision"]["law"]["terms"]) == 2
    terms = r["revision"]["law"]["terms"]
    assert terms[0]["coefficient"] == pytest.approx(-0.5, abs=0.0001)
    assert terms[1]["coefficient"] == pytest.approx(2 * 0.22 / 3, abs=0.0001)
    assert r["revision"]["fresh"]["relative"] < 0.001


def test_single_launch_loses_identifiability_on_plane():
    x = grid(128)
    time = np.linspace(0, 0.05, 11)
    assert inverse_estimate(x, np.ones((11, len(x))), time)["status"] == "unresolved"
    z = 1.45 + 0.36 * pulses(x, 1, 526)[0]
    med = Medium(0.45, -0.3)
    truth = abs(evolve(x, z, med, time[1], len(time), substeps=16)) ** 2
    assert inverse_estimate(x, truth, time)["estimate"] == pytest.approx(-0.135, abs=0.0005)
    with pytest.raises(ValueError):
        inverse_estimate(x, truth * 0, time)


def test_paired_stencil_and_structure_challenge():
    t = np.arange(13) * 0.025
    w = weights(t)
    assert w @ (t**2) == pytest.approx(2.0)
    assert w @ (t**4) == pytest.approx(0.0, abs=1e-12)
    r = transfer()
    assert r["transfer"]["relative"] > 0.25
    assert r["retest"]["relative"] < 0.001
    assert r["replacement"]["terms"][0]["derivative"] == 0


def test_new_trial_and_bad_input(tmp_path):
    p = tmp_path / "frames.npz"
    example(p)
    report = learn([p])
    assert report["single_term_ties"] == 4
    assert report["next_simulation"]["levels"] != (0.5, 1.5)
    with pytest.raises(FileExistsError):
        example(p)
    q = tmp_path / "bad.npz"
    np.savez(q, x=np.arange(128), dt=0.1, levels=[0, 0], intensity=np.zeros((5, 2, 1, 128)))
    with pytest.raises(ValueError):
        load(q)


@pytest.mark.parametrize(
    "kind", ["frame_count", "one_power", "missing", "complex", "dt", "infinite", "plain"]
)
def test_invalid_real_trial_is_rejected_before_search(tmp_path, kind):
    src = tmp_path / "case.npz"
    fields = dict(x=grid(128), dt=0.1, intensity=np.ones((5, 2, 1, 128)), levels=[1, 2])
    if kind == "frame_count":
        fields["intensity"] = np.zeros((0, 2, 1, 128))
    if kind == "one_power":
        fields["intensity"] = np.zeros((5, 1, 1, 128))
    if kind == "missing":
        del fields["dt"]
    if kind == "complex":
        fields["intensity"] = fields["intensity"] + 1j
    if kind == "dt":
        fields["dt"] = [0.1, 0.1]
    if kind == "infinite":
        fields["intensity"][0, 0, 0, 0] = np.inf
    if kind == "plain":
        with src.open("wb") as f:
            np.save(f, np.arange(9))
    else:
        np.savez(src, **fields)
    with pytest.raises(ValueError):
        load(src)
