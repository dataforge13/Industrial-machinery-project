# ============================================================
# INDUSTRIAL GUARD AI
# RANDOM FOREST vs BALANCED RANDOM FOREST
# ============================================================

from pathlib import Path
import json
import shutil
import joblib

import numpy as np
import pandas as pd

from sklearn.ensemble import RandomForestClassifier
from imblearn.ensemble import BalancedRandomForestClassifier

from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.model_selection import GroupShuffleSplit, train_test_split

from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    fbeta_score,
    confusion_matrix,
    average_precision_score,
    precision_recall_curve
)

from preprocessing import (
    FEATURE_COLUMNS,
    TARGET_COLUMN,
    clean_dataset
)


# ============================================================
# 1. PROJECT PATHS
# ============================================================

BASE_DIR = Path(__file__).resolve().parent

DATASET_PATH = BASE_DIR / "dataset" / "predictive_maintenance_dataset.csv"
MODEL_DIR = BASE_DIR / "models"

MODEL_PATH = MODEL_DIR / "failure_model.joblib"
METRICS_PATH = MODEL_DIR / "evaluation_metrics.json"

BACKUP_PATH = MODEL_DIR / "failure_model_backup.joblib"


# ============================================================
# 2. CREATE MODELS
# ============================================================

def create_random_forest():

    return Pipeline([

        ("imputer", SimpleImputer(strategy="median")),

        ("classifier", RandomForestClassifier(
            n_estimators=400,
            min_samples_leaf=1,
            class_weight="balanced",
            random_state=42,
            n_jobs=-1
        ))

    ])


def create_balanced_random_forest():

    return Pipeline([

        ("imputer", SimpleImputer(strategy="median")),

        ("classifier", BalancedRandomForestClassifier(
            n_estimators=400,
            sampling_strategy="all",
            replacement=True,
            random_state=42,
            n_jobs=-1
        ))

    ])


# ============================================================
# 3. GROUP-AWARE DATA SPLIT
# ============================================================

def get_group_split(X, y, groups, test_size=0.20):

    splitter = GroupShuffleSplit(
        n_splits=200,
        test_size=test_size,
        random_state=42
    )

    for train_idx, test_idx in splitter.split(X, y, groups):

        if (
            y.iloc[train_idx].nunique() == 2
            and y.iloc[test_idx].nunique() == 2
        ):

            return train_idx, test_idx

    raise ValueError(
        "Could not create a machine-based split containing both classes."
    )


# ============================================================
# 4. SELECT DECISION THRESHOLD
# ============================================================

def find_best_threshold(y_true, probabilities):

    precision, recall, thresholds = precision_recall_curve(
        y_true,
        probabilities
    )

    if len(thresholds) == 0:

        raise ValueError("Unable to calculate classification thresholds.")

    f2_scores = (
        5 * precision[:-1] * recall[:-1]
        /
        (4 * precision[:-1] + recall[:-1] + 1e-12)
    )

    best_index = int(np.argmax(f2_scores))

    return float(thresholds[best_index])


# ============================================================
# 5. EVALUATION FUNCTION
# ============================================================

def evaluate_model(model, X, y, threshold):

    probabilities = model.predict_proba(X)[:, 1]

    predictions = (
        probabilities >= threshold
    ).astype(int)

    matrix = confusion_matrix(
        y,
        predictions,
        labels=[0, 1]
    )

    return {

        "accuracy": float(accuracy_score(y, predictions)),

        "precision": float(
            precision_score(y, predictions, zero_division=0)
        ),

        "recall": float(
            recall_score(y, predictions, zero_division=0)
        ),

        "f1_score": float(
            f1_score(y, predictions, zero_division=0)
        ),

        "f2_score": float(
            fbeta_score(y, predictions, beta=2, zero_division=0)
        ),

        "pr_auc": float(
            average_precision_score(
                y,
                probabilities
            )
        ),

        "confusion_matrix": matrix.tolist(),

        "threshold": float(threshold)

    }


