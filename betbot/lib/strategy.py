def bet_math(p: float, odds: float, kelly_fraction: float = 0.25) -> dict:
    """
    Accomplishes: compute EV and suggested stake (fraction of bankroll).
    - p: model probability of winning (e.g., 0.27)
    - odds: decimal odds (e.g., 4.4)
    - kelly_fraction: use a fraction of Kelly (e.g., 0.25 = quarter Kelly)
    Returns: dict with ev_per_unit, kelly_full, kelly_suggested, b (odds-1)
    """
    b = odds - 1.0
    q = 1.0 - p
    # Expected value per 1 unit staked:
    ev_per_unit = p * b - q          # = p*(odds-1) - (1-p)
    # Kelly fraction (full Kelly):
    kelly_full = max((b * p - q) / b, 0.0) if b > 0 else 0.0
    return {
        "ev_per_unit": ev_per_unit,          # >0 means +EV
        "kelly_full": kelly_full,            # stake as % of bankroll if you were fearless
        "kelly_suggested": kelly_fraction * kelly_full,
        "b": b,
    }
def decide_stake(p: float, odds: float,
                 min_kelly: float = 0.005,    # don't bother if <0.5% of bankroll
                 max_kelly: float = 0.02,     # cap at 2% bankroll per bet
                 kelly_fraction: float = 0.75 # quarter Kelly
                 ) -> tuple[bool, float, dict]:
    """
    Accomplishes: decide to bet or skip, and how much to stake (as bankroll fraction).
    Returns: (should_bet, stake_frac, details)
    """
    info = bet_math(p, odds, kelly_fraction)
    stake = min(max(info["kelly_suggested"], 0.0), max_kelly)
    should = (info["ev_per_unit"] > 0) and (stake >= min_kelly)
    return should, stake, info
