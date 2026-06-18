import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
from typing import Optional
from mortgage_calc.loan import Loan
from mortgage_calc.calculator import amortization_schedule


def plot_amortization(loan: Loan, output_path: Optional[str] = None) -> None:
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


def plot_payment_breakdown(loan: Loan, output_path: Optional[str] = None) -> None:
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