# Mortgage Calculator Implementation Plan

> **Note:** This plan is written for a human developer. Tasks are checkboxes you can tick off as you go. Commit often after each task.

**Goal:** Build a feature-rich mortgage calculator CLI tool in Python that computes loan payments, generates amortization schedules, analyzes extra payments/refinancing, and renders charts.

**Architecture:** A core `calculator` module does all the math; thin CLI commands in `cli.py` call it and delegate rendering to `charts.py`. The `analysis.py` module composes core functions into higher-level scenarios (extra payments, refinance break-even, affordability).

**Tech Stack:** Python 3.11+, [Typer](https://typer.tiangolo.com/) (CLI), [Rich](https://rich.readthedocs.io/) (terminal tables/colors), [Matplotlib](https://matplotlib.org/) (charts), pytest (tests)

---

## File Structure

```
mortgage_calc/
├── mortgage_calc/
│   ├── __init__.py
│   ├── loan.py          # Loan dataclass — the shared data model
│   ├── calculator.py    # Core math: monthly payment, amortization schedule
│   ├── analysis.py      # Higher-level scenarios: extra payments, refinance, affordability
│   ├── charts.py        # Matplotlib visualizations
│   └── cli.py           # Typer CLI entry point and commands
├── tests/
│   ├── test_calculator.py
│   ├── test_analysis.py
│   └── test_loan.py
├── README.md
├── pyproject.toml
└── requirements.txt
```

---

## Task 1: Project Setup

**Files:** `pyproject.toml`, `requirements.txt`, `mortgage_calc/__init__.py`

- [ ] Create the project directory structure shown above
- [ ] Create `pyproject.toml`:

```toml
[build-system]
requires = ["setuptools>=68", "wheel"]
build-backend = "setuptools.backends.legacy:build"

[project]
name = "mortgage-calc"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = [
    "typer[all]>=0.12",
    "rich>=13",
    "matplotlib>=3.8",
]

[project.scripts]
mortgage = "mortgage_calc.cli:app"

[tool.pytest.ini_options]
testpaths = ["tests"]
```

- [ ] Create `requirements.txt` (for course submission clarity):

```
typer[all]>=0.12
rich>=13
matplotlib>=3.8
pytest>=8
```

- [ ] Create a virtual environment and install deps:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
# or: pip install -r requirements.txt
```

- [ ] Create empty `mortgage_calc/__init__.py`
- [ ] `git init`, create `.gitignore` (add `.venv/`, `__pycache__/`, `*.pyc`, `.DS_Store`)
- [ ] `git add -A && git commit -m "chore: project skeleton"`

---

## Task 2: Loan Data Model

**Files:** `mortgage_calc/loan.py`, `tests/test_loan.py`

The `Loan` dataclass is the shared input across all features. Every function receives a `Loan`.

- [ ] Write `mortgage_calc/loan.py`:

```python
from dataclasses import dataclass, field


@dataclass
class Loan:
    principal: float          # Home price minus down payment, in dollars
    annual_rate: float        # e.g. 0.065 for 6.5%
    term_years: int           # e.g. 30
    extra_monthly: float = 0.0   # Optional extra principal payment each month

    @property
    def monthly_rate(self) -> float:
        return self.annual_rate / 12

    @property
    def num_payments(self) -> int:
        return self.term_years * 12
```

- [ ] Write `tests/test_loan.py`:

```python
from mortgage_calc.loan import Loan


def test_monthly_rate():
    loan = Loan(principal=300_000, annual_rate=0.06, term_years=30)
    assert loan.monthly_rate == 0.005


def test_num_payments():
    loan = Loan(principal=300_000, annual_rate=0.06, term_years=30)
    assert loan.num_payments == 360


def test_extra_monthly_defaults_to_zero():
    loan = Loan(principal=300_000, annual_rate=0.06, term_years=30)
    assert loan.extra_monthly == 0.0
```

- [ ] Run `pytest tests/test_loan.py -v` — all should pass
- [ ] `git add -A && git commit -m "feat: Loan dataclass"`

---

## Task 3: Core Calculator — Monthly Payment & Amortization

**Files:** `mortgage_calc/calculator.py`, `tests/test_calculator.py`

This is the mathematical heart of the project. The two key functions are `monthly_payment` and `amortization_schedule`.

- [ ] Write `mortgage_calc/calculator.py`:

```python
from dataclasses import dataclass
from mortgage_calc.loan import Loan


@dataclass
class PaymentRow:
    month: int
    payment: float
    principal: float
    interest: float
    balance: float


def monthly_payment(loan: Loan) -> float:
    """Standard fixed-rate mortgage payment formula (M = P[r(1+r)^n]/[(1+r)^n-1])."""
    r = loan.monthly_rate
    n = loan.num_payments
    if r == 0:
        return loan.principal / n
    return loan.principal * (r * (1 + r) ** n) / ((1 + r) ** n - 1)


def amortization_schedule(loan: Loan) -> list[PaymentRow]:
    """
    Generate a full amortization schedule, respecting loan.extra_monthly.
    The schedule ends when the balance reaches zero, which may be before
    term_years * 12 if extra payments are made.
    """
    base_payment = monthly_payment(loan)
    balance = loan.principal
    schedule: list[PaymentRow] = []
    month = 1

    while balance > 0:
        interest = balance * loan.monthly_rate
        principal_due = base_payment - interest
        extra = min(loan.extra_monthly, balance - principal_due)
        principal_paid = principal_due + max(extra, 0)
        total_payment = interest + principal_paid
        balance = max(balance - principal_paid, 0)
        schedule.append(PaymentRow(
            month=month,
            payment=round(total_payment, 2),
            principal=round(principal_paid, 2),
            interest=round(interest, 2),
            balance=round(balance, 2),
        ))
        month += 1

    return schedule


def total_interest(loan: Loan) -> float:
    """Sum of all interest payments over the life of the loan."""
    return round(sum(row.interest for row in amortization_schedule(loan)), 2)


def total_cost(loan: Loan) -> float:
    """Total of all payments (principal + interest)."""
    return round(sum(row.payment for row in amortization_schedule(loan)), 2)
```

- [ ] Write `tests/test_calculator.py`:

```python
import pytest
from mortgage_calc.loan import Loan
from mortgage_calc.calculator import monthly_payment, amortization_schedule, total_interest


def test_monthly_payment_known_value():
    # $300k at 6% for 30 years = $1,798.65 (well-known reference value)
    loan = Loan(principal=300_000, annual_rate=0.06, term_years=30)
    assert monthly_payment(loan) == pytest.approx(1798.65, abs=0.01)


def test_monthly_payment_zero_rate():
    loan = Loan(principal=120_000, annual_rate=0.0, term_years=10)
    assert monthly_payment(loan) == pytest.approx(1000.0, abs=0.01)


def test_amortization_schedule_length():
    loan = Loan(principal=300_000, annual_rate=0.06, term_years=30)
    schedule = amortization_schedule(loan)
    assert len(schedule) == 360


def test_amortization_first_payment_interest():
    # Month 1 interest = 300000 * 0.005 = 1500
    loan = Loan(principal=300_000, annual_rate=0.06, term_years=30)
    row = amortization_schedule(loan)[0]
    assert row.interest == pytest.approx(1500.0, abs=0.01)


def test_amortization_final_balance_is_zero():
    loan = Loan(principal=300_000, annual_rate=0.06, term_years=30)
    schedule = amortization_schedule(loan)
    assert schedule[-1].balance == 0.0


def test_extra_payments_shorten_term():
    loan_base = Loan(principal=300_000, annual_rate=0.06, term_years=30)
    loan_extra = Loan(principal=300_000, annual_rate=0.06, term_years=30, extra_monthly=200)
    assert len(amortization_schedule(loan_extra)) < len(amortization_schedule(loan_base))


def test_total_interest_positive():
    loan = Loan(principal=300_000, annual_rate=0.06, term_years=30)
    assert total_interest(loan) > 0
```

- [ ] Run `pytest tests/test_calculator.py -v` — all should pass
- [ ] `git add -A && git commit -m "feat: core payment calculator and amortization schedule"`

---

## Task 4: Analysis Scenarios

**Files:** `mortgage_calc/analysis.py`, `tests/test_analysis.py`

Three higher-level analysis functions that compose the core calculator.

- [ ] Write `mortgage_calc/analysis.py`:

```python
from dataclasses import dataclass
from mortgage_calc.loan import Loan
from mortgage_calc.calculator import monthly_payment, amortization_schedule, total_interest


@dataclass
class ExtraPaymentResult:
    months_saved: int
    interest_saved: float
    payoff_months_with_extra: int


@dataclass
class RefinanceResult:
    monthly_savings: float
    break_even_months: int        # months until cumulative savings exceed closing costs
    lifetime_interest_savings: float


@dataclass
class AffordabilityResult:
    max_loan: float
    max_home_price: float         # max_loan + down_payment
    monthly_payment: float


def extra_payment_analysis(loan: Loan, extra: float) -> ExtraPaymentResult:
    """Compare loan with and without extra monthly payment."""
    base = loan
    with_extra = Loan(
        principal=loan.principal,
        annual_rate=loan.annual_rate,
        term_years=loan.term_years,
        extra_monthly=extra,
    )
    base_months = len(amortization_schedule(base))
    extra_months = len(amortization_schedule(with_extra))
    return ExtraPaymentResult(
        months_saved=base_months - extra_months,
        interest_saved=round(total_interest(base) - total_interest(with_extra), 2),
        payoff_months_with_extra=extra_months,
    )


def refinance_analysis(
    current_loan: Loan,
    remaining_balance: float,
    new_rate: float,
    new_term_years: int,
    closing_costs: float,
) -> RefinanceResult:
    """Determine whether refinancing makes financial sense."""
    current_payment = monthly_payment(current_loan)
    new_loan = Loan(
        principal=remaining_balance,
        annual_rate=new_rate,
        term_years=new_term_years,
    )
    new_payment = monthly_payment(new_loan)
    monthly_savings = current_payment - new_payment

    if monthly_savings <= 0:
        break_even = -1  # refinance never pays off
    else:
        break_even = int(closing_costs / monthly_savings) + 1

    current_remaining_interest = total_interest(
        Loan(remaining_balance, current_loan.annual_rate, current_loan.term_years)
    )
    new_total_interest = total_interest(new_loan)

    return RefinanceResult(
        monthly_savings=round(monthly_savings, 2),
        break_even_months=break_even,
        lifetime_interest_savings=round(
            current_remaining_interest - new_total_interest - closing_costs, 2
        ),
    )


def affordability_analysis(
    gross_monthly_income: float,
    annual_rate: float,
    term_years: int,
    down_payment: float,
    dti_limit: float = 0.28,     # front-end DTI ratio (housing costs / gross income)
) -> AffordabilityResult:
    """
    Calculate the maximum home price given income and a DTI limit.
    Uses a binary search to find the principal that produces a payment
    equal to dti_limit * gross_monthly_income.
    """
    max_payment = gross_monthly_income * dti_limit
    lo, hi = 1.0, 10_000_000.0

    for _ in range(64):  # converge in ~64 bisection steps
        mid = (lo + hi) / 2
        trial_loan = Loan(principal=mid, annual_rate=annual_rate, term_years=term_years)
        if monthly_payment(trial_loan) < max_payment:
            lo = mid
        else:
            hi = mid

    max_loan = round(lo, 2)
    return AffordabilityResult(
        max_loan=max_loan,
        max_home_price=round(max_loan + down_payment, 2),
        monthly_payment=round(max_payment, 2),
    )
```

- [ ] Write `tests/test_analysis.py`:

```python
import pytest
from mortgage_calc.loan import Loan
from mortgage_calc.analysis import (
    extra_payment_analysis,
    refinance_analysis,
    affordability_analysis,
)


def test_extra_payment_saves_months():
    loan = Loan(principal=300_000, annual_rate=0.06, term_years=30)
    result = extra_payment_analysis(loan, extra=200)
    assert result.months_saved > 0
    assert result.interest_saved > 0


def test_extra_payment_zero_changes_nothing():
    loan = Loan(principal=300_000, annual_rate=0.06, term_years=30)
    result = extra_payment_analysis(loan, extra=0)
    assert result.months_saved == 0
    assert result.interest_saved == 0.0


def test_refinance_break_even_positive():
    current = Loan(principal=300_000, annual_rate=0.07, term_years=30)
    result = refinance_analysis(
        current_loan=current,
        remaining_balance=280_000,
        new_rate=0.055,
        new_term_years=30,
        closing_costs=5000,
    )
    assert result.break_even_months > 0
    assert result.monthly_savings > 0


def test_refinance_higher_rate_negative_savings():
    current = Loan(principal=300_000, annual_rate=0.04, term_years=30)
    result = refinance_analysis(
        current_loan=current,
        remaining_balance=280_000,
        new_rate=0.07,
        new_term_years=30,
        closing_costs=5000,
    )
    assert result.monthly_savings < 0
    assert result.break_even_months == -1


def test_affordability_max_loan_within_dti():
    result = affordability_analysis(
        gross_monthly_income=8000,
        annual_rate=0.065,
        term_years=30,
        down_payment=50_000,
    )
    # 28% DTI on $8000 = $2240/mo — result.monthly_payment should be at or below that
    assert result.monthly_payment <= 8000 * 0.28 + 0.01
    assert result.max_home_price > result.max_loan
```

- [ ] Run `pytest tests/test_analysis.py -v` — all pass
- [ ] `git add -A && git commit -m "feat: extra payment, refinance, and affordability analysis"`

---

## Task 5: Charts

**Files:** `mortgage_calc/charts.py`

Two charts: an amortization breakdown over time, and a principal-vs-interest comparison bar chart.

- [ ] Write `mortgage_calc/charts.py`:

```python
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
from mortgage_calc.loan import Loan
from mortgage_calc.calculator import amortization_schedule


def plot_amortization(loan: Loan, output_path: str | None = None) -> None:
    """
    Stacked area chart showing cumulative principal paid vs. cumulative
    interest paid over the life of the loan.
    """
    schedule = amortization_schedule(loan)
    months = [row.month for row in schedule]
    cum_principal = []
    cum_interest = []
    p_total = i_total = 0.0
    for row in schedule:
        p_total += row.principal
        i_total += row.interest
        cum_principal.append(p_total)
        cum_interest.append(i_total)

    fig, ax = plt.subplots(figsize=(10, 5))
    ax.stackplot(
        months,
        cum_principal,
        cum_interest,
        labels=["Principal Paid", "Interest Paid"],
        alpha=0.8,
        colors=["#2196F3", "#FF5722"],
    )
    ax.set_xlabel("Month")
    ax.set_ylabel("Cumulative Amount ($)")
    ax.set_title(
        f"Amortization — ${loan.principal:,.0f} at {loan.annual_rate*100:.2f}% for {loan.term_years}yr"
    )
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x:,.0f}"))
    ax.legend(loc="upper left")
    plt.tight_layout()

    if output_path:
        plt.savefig(output_path, dpi=150)
    else:
        plt.show()
    plt.close(fig)


