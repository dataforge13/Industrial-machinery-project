
# ============================================================
# INDUSTRIAL GUARD AI
# FLASK BACKEND + DATABASE + PDF REPORTS + CSV ANALYTICS
# ============================================================

from pathlib import Path
import json
import math
from io import BytesIO
from datetime import datetime

import pandas as pd

from flask import (
    Flask, render_template, request,
    jsonify, send_file
)

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
)

from agent import MaintenanceAgent
from preprocessing import FEATURE_COLUMNS

from database.db import (
    initialize_database,
    save_prediction,
    get_prediction_history,
    get_total_predictions
)


# ============================================================
# 1. APPLICATION CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parent

app = Flask(
    __name__,
    template_folder="frontend/templates",
    static_folder="frontend/static"
)

ai_agent = MaintenanceAgent()

initialize_database()


# ============================================================
# 2. DATASET LOCATION
# ============================================================

CSV_CANDIDATES = [
    BASE_DIR / "dataset" / "predictive_maintenance_dataset.csv",
    BASE_DIR.parent / "dataset" / "predictive_maintenance_dataset.csv"
]

CSV_PATH = next(
    (path for path in CSV_CANDIDATES if path.exists()),
    None
)


# ============================================================
# 3. HOME PAGE
# ============================================================

@app.route("/")
def home():

    return render_template("index.html")


# ============================================================
# 4. BACKEND HEALTH CHECK
# ============================================================

@app.route("/api/health", methods=["GET"])
def health():

    return jsonify({
        "status": "success",
        "message": "Industrial Guard AI backend is running",
        "ai_agent": "connected",
        "database": "connected"
    })


# ============================================================
# 5. MACHINE FAILURE PREDICTION
# ============================================================

@app.route("/api/predict", methods=["POST"])
def predict():

    try:

        sensor_data = request.get_json(silent=True)

        if not isinstance(sensor_data, dict):
            return jsonify({
                "status": "error",
                "message": "Please provide sensor data as JSON."
            }), 400

        machine_id = str(
            sensor_data.pop("machine_id", "MACHINE-001")
        ).strip()

        if not machine_id:
            return jsonify({
                "status": "error",
                "message": "Machine ID cannot be empty."
            }), 400

        result = ai_agent.predict(sensor_data)

        save_prediction(machine_id, result)

        return jsonify({
            "status": "success",
            "machine_id": machine_id,
            "sensor_data": sensor_data,
            "data": result
        })

    except ValueError as error:

        return jsonify({
            "status": "error",
            "message": str(error)
        }), 400

    except Exception:

        app.logger.exception("Prediction failed")

        return jsonify({
            "status": "error",
            "message": "Prediction failed. Check backend terminal."
        }), 500


# ============================================================
# 6. PREDICTION HISTORY
# ============================================================

@app.route("/api/history", methods=["GET"])
def history():

    try:

        records = get_prediction_history()

        return jsonify({
            "status": "success",
            "total_records": len(records),
            "history": records
        })

    except Exception:

        app.logger.exception("History retrieval failed")

        return jsonify({
            "status": "error",
            "message": "Unable to retrieve prediction history."
        }), 500


# ============================================================
# 7. DASHBOARD STATISTICS
# ============================================================

@app.route("/api/dashboard-stats", methods=["GET"])
def dashboard_stats():

    try:

        records = get_prediction_history()
        total = get_total_predictions()

        high_risk = sum(
            1 for record in records
            if record["prediction"] == 1
        )

        lower_risk = max(0, total - high_risk)

        return jsonify({
            "status": "success",
            "total_predictions": total,
            "high_risk": high_risk,
            "lower_predicted_risk": lower_risk
        })

    except Exception:

        app.logger.exception("Dashboard statistics failed")

        return jsonify({
            "status": "error",
            "message": "Unable to retrieve dashboard statistics."
        }), 500


# ============================================================
# 8. MODEL PERFORMANCE
# ============================================================

@app.route("/api/metrics", methods=["GET"])
def metrics():

    metrics_path = (
        BASE_DIR / "models" / "evaluation_metrics.json"
    )

    try:

        with open(metrics_path, "r", encoding="utf-8") as file:
            data = json.load(file)

        return jsonify({
            "status": "success",
            "metrics": data
        })

    except FileNotFoundError:

        return jsonify({
            "status": "error",
            "message": "Model evaluation metrics not found."
        }), 404

    except Exception:

        app.logger.exception("Model metrics retrieval failed")

        return jsonify({
            "status": "error",
            "message": "Unable to load model metrics."
        }), 500


# ============================================================
# 9. CSV DATASET ANALYTICS
# ============================================================

