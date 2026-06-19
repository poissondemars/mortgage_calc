import csv
from pathlib import Path
import typer
from rich.console import Console
from rich.table import Table
from rich import box

OUTPUT_DIR = Path("output")

from mortgage_calc.loan import Loan
from mortgage_calc.calculator import monthly_payment, amortization_schedule, total_interest, total_cost

app = typer.Typer(help="Mortgage calculator CLI")
console = Console()


@app.callback()
def main():
    pass


def _make_loan(
    principal: float,
    rate: float,
    years: int,
    extra: float = 0.0,
    canadian: bool = False,
) -> Loan:
    return Loan(principal=principal, annual_rate=rate / 100, term_years=years, extra_monthly=extra, canadian=canadian)


@app.command()
def payment(
    principal: float = typer.Option(..., "--principal", "-p", help="Loan amount in dollars"),
    rate: float = typer.Option(..., "--rate", "-r", help="Annual interest rate as a percent (e.g. 6.5)"),
    years: int = typer.Option(30, "--years", "-y", help="Loan term in years"),
    extra: float = typer.Option(0.0, "--extra", "-e", help="Extra monthly principal payment"),
    schedule: bool = typer.Option(False, "--schedule", "-s", help="Print full amortization schedule"),
    chart: bool = typer.Option(False, "--chart", "-c", help="Show amortization chart"),
    canadian: bool = typer.Option(False, "--canadian", help="Use Canadian semi-annual compounding (Bank Act standard)"),
    csv_file: str = typer.Option("", "--csv", help="Write amortization schedule to a CSV file"),
    contract_term: int = typer.Option(0, "--contract-term", "-t", help="Contract duration in years (Canadian renewal); limits CSV output to this period"),
):
    """Calculate monthly payment and loan summary."""
    loan = _make_loan(principal, rate, years, extra, canadian)
    pmt = monthly_payment(loan)
    interest = total_interest(loan)
    cost = total_cost(loan)

    console.print(f"\n[bold cyan]Loan Summary[/bold cyan]")
    console.print(f"  Principal:          [green]${principal:>12,.2f}[/green]")
    console.print(f"  Annual Rate:        [green]{rate:>11.2f}%[/green]")
    console.print(f"  Amortization:       [green]{years:>9} years[/green]")
    if contract_term:
        console.print(f"  Contract term:      [green]{contract_term:>9} years[/green]")
    if extra:
        console.print(f"  Extra/month:        [yellow]${extra:>12,.2f}[/yellow]")
    console.print(f"\n  Monthly Payment:    [bold green]${pmt:>12,.2f}[/bold green]")
    console.print(f"  Total Interest:     [red]${interest:>12,.2f}[/red]")
    console.print(f"  Total Cost:         [red]${cost:>12,.2f}[/red]")

    if schedule or csv_file or contract_term:
        rows = amortization_schedule(loan)

    if contract_term:
        term_rows = rows[:contract_term * 12]
        term_principal = sum(r.principal for r in term_rows)
        term_interest = sum(r.interest for r in term_rows)
        balance_at_renewal = term_rows[-1].balance
        console.print(f"\n[bold cyan]{contract_term}-Year Contract Summary[/bold cyan]")
        console.print(f"  Principal paid:     [green]${term_principal:>12,.2f}[/green]")
        console.print(f"  Interest paid:      [red]${term_interest:>12,.2f}[/red]")
        console.print(f"  Balance at renewal: [bold yellow]${balance_at_renewal:>12,.2f}[/bold yellow]")

    if schedule:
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

    if csv_file:
        csv_rows = rows[:contract_term * 12] if contract_term else rows
        OUTPUT_DIR.mkdir(exist_ok=True)
        dest = OUTPUT_DIR / Path(csv_file).name
        with open(dest, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["month", "payment", "principal", "interest", "balance"])
            for row in csv_rows:
                writer.writerow([row.month, round(row.payment, 2), round(row.principal, 2), round(row.interest, 2), round(row.balance, 2)])
        console.print(f"  Schedule saved to [green]{dest}[/green]")

    if chart:
        from mortgage_calc.charts import plot_amortization
        OUTPUT_DIR.mkdir(exist_ok=True)
        dest = OUTPUT_DIR / "amortization.png"
        plot_amortization(loan, output_path=str(dest))
        console.print(f"  Chart saved to [green]{dest}[/green]")


@app.command()
def extra(
    principal: float = typer.Option(..., "--principal", "-p"),
    rate: float = typer.Option(..., "--rate", "-r"),
    years: int = typer.Option(30, "--years", "-y"),
    amount: float = typer.Option(..., "--amount", "-a", help="Extra monthly payment to analyze"),
    canadian: bool = typer.Option(False, "--canadian", help="Use Canadian semi-annual compounding (Bank Act standard)"),
):
    """Show how extra monthly payments affect payoff time and total interest."""
    from mortgage_calc.analysis import extra_payment_analysis
    loan = _make_loan(principal, rate, years, canadian=canadian)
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
    canadian: bool = typer.Option(False, "--canadian", help="Use Canadian semi-annual compounding (Bank Act standard)"),
):
    """Analyze whether refinancing makes sense."""
    from mortgage_calc.analysis import refinance_analysis
    current_loan = _make_loan(balance, current_rate, years, canadian=canadian)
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
    canadian: bool = typer.Option(False, "--canadian", help="Use Canadian semi-annual compounding (Bank Act standard)"),
):
    """Calculate maximum affordable home price given income."""
    from mortgage_calc.analysis import affordability_analysis
    result = affordability_analysis(
        gross_monthly_income=income,
        annual_rate=rate / 100,
        term_years=years,
        down_payment=down,
        dti_limit=dti,
        canadian=canadian,
    )
    console.print(f"\n[bold cyan]Affordability Analysis[/bold cyan]")
    console.print(f"  Max monthly payment: [green]${result.monthly_payment:>11,.2f}[/green]")
    console.print(f"  Max loan amount:     [green]${result.max_loan:>11,.2f}[/green]")
    console.print(f"  Max home price:      [bold green]${result.max_home_price:>11,.2f}[/bold green]  (includes ${down:,.0f} down)")


if __name__ == "__main__":
    app()