def plot_payment_breakdown(loan: Loan, output_path: str | None = None) -> None:
    """
    Pie chart showing total principal vs. total interest over loan lifetime.
    """
    from mortgage_calc.calculator import total_interest

    interest = total_interest(loan)
    principal = loan.principal

    fig, ax = plt.subplots(figsize=(6, 6))
    ax.pie(
        [principal, interest],
        labels=[f"Principal\n${principal:,.0f}", f"Interest\n${interest:,.0f}"],
        colors=["#2196F3", "#FF5722"],
        autopct="%1.1f%%",
        startangle=90,
    )
    ax.set_title("Total Cost Breakdown")
    plt.tight_layout()

    if output_path:
        plt.savefig(output_path, dpi=150)
    else:
        plt.show()
    plt.close(fig)
```

- [ ] Manual test: open a Python REPL and call both functions to verify they render:

```python
from mortgage_calc.loan import Loan
from mortgage_calc.charts import plot_amortization, plot_payment_breakdown
loan = Loan(300_000, 0.06, 30)
plot_amortization(loan)
plot_payment_breakdown(loan)
```

- [ ] `git add -A && git commit -m "feat: amortization and payment breakdown charts"`

---

## Task 6: CLI — Basic Payment Command

**Files:** `mortgage_calc/cli.py`

Build the CLI with Typer. Start with the most-used command: `mortgage payment`.

- [ ] Write `mortgage_calc/cli.py` (initial version — more commands added in Task 7):

```python
import typer
from rich.console import Console
from rich.table import Table
from rich import box