@app.route("/api/csv-analysis", methods=["GET"])
def csv_analysis():

    try:

        if CSV_PATH is None:

            return jsonify({
                "success": False,
                "error": "CSV file not found. Check the dataset folder."
            }), 404

        # Read original dataset
        df = pd.read_csv(CSV_PATH)

        # Validate required columns
        required = ["date", "device", "failure"]

        missing_columns = [
            column for column in required
            if column not in df.columns
        ]

        if missing_columns:

            return jsonify({
                "success": False,
                "error": (
                    "Missing required CSV columns: "
                    + ", ".join(missing_columns)
                )
            }), 400

        # Clean failure column
        df["failure"] = pd.to_numeric(
            df["failure"],
            errors="coerce"
        )

        df = df.dropna(
            subset=["failure", "device"]
        )

        df = df[
            df["failure"].isin([0, 1])
        ].copy()

        # Dataset statistics
        total_records = int(len(df))

        normal_count = int(
            (df["failure"] == 0).sum()
        )

        failure_count = int(
            (df["failure"] == 1).sum()
        )

        total_machines = int(
            df["device"].nunique()
        )

        # Top 10 machines by failure count
        machine_failures = (
            df[df["failure"] == 1]
            .groupby("device")
            .size()
            .sort_values(ascending=False)
            .head(10)
        )

        # Monthly failure trend
        df["date"] = pd.to_datetime(
            df["date"],
            errors="coerce"
        )

        monthly = (
            df.dropna(subset=["date"])
            .assign(
                month=lambda x:
                x["date"].dt.to_period("M").astype(str)
            )
            .groupby("month")["failure"]
            .sum()
            .sort_index()
        )

        # Return analytics data to frontend
        return jsonify({

            "success": True,

            "statistics": {
                "total_records": total_records,
                "normal_records": normal_count,
                "failure_records": failure_count,
                "total_machines": total_machines
            },

            "pie": {
                "labels": ["Normal", "Failure"],
                "values": [
                    normal_count,
                    failure_count
                ]
            },

            "bar": {
                "labels": machine_failures.index.tolist(),
                "values": machine_failures.astype(int).tolist()
            },

            "trend": {
                "labels": monthly.index.tolist(),
                "values": monthly.astype(int).tolist()
            }

        })

    except Exception:

        app.logger.exception("CSV analytics error")

        return jsonify({
            "success": False,
            "error": "Unable to analyze CSV dataset. Check backend terminal."
        }), 500


# ============================================================
# 10. GENERATE PDF MAINTENANCE REPORT
# ============================================================

