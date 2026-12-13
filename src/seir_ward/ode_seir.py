"""Homogeneous-mixing SEIR model of influenza, integrated with the hand-written RK4.

Closed population of size ``N`` (no births, deaths or migration), time in days::

    dS/dt = -beta S I / N
    dE/dt =  beta S I / N - sigma E
    dI/dt =  sigma E - gamma I
    dR/dt =  gamma I

``beta`` is the transmission rate, ``sigma = 1 / D_E`` the rate of becoming infectious after the
latent period and ``gamma = 1 / D_I`` the recovery rate. Transmission is frequency dependent
(``S I / N``), so ``beta`` is the number of effective contacts per person per day.

One infectious person in a fully susceptible population infects ``beta`` people per day for an
average of ``1 / gamma`` days, so ``R0 = beta / gamma``. The exposed stage delays the epidemic
but does not change ``R0`` because nobody leaves E except by becoming infectious. An outbreak
grows only when ``R0 > 1``, and the fraction ``z`` of the population ever infected (starting
from a vanishing number of cases) solves the final-size relation ``z = 1 - exp(-R0 z)``.
"""

import math
from dataclasses import dataclass

import numpy as np

from seir_ward import parameters
from seir_ward.rk4 import FloatArray, integrate


@dataclass(frozen=True)
class SEIRParams:
    """Rates per day: transmission ``beta``, latent exit ``sigma`` and recovery ``gamma``."""

    beta: float
    sigma: float
    gamma: float

    def __post_init__(self) -> None:
        if self.beta < 0:
            raise ValueError(f"beta must be non-negative, got {self.beta}")
        if self.sigma <= 0 or self.gamma <= 0:
            raise ValueError(f"sigma and gamma must be positive, got {self.sigma}, {self.gamma}")

    @classmethod
    def from_periods(cls, r0: float, latent_days: float, infectious_days: float) -> "SEIRParams":
        """Build the rates from R0 and the mean latent and infectious periods (days)."""
        if latent_days <= 0 or infectious_days <= 0:
            raise ValueError("latent and infectious periods must be positive")
        gamma = 1 / infectious_days
        return cls(beta=r0 * gamma, sigma=1 / latent_days, gamma=gamma)

    @classmethod
    def default(cls) -> "SEIRParams":
        """Rates from the literature defaults in ``seir_ward.parameters``."""
        return cls.from_periods(
            parameters.R0.default,
            parameters.LATENT_PERIOD.default,
            parameters.INFECTIOUS_PERIOD.default,
        )


@dataclass(frozen=True)
class SEIRTrajectory:
    """Solution of the SEIR model: the four compartments (people) at each time (days)."""

    times: FloatArray
    s: FloatArray
    e: FloatArray
    i: FloatArray
    r: FloatArray
    n: float


@dataclass(frozen=True)
class EpidemicSummary:
    """Final size and peak prevalence as fractions of N; peak time in days."""

    final_size: float
    peak_prevalence: float
    peak_time: float


def basic_reproduction_number(params: SEIRParams) -> float:
    """R0 = beta / gamma for the SEIR model without demography."""
    return params.beta / params.gamma


def seir_rhs(t: float, y: FloatArray, params: SEIRParams, n: float) -> FloatArray:
    """Right-hand side of the SEIR equations for the state ``y = (S, E, I, R)``."""
    s, e, i, _ = y
    infection = params.beta * s * i / n
    becoming_infectious = params.sigma * e
    recovery = params.gamma * i
    return np.array(
        [-infection, infection - becoming_infectious, becoming_infectious - recovery, recovery]
    )


def simulate_seir(
    params: SEIRParams,
    n: float,
    *,
    e0: float = 0.0,
    i0: float = 1.0,
    days: float = 365.0,
    h: float = 0.1,
) -> SEIRTrajectory:
    """Integrate the SEIR model from ``S = n - e0 - i0`` over ``days`` with RK4 step ``h``."""
    if n <= 0:
        raise ValueError(f"population size must be positive, got {n}")
    if e0 < 0 or i0 < 0 or e0 + i0 > n:
        raise ValueError(f"need 0 <= e0, i0 and e0 + i0 <= n, got e0={e0}, i0={i0}, n={n}")

    def rhs(t: float, y: FloatArray) -> FloatArray:
        return seir_rhs(t, y, params, n)

    times, states = integrate(rhs, [n - e0 - i0, e0, i0, 0.0], 0.0, days, h)
    return SEIRTrajectory(
        times=times, s=states[:, 0], e=states[:, 1], i=states[:, 2], r=states[:, 3], n=n
    )


def final_size(r0: float, *, tolerance: float = 1e-12) -> float:
    """Solve ``z = 1 - exp(-r0 z)`` for the fraction ever infected, by bisection.

    Returns 0 when ``r0 <= 1`` (no major outbreak). For ``r0 > 1`` the positive root lies in
    ``(0, 1)``: ``g(z) = 1 - exp(-r0 z) - z`` is positive just above 0 and negative at 1.
    """
    if r0 < 0:
        raise ValueError(f"r0 must be non-negative, got {r0}")
    if r0 <= 1:
        return 0.0

    def g(z: float) -> float:
        return -math.expm1(-r0 * z) - z

    low, high = tolerance, 1.0
    while high - low > tolerance:
        middle = (low + high) / 2
        if g(middle) > 0:
            low = middle
        else:
            high = middle
    return (low + high) / 2


def epidemic_summary(trajectory: SEIRTrajectory) -> EpidemicSummary:
    """Fraction ever infected at the end, peak prevalence of I and the time of the peak."""
    peak = int(np.argmax(trajectory.i))
    return EpidemicSummary(
        final_size=float((trajectory.n - trajectory.s[-1]) / trajectory.n),
        peak_prevalence=float(trajectory.i[peak] / trajectory.n),
        peak_time=float(trajectory.times[peak]),
    )