# ============================================================
# 6. MAIN TRAINING FUNCTION
# ============================================================

def train_model():

    print("\n========================================")
    print("       INDUSTRIAL GUARD AI")
    print("       MODEL COMPARISON")
    print("========================================")

    MODEL_DIR.mkdir(parents=True, exist_ok=True)

    # --------------------------------------------------------
    # LOAD DATASET
    # --------------------------------------------------------

    print("\nLoading dataset...")

    if not DATASET_PATH.exists():

        raise FileNotFoundError(
            f"Dataset not found: {DATASET_PATH}"
        )

    data = pd.read_csv(DATASET_PATH)

    data = clean_dataset(data)

    X = data[FEATURE_COLUMNS]
    y = data[TARGET_COLUMN]

    print("Total records:", len(data))
    print("Total machines:", data["device"].nunique())
    print("Normal records:", int((y == 0).sum()))
    print("Failure records:", int((y == 1).sum()))

    # --------------------------------------------------------
    # OUTER TRAIN-TEST SPLIT
    # --------------------------------------------------------

    print("\nCreating machine-based train-test split...")

    if "device" in data.columns:

        groups = data["device"]

        train_idx, test_idx = get_group_split(
            X,
            y,
            groups,
            test_size=0.20
        )

        X_train = X.iloc[train_idx]
        X_test = X.iloc[test_idx]

        y_train = y.iloc[train_idx]
        y_test = y.iloc[test_idx]

        train_groups = groups.iloc[train_idx]

    else:

        X_train, X_test, y_train, y_test = train_test_split(
            X,
            y,
            test_size=0.20,
            random_state=42,
            stratify=y
        )

        train_groups = None

    print("Training records:", len(X_train))
    print("Testing records:", len(X_test))
    print("Training failures:", int(y_train.sum()))
    print("Testing failures:", int(y_test.sum()))

    # --------------------------------------------------------
    # INNER TRAIN-VALIDATION SPLIT
    # --------------------------------------------------------

    print("\nCreating validation dataset...")

    if train_groups is not None:

        fit_idx, val_idx = get_group_split(
            X_train,
            y_train,
            train_groups,
            test_size=0.20
        )

        X_fit = X_train.iloc[fit_idx]
        X_val = X_train.iloc[val_idx]

        y_fit = y_train.iloc[fit_idx]
        y_val = y_train.iloc[val_idx]

    else:

        X_fit, X_val, y_fit, y_val = train_test_split(
            X_train,
            y_train,
            test_size=0.20,
            random_state=42,
            stratify=y_train
        )

    print("Validation records:", len(X_val))
    print("Validation failures:", int(y_val.sum()))

    # --------------------------------------------------------
    # TRAIN AND COMPARE MODELS
    # --------------------------------------------------------

    models = {

        "Random Forest": create_random_forest(),

        "Balanced Random Forest": create_balanced_random_forest()

    }

    comparison = {}

    best_name = None
    best_validation_f2 = -1
    best_threshold = None

    for name, model in models.items():

        print("\n----------------------------------------")
        print("Training:", name)
        print("----------------------------------------")

        model.fit(X_fit, y_fit)

        probabilities = model.predict_proba(X_val)[:, 1]

        threshold = find_best_threshold(
            y_val,
            probabilities
        )

        predictions = (
            probabilities >= threshold
        ).astype(int)

        validation_f2 = fbeta_score(
            y_val,
            predictions,
            beta=2,
            zero_division=0
        )

        validation_precision = precision_score(
            y_val,
            predictions,
            zero_division=0
        )

        validation_recall = recall_score(
            y_val,
            predictions,
            zero_division=0
        )

        comparison[name] = {

            "validation_f2": float(validation_f2),

            "validation_precision": float(validation_precision),

            "validation_recall": float(validation_recall),

            "threshold": float(threshold)

        }

        print("Threshold:", round(threshold, 6))
        print("Validation precision:", round(validation_precision, 4))
        print("Validation recall:", round(validation_recall, 4))
        print("Validation F2:", round(validation_f2, 4))

        if validation_f2 > best_validation_f2:

            best_validation_f2 = validation_f2
            best_name = name
            best_threshold = threshold

    # --------------------------------------------------------
    # SELECT BEST MODEL
    # --------------------------------------------------------

    print("\n========================================")
    print("           MODEL SELECTED")
    print("========================================")

    print("Selected model:", best_name)
    print("Validation F2:", round(best_validation_f2, 4))

    # --------------------------------------------------------
    # RETRAIN SELECTED MODEL ON FULL TRAINING DATA
    # --------------------------------------------------------

    print("\nRetraining selected model...")

    if best_name == "Random Forest":

        final_model = create_random_forest()

    else:

        final_model = create_balanced_random_forest()

    final_model.fit(X_train, y_train)

    # --------------------------------------------------------
    # FINAL TEST EVALUATION
    # --------------------------------------------------------

    print("\nEvaluating selected model on untouched test data...")

    metrics = evaluate_model(
        final_model,
        X_test,
        y_test,
        best_threshold
    )

    print("\n========================================")
    print("          FINAL PERFORMANCE")
    print("========================================")

    for key, value in metrics.items():

        if key != "confusion_matrix":

            print(f"{key}: {value}")

    print("\nConfusion Matrix:")

    print(np.array(metrics["confusion_matrix"]))

    # --------------------------------------------------------
    # FEATURE IMPORTANCE
    # --------------------------------------------------------

    classifier = final_model.named_steps["classifier"]

    feature_importance = dict(
        zip(
            FEATURE_COLUMNS,
            classifier.feature_importances_.tolist()
        )
    )

    feature_importance = dict(
        sorted(
            feature_importance.items(),
            key=lambda item: item[1],
            reverse=True
        )
    )

    print("\nFeature Importance:")

    for feature, importance in feature_importance.items():

        print(f"{feature}: {importance:.4f}")

    # --------------------------------------------------------
    # BACKUP PREVIOUS MODEL
    # --------------------------------------------------------

    if MODEL_PATH.exists():

        print("\nBacking up previous model...")

        shutil.copy2(
            MODEL_PATH,
            BACKUP_PATH
        )

        print("Backup saved:", BACKUP_PATH)

    # --------------------------------------------------------
    # SAVE FINAL MODEL
    # --------------------------------------------------------

    model_artifact = {

        "pipeline": final_model,

        "features": FEATURE_COLUMNS,

        "target": TARGET_COLUMN,

        "threshold": best_threshold,

        "feature_importance": feature_importance,

        "model_name": best_name

    }

    joblib.dump(
        model_artifact,
        MODEL_PATH
    )

    # --------------------------------------------------------
    # SAVE EVALUATION METRICS
    # --------------------------------------------------------

    final_results = {

        "selected_model": best_name,

        "model_comparison": comparison,

        "accuracy": metrics["accuracy"],

        "precision": metrics["precision"],

        "recall": metrics["recall"],

        "f1_score": metrics["f1_score"],

        "f2_score": metrics["f2_score"],

        "pr_auc": metrics["pr_auc"],

        "confusion_matrix": metrics["confusion_matrix"],

        "training_records": int(len(X_train)),

        "testing_records": int(len(X_test)),

        "training_failures": int(y_train.sum()),

        "testing_failures": int(y_test.sum()),

        "threshold": float(best_threshold),

        "feature_importance": feature_importance

    }

    with open(
        METRICS_PATH,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            final_results,
            file,
            indent=4
        )

    # --------------------------------------------------------
    # COMPLETION
    # --------------------------------------------------------

    print("\n========================================")
    print("          TRAINING COMPLETED")
    print("========================================")

    print("Selected model:", best_name)

    print("Model saved:", MODEL_PATH)

    print("Metrics saved:", METRICS_PATH)

    if BACKUP_PATH.exists():

        print("Previous model backup:", BACKUP_PATH)


# ============================================================
# 7. RUN TRAINING
# ============================================================

if __name__ == "__main__":

    train_model()