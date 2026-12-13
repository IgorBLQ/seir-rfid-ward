"""Tests for the homogeneous-mixing SEIR model in seir_ward.ode_seir."""

import numpy as np
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from seir_ward import parameters
from seir_ward.ode_seir import (
    SEIRParams,
    basic_reproduction_number,
    epidemic_summary,
    final_size,
    seir_rhs,
    simulate_seir,
)

N = 1000.0


def test_default_uses_literature_values() -> None:
    params = SEIRParams.default()

    assert params.sigma == pytest.approx(1 / parameters.LATENT_PERIOD.default)
    assert params.gamma == pytest.approx(1 / parameters.INFECTIOUS_PERIOD.default)
    assert basic_reproduction_number(params) == pytest.approx(parameters.R0.default)


@pytest.mark.parametrize("r0", [0.5, 1.28, 3.0])
def test_from_periods_round_trips_r0(r0: float) -> None:
    params = SEIRParams.from_periods(r0, latent_days=1.5, infectious_days=4.0)

    assert basic_reproduction_number(params) == pytest.approx(r0)
    assert params.beta == pytest.approx(r0 / 4.0)
    assert params.sigma == pytest.approx(1 / 1.5)


def test_rhs_sums_to_zero() -> None:
    derivative = seir_rhs(0.0, np.array([900.0, 50.0, 40.0, 10.0]), SEIRParams(0.3, 0.5, 0.2), N)

    assert derivative.sum() == pytest.approx(0.0, abs=1e-12)
    assert derivative[0] == pytest.approx(-0.3 * 900 * 40 / N)


def test_population_is_conserved_at_every_step() -> None:
    trajectory = simulate_seir(SEIRParams.from_periods(2.0, 1.0, 4.8), N, days=200)

    total = trajectory.s + trajectory.e + trajectory.i + trajectory.r
    assert np.max(np.abs(total - N)) < 1e-9 * N


def test_initial_state() -> None:
    trajectory = simulate_seir(SEIRParams.default(), N, e0=3, i0=2, days=1)

    assert (trajectory.s[0], trajectory.e[0], trajectory.i[0], trajectory.r[0]) == (995, 3, 2, 0)
    assert trajectory.times[-1] == 1.0


def test_below_threshold_infections_stay_small() -> None:
    trajectory = simulate_seir(SEIRParams.from_periods(0.8, 1.0, 4.8), N, i0=1, days=500)

    summary = epidemic_summary(trajectory)
    # Expected size of a subcritical chain started by one case is 1 / (1 - R0) = 5 people.
    assert summary.final_size * N < 6
    assert trajectory.i[-1] < trajectory.i[0]


def test_above_threshold_an_outbreak_occurs() -> None:
    trajectory = simulate_seir(SEIRParams.from_periods(2.0, 1.0, 4.8), N, i0=1, days=500)

    summary = epidemic_summary(trajectory)
    assert summary.final_size > 0.5
    assert summary.peak_prevalence * N > 10
    assert 0 < summary.peak_time < 500


def test_no_transmission_keeps_everyone_susceptible() -> None:
    trajectory = simulate_seir(SEIRParams(0.0, 1.0, 0.2), N, i0=1, days=100)

    assert np.all(trajectory.s == N - 1)
    assert trajectory.r[-1] == pytest.approx(1.0, rel=1e-6)


@pytest.mark.parametrize(
    ("beta", "sigma", "gamma"),
    [(-0.1, 1.0, 0.2), (0.3, 0.0, 0.2), (0.3, 1.0, -0.2)],
)
def test_invalid_rates_are_rejected(beta: float, sigma: float, gamma: float) -> None:
    with pytest.raises(ValueError, match="must be"):
        SEIRParams(beta, sigma, gamma)


def test_invalid_periods_are_rejected() -> None:
    with pytest.raises(ValueError, match="periods must be positive"):
        SEIRParams.from_periods(1.28, 0.0, 4.8)


@pytest.mark.parametrize(("n", "e0", "i0"), [(0.0, 0.0, 1.0), (10.0, -1.0, 1.0), (10.0, 6.0, 5.0)])
def test_invalid_initial_conditions_are_rejected(n: float, e0: float, i0: float) -> None:
    with pytest.raises(ValueError, match=r"must be positive|need 0"):
        simulate_seir(SEIRParams.default(), n, e0=e0, i0=i0)


@pytest.mark.parametrize(
    ("r0", "expected"),
    # z = 1 - exp(-R0 z): for R0 = 2 the root is 0.7968...; for R0 = ln(4) / 0.75 it is 0.75.
    [(2.0, 0.796812130), (np.log(4) / 0.75, 0.75)],
)
def test_final_size_solves_the_relation(r0: float, expected: float) -> None:
    z = final_size(r0)

    assert z == pytest.approx(expected, abs=1e-8)
    assert z == pytest.approx(1 - np.exp(-r0 * z), abs=1e-10)


@pytest.mark.parametrize("r0", [0.0, 0.5, 1.0])
def test_final_size_is_zero_at_or_below_threshold(r0: float) -> None:
    assert final_size(r0) == 0.0


def test_final_size_rejects_negative_r0() -> None:
    with pytest.raises(ValueError, match="non-negative"):
        final_size(-1.0)


@pytest.mark.parametrize("r0", [parameters.R0.low, parameters.R0.default, 2.0])
def test_simulated_final_size_matches_the_relation(r0: float) -> None:
    params = SEIRParams.from_periods(r0, 1.0, 4.8)

    trajectory = simulate_seir(params, 1e7, i0=1, days=4000, h=0.5)

    assert epidemic_summary(trajectory).final_size == pytest.approx(final_size(r0), abs=1e-3)


def test_trajectory_matches_reference_solver() -> None:
    # scipy is used only here, as an independent reference; the project code never imports it.
    from scipy.integrate import solve_ivp

    params = SEIRParams.from_periods(2.0, 1.0, 4.8)
    trajectory = simulate_seir(params, N, i0=1, days=150, h=0.1)
    reference = solve_ivp(
        seir_rhs,
        (0.0, 150.0),
        [N - 1, 0.0, 1.0, 0.0],
        t_eval=trajectory.times,
        args=(params, N),
        rtol=1e-10,
        atol=1e-10,
    )

    assert reference.success
    ours = np.column_stack([trajectory.s, trajectory.e, trajectory.i, trajectory.r])
    assert np.max(np.abs(ours - reference.y.T)) < 1e-4


@settings(max_examples=40, deadline=None)
@given(
    r0=st.floats(min_value=0.0, max_value=5.0),
    latent=st.floats(min_value=0.2, max_value=5.0),
    infectious=st.floats(min_value=0.5, max_value=10.0),
    i0=st.floats(min_value=0.5, max_value=50.0),
)
def test_compartments_never_negative(
    r0: float, latent: float, infectious: float, i0: float
) -> None:
    params = SEIRParams.from_periods(r0, latent, infectious)

    trajectory = simulate_seir(params, N, i0=i0, days=120, h=0.1)

    for compartment in (trajectory.s, trajectory.e, trajectory.i, trajectory.r):
        assert compartment.min() >= -1e-9 * N
