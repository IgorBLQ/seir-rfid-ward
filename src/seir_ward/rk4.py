"""Classical fourth-order Runge-Kutta method with fixed step, written by hand.

For a system ``dy/dt = f(t, y)`` and step ``h``, one step from ``(t_n, y_n)`` is::

    k1 = f(t_n,         y_n)
    k2 = f(t_n + h / 2, y_n + h / 2 * k1)
    k3 = f(t_n + h / 2, y_n + h / 2 * k2)
    k4 = f(t_n + h,     y_n + h * k3)

    y_{n+1} = y_n + h / 6 * (k1 + 2 k2 + 2 k3 + k4)

The local error is O(h^5) and the global error O(h^4): halving the step divides the error at
a fixed time by about 2^4 = 16.
"""

import math
from collections.abc import Callable, Sequence

import numpy as np
from numpy.typing import NDArray

FloatArray = NDArray[np.float64]
RHS = Callable[[float, FloatArray], FloatArray]

_INTEGER_STEPS_TOLERANCE = 1e-9


def rk4_step(f: RHS, t: float, y: FloatArray, h: float) -> FloatArray:
    """Advance ``y`` from ``t`` to ``t + h`` with one classical Runge-Kutta step."""
    k1 = f(t, y)
    k2 = f(t + h / 2, y + h / 2 * k1)
    k3 = f(t + h / 2, y + h / 2 * k2)
    k4 = f(t + h, y + h * k3)
    return y + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)


def _number_of_steps(t0: float, t1: float, h: float) -> int:
    """Steps of size ``h`` needed to cover ``[t0, t1]``, the last one possibly shorter.

    A ratio within a small tolerance of an integer (``1.0 / 0.1`` is ``10.000000000000002`` in
    floating point) counts as that integer, so no tiny extra step is added.
    """
    ratio = (t1 - t0) / h
    nearest = round(ratio)
    if math.isclose(ratio, nearest, rel_tol=_INTEGER_STEPS_TOLERANCE, abs_tol=1e-12):
        return int(nearest)
    return math.ceil(ratio)


def integrate(
    f: RHS, y0: float | Sequence[float] | FloatArray, t0: float, t1: float, h: float
) -> tuple[FloatArray, FloatArray]:
    """Integrate ``dy/dt = f(t, y)`` from ``t0`` to ``t1`` with fixed step ``h``.

    ``f(t, y)`` receives the time and the state as a one-dimensional array and returns the
    derivative with the same shape. A scalar ``y0`` is treated as a one-element state.

    Returns ``(times, states)``: ``times`` has shape ``(n + 1,)``, starts at ``t0`` and ends
    exactly at ``t1``; ``states`` has shape ``(n + 1, dimension)``. When ``t1 - t0`` is not a
    multiple of ``h`` the last step is shortened.

    Raises ``ValueError`` if ``h <= 0``, ``t1 < t0`` or any input is not finite.
    """
    y = np.atleast_1d(np.asarray(y0, dtype=np.float64)).copy()
    if y.ndim != 1:
        raise ValueError(f"y0 must be a scalar or a one-dimensional array, got shape {y.shape}")
    if not all(math.isfinite(value) for value in (t0, t1, h)) or not np.isfinite(y).all():
        raise ValueError("t0, t1, h and y0 must be finite")
    if h <= 0:
        raise ValueError(f"step h must be positive, got {h}")
    if t1 < t0:
        raise ValueError(f"t1 ({t1}) must not be before t0 ({t0})")

    n = _number_of_steps(t0, t1, h)
    times = t0 + h * np.arange(n + 1, dtype=np.float64)
    times[-1] = t1
    states = np.empty((n + 1, y.size), dtype=np.float64)
    states[0] = y
    for k in range(n):
        step = times[k + 1] - times[k]
        states[k + 1] = rk4_step(f, float(times[k]), states[k], float(step))
    return times, states
