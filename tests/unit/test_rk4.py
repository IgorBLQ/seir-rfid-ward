"""Tests for the hand-written Runge-Kutta integrator in seir_ward.rk4."""

import math
from itertools import pairwise

import numpy as np
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from seir_ward.rk4 import FloatArray, integrate, rk4_step

DECAY_RATE = 0.7


def decay(t: float, y: FloatArray) -> FloatArray:
    """y' = -k y, solution y0 exp(-k t)."""
    return -DECAY_RATE * y


def oscillator(t: float, y: FloatArray) -> FloatArray:
    """x'' = -x as (x, v); with x(0) = 1, v(0) = 0 the solution is (cos t, -sin t)."""
    return np.array([y[1], -y[0]])


def test_single_step_matches_taylor_series() -> None:
    h = 0.1
    y = rk4_step(decay, 0.0, np.array([1.0]), h)

    # For a linear ODE one RK4 step equals the Taylor series of exp(-k h) up to order 4.
    z = -DECAY_RATE * h
    assert y[0] == pytest.approx(1 + z + z**2 / 2 + z**3 / 6 + z**4 / 24, rel=1e-14)


def test_exponential_decay_matches_analytical_solution() -> None:
    times, states = integrate(decay, 2.0, 0.0, 5.0, 0.1)

    exact = 2.0 * np.exp(-DECAY_RATE * times)
    assert np.max(np.abs(states[:, 0] - exact)) < 1e-6


def test_harmonic_oscillator_matches_analytical_solution() -> None:
    times, states = integrate(oscillator, [1.0, 0.0], 0.0, 2 * math.pi, 0.01)

    assert np.allclose(states[:, 0], np.cos(times), atol=1e-9)
    assert np.allclose(states[:, 1], -np.sin(times), atol=1e-9)


def test_output_shapes_and_grid() -> None:
    times, states = integrate(oscillator, [1.0, 0.0], 0.0, 1.0, 0.1)

    assert times.shape == (11,)
    assert states.shape == (11, 2)
    assert times[0] == 0.0
    assert times[-1] == 1.0
    assert np.allclose(np.diff(times), 0.1)


def test_last_step_is_shortened_to_end_at_t1() -> None:
    times, states = integrate(decay, 1.0, 0.0, 1.05, 0.1)

    assert len(times) == 12
    assert times[-1] == 1.05
    assert times[-1] - times[-2] == pytest.approx(0.05)
    assert states[-1, 0] == pytest.approx(math.exp(-DECAY_RATE * 1.05), rel=1e-6)


def test_equal_start_and_end_returns_initial_state() -> None:
    times, states = integrate(decay, 3.0, 2.0, 2.0, 0.1)

    assert times.tolist() == [2.0]
    assert states.tolist() == [[3.0]]


def test_does_not_modify_initial_state() -> None:
    y0 = np.array([1.0, 0.0])
    integrate(oscillator, y0, 0.0, 1.0, 0.1)

    assert y0.tolist() == [1.0, 0.0]


@pytest.mark.parametrize(
    ("y0", "t0", "t1", "h", "message"),
    [
        (1.0, 0.0, 1.0, 0.0, "positive"),
        (1.0, 0.0, 1.0, -0.1, "positive"),
        (1.0, 1.0, 0.0, 0.1, "before"),
        (1.0, 0.0, math.inf, 0.1, "finite"),
        (math.nan, 0.0, 1.0, 0.1, "finite"),
        ([[1.0, 2.0]], 0.0, 1.0, 0.1, "one-dimensional"),
    ],
)
def test_invalid_input_raises(
    y0: float | list[list[float]], t0: float, t1: float, h: float, message: str
) -> None:
    with pytest.raises(ValueError, match=message):
        integrate(decay, y0, t0, t1, h)  # type: ignore[arg-type]


def error_at_end(h: float) -> float:
    """Error of the oscillator position at t = 4 for step h."""
    _, states = integrate(oscillator, [1.0, 0.0], 0.0, 4.0, h)
    return abs(float(states[-1, 0]) - math.cos(4.0))


STEPS = [0.2, 0.1, 0.05, 0.025]


def test_error_shrinks_sixteen_times_when_step_halves() -> None:
    errors = [error_at_end(h) for h in STEPS]

    orders = [math.log2(coarse / fine) for coarse, fine in pairwise(errors)]
    for order in orders:
        assert 3.8 < order < 4.2, orders


def test_log_log_slope_is_four() -> None:
    errors = [error_at_end(h) for h in STEPS]

    slope = np.polyfit(np.log(STEPS), np.log(errors), 1)[0]
    assert slope == pytest.approx(4.0, abs=0.1)


GROWTH_RATE = 1.5
CAPACITY = 10.0


def logistic(t: float, y: FloatArray) -> FloatArray:
    """y' = r y (1 - y / K), a nonlinear equation."""
    return GROWTH_RATE * y * (1 - y / CAPACITY)


def test_logistic_matches_reference_solver() -> None:
    # scipy is used only here, as an independent reference; the project code never imports it.
    from scipy.integrate import solve_ivp

    times, states = integrate(logistic, 0.5, 0.0, 8.0, 0.05)
    reference = solve_ivp(logistic, (0.0, 8.0), [0.5], t_eval=times, rtol=1e-10, atol=1e-12)

    assert reference.success
    assert np.max(np.abs(states[:, 0] - reference.y[0])) < 1e-6


@settings(max_examples=50, deadline=None)
@given(
    rate=st.floats(min_value=-2.0, max_value=2.0),
    y0=st.floats(min_value=-10.0, max_value=10.0),
    t1=st.floats(min_value=0.0, max_value=3.0),
)
def test_linear_ode_property(rate: float, y0: float, t1: float) -> None:
    def linear(t: float, y: FloatArray) -> FloatArray:
        return rate * y

    _, states = integrate(linear, y0, 0.0, t1, 0.01)

    exact = y0 * math.exp(rate * t1)
    assert abs(states[-1, 0] - exact) <= 1e-6 * abs(exact) + 1e-12