from mortgage_calc.loan import Loan
from mortgage_calc.calculator import monthly_payment, amortization_schedule, total_interest, total_cost

app = typer.Typer(help="Mortgage calculator CLI")
console = Console()


def _make_loan(
    principal: float,
    rate: float,
    years: int,
    extra: float = 0.0,
) -> Loan:
    return Loan(principal=principal, annual_rate=rate / 100, term_years=years, extra_monthly=extra)


@app.command()
def payment(
    principal: float = typer.Option(..., "--principal", "-p", help="Loan amount in dollars"),
    rate: float = typer.Option(..., "--rate", "-r", help="Annual interest rate as a percent (e.g. 6.5)"),
    years: int = typer.Option(30, "--years", "-y", help="Loan term in years"),
    extra: float = typer.Option(0.0, "--extra", "-e", help="Extra monthly principal payment"),
    schedule: bool = typer.Option(False, "--schedule", "-s", help="Print full amortization schedule"),
    chart: bool = typer.Option(False, "--chart", "-c", help="Show amortization chart"),
):
    """Calculate monthly payment and loan summary."""
    loan = _make_loan(principal, rate, years, extra)
    pmt = monthly_payment(loan)
    interest = total_interest(loan)
    cost = total_cost(loan)

    console.print(f"\n[bold cyan]Loan Summary[/bold cyan]")
    console.print(f"  Principal:          [green]${principal:>12,.2f}[/green]")
    console.print(f"  Annual Rate:        [green]{rate:>11.2f}%[/green]")
    console.print(f"  Term:               [green]{years:>9} years[/green]")
    if extra:
        console.print(f"  Extra/month:        [yellow]${extra:>12,.2f}[/yellow]")
    console.print(f"\n  Monthly Payment:    [bold green]${pmt:>12,.2f}[/bold green]")
    console.print(f"  Total Interest:     [red]${interest:>12,.2f}[/red]")
    console.print(f"  Total Cost:         [red]${cost:>12,.2f}[/red]")

    if schedule:
        rows = amortization_schedule(loan)
        table = Table(title="Amortization Schedule", box=box.SIMPLE)
        table.add_column("Month", justify="right")
        table.add_column("Payment", justify="right")
        table.add_column("Principal", justify="right")
        table.add_column("Interest", justify="right")
        table.add_column("Balance", justify="right")
        for row in rows:
            table.add_row(
                str(row.month),
                f"${row.payment:,.2f}",
                f"${row.principal:,.2f}",
                f"${row.interest:,.2f}",
                f"${row.balance:,.2f}",
            )
        console.print(table)

    if chart:
        from mortgage_calc.charts import plot_amortization
        plot_amortization(loan)


