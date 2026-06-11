import pandas as pd
import numpy as np
from evidently.report import Report
from evidently.metric_preset import DataDriftPreset
from evidently.metrics import DatasetDriftMetric
import json
import os
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, '..', 'data')
REPORTS_DIR = os.path.join(BASE_DIR, '..', 'reports')

os.makedirs(REPORTS_DIR, exist_ok=True)


def load_reference_data() -> pd.DataFrame:
    X_train = pd.read_csv(
        os.path.join(DATA_DIR, 'processed', 'X_train.csv')
    )
    return X_train


def generate_drift_report(current_data: pd.DataFrame) -> dict:
    reference_data = load_reference_data()

    common_cols = [
        col for col in current_data.columns
        if col in reference_data.columns
    ]

    reference = reference_data[common_cols]
    current = current_data[common_cols]

    report = Report(metrics=[
        DataDriftPreset(),
        DatasetDriftMetric()
    ])

    report.run(
        reference_data=reference,
        current_data=current
    )

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    report_path = os.path.join(
        REPORTS_DIR,
        f"drift_report_{timestamp}.html"
    )
    report.save_html(report_path)
    print(f"Drift report saved: {report_path}")

    report_dict = report.as_dict()
    dataset_drift = report_dict['metrics'][1]['result']
    drift_detected = dataset_drift.get('dataset_drift', False)
    drift_share = dataset_drift.get(
        'share_of_drifted_columns', 0
    )

    return {
        'drift_detected': drift_detected,
        'drift_share': round(drift_share * 100, 2),
        'report_path': report_path,
        'timestamp': timestamp,
        'message': (
            'WARNING: Data drift detected — consider retraining'
            if drift_detected else
            'No significant drift detected — model is stable'
        )
    }


def simulate_drift_check():
    print("Running drift detection simulation...")

    X_test = pd.read_csv(
        os.path.join(DATA_DIR, 'processed', 'X_test.csv')
    )

    current_data = X_test.copy()
    current_data['Time_period'] = np.random.choice(
        [0, 1, 2, 3],
        size=len(current_data),
        p=[0.4, 0.3, 0.2, 0.1]
    )

    result = generate_drift_report(current_data)

    print(f"\nDrift Detection Results:")
    print(f"Drift detected: {result['drift_detected']}")
    print(f"Columns drifted: {result['drift_share']}%")
    print(f"Message: {result['message']}")
    print(f"Full report: {result['report_path']}")

    return result


if __name__ == "__main__":
    simulate_drift_check()