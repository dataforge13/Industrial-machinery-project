document.getElementById("predictBtn").addEventListener("click", async () => {
  const result = document.getElementById("result");
  result.textContent = "Analyzing machine...";

  const body = {
    machine_id: document.getElementById("machineId").value,
    Type: document.getElementById("machineType").value,
    "Air temperature [K]": Number(document.getElementById("air").value),
    "Process temperature [K]": Number(document.getElementById("process").value),
    "Rotational speed [rpm]": Number(document.getElementById("speed").value),
    "Torque [Nm]": Number(document.getElementById("torque").value),
    "Tool wear [min]": Number(document.getElementById("wear").value)
  };

  try {
    const response = await fetch("http://127.0.0.1:5000/api/predict", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body)
    });

    const data = await response.json();

    if (!response.ok) throw new Error(data.error || "Prediction failed");

    result.textContent = JSON.stringify(data, null, 2);
  } catch (error) {
    result.textContent = "Error: " + error.message;
  }
});

async function checkMachine() {

    const response = await fetch("/api/status");

    const data = await response.json();

    console.log(data);
}
document.addEventListener("DOMContentLoaded", function () {

    fetch("/api/info")
        .then(response => response.json())
        .then(data => {
            console.log("Backend Connected Successfully!");
            console.log(data);
        })
        .catch(error => {
            console.error("Backend Connection Failed:", error);
        });

});

let charts = {};

async function loadDashboard() {
    try {
        const response = await fetch(
            "http://127.0.0.1:5000/api/dashboard-stats"
        );

        if (!response.ok) {
            throw new Error("Unable to load database statistics");
        }

        const data = await response.json();

        document.getElementById("totalPredictions").textContent =
            data.total_predictions;

        document.getElementById("highRisk").textContent =
            data.risk_distribution.High || 0;

        function drawChart(id, type, labels, values, title) {
            if (charts[id]) {
                charts[id].destroy();
            }

            charts[id] = new Chart(
                document.getElementById(id),
                {
                    type: type,
                    data: {
                        labels: labels,
                        datasets: [{
                            label: title,
                            data: values,
                            backgroundColor: [
                                "#45d6c5",
                                "#f5c451",
                                "#ff626f",
                                "#658cff",
                                "#ad8cff"
                            ],
                            borderWidth: 1
                        }]
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: true,
                        plugins: {
                            legend: {
                                labels: {
                                    color: "#ffffff"
                                }
                            }
                        },
                        scales: type === "bar" || type === "line"
                            ? {
                                x: {
                                    ticks: { color: "#ffffff" }
                                },
                                y: {
                                    beginAtZero: true,
                                    ticks: { color: "#ffffff" }
                                }
                            }
                            : {}
                    }
                }
            );
        }

        const risk = data.risk_distribution;
        drawChart(
            "riskChart",
            "pie",
            ["Low", "Medium", "High"],
            [risk.Low || 0, risk.Medium || 0, risk.High || 0],
            "Risk distribution"
        );

        const status = data.status_distribution;
        drawChart(
            "statusChart",
            "doughnut",
            Object.keys(status),
            Object.values(status),
            "Prediction status"
        );

        drawChart(
            "machineChart",
            "bar",
            data.machine_comparison.map(x => x.machine_id),
            data.machine_comparison.map(x => x.total),
            "Predictions per machine"
        );

        drawChart(
            "trendChart",
            "line",
            data.prediction_trend.map(x => x.day),
            data.prediction_trend.map(x => x.total),
            "Predictions per day"
        );

    } catch (error) {
        console.error(error);
        alert("Dashboard error: " + error.message);
    }
}

document.addEventListener("DOMContentLoaded", loadDashboard);
