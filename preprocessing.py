# ============================================================
# INDUSTRIAL GUARD AI
# DATA PREPROCESSING MODULE
# ============================================================

import pandas as pd
import numpy as np

# ------------------------------------------------------------
# 1. DATASET CONFIGURATION
# ------------------------------------------------------------

FEATURE_COLUMNS = [
    "metric1",
    "metric2",
    "metric3",
    "metric4",
    "metric5",
    "metric6",
    "metric7",
    "metric8",
    "metric9"
]

TARGET_COLUMN = "failure"


# ------------------------------------------------------------
# 2. VALIDATE DATASET
# ------------------------------------------------------------

def validate_dataset_columns(data):

    required_columns = FEATURE_COLUMNS + [TARGET_COLUMN]

    missing_columns = [
        col for col in required_columns
        if col not in data.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing dataset columns: {missing_columns}"
        )

    return True


# ------------------------------------------------------------
# 3. CLEAN DATASET
# ------------------------------------------------------------

def clean_dataset(data):

    data = data.copy()

    validate_dataset_columns(data)

    # Convert sensor metrics into numeric values
    for col in FEATURE_COLUMNS:
        data[col] = pd.to_numeric(
            data[col],
            errors="coerce"
        )

    data[TARGET_COLUMN] = pd.to_numeric(
        data[TARGET_COLUMN],
        errors="coerce"
    )

    # Remove invalid and missing values
    data = data.replace(
        [np.inf, -np.inf],
        np.nan
    )

    data = data.dropna(
        subset=FEATURE_COLUMNS + [TARGET_COLUMN]
    )

    # Failure must be binary: 0 or 1
    data = data[
        data[TARGET_COLUMN].isin([0, 1])
    ]

    # Remove duplicate records
    data = data.drop_duplicates()

    data[TARGET_COLUMN] = data[TARGET_COLUMN].astype(int)

    return data.reset_index(drop=True)


# ------------------------------------------------------------
# 4. PREPARE SENSOR INPUT FOR PREDICTION
# ------------------------------------------------------------

def prepare_sensor_data(sensor_data):

    if not isinstance(sensor_data, dict):
        raise ValueError("Sensor input must be a JSON object.")

    missing = [
        col for col in FEATURE_COLUMNS
        if col not in sensor_data
    ]

    if missing:
        raise ValueError(
            f"Missing sensor values: {missing}"
        )

    values = {}

    for col in FEATURE_COLUMNS:

        try:
            value = float(sensor_data[col])
        except (TypeError, ValueError):
            raise ValueError(
                f"{col} must be a valid number."
            )

        if not np.isfinite(value):
            raise ValueError(
                f"{col} must be finite."
            )

        values[col] = value

    return pd.DataFrame(
        [values],
        columns=FEATURE_COLUMNS
    )