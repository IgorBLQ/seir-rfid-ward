# Contributing

## Setup

Requires [uv](https://docs.astral.sh/uv/).

```bash
uv sync                        # create .venv with all dependencies
uv run pre-commit install      # ruff, mypy and the commit message check run on every commit
uv run pytest --cov            # or: make test
```

## Workflow

- One issue = one branch = one small pull request into `main`.
- Branch names: `<type>/<issue number>-<short-slug>`, e.g. `feat/3-rk4-solver`.
- `main` is protected: changes arrive only through pull requests with green CI.
- Every pull request that changes code also adds or updates tests.
- The pull request body has four sections: **Summary**, **Changes**, **How to test** and
  `Closes #N`.

## Tests

- Unit tests (`tests/unit/`) never download data: they use the small synthetic network in
  `tests/fixtures/`.
- Integration tests (`tests/integration/`) are marked `@pytest.mark.integration` and run the
  pipeline end to end on the same fixture. Run only them with `uv run pytest -m integration`.
- Use fixed random seeds so that results are reproducible.
- Coverage must stay at or above 90 %.

## Parameters and references

Every model parameter comes from the literature and is listed, with its source, in
`docs/parameters.md`. Check every DOI before citing it.

## Commit messages

Commits follow [Conventional Commits](https://www.conventionalcommits.org/), with titles in English:

```
<type>(<optional scope>): <description>

<optional body explaining what changed and why>
```

| Type | Use it for |
|---|---|
| `feat` | a new feature |
| `fix` | a bug fix |
| `test` | adding or changing tests |
| `docs` | documentation, the paper and the parameter table |
| `refactor` | code changes that neither fix a bug nor add a feature |
| `perf` | performance improvements |
| `style` | formatting, no code change |
| `build` | dependencies, packaging and the Makefile |
| `ci` | GitHub Actions workflows |
| `chore` | other maintenance (scripts, generated results) |
| `revert` | reverting a previous commit |

Common scopes: `data`, `solver`, `ode`, `network`, `sim`, `exp`, `plot`, `paper`, `prompts`.

Rules checked automatically by `scripts/commit_msg_lint.py`:

- the header has at most 72 characters;
- the description starts with a lowercase letter and has no final period;
- the header uses only ASCII characters;
- a blank line separates the header from the body;
- body lines have at most 100 characters.

Write the description in the imperative mood ("add", "fix", not "added", "fixes").
Keep each commit to one topic.

Examples:

```
feat(solver): add hand-written rk4 step
test(ode): check that s+e+i+r stays equal to n
docs(params): add latent period with source
```

The check runs locally through the `commit-msg` hook and again on every pull request.
