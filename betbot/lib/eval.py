# Accomplishes: compute Brier score for a class (e.g., Draw).
import numpy as np, pandas as pd

def brier_score(probs: np.ndarray, outcomes: np.ndarray) -> float:
    # outcomes: 1 if event happened (e.g., draw), else 0
    return float(np.mean((probs - outcomes)**2))

def reliability_bins(probs: np.ndarray, outcomes: np.ndarray, bins=10):
    df = pd.DataFrame({"p": probs, "y": outcomes})
    df["bin"] = pd.cut(df["p"], bins=bins, labels=False)
    grp = df.groupby("bin").agg(p_avg=("p","mean"), y_rate=("y","mean"), n=("y","size")).reset_index(drop=True)
    return grp
