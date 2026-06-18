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