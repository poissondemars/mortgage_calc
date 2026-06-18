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
        canadian=loan.canadian,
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
        canadian=current_loan.canadian,
    )
    new_payment = monthly_payment(new_loan)
    monthly_savings = current_payment - new_payment

    if monthly_savings <= 0:
        break_even = -1  # refinance never pays off
    else:
        break_even = int(closing_costs / monthly_savings) + 1

    current_remaining_interest = total_interest(
        Loan(remaining_balance, current_loan.annual_rate, current_loan.term_years, canadian=current_loan.canadian)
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
    canadian: bool = False,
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
        trial_loan = Loan(principal=mid, annual_rate=annual_rate, term_years=term_years, canadian=canadian)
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