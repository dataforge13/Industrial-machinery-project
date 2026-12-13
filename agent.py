# ============================================================
# INDUSTRIAL GUARD AI
# AI MAINTENANCE AGENT
# ============================================================

from pathlib import Path
import joblib

from preprocessing import prepare_sensor_data


# ============================================================
# 1. PROJECT PATHS
# ============================================================

BASE_DIR = Path(__file__).resolve().parent

MODEL_PATH = BASE_DIR / "models" / "failure_model.joblib"


# ============================================================
# 2. MAINTENANCE AGENT
# ============================================================

class MaintenanceAgent:

    def __init__(self):

        if not MODEL_PATH.exists():
            raise FileNotFoundError(
                "Trained model not found. Run python train_model.py first."
            )

        # Load trained model
        self.artifact = joblib.load(MODEL_PATH)

        self.model = self.artifact["pipeline"]

        self.threshold = self.artifact["threshold"]

        self.features = self.artifact["features"]

        print("Industrial Guard AI Agent initialized!")
        print("Failure threshold:", self.threshold)

    # ========================================================
    # 3. PREDICT MACHINE FAILURE
    # ========================================================

    def predict(self, sensor_data):

        # Validate sensor input
        input_data = prepare_sensor_data(sensor_data)

        # Generate failure probability
        probability = float(
            self.model.predict_proba(input_data)[0][1]
        )

        # Classify machine condition
        if probability >= self.threshold:

            status = "HIGH RISK"

            recommendation = (
                "Potential failure detected. "
                "Arrange an inspection by a qualified maintenance technician."
            )

        else:

            status = "LOWER PREDICTED RISK"

            recommendation = (
                "No failure alert at the current threshold. "
                "Continue routine monitoring and scheduled maintenance."
            )

        # Return prediction
        return {

            "failure_probability": round(probability * 100, 2),

            "risk_level": status,

            "prediction": int(
                probability >= self.threshold
            ),

            "threshold": round(self.threshold, 6),

            "recommendation": recommendation,

            "message": (
                "This is an experimental prediction, "
                "not a guarantee of machine safety."
            )

        }

    # ========================================================
    # 4. ANALYZE ALIAS
    # ========================================================

    def analyze(self, sensor_data):

        return self.predict(sensor_data)


# ============================================================
# 5. TEST AGENT
# ============================================================

if __name__ == "__main__":

    agent = MaintenanceAgent()

    sample_sensor_data = {

        "metric1": 215630672,
        "metric2": 55,
        "metric3": 0,
        "metric4": 52,
        "metric5": 6,
        "metric6": 407438,
        "metric7": 0,
        "metric8": 0,
        "metric9": 7

    }

    result = agent.predict(sample_sensor_data)

    print("\nAI MAINTENANCE REPORT")
    print("======================")

    for key, value in result.items():

        print(f"{key}: {value}")