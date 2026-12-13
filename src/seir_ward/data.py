"""Load the SocioPatterns hospital-ward contact list.

File format (tab-separated, one line per contact, sorted by time)::

    t   i   j   Si   Sj

``t`` is the end of the 20-second interval ``[t - 20 s, t]`` during which persons ``i`` and
``j`` were in face-to-face proximity, in seconds from the start of the recording. ``Si`` and
``Sj`` are their roles: ``ADM`` (administrative staff), ``MED`` (medical doctors), ``NUR``
(nurses and nurses' aides) and ``PAT`` (patients). Several lines may share the same ``t``.

Source: Vanhems et al. (2013), PLoS ONE 8(9): e73970, doi:10.1371/journal.pone.0073970;
data from www.sociopatterns.org under CC BY-NC-SA. Download it with ``make data``.
"""

from pathlib import Path

import pandas as pd

RESOLUTION_S = 20
"""Length of one contact window, in seconds."""

ROLES = ("ADM", "MED", "NUR", "PAT")
COLUMNS = ("t", "i", "j", "role_i", "role_j")

DEFAULT_CONTACTS_PATH = (
    Path(__file__).resolve().parents[2] / "data" / "raw" / "hospital_lyon_contacts.dat"
)


def _parse_line(line: str, number: int) -> tuple[int, int, int, str, str]:
    fields = line.split()
    if len(fields) != len(COLUMNS):
        raise ValueError(f"line {number}: expected 5 fields 't i j Si Sj', got {len(fields)}")
    try:
        t, i, j = (int(field) for field in fields[:3])
    except ValueError:
        raise ValueError(f"line {number}: t, i and j must be integers") from None
    role_i, role_j = fields[3], fields[4]

    if t <= 0 or t % RESOLUTION_S != 0:
        raise ValueError(f"line {number}: time {t} is not a positive multiple of {RESOLUTION_S}")
    if i == j:
        raise ValueError(f"line {number}: person {i} in contact with itself")
    for role in (role_i, role_j):
        if role not in ROLES:
            raise ValueError(f"line {number}: unknown role {role!r} (expected one of {ROLES})")

    if i > j:
        i, j, role_i, role_j = j, i, role_j, role_i
    return t, i, j, role_i, role_j


def load_contacts(path: str | Path = DEFAULT_CONTACTS_PATH) -> pd.DataFrame:
    """Read the contact list into a DataFrame.

    Columns: ``t`` (int, seconds), ``i`` and ``j`` (int person ids with ``i < j``), ``role_i``
    and ``role_j`` (str). Rows are sorted by ``t``, then ``i``, then ``j``.

    Raises ``ValueError`` with the line number for malformed lines, unknown roles, a person
    listed with two different roles, times off the 20-second grid or repeated contacts.
    """
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"{path} not found; run 'make data' to download it")

    rows: list[tuple[int, int, int, str, str]] = []
    roles: dict[int, str] = {}
    seen: set[tuple[int, int, int]] = set()
    with path.open(encoding="utf-8") as file:
        for number, line in enumerate(file, start=1):
            if not line.strip():
                continue
            row = _parse_line(line, number)
            t, i, j, role_i, role_j = row
            for person, role in ((i, role_i), (j, role_j)):
                known = roles.setdefault(person, role)
                if known != role:
                    raise ValueError(
                        f"line {number}: person {person} has role {role} but was {known} before"
                    )
            if (t, i, j) in seen:
                raise ValueError(f"line {number}: contact {i}-{j} at t={t} is repeated")
            seen.add((t, i, j))
            rows.append(row)

    if not rows:
        raise ValueError(f"{path} has no contacts")

    contacts = pd.DataFrame(rows, columns=list(COLUMNS))
    contacts = contacts.astype({"t": "int64", "i": "int64", "j": "int64"})
    return contacts.sort_values(["t", "i", "j"], ignore_index=True)


def node_roles(contacts: pd.DataFrame) -> dict[int, str]:
    """Map every person who appears in the contacts to their role, sorted by id."""
    pairs = pd.concat(
        [
            contacts[["i", "role_i"]].set_axis(["id", "role"], axis=1),
            contacts[["j", "role_j"]].set_axis(["id", "role"], axis=1),
        ]
    ).drop_duplicates()
    if pairs["id"].duplicated().any():
        conflicting = sorted(pairs.loc[pairs["id"].duplicated(), "id"].tolist())
        raise ValueError(f"persons with more than one role: {conflicting}")
    pairs = pairs.sort_values("id")
    return dict(
        zip(pairs["id"].astype(int).tolist(), pairs["role"].astype(str).tolist(), strict=True)
    )
