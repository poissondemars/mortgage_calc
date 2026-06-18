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


def test_monthly_payment_canadian():
    # $1M at 4.7% for 25 years with Canadian semi-annual compounding → ~$5,646.46
    loan = Loan(principal=1_000_000, annual_rate=0.047, term_years=25, canadian=True)
    assert monthly_payment(loan) == pytest.approx(5646.46, abs=0.01)


def test_canadian_payment_lower_than_us():
    us_loan = Loan(principal=1_000_000, annual_rate=0.047, term_years=25)
    ca_loan = Loan(principal=1_000_000, annual_rate=0.047, term_years=25, canadian=True)
    assert monthly_payment(ca_loan) < monthly_payment(us_loan)