
# ==========================================
# INDUSTRIAL GUARD AI
# Data Preprocessing and Validation
# ==========================================

import math
import pandas as pd


FEATURE_COLUMNS = [
    "Type",
    "Air temperature [K]",
    "Process temperature [K]",
    "Rotational speed [rpm]",
    "Torque [Nm]",
    "Tool wear [min]"
]


NUMERIC_COLUMNS = [
    "Air temperature [K]",
    "Process temperature [K]",
    "Rotational speed [rpm]",
    "Torque [Nm]",
    "Tool wear [min]"
]


# ------------------------------------------
# 1. Validate incoming sensor data
# ------------------------------------------

def validate_input(sensor_data):

    if not isinstance(sensor_data, dict):
        raise ValueError("Input must be a dictionary.")

    missing_columns = [
        col for col in FEATURE_COLUMNS
        if col not in sensor_data
    ]

    if missing_columns:
        raise ValueError(
            f"Missing sensor values: {missing_columns}"
        )

    cleaned_data = {}

    # Validate machine type
    machine_type = str(
        sensor_data["Type"]
    ).strip().upper()

    if machine_type not in ["L", "M", "H"]:
        raise ValueError(
            "Machine type must be L, M or H."
        )

    cleaned_data["Type"] = machine_type

    # Validate numerical sensor readings
    for column in NUMERIC_COLUMNS:

        try:
            value = float(sensor_data[column])

        except (ValueError, TypeError):
            raise ValueError(
                f"{column} must be a valid number."
            )

        if not math.isfinite(value):
            raise ValueError(
                f"{column} must be finite."
            )

        cleaned_data[column] = value

    # Basic physical validity checks
    if cleaned_data["Air temperature [K]"] <= 0:
        raise ValueError(
            "Air temperature must be positive."
        )

    if cleaned_data["Process temperature [K]"] <= 0:
        raise ValueError(
            "Process temperature must be positive."
        )

    if cleaned_data["Rotational speed [rpm]"] <= 0:
        raise ValueError(
            "Rotational speed must be positive."
        )

    if cleaned_data["Torque [Nm]"] < 0:
        raise ValueError(
            "Torque cannot be negative."
        )

    if cleaned_data["Tool wear [min]"] < 0:
        raise ValueError(
            "Tool wear cannot be negative."
        )

    return cleaned_data


# ------------------------------------------
# 2. Convert data into DataFrame
# ------------------------------------------

def prepare_sensor_data(sensor_data):

    cleaned_data = validate_input(sensor_data)

    dataframe = pd.DataFrame(
        [cleaned_data],
        columns=FEATURE_COLUMNS
    )

    return dataframe


# ------------------------------------------
# 3. Validate dataset columns
# ------------------------------------------

def validate_dataset_columns(dataframe):

    if dataframe.empty:
        raise ValueError("Dataset is empty.")

    missing_columns = [
        col for col in FEATURE_COLUMNS
        if col not in dataframe.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Dataset is missing columns: {missing_columns}"
        )

    return True


# ------------------------------------------
# 4. Clean dataset
# ------------------------------------------

def clean_dataset(dataframe):

    validate_dataset_columns(dataframe)

    dataframe = dataframe.copy()

    dataframe = dataframe.drop_duplicates()

    for column in NUMERIC_COLUMNS:

        dataframe[column] = pd.to_numeric(
            dataframe[column],
            errors="coerce"
        )

    dataframe["Type"] = (
        dataframe["Type"]
        .astype("string")
        .str.strip()
        .str.upper()
    )

    dataframe = dataframe.dropna(
        subset=FEATURE_COLUMNS
    )

    dataframe = dataframe[
        dataframe["Type"].isin(["L", "M", "H"])
    ]

    dataframe = dataframe[
        dataframe[NUMERIC_COLUMNS].gt(0).all(axis=1)
        & (dataframe["Torque [Nm]"] >= 0)
        & (dataframe["Tool wear [min]"] >= 0)
    ]

    if dataframe.empty:
        raise ValueError(
            "No valid records remain after cleaning."
        )

    return dataframe


# ------------------------------------------
# 5. Standalone testing
# ------------------------------------------

if __name__ == "__main__":

    sample_data = {

        "Type": "M",

        "Air temperature [K]": 300,

        "Process temperature [K]": 310,

        "Rotational speed [rpm]": 1500,

        "Torque [Nm]": 40,

        "Tool wear [min]": 120

    }

    try:

        result = prepare_sensor_data(sample_data)

        print("\nDATA VALIDATION SUCCESSFUL")

        print("\nCleaned Sensor Data:")

        print(result.to_string(index=False))

        print("\nAll sensor inputs are valid.")

    except ValueError as error:

        print("\nVALIDATION ERROR:", error)
