
# ==========================================
# INDUSTRIAL GUARD AI
# ML TRAINING PIPELINE
# ==========================================

from pathlib import Path
import json
import joblib

from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
    classification_report
)

from preprocessing import (
    FEATURE_COLUMNS,
    NUMERIC_COLUMNS
)


BASE_DIR = Path(__file__).resolve().parent.parent

MODEL_DIR = BASE_DIR / "models"

MODEL_PATH = MODEL_DIR / "failure_model.joblib"

METRICS_PATH = MODEL_DIR / "evaluation_metrics.json"


def build_training_pipeline():

    numeric_pipeline = Pipeline([
        ("imputer", SimpleImputer(strategy="median"))
    ])

    categorical_pipeline = Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("encoder", OneHotEncoder(handle_unknown="ignore"))
    ])

    preprocessor = ColumnTransformer([
        ("numeric", numeric_pipeline, NUMERIC_COLUMNS),
        ("categorical", categorical_pipeline, ["Type"])
    ])

    classifier = RandomForestClassifier(
        n_estimators=300,
        class_weight="balanced",
        random_state=42,
        min_samples_leaf=2,
        n_jobs=-1
    )

    return Pipeline([
        ("preprocessor", preprocessor),
        ("classifier", classifier)
    ])


def train(file_path, target_column):

    import pandas as pd

    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(
            f"Dataset not found: {file_path}"
        )

    df = pd.read_csv(file_path)

    required = FEATURE_COLUMNS + [target_column]

    missing = [c for c in required if c not in df.columns]

    if missing:
        raise ValueError(f"Missing columns: {missing}")

    df = df[required].copy()

    for col in NUMERIC_COLUMNS:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df[target_column] = pd.to_numeric(
        df[target_column], errors="coerce"
    )

    df["Type"] = df["Type"].astype("string").str.strip().str.upper()

    df = df.dropna(subset=required)

    df = df[
        df["Type"].isin(["L", "M", "H"])
        & df[target_column].isin([0, 1])
        & (df[NUMERIC_COLUMNS] > 0).all(axis=1)
    ]

    if df.empty or df[target_column].nunique() != 2:
        raise ValueError(
            "Need valid records from both target classes."
        )

    X = df[FEATURE_COLUMNS]
    y = df[target_column].astype(int)

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.2,
        random_state=42,
        stratify=y
    )

    model = build_training_pipeline()

    model.fit(X_train, y_train)

    predictions = model.predict(X_test)

    metrics = {
        "accuracy": float(accuracy_score(y_test, predictions)),
        "precision": float(
            precision_score(y_test, predictions, zero_division=0)
        ),
        "recall": float(
            recall_score(y_test, predictions, zero_division=0)
        ),
        "f1_score": float(
            f1_score(y_test, predictions, zero_division=0)
        ),
        "confusion_matrix": confusion_matrix(
            y_test, predictions, labels=[0, 1]
        ).tolist(),
        "classification_report": classification_report(
            y_test,
            predictions,
            labels=[0, 1],
            target_names=["No Failure", "Failure"],
            output_dict=True,
            zero_division=0
        )
    }

    MODEL_DIR.mkdir(parents=True, exist_ok=True)

    joblib.dump({
        "pipeline": model,
        "features": FEATURE_COLUMNS,
        "target": target_column
    }, MODEL_PATH)

    with open(METRICS_PATH, "w") as file:
        json.dump(metrics, file, indent=4)

    print("MODEL TRAINING SUCCESSFUL")
    print(json.dumps(metrics, indent=4))

    return metrics


if __name__ == "__main__":

    print("Training pipeline is ready.")
    print("Waiting for the dataset and confirmed target column.")
    print("No model has been trained yet.")
