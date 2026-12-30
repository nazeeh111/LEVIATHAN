import numpy as np
import pytest
from scipy.fft import irfft2

from leviathan.crossing import LENGTH, OMEGA, exact, initial
from leviathan.euler import FreeSurface
from leviathan.recovery import (
    BASE,
    CAP,
    LAYOUTS,
    SIDE,
    dictionary,
    direct,
    field,
    functional,
    gram,
    solve,
    spectral_geometry,
    verify,
)
from leviathan.twins import highest


def test_crossed_lines_wave_and_potential_from_independent_real_fields():
    model = FreeSurface(96, LENGTH)
    axis = np.arange(96) * LENGTH / 96
    time = np.arange(-18, 18.001, 0.125)
    for sign in [1, -1]:
        launch = initial(model, sign, at=-75)
        z, psi = irfft2(launch)
        analytic = exact(axis, axis[:, None], -75.0, sign)
        np.testing.assert_allclose(analytic, z, atol=3e-14)
        step = 1e-4
        numeric = (
            exact(axis, axis[:, None], -75 + step, sign)
            - exact(axis, axis[:, None], -75 - step, sign)
        ) / (2 * step)
        np.testing.assert_allclose(irfft2(model.k * launch[1]), numeric, atol=3e-9)
        np.testing.assert_allclose(
            psi, np.roll(np.flip(psi, axis=(0, 1)), (1, 1), axis=(0, 1)), atol=2e-13
        )
    assert highest(exact(288.0, 288.0, time))[2] > 11
    assert (
        np.ptp(exact(288.0, 288.0, time, -1))
        < 4 * np.sqrt(2) * 18 * abs(OMEGA[0] - OMEGA[2])
        < 1
    )
    a, b = initial(model, 1), initial(model, -1)
    for _ in range(5):
        e, f = irfft2(a[0]), irfft2(b[0])
        np.testing.assert_allclose(e[0], f[0], atol=2e-13)
        np.testing.assert_allclose(e[:, 0], f[:, 0], atol=2e-13)
        a, b = (model.step(v, 0.125) for v in (a, b))


def test_optimal_resolved_arrays_and_the_target_exception():
    one = spectral_geometry(LAYOUTS["single"])
    two = spectral_geometry(LAYOUTS["parallel"])
    four = spectral_geometry(LAYOUTS["difference_set"])
    assert one["minimum"] == 0
    assert max(two["coherence"]) == pytest.approx(np.cos(np.pi / 13))
    np.testing.assert_allclose(four["coherence"], np.sqrt(3) / 4, atol=1e-13)
    assert BASE == pytest.approx(44.3076923)
    for n in range(1, 13):
        y = np.array(LAYOUTS["shifted"])
        k = 2 * np.pi * n / SIDE
        a = np.exp(1j * k * np.outer(y, [-1, 1]))
        target = np.exp(1j * k * 72 * np.array([-1, 1]))
        # At n = 4, 8, 12 a complete wave component is hidden, but its value
        # at the selected target is forced to vanish too.
        assert np.linalg.matrix_rank(a, tol=1e-11) == (1 if n % 4 == 0 else 2)
        np.testing.assert_allclose(
            target @ np.linalg.pinv(a, rcond=1e-11) @ a, target, atol=1e-12
        )


def test_real_surface_and_coefficients_agree():
    rng = np.random.default_rng(322)
    m = 4
    rows = np.array([0.0, 54.0, 136.0])
    b = rng.normal(size=(m, 4 * m)) + 1j * rng.normal(size=(m, 4 * m))
    target = functional(modes=m)
    assert np.vdot(target, b).real == pytest.approx(field(b, 0, 72, 0) - field(b, 0, 72, 5))
    times = np.arange(-75, -29)
    x = SIDE * np.arange(25) / 25
    z = field(b, x, rows[:, None], times[:, None, None])
    matrix = direct(rows, len(times), m)
    signal = (matrix @ b[:, :, None])[:, :, 0]
    numer = np.fft.fft(z, axis=-1)[:, :, 1 : m + 1] * 2 / 25
    np.testing.assert_allclose(
        signal, numer.reshape(-1, m).T / np.sqrt(len(rows) * len(times)), atol=2e-14
    )
    assert np.mean(z**2) * 2 == pytest.approx(np.linalg.norm(signal) ** 2)
    assert len(dictionary(m)[1]) == 4 * m


def test_observation_bound_and_decoder_on_adversarial_and_random_inputs():
    rng = np.random.default_rng(76)
    for n in (6, 46, 190, 600):
        for y in ([0], LAYOUTS["difference_set"]):
            t = direct(y, n, 4)
            g = gram(y, n, 4)
            np.testing.assert_allclose(g, t.conj().transpose(0, 2, 1) @ t, atol=2e-13)
            c = functional(modes=4)
            for eps in (0.001, 0.08, 100):
                sol = solve(g, c, eps)
                receipt = verify(t, c, sol, eps)
                assert receipt["signal_rms"] <= 1 + 1e-8
                assert receipt["reading_rms"] <= eps / np.sqrt(2) + 1e-8

                def observe(b, matrix=t):
                    return (matrix @ b[:, :, None])[:, :, 0]

                weights = observe(sol["estimator"])
                for _ in range(3):
                    b = rng.normal(size=c.shape) + 1j * rng.normal(size=c.shape)
                    e = rng.normal(size=weights.shape) + 1j * rng.normal(size=weights.shape)
                    b *= CAP / np.linalg.norm(b)
                    e *= eps / np.linalg.norm(e)
                    err = abs(np.vdot(weights, observe(b) + e).real - np.vdot(c, b).real)
                    assert err <= receipt["upper"] + 1e-7
    with pytest.raises(ValueError):
        solve(g, c, 0)
