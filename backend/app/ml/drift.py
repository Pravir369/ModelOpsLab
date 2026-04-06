import numpy as np


def compute_psi(reference: np.ndarray, current: np.ndarray, bins: int = 10) -> float:
    """Population Stability Index between reference and current distributions."""
    eps = 1e-6

    breakpoints = np.linspace(
        min(reference.min(), current.min()),
        max(reference.max(), current.max()),
        bins + 1,
    )

    ref_counts = np.histogram(reference, bins=breakpoints)[0].astype(float)
    cur_counts = np.histogram(current, bins=breakpoints)[0].astype(float)

    ref_pct = ref_counts / ref_counts.sum() + eps
    cur_pct = cur_counts / cur_counts.sum() + eps

    psi = float(np.sum((cur_pct - ref_pct) * np.log(cur_pct / ref_pct)))
    return round(psi, 6)


def compute_drift_report(
    reference_stats: dict,
    current_data: list[dict],
    feature_columns: list[str],
) -> list[dict]:
    """Compare reference column_stats with recent prediction inputs.

    Only numeric features are evaluated (PSI requires continuous distributions).
    ``reference_stats`` is the ``column_stats`` JSONB stored on the DatasetVersion.
    ``current_data`` is a list of dicts where each dict has the raw feature column names.
    """
    import pandas as pd

    current_df = pd.DataFrame(current_data)
    numeric_features = ["tenure", "MonthlyCharges", "TotalCharges", "SeniorCitizen"]

    report: list[dict] = []
    for feat in feature_columns:
        if feat not in numeric_features:
            continue
        if feat not in current_df.columns:
            continue

        ref_info = reference_stats.get(feat, {})
        ref_mean = ref_info.get("mean")
        ref_std = ref_info.get("std")

        if ref_mean is None or ref_std is None:
            continue

        current_vals = pd.to_numeric(current_df[feat], errors="coerce").dropna().values
        if len(current_vals) < 2:
            continue

        # Build a synthetic reference sample from stored statistics so we can
        # compute PSI even when we only have summary stats for the training set.
        rng = np.random.default_rng(42)
        ref_sample = rng.normal(loc=ref_mean, scale=max(ref_std, 1e-6), size=max(len(current_vals), 200))

        psi_value = compute_psi(ref_sample, current_vals)

        report.append({
            "feature_name": feat,
            "psi_value": round(psi_value, 6),
            "drift_detected": psi_value > 0.2,
            "reference_mean": round(float(ref_mean), 4),
            "current_mean": round(float(current_vals.mean()), 4),
            "reference_std": round(float(ref_std), 4),
            "current_std": round(float(current_vals.std()), 4),
        })

    return report
