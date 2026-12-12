
# ==========================================
# INDUSTRIAL GUARD AI
# Intelligent Maintenance Recommendation Agent
# ==========================================

from datetime import datetime


class MaintenanceAgent:

    def __init__(self):
        self.agent_name = "Industrial Guard AI"
        self.version = "1.0"

    # --------------------------------------
    # 1. Analyse machine sensor readings
    # --------------------------------------

    def analyse_sensors(self, sensor_data):

        alerts = []

        air_temp = float(
            sensor_data["Air temperature [K]"]
        )

        process_temp = float(
            sensor_data["Process temperature [K]"]
        )

        rpm = float(
            sensor_data["Rotational speed [rpm]"]
        )

        torque = float(
            sensor_data["Torque [Nm]"]
        )

        tool_wear = float(
            sensor_data["Tool wear [min]"]
        )

        # Illustrative screening rules only.
        # Replace thresholds with validated machine limits.

        if process_temp - air_temp > 12:
            alerts.append({
                "sensor": "Temperature",
                "severity": "Medium",
                "message": "Large temperature difference detected."
            })

        if rpm < 1200 or rpm > 2500:
            alerts.append({
                "sensor": "Rotational Speed",
                "severity": "Medium",
                "message": "Speed is outside the configured screening range."
            })

        if torque > 55:
            alerts.append({
                "sensor": "Torque",
                "severity": "Medium",
                "message": "Elevated torque reading detected."
            })

        if tool_wear > 180:
            alerts.append({
                "sensor": "Tool Wear",
                "severity": "Medium",
                "message": "Elevated tool wear reading detected."
            })

        return alerts

    # --------------------------------------
    # 2. Determine machine risk level
    # --------------------------------------

    def calculate_risk(self, failure_probability):

        probability = float(failure_probability)

        if not 0 <= probability <= 1:
            raise ValueError(
                "Failure probability must be between 0 and 1."
            )

        if probability >= 0.60:
            return "HIGH"

        elif probability >= 0.25:
            return "MEDIUM"

        return "LOW"

    # --------------------------------------
    # 3. Generate maintenance recommendation
    # --------------------------------------

    def generate_recommendation(self, risk_level, alerts):

        if risk_level == "HIGH":

            recommendation = (
                "Prioritise a qualified maintenance inspection. "
                "Verify sensor readings and review machine condition."
            )

        elif risk_level == "MEDIUM" or alerts:

            recommendation = (
                "Schedule a maintenance inspection. "
                "Review unusual sensor readings and operating conditions."
            )

        else:

            recommendation = (
                "No elevated risk identified by the current model. "
                "Continue routine monitoring and scheduled maintenance."
            )

        return recommendation

    # --------------------------------------
    # 4. Generate complete machine report
    # --------------------------------------

    def generate_report(
        self,
        machine_id,
        sensor_data,
        failure_probability,
        prediction
    ):

        alerts = self.analyse_sensors(sensor_data)

        risk_level = self.calculate_risk(
            failure_probability
        )

        recommendation = self.generate_recommendation(
            risk_level,
            alerts
        )

        report = {

            "agent": self.agent_name,

            "version": self.version,

            "machine_id": machine_id,

            "timestamp": datetime.now().isoformat(),

            "failure_prediction": int(prediction),

            "failure_score_percent": round(
                float(failure_probability) * 100, 2
            ),

            "risk_level": risk_level,

            "sensor_alerts": alerts,

            "alert_count": len(alerts),

            "maintenance_recommendation": recommendation,

            "human_review_required": True,

            "disclaimer": (
                "This is a decision-support prediction, "
                "not a confirmed mechanical diagnosis."
            )

        }

        return report


# ==========================================
# 5. Standalone testing
# ==========================================

if __name__ == "__main__":

    agent = MaintenanceAgent()

    sample_sensor_data = {

        "Air temperature [K]": 300,

        "Process temperature [K]": 310,

        "Rotational speed [rpm]": 1500,

        "Torque [Nm]": 40,

        "Tool wear [min]": 120

    }

    result = agent.generate_report(

        machine_id="M001",

        sensor_data=sample_sensor_data,

        failure_probability=0.35,

        prediction=0

    )

    import json

    print(
        json.dumps(result, indent=4)
    )
