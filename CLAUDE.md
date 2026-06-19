# CLAUDE.md

## Project overview

`mortgage-calc` is a Python CLI mortgage calculator built with Typer and Rich. It supports US (monthly compounding) and Canadian (semi-annual compounding per the Bank Act) interest conventions.

## Commands

```
mortgage payment    # monthly payment, amortization schedule, chart, CSV export
mortgage extra      # impact of extra monthly payments
mortgage refinance  # break-even analysis for refinancing / Canadian renewal
mortgage afford     # maximum home price from income and DTI
```

## Running tests

```bash
pytest
```

All tests are in `tests/`. No mocking — tests hit real calculation logic directly.

## Key conventions

**Interest compounding:** `Loan.monthly_rate` returns `annual_rate / 12` by default (US). With `canadian=True` it returns `(1 + annual_rate/2)^(1/6) - 1` (Bank Act semi-annual compounding). This is the only place the formula lives; everything else uses `loan.monthly_rate`.

**Output files:** All generated files (CSV, charts) go to `output/` (auto-created, gitignored). Use `OUTPUT_DIR` from `cli.py` — do not hardcode paths elsewhere.

**CLI pattern:** All four commands share `_make_loan()` as the single place that converts the CLI's percent rate to a decimal and constructs `Loan`. Add new `Loan` fields there first, then expose them as Typer options on each command.

**Analysis functions** (`analysis.py`) construct `Loan` objects internally. When propagating new `Loan` fields (like `canadian`), update those internal constructors too — there are three functions to check: `extra_payment_analysis`, `refinance_analysis`, `affordability_analysis`.

**Python version:** 3.9+. Use `Optional[X]` from `typing`, not `X | None` (requires 3.10).

## Canadian mortgage model

Canadian mortgages have two separate durations:
- **Amortization period** (`--years`): total payoff horizon, e.g. 25 years
- **Contract term** (`--contract-term`): how long the current rate is locked in, typically 3–5 years

After the contract term expires the borrower renews at a new rate. The `--contract-term` flag on `payment` prints the balance at renewal; that number feeds into `refinance` to model the next term.

## Project structure

```
mortgage_calc/
├── mortgage_calc/
│   ├── loan.py        # Loan dataclass — monthly_rate property is the rate formula
│   ├── calculator.py  # monthly_payment(), amortization_schedule(), totals
│   ├── analysis.py    # extra_payment_analysis, refinance_analysis, affordability_analysis
│   ├── charts.py      # plot_amortization(), plot_payment_breakdown() — saves to output/
│   └── cli.py         # Typer app — OUTPUT_DIR, _make_loan(), all commands
├── tests/
│   ├── test_loan.py
│   ├── test_calculator.py
│   └── test_analysis.py
├── output/            # gitignored; created automatically on first file write
└── pyproject.toml
```
