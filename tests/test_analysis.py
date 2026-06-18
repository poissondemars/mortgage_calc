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