if __name__ == "__main__":
    app()
```

- [ ] Install in editable mode if not already: `pip install -e .`
- [ ] Manual test:

```bash
mortgage payment --principal 300000 --rate 6.5 --years 30
mortgage payment -p 300000 -r 6.5 -y 30 --extra 200 --schedule
```

- [ ] `git add -A && git commit -m "feat: CLI payment command with schedule and chart"`

---

## Task 7: CLI — Analysis Commands

**Files:** `mortgage_calc/cli.py` (add commands)

Add `mortgage extra`, `mortgage refinance`, and `mortgage afford` commands.

- [ ] Append to `mortgage_calc/cli.py` (after the `payment` command):

```python
@app.command()
def extra(
    principal: float = typer.Option(..., "--principal", "-p"),
    rate: float = typer.Option(..., "--rate", "-r"),
    years: int = typer.Option(30, "--years", "-y"),
    amount: float = typer.Option(..., "--amount", "-a", help="Extra monthly payment to analyze"),
):
    """Show how extra monthly payments affect payoff time and total interest."""
    from mortgage_calc.analysis import extra_payment_analysis
    loan = _make_loan(principal, rate, years)
    result = extra_payment_analysis(loan, extra=amount)

    years_saved = result.months_saved // 12
    months_saved = result.months_saved % 12
    payoff_years = result.payoff_months_with_extra // 12
    payoff_months = result.payoff_months_with_extra % 12

    console.print(f"\n[bold cyan]Extra Payment Analysis (${amount:,.0f}/month extra)[/bold cyan]")
    console.print(f"  Paid off in:        [green]{payoff_years}yr {payoff_months}mo[/green]")
    console.print(f"  Time saved:         [bold green]{years_saved}yr {months_saved}mo[/bold green]")
    console.print(f"  Interest saved:     [bold green]${result.interest_saved:>12,.2f}[/bold green]")


