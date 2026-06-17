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