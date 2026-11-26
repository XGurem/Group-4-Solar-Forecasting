"""
Standalone CLI training & evaluation script for SolarCast AI.
Run: python train_model.py
"""

import argparse
from modules.forecaster import JAMAICA_SITES, train_and_evaluate_forest


def main() -> None:
    parser = argparse.ArgumentParser(description="Train and evaluate SolarCast AI Random Forest model.")
    parser.add_argument("--site", default="Kingston (18.02° N, 76.74° W)", choices=list(JAMAICA_SITES.keys()))
    parser.add_argument("--watts", type=float, default=50_000.0, help="Total PV array wattage in W.")
    parser.add_argument("--pr", type=float, default=0.80, help="System performance ratio (0.0 - 1.0).")
    parser.add_argument("--trees", type=int, default=150, help="Number of trees in Random Forest.")
    args = parser.parse_args()

    # Call underlying function directly when running outside Streamlit runtime
    fn = getattr(train_and_evaluate_forest, "__wrapped__", train_and_evaluate_forest)
    _, test_df, metrics, importances = fn(
        site_name=args.site,
        panel_watts=args.watts,
        performance_ratio=args.pr,
        n_estimators=args.trees,
    )

    print(f"=== SolarCast AI Evaluation ({args.site}) ===")
    print(f"Train days: {metrics['train_days']} | Unseen Test days: {metrics['test_days']}")
    print(f"Baseline Hourly MAE : {metrics['baseline_hourly_mae']:.3f} kW")
    print(f"RF Model Hourly MAE : {metrics['rf_hourly_mae']:.3f} kW")
    print(f"Baseline Daily MAE  : {metrics['baseline_daily_mae_kwh']:.2f} kWh/day")
    print(f"RF Model Daily MAE  : {metrics['rf_daily_mae_kwh']:.2f} kWh/day")
    print("\nTop 5 Most Important Features:")
    for feat, score in importances.head(5).items():
        print(f"  - {feat:<16}: {score:.4f}")


if __name__ == "__main__":
    main()