@app.route("/api/report", methods=["POST"])
def generate_report():

    try:

        report_data = request.get_json(silent=True)

        if not isinstance(report_data, dict):

            return jsonify({
                "status": "error",
                "message": "Invalid report information."
            }), 400

        machine_id = str(
            report_data.get("machine_id", "MACHINE-001")
        ).strip()

        sensor_data = report_data.get("sensor_data")
        prediction = report_data.get("prediction")

        if not machine_id:

            return jsonify({
                "status": "error",
                "message": "Machine ID is required."
            }), 400

        if (
            not isinstance(sensor_data, dict)
            or not isinstance(prediction, dict)
        ):

            return jsonify({
                "status": "error",
                "message": "Sensor readings or prediction information is missing."
            }), 400

        if not all(
            key in sensor_data
            for key in FEATURE_COLUMNS
        ):

            return jsonify({
                "status": "error",
                "message": "All nine sensor readings are required."
            }), 400

        # Validate sensor readings
        for key in FEATURE_COLUMNS:

            try:

                value = float(sensor_data[key])

                if not math.isfinite(value):
                    raise ValueError()

                sensor_data[key] = value

            except (TypeError, ValueError):

                return jsonify({
                    "status": "error",
                    "message": f"Invalid sensor reading: {key}"
                }), 400

        # Validate prediction information
        probability = float(
            prediction["failure_probability"]
        )

        threshold = float(
            prediction["threshold"]
        )

        risk_level = str(
            prediction["risk_level"]
        )

        recommendation = str(
            prediction["recommendation"]
        )

        if not 0 <= probability <= 100:
            raise ValueError("Invalid failure probability.")

        if not 0 <= threshold <= 1:
            raise ValueError("Invalid decision threshold.")

        if (
            len(machine_id) > 100
            or len(recommendation) > 1000
        ):

            raise ValueError("Report information is too long.")

        # Create PDF in memory
        buffer = BytesIO()

        document = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=45,
            leftMargin=45,
            topMargin=45,
            bottomMargin=45
        )

        styles = getSampleStyleSheet()

        title_style = ParagraphStyle(
            "ReportTitle",
            parent=styles["Title"],
            fontSize=23,
            textColor=colors.HexColor("#087f70"),
            alignment=TA_CENTER,
            spaceAfter=10
        )

        subtitle_style = ParagraphStyle(
            "ReportSubtitle",
            parent=styles["Normal"],
            fontSize=10,
            alignment=TA_CENTER,
            textColor=colors.grey
        )

        section_style = ParagraphStyle(
            "SectionHeading",
            parent=styles["Heading2"],
            textColor=colors.HexColor("#087f70"),
            spaceBefore=18,
            spaceAfter=10
        )

        story = []

        story.append(
            Paragraph(
                "INDUSTRIAL GUARD AI",
                title_style
            )
        )

        story.append(
            Paragraph(
                "PREDICTIVE MAINTENANCE REPORT",
                subtitle_style
            )
        )

        story.append(Spacer(1, 25))

        # Machine information
        story.append(
            Paragraph(
                "Machine Information",
                section_style
            )
        )

        machine_table = [
            ["Machine ID", machine_id],
            [
                "Report Date",
                datetime.now().strftime("%d-%m-%Y")
            ],
            [
                "Report Time",
                datetime.now().strftime("%H:%M:%S")
            ],
            ["System", "Industrial Guard AI"]
        ]

        table = Table(
            machine_table,
            colWidths=[150, 330]
        )

        table.setStyle(TableStyle([
            (
                "BACKGROUND",
                (0, 0), (0, -1),
                colors.HexColor("#e5f3f0")
            ),
            (
                "TEXTCOLOR",
                (0, 0), (0, -1),
                colors.HexColor("#087f70")
            ),
            (
                "GRID",
                (0, 0), (-1, -1),
                0.5, colors.lightgrey
            ),
            (
                "PADDING",
                (0, 0), (-1, -1),
                10
            )
        ]))

        story.append(table)

        # Sensor readings
        story.append(
            Paragraph(
                "Machine Sensor Readings",
                section_style
            )
        )

        sensor_table = [
            ["Sensor Metric", "Recorded Value"]
        ]

        for metric in FEATURE_COLUMNS:

            sensor_table.append([
                metric.upper(),
                str(sensor_data[metric])
            ])

        table = Table(
            sensor_table,
            colWidths=[240, 240]
        )

        table.setStyle(TableStyle([
            (
                "BACKGROUND",
                (0, 0), (-1, 0),
                colors.HexColor("#087f70")
            ),
            (
                "TEXTCOLOR",
                (0, 0), (-1, 0),
                colors.white
            ),
            (
                "GRID",
                (0, 0), (-1, -1),
                0.5, colors.lightgrey
            ),
            (
                "PADDING",
                (0, 0), (-1, -1),
                9
            )
        ]))

        story.append(table)

        # AI prediction results
        story.append(
            Paragraph(
                "AI Prediction Results",
                section_style
            )
        )

        prediction_table = [
            ["Parameter", "Result"],
            ["Failure Probability", f"{probability}%"],
            ["Risk Classification", risk_level],
            ["Decision Threshold", str(threshold)]
        ]

        table = Table(
            prediction_table,
            colWidths=[240, 240]
        )

        table.setStyle(TableStyle([
            (
                "BACKGROUND",
                (0, 0), (-1, 0),
                colors.HexColor("#087f70")
            ),
            (
                "TEXTCOLOR",
                (0, 0), (-1, 0),
                colors.white
            ),
            (
                "GRID",
                (0, 0), (-1, -1),
                0.5, colors.lightgrey
            ),
            (
                "PADDING",
                (0, 0), (-1, -1),
                10
            )
        ]))

        story.append(table)

        # Maintenance recommendation
        story.append(
            Paragraph(
                "Maintenance Recommendation",
                section_style
            )
        )

        safe_recommendation = (
            recommendation.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
        )

        story.append(
            Paragraph(
                safe_recommendation,
                styles["BodyText"]
            )
        )

        story.append(Spacer(1, 25))

        disclaimer = (
            "DISCLAIMER: This report contains experimental AI predictions. "
            "It is not a guarantee of machine safety and must not replace "
            "inspection by qualified maintenance personnel."
        )

        story.append(
            Paragraph(
                disclaimer,
                styles["Italic"]
            )
        )

        # Build PDF
        document.build(story)

        buffer.seek(0)

        filename = (
            "Industrial_Guard_Report_"
            f"{machine_id.replace(' ', '_')}.pdf"
        )

        return send_file(
            buffer,
            mimetype="application/pdf",
            as_attachment=True,
            download_name=filename
        )

    except (ValueError, KeyError) as error:

        return jsonify({
            "status": "error",
            "message": str(error)
        }), 400

    except Exception:

        app.logger.exception(
            "PDF report generation failed"
        )

        return jsonify({
            "status": "error",
            "message": "Unable to generate PDF report."
        }), 500


# ============================================================
# 11. RUN SERVER
# ============================================================

if __name__ == "__main__":

    print("\n====================================")
    print("       INDUSTRIAL GUARD AI")
    print("       FLASK SERVER STARTING")
    print("====================================")

    print("AI Agent: Connected")
    print("Database: Connected")
    print("PDF Reports: Enabled")

    if CSV_PATH:
        print(f"Dataset: Found at {CSV_PATH}")
    else:
        print("Dataset: NOT FOUND")

    print("Server: http://127.0.0.1:5000")

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )
