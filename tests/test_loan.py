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


def test_monthly_rate_canadian():
    loan = Loan(principal=100_000, annual_rate=0.047, term_years=25, canadian=True)
    expected = (1 + 0.047 / 2) ** (1 / 6) - 1
    assert abs(loan.monthly_rate - expected) < 1e-10


def test_canadian_rate_lower_than_us():
    # Semi-annual compounding accumulates less than monthly at the same nominal rate
    us_loan = Loan(principal=100_000, annual_rate=0.047, term_years=25)
    ca_loan = Loan(principal=100_000, annual_rate=0.047, term_years=25, canadian=True)
    assert ca_loan.monthly_rate < us_loan.monthly_rate