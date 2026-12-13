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

from dataclasses import dataclass

import numpy as np

from seir_ward import parameters
from seir_ward.rk4 import FloatArray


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


def seir_rhs(t: float, y: FloatArray, params: SEIRParams, n: float) -> FloatArray:
    """Right-hand side of the SEIR equations for the state ``y = (S, E, I, R)``."""
    s, e, i, _ = y
    infection = params.beta * s * i / n
    becoming_infectious = params.sigma * e
    recovery = params.gamma * i
    return np.array(
        [-infection, infection - becoming_infectious, becoming_infectious - recovery, recovery]
    )