@app.command()
def refinance(
    balance: float = typer.Option(..., "--balance", "-b", help="Remaining loan balance"),
    current_rate: float = typer.Option(..., "--current-rate", help="Current annual rate as percent"),
    new_rate: float = typer.Option(..., "--new-rate", help="New annual rate as percent"),
    years: int = typer.Option(30, "--years", "-y", help="New loan term in years"),
    closing: float = typer.Option(5000.0, "--closing", help="Closing costs in dollars"),
):
    """Analyze whether refinancing makes sense."""
    from mortgage_calc.analysis import refinance_analysis
    current_loan = _make_loan(balance, current_rate, years)
    result = refinance_analysis(
        current_loan=current_loan,
        remaining_balance=balance,
        new_rate=new_rate / 100,
        new_term_years=years,
        closing_costs=closing,
    )

    console.print(f"\n[bold cyan]Refinance Analysis[/bold cyan]")
    if result.monthly_savings > 0:
        be_years = result.break_even_months // 12
        be_months = result.break_even_months % 12
        console.print(f"  Monthly savings:    [bold green]${result.monthly_savings:>12,.2f}[/bold green]")
        console.print(f"  Break-even point:   [green]{be_years}yr {be_months}mo[/green]")
        console.print(f"  Lifetime savings:   [bold green]${result.lifetime_interest_savings:>12,.2f}[/bold green]")
    else:
        console.print(f"  [red]Refinancing at {new_rate}% costs more than your current {current_rate}% rate.[/red]")
        console.print(f"  Monthly change:     [red]${result.monthly_savings:>12,.2f}[/red]")


