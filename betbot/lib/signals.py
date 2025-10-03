from __future__ import annotations

import pandas as pd

from lib.model_poisson import (
    prepare_history,
    fit_team_strength,
    expected_lambdas,
    poisson_probs,
    _norm_name as normalize_team,
)
from lib.strategy import decide_stake


def best_price(df: pd.DataFrame, event_id: str, sel: str):
    mask = (df["event_id"] == event_id) & (df["market"] == "h2h") & (df["name"] == sel)
    sub = df.loc[mask]
    if sub.empty:
        return None
    row = sub.sort_values("price", ascending=False).iloc[0]
    return float(row["price"]), row["bookmaker"]


def _match_label(home: str, away: str) -> str:
    home_norm = normalize_team(home).title()
    away_norm = normalize_team(away).title()
    return f"{home_norm} vs {away_norm}"


def model_signal(
    df_odds: pd.DataFrame,
    df_matches_raw: pd.DataFrame,
    edge_threshold: float = 0.03,
    kelly_fraction: float = 0.25,
    min_kelly: float = 0.005,
    max_kelly: float = 0.02,
) -> pd.DataFrame:
    """Create signals enriched with staking guidance from the Poisson model."""
    hist = prepare_history(df_matches_raw, recent_days=365)
    params = fit_team_strength(hist, reg=0.20)

    events = df_odds[["event_id", "home", "away"]].drop_duplicates().dropna()
    events["home_n"] = events["home"].map(normalize_team)
    events["away_n"] = events["away"].map(normalize_team)

    rows = []
    for _, ev in events.iterrows():
        source_id, home, away = ev["event_id"], ev["home"], ev["away"]
        if not isinstance(home, str) or not isinstance(away, str):
            continue

        lam_h, lam_a = expected_lambdas(params, home, away)
        probs = poisson_probs(lam_h, lam_a)  # dict H/D/A

        mapping = {"Home": "H", "Draw": "D", "Away": "A"}
        for sel, key in mapping.items():
            bp = best_price(df_odds, source_id, sel)
            if not bp:
                continue
            price, bk = bp
            p = probs[key]
            fair = 1.0 / max(p, 1e-9)
            edge = (price - fair) / fair
            if edge < edge_threshold:
                continue

            should_bet, stake_frac, details = decide_stake(
                p,
                price,
                kelly_fraction=kelly_fraction,
                min_kelly=min_kelly,
                max_kelly=max_kelly,
            )
            if not should_bet:
                continue

            rows.append(
                {
                    "event_id": _match_label(home, away),
                    "selection": sel,
                    "model_prob": p,
                    "fair_odds": fair,
                    "best_price": price,
                    "bookmaker": bk,
                    "edge": edge,
                    "stake_fraction": stake_frac,
                    "kelly_full": details["kelly_full"],
                    "ev_per_unit": details["ev_per_unit"],
                    "note": source_id,
                }
            )
    return pd.DataFrame(rows)


def to_signal_rows(df_signals: pd.DataFrame):
    """Convert DataFrame -> dict rows matching ORM Signal fields."""
    out = []
    for _, r in df_signals.iterrows():
        out.append(
            {
                "event_id": r["event_id"],
                "selection": r["selection"],
                "model_prob": float(r.get("model_prob")) if pd.notna(r.get("model_prob")) else None,
                "fair_odds": float(r.get("fair_odds")) if pd.notna(r.get("fair_odds")) else None,
                "best_price": float(r["best_price"]),
                "bookmaker": r.get("bookmaker"),
                "edge": float(r["edge"]),
                "stake_fraction": float(r.get("stake_fraction")) if pd.notna(r.get("stake_fraction")) else None,
                "kelly_full": float(r.get("kelly_full")) if pd.notna(r.get("kelly_full")) else None,
                "ev_per_unit": float(r.get("ev_per_unit")) if pd.notna(r.get("ev_per_unit")) else None,
                "note": r.get("note"),
            }
        )
    return out
