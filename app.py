# ==========================================
# INDUSTRIAL GUARD AI
# Flask Backend API
# ==========================================

from flask import Flask, render_template, jsonify, request
from flask_cors import CORS
from pathlib import Path
import sys
import joblib

# ==========================================
# 1. PROJECT PATHS AND IMPORTS
# ==========================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from preprocessing import prepare_sensor_data
from agent import MaintenanceAgent

from database.db import (
    initialize_database,
    save_prediction,
    get_dashboard_stats
)

BASE_DIR = PROJECT_ROOT

# ==========================================
# 2. FLASK CONFIGURATION
# ==========================================

app = Flask(
    __name__,
    template_folder=str(BASE_DIR / "frontend" / "templates"),
    static_folder=str(BASE_DIR / "frontend" / "static"),
    static_url_path="/static"
)

CORS(app)

MODEL_PATH = BASE_DIR / "models" / "failure_model.joblib"

agent = MaintenanceAgent()
model = None

# Initialize database
initialize_database()

# ==========================================
# 3. LOAD TRAINED ML MODEL
# ==========================================

def load_model():

    global model

    if model is None:

        if not MODEL_PATH.exists():
            raise FileNotFoundError(
                "Model not found. Train your ML model first."
            )

        saved_model = joblib.load(MODEL_PATH)
        model = saved_model["pipeline"]

    return model


# ==========================================
# 4. HOME PAGE
# ==========================================

@app.route("/")
def home():

    return render_template(
        "index.html",
        project="Industrial Guard AI",
        description="Predictive Maintenance System",
        status="Backend Running",
        version="1.0"
    )


# ==========================================
# 5. PROJECT INFORMATION
# ==========================================

@app.route("/api/info")
def project_info():

    return jsonify({
        "project": "Industrial Guard AI",
        "description": "Predictive Maintenance System",
        "status": "Backend Running",
        "version": "1.0"
    })


# ==========================================
# 6. HEALTH CHECK
# ==========================================

@app.route("/health")
def health():

    return jsonify({
        "backend_status": "Online",
        "model_status": (
            "Available" if MODEL_PATH.exists()
            else "Waiting for training"
        ),
        "agent_status": "Active"
    })


# ==========================================
# 7. MACHINE FEATURES
# ==========================================

@app.route("/api/features")
def features():

    return jsonify({
        "required_features": [
            "Type",
            "Air temperature [K]",
            "Process temperature [K]",
            "Rotational speed [rpm]",
            "Torque [Nm]",
            "Tool wear [min]"
        ]
    })


# ==========================================
# 8. MACHINE PREDICTION API
# ==========================================

@app.route("/api/predict", methods=["POST"])
def predict():

    try:

        data = request.get_json(silent=True)

        if not isinstance(data, dict):
            return jsonify({
                "success": False,
                "error": "Valid JSON input required."
            }), 400

        machine_id = str(
            data.get("machine_id", "")
        ).strip()

        machine_type = str(
            data.get("Type", "")
        ).strip()

        if not machine_id:
            return jsonify({
                "success": False,
                "error": "Machine ID is required."
            }), 400

        # Prepare sensor data
        sensor_data = prepare_sensor_data(data)

        # Load trained model
        trained_model = load_model()

        # Predict machine failure
        prediction = int(
            trained_model.predict(sensor_data)[0]
        )

        # Calculate failure probability
        probabilities = trained_model.predict_proba(
            sensor_data
        )[0]

        classes = list(trained_model.classes_)

        failure_probability = (
            float(probabilities[classes.index(1)])
            if 1 in classes else 0.0
        )

        # Calculate risk level
        risk_level = (
            "High" if failure_probability >= 0.70
            else "Medium" if failure_probability >= 0.30
            else "Low"
        )

        status = (
            "Failure Risk" if prediction == 1
            else "Normal Prediction"
        )

        # Generate maintenance report
        report = agent.generate_report(
            machine_id=machine_id,
            sensor_data=data,
            failure_probability=failure_probability,
            prediction=prediction
        )

        # Extract recommendation safely
        if isinstance(report, dict):
            recommendation = str(
                report.get(
                    "recommendation",
                    report.get("maintenance_action", str(report))
                )
            )
        else:
            recommendation = str(report)

        # SAVE RESULT IN DATABASE
        save_prediction(
            machine_id=machine_id,
            machine_type=machine_type,
            probability=failure_probability,
            risk_level=risk_level,
            status=status,
            recommendation=recommendation
        )

        # Send result to frontend
        return jsonify({

            "success": True,

            "machine_id": machine_id,

            "prediction": prediction,

            "failure_probability": round(
                failure_probability * 100, 2
            ),

            "risk_level": risk_level,

            "status": status,

            "recommendation": recommendation,

            "report": report

        }), 200

    except FileNotFoundError as error:

        return jsonify({
            "success": False,
            "error": str(error)
        }), 503

    except ValueError as error:

        return jsonify({
            "success": False,
            "error": str(error)
        }), 400

    except Exception as error:

        app.logger.exception("Prediction failed")

        return jsonify({
            "success": False,
            "error": str(error)
        }), 500


# ==========================================
# 9. DASHBOARD STATISTICS
# ==========================================

@app.route("/api/dashboard-stats")
def dashboard_stats():

    try:
        return jsonify({
            "success": True,
            "stats": get_dashboard_stats()
        })

    except Exception as error:

        app.logger.exception("Dashboard statistics failed")

        return jsonify({
            "success": False,
            "error": str(error)
        }), 500


# ==========================================
# 10. START SERVER
# ==========================================

if __name__ == "__main__":

    print("\nINDUSTRIAL GUARD AI")
    print("Registered Flask Routes:")
    print(app.url_map)

    app.run(
        host="127.0.0.1",
        port=8000,
        debug=True
    )  