@app.command()
def afford(
    income: float = typer.Option(..., "--income", "-i", help="Gross monthly income"),
    rate: float = typer.Option(..., "--rate", "-r", help="Expected annual rate as percent"),
    years: int = typer.Option(30, "--years", "-y"),
    down: float = typer.Option(0.0, "--down", "-d", help="Down payment in dollars"),
    dti: float = typer.Option(0.28, "--dti", help="Front-end DTI limit (default 0.28)"),
):
    """Calculate maximum affordable home price given income."""
    from mortgage_calc.analysis import affordability_analysis
    result = affordability_analysis(
        gross_monthly_income=income,
        annual_rate=rate / 100,
        term_years=years,
        down_payment=down,
        dti_limit=dti,
    )
    console.print(f"\n[bold cyan]Affordability Analysis[/bold cyan]")
    console.print(f"  Max monthly payment: [green]${result.monthly_payment:>11,.2f}[/green]")
    console.print(f"  Max loan amount:     [green]${result.max_loan:>11,.2f}[/green]")
    console.print(f"  Max home price:      [bold green]${result.max_home_price:>11,.2f}[/bold green]  (includes ${down:,.0f} down)")
```

- [ ] Manual test all three commands:

```bash
mortgage extra -p 300000 -r 6.5 -y 30 --amount 300
mortgage refinance --balance 280000 --current-rate 7.0 --new-rate 5.5 --closing 4500
mortgage afford --income 9000 --rate 6.5 --down 60000
```

- [ ] `git add -A && git commit -m "feat: CLI extra, refinance, and afford commands"`

---

## Task 8: README

**Files:** `README.md`

- [ ] Write `README.md` covering:
  - What the project is (mortgage calculator CLI with amortization, extra payment analysis, refinance break-even, affordability)
  - Requirements (Python 3.11+)
  - Installation:
    ```bash
    git clone <repo-url>
    cd mortgage_calc
    python3 -m venv .venv
    source .venv/bin/activate   # Windows: .venv\Scripts\activate
    pip install -e .
    ```
  - Usage examples for all four commands (`payment`, `extra`, `refinance`, `afford`) with sample output
  - How to run tests: `pytest`
  - Brief description of project structure

- [ ] `git add README.md && git commit -m "docs: README with install and usage guide"`

---

## Task 9: Stretch Goals (if time allows — target 20-40 hrs)

These are optional but will push the project toward the upper end of that time range.

- [ ] **Loan comparison table** — a `mortgage compare` command that takes two or three sets of `--rate`/`--years` options and prints a side-by-side Rich table so the user can compare total cost at a glance.

- [ ] **Save schedule to CSV** — add `--csv <filename>` flag to `payment --schedule` that writes the amortization table using the `csv` stdlib module.

- [ ] **Interactive prompts mode** — `mortgage wizard` command that uses `typer.prompt()` to walk the user through entering all values interactively (good for users unfamiliar with CLI flags).

- [ ] **Chart for extra-payment comparison** — in `charts.py`, add `plot_extra_comparison(loan, extras: list[float])` that draws multiple balance-over-time curves on one axis (one per extra-payment scenario).

- [ ] **Unit test coverage for CLI** — use `typer.testing.CliRunner` to write tests that invoke CLI commands and assert on stdout:

```python
from typer.testing import CliRunner
from mortgage_calc.cli import app

runner = CliRunner()

def test_payment_command_output():
    result = runner.invoke(app, ["payment", "-p", "300000", "-r", "6.0", "-y", "30"])
    assert result.exit_code == 0
    assert "Monthly Payment" in result.output
```

- [ ] `git add -A && git commit -m "feat: <whatever stretch goal you implemented>"`

---

## Estimated Hours

| Task | Est. Time |
|------|-----------|
| 1 — Project setup | 1–2 hrs |
| 2 — Loan model | 30 min |
| 3 — Core calculator | 2–3 hrs |
| 4 — Analysis scenarios | 3–4 hrs |
| 5 — Charts | 2–3 hrs |
| 6 — CLI payment command | 2–3 hrs |
| 7 — CLI analysis commands | 2–3 hrs |
| 8 — README | 1–2 hrs |
| 9 — Stretch goals (each) | 2–4 hrs each |

**Total without stretch goals: ~14–21 hrs**
**With 2–3 stretch goals: ~20–33 hrs**
