from dataclasses import dataclass, field


@dataclass
class Loan:
    principal: float            # Home price minus down payment, in dollars
    annual_rate: float          # e.g. 0.065 for 6.5%
    term_years: int             # e.g. 30
    extra_monthly: float = 0.0  # Optional extra principal payment each month
    canadian: bool = False      # Semi-annual compounding per Canadian Bank Act

    @property
    def monthly_rate(self) -> float:
        if self.canadian:
            # Canadian Bank Act: nominal rate compounds semi-annually
            return (1 + self.annual_rate / 2) ** (1 / 6) - 1
        return self.annual_rate / 12
    
    @property
    def num_payments(self) -> int:
        return self.term_years * 12