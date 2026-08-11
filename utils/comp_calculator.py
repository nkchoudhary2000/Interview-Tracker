def calculate_compensation(base_salary, annual_bonus_pct=0.0, equity_total_val=0.0, equity_vesting_years=4.0, sign_on_bonus=0.0):
    """
    Calculates total compensation metrics:
    - annual_bonus: Base * (bonus_pct / 100)
    - annual_equity: equity_total_val / vesting_years
    - first_year_tc: Base + Annual Bonus + Annual Equity + Sign On Bonus
    - recurring_annual_tc: Base + Annual Bonus + Annual Equity
    """
    base = float(base_salary or 0)
    bonus_pct = float(annual_bonus_pct or 0)
    equity_val = float(equity_total_val or 0)
    vest_years = float(equity_vesting_years or 4) if float(equity_vesting_years or 4) > 0 else 4.0
    sign_on = float(sign_on_bonus or 0)

    annual_bonus = base * (bonus_pct / 100.0)
    annual_equity = equity_val / vest_years
    first_year_tc = base + annual_bonus + annual_equity + sign_on
    recurring_annual_tc = base + annual_bonus + annual_equity

    return {
        'base_salary': round(base, 2),
        'annual_bonus_pct': round(bonus_pct, 2),
        'annual_bonus_amount': round(annual_bonus, 2),
        'equity_total_val': round(equity_val, 2),
        'equity_vesting_years': round(vest_years, 2),
        'annual_equity_amount': round(annual_equity, 2),
        'sign_on_bonus': round(sign_on, 2),
        'first_year_tc': round(first_year_tc, 2),
        'recurring_annual_tc': round(recurring_annual_tc, 2)
    }
