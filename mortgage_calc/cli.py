import typer
from rich.console import Console
from rich.table import Table
from rich import box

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