# mortgage-calc

A command-line mortgage calculator with amortization schedules, extra payment analysis, refinance break-even, and affordability estimates.

Supports both US (monthly compounding) and Canadian (semi-annual compounding per the Bank Act) interest conventions. At the same nominal rate, Canadian compounding produces a slightly lower effective monthly rate and therefore a lower payment — most calculators get this wrong.

## Requirements

- Python 3.9+

## Installation

```bash
git clone <repo-url>
cd mortgage_calc
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e .
```

After installation the `mortgage` command is available in your shell.

## Usage

### `payment` — Monthly payment and loan summary

```
mortgage payment --principal 400000 --rate 6.5 --years 30
```

```
Loan Summary
  Principal:          $  400,000.00
  Annual Rate:               6.50%
  Amortization:              30 years

  Monthly Payment:    $    2,528.27
  Total Interest:     $  510,178.10
  Total Cost:         $  910,177.20
```

Options:

| Flag | Short | Default | Description |
|------|-------|---------|-------------|
| `--principal` | `-p` | required | Loan amount in dollars |
| `--rate` | `-r` | required | Annual interest rate as a percent (e.g. `6.5`) |
| `--years` | `-y` | `30` | Amortization period in years |
| `--extra` | `-e` | `0` | Extra monthly principal payment |
| `--schedule` | `-s` | off | Print full amortization schedule |
| `--chart` | `-c` | off | Save amortization chart to `output/amortization.png` |
| `--canadian` | | off | Use Canadian semi-annual compounding (Bank Act) |
| `--contract-term` | `-t` | | Contract duration in years; shows renewal summary and limits CSV to this period |
| `--csv` | | | Write amortization schedule to a CSV file |

Full amortization schedule (`-s`):

```
mortgage payment -p 400000 -r 6.5 -y 30 --schedule
```

```
                 Amortization Schedule
  Month     Payment   Principal    Interest       Balance
 ─────────────────────────────────────────────────────────
      1   $2,528.27     $361.61   $2,166.67   $399,638.39
      2   $2,528.27     $363.56   $2,164.71   $399,274.83
    ...
```

Canadian contract term (`--contract-term`):

Canadian mortgages have a short contract term (typically 3 or 5 years) after which the rate is renegotiated. `--contract-term` prints a renewal summary showing how much principal and interest you paid during the term and what balance remains — which you can feed directly into `refinance` to model the renewal.

```
mortgage payment --principal 884000 --rate 4.7 --years 25 --canadian --contract-term 5
```

```
Loan Summary
  Principal:          $  884,000.00
  Annual Rate:               4.70%
  Amortization:              25 years
  Contract term:              5 years

  Monthly Payment:    $    4,991.47
  Total Interest:     $  613,440.18
  Total Cost:         $1,497,441.00

5-Year Contract Summary
  Principal paid:     $  105,332.27
  Interest paid:      $  194,155.80
  Balance at renewal: $  778,667.76
```

Then model the renewal at a new rate:

```
mortgage refinance --balance 778667.76 --current-rate 4.7 --new-rate 5.2 --years 20 --canadian
```

Export to CSV (`--csv`):

```
mortgage payment -p 400000 -r 6.5 -y 30 --csv schedule.csv
```

Writes `month,payment,principal,interest,balance` rows with bare numeric values (no `$` formatting) so the file opens cleanly in Excel or any spreadsheet tool. Can be combined with `--schedule` and `--chart`.

All output files (CSV and chart) are saved to the `output/` directory, which is created automatically and excluded from version control.

When `--contract-term` is also set, only rows within that period are written to the CSV:

```
mortgage payment --principal 884000 --rate 4.7 --years 25 --canadian --contract-term 5 --csv term.csv
```

---

### `extra` — Impact of extra monthly payments

```
mortgage extra --principal 400000 --rate 6.5 --years 30 --amount 200
```

```
Extra Payment Analysis ($200/month extra)
  Paid off in:        24yr 5mo
  Time saved:         5yr 7mo
  Interest saved:     $  111,891.64
```

Options:

| Flag | Short | Default | Description |
|------|-------|---------|-------------|
| `--principal` | `-p` | required | Loan amount in dollars |
| `--rate` | `-r` | required | Annual interest rate as a percent |
| `--years` | `-y` | `30` | Loan term in years |
| `--amount` | `-a` | required | Extra monthly payment to analyze |
| `--canadian` | | off | Use Canadian semi-annual compounding (Bank Act) |

---

### `refinance` — Break-even analysis

```
mortgage refinance --balance 380000 --current-rate 7.0 --new-rate 6.0 --years 30 --closing 4000
```

```
Refinance Analysis
  Monthly savings:    $      249.86
  Break-even point:   1yr 5mo
  Lifetime savings:   $   85,948.67
```

Options:

| Flag | Default | Description |
|------|---------|-------------|
| `--balance` / `-b` | required | Remaining loan balance |
| `--current-rate` | required | Current annual rate as a percent |
| `--new-rate` | required | New annual rate as a percent |
| `--years` / `-y` | `30` | New loan term in years |
| `--closing` | `5000` | Closing costs in dollars |
| `--canadian` | off | Use Canadian semi-annual compounding (Bank Act) |

---

### `afford` — Maximum home price from income

```
mortgage afford --income 8000 --rate 6.5 --years 30 --down 60000
```

```
Affordability Analysis
  Max monthly payment: $   2,240.00
  Max loan amount:     $ 354,392.24
  Max home price:      $ 414,392.24  (includes $60,000 down)
```

Options:

| Flag | Short | Default | Description |
|------|-------|---------|-------------|
| `--income` | `-i` | required | Gross monthly income |
| `--rate` | `-r` | required | Expected annual rate as a percent |
| `--years` | `-y` | `30` | Loan term in years |
| `--down` | `-d` | `0` | Down payment in dollars |
| `--dti` | | `0.28` | Front-end debt-to-income limit |
| `--canadian` | | off | Use Canadian semi-annual compounding (Bank Act) |

## Running tests

```bash
pytest
```

## Project structure

```
mortgage_calc/
├── mortgage_calc/
│   ├── loan.py          # Loan dataclass
│   ├── calculator.py    # Payment formula, amortization schedule
│   ├── analysis.py      # Extra payment, refinance, affordability logic
│   ├── charts.py        # Matplotlib amortization chart
│   └── cli.py           # Typer CLI (payment, extra, refinance, afford)
├── tests/
│   ├── test_loan.py
│   ├── test_calculator.py
│   └── test_analysis.py
└── pyproject.toml
```
