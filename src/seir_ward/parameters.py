"""Epidemiological parameters of seasonal influenza, with their sources.

The values and the reasoning behind them are documented in ``docs/parameters.md``; a test keeps
that table and this module in step. ``source_keys`` are BibTeX keys in
``paper/references.bib``.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Parameter:
    """A model parameter: default value, range for sensitivity analysis and its sources."""

    name: str
    symbol: str
    default: float
    low: float
    high: float
    unit: str
    source_keys: tuple[str, ...]

    def __post_init__(self) -> None:
        if not 0 < self.low <= self.default <= self.high:
            raise ValueError(
                f"{self.symbol}: need 0 < low <= default <= high, "
                f"got {self.low}, {self.default}, {self.high}"
            )
        if not self.source_keys:
            raise ValueError(f"{self.symbol}: every parameter needs a source")


LATENT_PERIOD = Parameter(
    name="latent period",
    symbol="D_E",
    default=1.0,
    low=0.5,
    high=1.4,
    unit="days",
    source_keys=("carrat2008", "lessler2009"),
)

INFECTIOUS_PERIOD = Parameter(
    name="infectious period",
    symbol="D_I",
    default=4.8,
    low=4.31,
    high=5.29,
    unit="days",
    source_keys=("carrat2008",),
)

R0 = Parameter(
    name="basic reproduction number",
    symbol="R_0",
    default=1.28,
    low=1.19,
    high=1.37,
    unit="dimensionless",
    source_keys=("biggerstaff2014",),
)

ALL_PARAMETERS: tuple[Parameter, ...] = (LATENT_PERIOD, INFECTIOUS_PERIOD, R0)
