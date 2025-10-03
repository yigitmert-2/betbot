# lib/model_poisson.py
from __future__ import annotations

from dataclasses import dataclass
import math
import numpy as np
import pandas as pd


@dataclass
class PoissonParams:
    team_attack: dict
    team_defence: dict
    mu_home: float
    mu_away: float
    home_adv: float


def _norm_name(s: str) -> str:
    text = (s or "").lower().strip()
    text = text.replace("&", "and")
    for suffix in (" fc", " afc", " f.c.", " football club"):
        if text.endswith(suffix):
            text = text[: -len(suffix)]
    for prefix in ("afc ", "fc "):
        if text.startswith(prefix):
            text = text[len(prefix):]
    for ch in (".", "-", "'"):
        text = text.replace(ch, " ")
    text = " ".join(text.split())
    return text


def prepare_history(df_matches: pd.DataFrame, recent_days: int = 365) -> pd.DataFrame:
    """Clean raw match payload into rolling history with normalized team names."""
    if df_matches.empty:
        return pd.DataFrame(columns=["date", "home", "away", "goals_h", "goals_a", "home_n", "away_n"])

    # try to locate relevant columns with light fallback heuristics
    dtcol = next((c for c in df_matches.columns if c.lower().endswith("date")), "utcDate")
    hname = next((c for c in df_matches.columns if "homeTeam.name" in c or c.endswith("hometeam.name")), "homeTeam.name")
    aname = next((c for c in df_matches.columns if "awayTeam.name" in c or c.endswith("awayteam.name")), "awayTeam.name")
    ghcol = next((c for c in df_matches.columns if "score.fullTime.home" in c), "score.fullTime.home")
    gacol = next((c for c in df_matches.columns if "score.fullTime.away" in c), "score.fullTime.away")

    df = df_matches[[dtcol, hname, aname, ghcol, gacol]].copy()
    df.columns = ["date", "home", "away", "goals_h", "goals_a"]

    df["date"] = pd.to_datetime(df["date"], errors="coerce", utc=True)
    df = df.dropna(subset=["date", "home", "away"])
    df = df[pd.notna(df["goals_h"]) & pd.notna(df["goals_a"])]

    cutoff = pd.Timestamp.utcnow() - pd.Timedelta(days=recent_days)
    df = df[df["date"] >= cutoff]

    df["home_n"] = df["home"].map(_norm_name)
    df["away_n"] = df["away"].map(_norm_name)
    return df


def fit_team_strength(df_hist: pd.DataFrame, reg: float = 0.20) -> PoissonParams:
    """Estimate team attack/defence multipliers plus league averages."""
    if df_hist.empty:
        return PoissonParams({}, {}, 1.3, 1.1, 1.10)

    mu_home = df_hist["goals_h"].mean()
    mu_away = df_hist["goals_a"].mean()

    home_for = df_hist.groupby("home_n")["goals_h"].mean()
    home_against = df_hist.groupby("home_n")["goals_a"].mean()
    away_for = df_hist.groupby("away_n")["goals_a"].mean()
    away_against = df_hist.groupby("away_n")["goals_h"].mean()

    teams = set(home_for.index) | set(away_for.index) | set(home_against.index) | set(away_against.index)
    team_attack: dict[str, float] = {}
    team_defence: dict[str, float] = {}

    for team in teams:
        att_h = home_for.get(team, mu_home)
        att_a = away_for.get(team, mu_away)
        att_raw = 0.6 * (att_h / mu_home) + 0.4 * (att_a / mu_away)

        def_h = home_against.get(team, mu_away)
        def_a = away_against.get(team, mu_home)
        def_raw = 0.6 * (def_h / mu_away) + 0.4 * (def_a / mu_home)

        team_attack[team] = (1 - reg) * att_raw + reg * 1.0
        team_defence[team] = (1 - reg) * def_raw + reg * 1.0

    home_adv = max(1.05, min(1.20, mu_home / max(mu_away, 1e-6)))
    return PoissonParams(team_attack, team_defence, float(mu_home), float(mu_away), float(home_adv))


def poisson_probs(lambda_home: float, lambda_away: float, max_goals: int = 10) -> dict:
    """Compute match result probabilities (H/D/A) using independent Poisson goals."""
    k = np.arange(0, max_goals + 1)
    factorial = np.vectorize(math.factorial)
    pmf_h = np.exp(-lambda_home) * (lambda_home ** k) / factorial(k)
    pmf_a = np.exp(-lambda_away) * (lambda_away ** k) / factorial(k)

    P = np.outer(pmf_h, pmf_a)
    P = dixon_coles_adjust(P)
    p_home = np.tril(P, -1).sum()
    p_draw = np.trace(P)
    p_away = np.triu(P, +1).sum()

    total = p_home + p_draw + p_away
    if total <= 0:
        return {"H": 0.0, "D": 0.0, "A": 0.0}

    return {"H": float(p_home / total), "D": float(p_draw / total), "A": float(p_away / total)}


def expected_lambdas(params: PoissonParams, home_team: str, away_team: str) -> tuple[float, float]:
    """Transform team strengths into goal expectations for a fixture."""
    h, a = _norm_name(home_team), _norm_name(away_team)
    att_h = params.team_attack.get(h, 1.0)
    def_h = params.team_defence.get(h, 1.0)
    att_a = params.team_attack.get(a, 1.0)
    def_a = params.team_defence.get(a, 1.0)

    lambda_home = params.mu_home * att_h * def_a * params.home_adv
    lambda_away = params.mu_away * att_a * def_h

    return float(max(0.05, min(4.5, lambda_home))), float(max(0.05, min(4.5, lambda_away)))

# Accomplishes: apply Dixon-Coles adjustment factor to joint score matrix.
def dixon_coles_adjust(P, rho=0.05):
    # P is (max_goals+1, max_goals+1) joint matrix
    P = P.copy()
    # tweak cells near zero
    P[0,0] *= (1 + rho)
    P[1,0] *= (1 - rho)
    P[0,1] *= (1 - rho)
    P[1,1] *= (1 + rho/2)
    P /= P.sum()  # renormalize
    return P
