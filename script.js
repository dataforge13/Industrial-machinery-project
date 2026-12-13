
// ============================================================
// INDUSTRIAL GUARD AI
// COMPLETE FRONTEND JAVASCRIPT
// Native Canvas Charts - No External Chart Library
// ============================================================


// ============================================================
// 1. HTML ELEMENTS
// ============================================================

const predictionForm = document.getElementById("predictionForm");
const resultContainer = document.getElementById("result");
const analyzeButton = document.getElementById("analyzeButton");

let latestReport = null;


// ============================================================
// 2. COMMON HELPERS
// ============================================================

function showError(message) {

    resultContainer.innerHTML = `
        <div class="result-data">
            <h3 style="color:#ff6969;">Analysis Failed</h3>
            <p>${message}</p>
        </div>
    `;

}


function getCanvasContext(canvas) {

    if (!canvas) return null;

    canvas.style.width = "100%";
    canvas.style.height = "280px";

    const width = canvas.clientWidth || 400;
    const height = canvas.clientHeight || 280;

    const ratio = window.devicePixelRatio || 1;

    canvas.width = width * ratio;
    canvas.height = height * ratio;

    const ctx = canvas.getContext("2d");

    ctx.setTransform(ratio, 0, 0, ratio, 0, 0);

    ctx.clearRect(0, 0, width, height);

    return {
        ctx,
        width,
        height
    };

}


// ============================================================
// 3. DISPLAY AI RESULT
// ============================================================

function displayResult(data) {

    const isHighRisk = Number(data.prediction) === 1;

    const riskClass = isHighRisk ? "high" : "";

    const riskColor = isHighRisk ? "#ff6969" : "#00d4a6";

    resultContainer.innerHTML = `

        <div class="result-data">

            <h3>Machine Analysis Complete</h3>

            <div class="risk-badge ${riskClass}">
                ${data.risk_level}
            </div>

            <p style="color:#91a2b9;font-size:12px;">
                Predicted Failure Probability
            </p>

            <div class="probability" style="color:${riskColor};">
                ${data.failure_probability}%
            </div>

            <div style="
                height:8px;
                background:#26364c;
                border-radius:10px;
                overflow:hidden;
                margin:15px 0;
            ">

                <div style="
                    height:100%;
                    width:${data.failure_probability}%;
                    background:${riskColor};
                    border-radius:10px;
                    transition:width 0.5s;
                "></div>

            </div>

            <p style="font-size:11px;color:#91a2b9;">
                Decision threshold: ${data.threshold}
            </p>

            <div class="recommendation">

                <strong>AI Maintenance Recommendation</strong>

                <p>${data.recommendation}</p>

            </div>

            <button
                type="button"
                id="downloadReportButton"
                style="
                    width:100%;
                    margin-top:20px;
                    padding:14px;
                    background:#00d4a6;
                    color:#081522;
                    border:none;
                    border-radius:8px;
                    font-weight:bold;
                    cursor:pointer;
                "
            >
                ↓ DOWNLOAD PDF REPORT
            </button>

        </div>

    `;

}


// ============================================================
// 4. MACHINE FAILURE PREDICTION
// ============================================================

if (predictionForm) {

    predictionForm.addEventListener("submit", async function(event) {

        event.preventDefault();

        analyzeButton.disabled = true;

        analyzeButton.textContent = "ANALYZING MACHINE...";

        latestReport = null;

        resultContainer.innerHTML = `

            <div class="result-placeholder">

                <div class="result-icon">⚙</div>

                <h3>AI Analysis Running</h3>

                <p>
                    Processing sensor readings through the
                    machine learning model...
                </p>

            </div>

        `;

        try {

            const formData = new FormData(predictionForm);

            const sensorData = {};

            for (const [key, value] of formData.entries()) {

                sensorData[key] = Number(value);

            }

            const response = await fetch("/api/predict", {

                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify(sensorData)

            });

            const result = await response.json();

            if (!response.ok || result.status !== "success") {

                throw new Error(
                    result.message || "Unable to analyze machine."
                );

            }

            latestReport = {

                machine_id: result.machine_id,

                sensor_data: sensorData,

                prediction: result.data

            };

            displayResult(result.data);

            loadPredictionHistory();

            loadDashboardStats();

            loadPredictionChart();

        }

        catch (error) {

            console.error("Prediction Error:", error);

            showError(error.message);

        }

        finally {

            analyzeButton.disabled = false;

            analyzeButton.textContent = "ANALYZE MACHINE →";

        }

    });

}


// ============================================================
// 5. BACKEND CONNECTION
// ============================================================

async function checkBackend() {

    try {

        const response = await fetch("/api/health");

        const result = await response.json();

        console.log("Backend Connection:", result.message);

    }

    catch (error) {

        console.error("Backend connection failed:", error);

    }

}


// ============================================================
// 6. PREDICTION HISTORY
// ============================================================

async function loadPredictionHistory() {

    try {

        const response = await fetch("/api/history");

        const data = await response.json();

        if (!response.ok || data.status !== "success") {

            throw new Error("Unable to load prediction history.");

        }

        let historySection = document.getElementById("historySection");

        if (!historySection) {

            historySection = document.createElement("section");

            historySection.id = "historySection";

            historySection.style.cssText = `
                margin:35px auto;
                max-width:1295px;
                padding:30px;
                background:#111f30;
                border:1px solid #26384b;
                border-radius:18px;
                color:#edf5ff;
                overflow-x:auto;
            `;

            document.querySelector("main.container").appendChild(historySection);

        }

        let rows = "";

        data.history.forEach(record => {

            const riskColor =
                Number(record.prediction) === 1
                    ? "#ff6969"
                    : "#00d4a6";

            rows += `

                <tr>

                    <td>${record.id}</td>

                    <td>${record.machine_id}</td>

                    <td>${record.failure_probability}%</td>

                    <td style="color:${riskColor};">
                        ${record.risk_level}
                    </td>

                    <td>${record.recommendation}</td>

                    <td>${record.created_at}</td>

                </tr>

            `;

        });

        historySection.innerHTML = `

            <h2>Machine Prediction History</h2>

            <p style="color:#91a2b9;margin:10px 0 25px;">
                Previously analyzed machine records
            </p>

            <h3 style="color:#00d4a6;margin-bottom:20px;">
                Total Analyses: ${data.total_records}
            </h3>

            <table style="
                width:100%;
                min-width:850px;
                border-collapse:collapse;
                text-align:left;
            ">

                <thead>

                    <tr style="background:#1c3045;">

                        <th style="padding:15px;">ID</th>

                        <th style="padding:15px;">Machine</th>

                        <th style="padding:15px;">Probability</th>

                        <th style="padding:15px;">Risk Level</th>

                        <th style="padding:15px;">Recommendation</th>

                        <th style="padding:15px;">Date & Time</th>

                    </tr>

                </thead>

                <tbody>

                    ${rows || `
                        <tr>
                            <td colspan="6" style="padding:20px;">
                                No prediction records available.
                            </td>
                        </tr>
                    `}

                </tbody>

            </table>

        `;

    }

    catch (error) {

        console.error("History Error:", error);

    }

}


// ============================================================
// 7. DASHBOARD STATISTICS
// ============================================================

async function loadDashboardStats() {

    try {

        const response = await fetch("/api/dashboard-stats");

        const data = await response.json();

        if (!response.ok || data.status !== "success") {

            throw new Error("Unable to load dashboard statistics.");

        }

        let statsSection = document.getElementById("statsSection");

        if (!statsSection) {

            statsSection = document.createElement("section");

            statsSection.id = "statsSection";

            statsSection.style.cssText = `
                max-width:1295px;
                margin:35px auto;
                padding:25px;
                color:#edf5ff;
            `;

            const historySection =
                document.getElementById("historySection");

            if (historySection) {

                historySection.before(statsSection);

            } else {

                document.querySelector("main.container")
                    .appendChild(statsSection);

            }

        }

        statsSection.innerHTML = `

            <h2 style="margin-bottom:8px;">
                Industrial Monitoring Overview
            </h2>

            <p style="color:#91a2b9;margin-bottom:25px;">
                Live statistics from saved machine predictions
            </p>

            <div style="
                display:grid;
                grid-template-columns:repeat(auto-fit,minmax(220px,1fr));
                gap:20px;
            ">

                <div class="stat-card">

                    <h3>Total Analyses</h3>

                    <div class="stat-number">
                        ${data.total_predictions}
                    </div>

                    <p>Machine predictions saved</p>

                </div>

                <div class="stat-card">

                    <h3>High Risk</h3>

                    <div class="stat-number" style="color:#ff6969;">
                        ${data.high_risk}
                    </div>

                    <p>Predictions above the decision threshold</p>

                </div>

                <div class="stat-card">

                    <h3>Lower Predicted Risk</h3>

                    <div class="stat-number" style="color:#00d4a6;">
                        ${data.lower_predicted_risk}
                    </div>

                    <p>Predictions below the decision threshold</p>

                </div>

            </div>

        `;

    }

    catch (error) {

        console.error("Dashboard Statistics Error:", error);

    }

}


// ============================================================
// 8. PREDICTION DOUGHNUT CHART
// ============================================================

async function loadPredictionChart() {

    try {

        const canvas = document.getElementById("predictionChart");

        const message = document.getElementById("chartMessage");

        if (!canvas) return;

        const response = await fetch("/api/dashboard-stats");

        const data = await response.json();

        if (!response.ok || data.status !== "success") {

            throw new Error("Unable to retrieve chart data.");

        }

        const highRisk = Number(data.high_risk) || 0;

        const lowerRisk = Number(data.lower_predicted_risk) || 0;

        const total = highRisk + lowerRisk;

        const setup = getCanvasContext(canvas);

        if (!setup) return;

        const { ctx, width, height } = setup;

        const centerX = width / 2;

        const centerY = height * 0.43;

        const radius = Math.min(width * 0.25, 105);

        const thickness = 22;

        // Background ring

        ctx.beginPath();

        ctx.arc(
            centerX,
            centerY,
            radius,
            0,
            Math.PI * 2
        );

        ctx.strokeStyle = "#26384b";

        ctx.lineWidth = thickness;

        ctx.stroke();

        // Risk segments

        if (total > 0) {

            const segments = [

                { value: highRisk, color: "#ff6969" },

                { value: lowerRisk, color: "#00d4a6" }

            ];

            let startAngle = -Math.PI / 2;

            segments.forEach(segment => {

                if (segment.value <= 0) return;

                const angle =
                    (segment.value / total) * Math.PI * 2;

                ctx.beginPath();

                ctx.arc(
                    centerX,
                    centerY,
                    radius,
                    startAngle,
                    startAngle + angle
                );

                ctx.strokeStyle = segment.color;

                ctx.lineWidth = thickness;

                ctx.lineCap = "butt";

                ctx.stroke();

                startAngle += angle;

            });

        }

        // Center text

        ctx.textAlign = "center";

        ctx.textBaseline = "middle";

        ctx.fillStyle = "#edf5ff";

        ctx.font = "bold 32px Arial";

        ctx.fillText(total, centerX, centerY - 5);

        ctx.fillStyle = "#91a2b9";

        ctx.font = "12px Arial";

        ctx.fillText(
            "TOTAL ANALYSES",
            centerX,
            centerY + 23
        );

        // Legend

        const legendItems = [

            {
                label: "High Risk",
                value: highRisk,
                color: "#ff6969"
            },

            {
                label: "Lower Risk",
                value: lowerRisk,
                color: "#00d4a6"
            }

        ];

        ctx.font = "12px Arial";

        const legendY = height - 25;

        const widths = legendItems.map(item =>
            ctx.measureText(
                `${item.label}: ${item.value}`
            ).width + 25
        );

        let x = Math.max(
            10,
            (width - widths[0] - widths[1] - 20) / 2
        );

        legendItems.forEach((item, index) => {

            ctx.beginPath();

            ctx.arc(x + 5, legendY, 5, 0, Math.PI * 2);

            ctx.fillStyle = item.color;

            ctx.fill();

            ctx.fillStyle = "#edf5ff";

            ctx.textAlign = "left";

            ctx.fillText(
                `${item.label}: ${item.value}`,
                x + 15,
                legendY
            );

            x += widths[index] + 20;

        });

        if (message) {

            message.textContent =
                `Total machine predictions analyzed: ${data.total_predictions}`;

        }

    }

    catch (error) {

        console.error("Prediction Chart Error:", error);

    }

}


// ============================================================
// 9. CSV ANALYTICS - PIE CHART
// ============================================================

function drawCSVPieChart(labels, values) {

    const canvas = document.getElementById("csvPieChart");

    if (!canvas) return;

    const setup = getCanvasContext(canvas);

    const { ctx, width, height } = setup;

    const total = values.reduce((sum, value) => sum + value, 0);

    const centerX = width / 2;

    const centerY = height * 0.43;

    const radius = Math.min(width * 0.25, 90);

    const colors = ["#20c997", "#ff6384"];

    let startAngle = -Math.PI / 2;

    if (total > 0) {

        values.forEach((value, index) => {

            const angle = (value / total) * Math.PI * 2;

            ctx.beginPath();

            ctx.moveTo(centerX, centerY);

            ctx.arc(
                centerX,
                centerY,
                radius,
                startAngle,
                startAngle + angle
            );

            ctx.closePath();

            ctx.fillStyle = colors[index];

            ctx.fill();

            ctx.strokeStyle = "#111f30";

            ctx.lineWidth = 3;

            ctx.stroke();

            startAngle += angle;

        });

    }

    // Center value

    ctx.fillStyle = "#edf5ff";

    ctx.textAlign = "center";

    ctx.textBaseline = "middle";

    ctx.font = "bold 23px Arial";

    ctx.fillText(total.toLocaleString(), centerX, centerY);

    ctx.font = "11px Arial";

    ctx.fillStyle = "#91a2b9";

    ctx.fillText("TOTAL RECORDS", centerX, centerY + 23);

    // Legend

    labels.forEach((label, index) => {

        const x = width / 2 - 95 + index * 120;

        const y = height - 25;

        ctx.fillStyle = colors[index];

        ctx.fillRect(x, y - 5, 10, 10);

        ctx.fillStyle = "#edf5ff";

        ctx.font = "11px Arial";

        ctx.textAlign = "left";

        ctx.fillText(label, x + 15, y + 3);

    });

}


// ============================================================
// 10. CSV ANALYTICS - BAR CHART
// ============================================================

function drawCSVBarChart(labels, values) {

    const canvas = document.getElementById("csvBarChart");

    if (!canvas) return;

    const setup = getCanvasContext(canvas);

    const { ctx, width, height } = setup;

    const padding = {
        top: 25,
        right: 20,
        bottom: 65,
        left: 45
    };

    const chartWidth = width - padding.left - padding.right;

    const chartHeight = height - padding.top - padding.bottom;

    const maxValue = Math.max(...values, 1);

    const barSpace = chartWidth / Math.max(labels.length, 1);

    const barWidth = Math.max(5, barSpace * 0.55);

    // Grid and Y labels

    ctx.font = "11px Arial";

    ctx.textAlign = "right";

    ctx.fillStyle = "#a9b8ca";

    for (let i = 0; i <= 4; i++) {

        const value = Math.ceil(maxValue * i / 4);

        const y = padding.top + chartHeight -
            (i / 4) * chartHeight;

        ctx.strokeStyle = "#26384b";

        ctx.beginPath();

        ctx.moveTo(padding.left, y);

        ctx.lineTo(width - padding.right, y);

        ctx.stroke();

        ctx.fillText(value, padding.left - 8, y + 4);

    }

    // Bars

    values.forEach((value, index) => {

        const barHeight = (value / maxValue) * chartHeight;

        const x = padding.left +
            index * barSpace +
            (barSpace - barWidth) / 2;

        const y = padding.top + chartHeight - barHeight;

        ctx.fillStyle = "#36b9cc";

        ctx.beginPath();

        ctx.roundRect(
            x,
            y,
            barWidth,
            barHeight,
            4
        );

        ctx.fill();

        // Value above bar

        ctx.fillStyle = "#edf5ff";

        ctx.textAlign = "center";

        ctx.font = "10px Arial";

        ctx.fillText(value, x + barWidth / 2, y - 7);

        // Machine labels

        ctx.save();

        ctx.translate(
            x + barWidth / 2,
            padding.top + chartHeight + 12
        );

        ctx.rotate(-Math.PI / 4);

        ctx.textAlign = "right";

        ctx.fillStyle = "#a9b8ca";

        ctx.font = "10px Arial";

        ctx.fillText(labels[index], 0, 0);

        ctx.restore();

    });

}


// ============================================================
// 11. CSV ANALYTICS - MONTHLY TREND LINE CHART
// ============================================================

function drawCSVTrendChart(labels, values) {

    const canvas = document.getElementById("csvTrendChart");

    if (!canvas) return;

    const setup = getCanvasContext(canvas);

    const { ctx, width, height } = setup;

    const padding = {
        top: 25,
        right: 25,
        bottom: 45,
        left: 45
    };

    const chartWidth = width - padding.left - padding.right;

    const chartHeight = height - padding.top - padding.bottom;

    const maxValue = Math.max(...values, 1);

    // Grid

    ctx.strokeStyle = "#26384b";

    ctx.fillStyle = "#a9b8ca";

    ctx.font = "11px Arial";

    ctx.textAlign = "right";

    for (let i = 0; i <= 4; i++) {

        const y = padding.top + chartHeight -
            (i / 4) * chartHeight;

        const value = Math.round(maxValue * i / 4);

        ctx.beginPath();

        ctx.moveTo(padding.left, y);

        ctx.lineTo(width - padding.right, y);

        ctx.stroke();

        ctx.fillText(value, padding.left - 8, y + 4);

    }

    if (values.length === 0) return;

    const points = values.map((value, index) => {

        const x = labels.length === 1
            ? padding.left + chartWidth / 2
            : padding.left +
                (index / (labels.length - 1)) * chartWidth;

        const y = padding.top + chartHeight -
            (value / maxValue) * chartHeight;

        return { x, y, value };

    });

    // Filled area

    ctx.beginPath();

    ctx.moveTo(points[0].x, padding.top + chartHeight);

    points.forEach(point => {

        ctx.lineTo(point.x, point.y);

    });

    ctx.lineTo(
        points[points.length - 1].x,
        padding.top + chartHeight
    );

    ctx.closePath();

    ctx.fillStyle = "rgba(54,185,204,0.14)";

    ctx.fill();

    // Line

    ctx.beginPath();

    points.forEach((point, index) => {

        if (index === 0) {

            ctx.moveTo(point.x, point.y);

        } else {

            ctx.lineTo(point.x, point.y);

        }

    });

    ctx.strokeStyle = "#36b9cc";

    ctx.lineWidth = 3;

    ctx.stroke();

    // Data points

    points.forEach(point => {

        ctx.beginPath();

        ctx.arc(point.x, point.y, 4, 0, Math.PI * 2);

        ctx.fillStyle = "#36b9cc";

        ctx.fill();

        ctx.strokeStyle = "#edf5ff";

        ctx.lineWidth = 1.5;

        ctx.stroke();

    });

    // Month labels

    ctx.fillStyle = "#a9b8ca";

    ctx.font = "10px Arial";

    ctx.textAlign = "center";

    labels.forEach((label, index) => {

        const point = points[index];

        ctx.fillText(
            label,
            point.x,
            height - 15
        );

    });

}


// ============================================================
// 12. LOAD CSV DATASET ANALYTICS
// ============================================================

async function loadCSVAnalysis() {

    const status = document.getElementById("csvStatus");

    try {

        if (status) {

            status.textContent = "Loading CSV dataset...";

        }

        const response = await fetch("/api/csv-analysis");

        const data = await response.json();

        if (!response.ok || !data.success) {

            throw new Error(
                data.error || "Unable to load CSV dataset."
            );

        }

        // Update dataset statistics

        const csvTotal = document.getElementById("csvTotal");

        const csvNormal = document.getElementById("csvNormal");

        const csvFailure = document.getElementById("csvFailure");

        const csvMachines = document.getElementById("csvMachines");

        if (csvTotal) {

            csvTotal.textContent =
                data.statistics.total_records.toLocaleString();

        }

        if (csvNormal) {

            csvNormal.textContent =
                data.statistics.normal_records.toLocaleString();

        }

        if (csvFailure) {

            csvFailure.textContent =
                data.statistics.failure_records.toLocaleString();

        }

        if (csvMachines) {

            csvMachines.textContent =
                data.statistics.total_machines.toLocaleString();

        }

        // Draw all three charts

        drawCSVPieChart(
            data.pie.labels,
            data.pie.values
        );

        drawCSVBarChart(
            data.bar.labels,
            data.bar.values
        );

        drawCSVTrendChart(
            data.trend.labels,
            data.trend.values
        );

        if (status) {

            status.textContent =
                "CSV dataset successfully loaded and analyzed.";

        }

        console.log("CSV Analytics Loaded Successfully.");

    }

    catch (error) {

        console.error("CSV Analytics Error:", error);

        if (status) {

            status.textContent =
                "CSV Analytics Error: " + error.message;

        }

    }

}


// ============================================================
// 13. PDF MAINTENANCE REPORT DOWNLOAD
// ============================================================

document.addEventListener("click", async function(event) {

    if (event.target.id !== "downloadReportButton") {

        return;

    }

    if (!latestReport) {

        alert("Please analyze a machine before downloading a report.");

        return;

    }

    const button = event.target;

    button.disabled = true;

    button.textContent = "GENERATING PDF...";

    try {

        const response = await fetch("/api/report", {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify(latestReport)

        });

        if (!response.ok) {

            let errorMessage = "PDF generation failed.";

            try {

                const errorData = await response.json();

                errorMessage =
                    errorData.message || errorMessage;

            } catch (error) {

                console.error("Could not read PDF error response.");

            }

            throw new Error(errorMessage);

        }

        const blob = await response.blob();

        const downloadURL = window.URL.createObjectURL(blob);

        const link = document.createElement("a");

        link.href = downloadURL;

        link.download =
            "Industrial_Guard_Maintenance_Report.pdf";

        document.body.appendChild(link);

        link.click();

        link.remove();

        window.URL.revokeObjectURL(downloadURL);

        button.textContent = "✓ PDF DOWNLOADED";

    }

    catch (error) {

        console.error("PDF Download Error:", error);

        alert(error.message);

        button.textContent = "↓ DOWNLOAD PDF REPORT";

    }

    finally {

        button.disabled = false;

    }

});


// ============================================================
// 14. INITIALIZE DASHBOARD
// ============================================================

function initializeDashboard() {

    checkBackend();

    loadPredictionHistory();

    loadDashboardStats();

    loadPredictionChart();

    loadCSVAnalysis();

}


// Run after HTML is ready

if (document.readyState === "loading") {

    document.addEventListener(
        "DOMContentLoaded",
        initializeDashboard
    );

} else {

    initializeDashboard();

}


// ============================================================
// 15. AUTOMATIC DASHBOARD REFRESH
// ============================================================

setInterval(() => {

    loadPredictionHistory();

    loadDashboardStats();

    loadPredictionChart();

}, 5000);


// ============================================================
// 16. REDRAW CHARTS WHEN WINDOW RESIZES
// ============================================================

window.addEventListener("resize", () => {

    loadPredictionChart();

    loadCSVAnalysis();

});


// ============================================================
// END OF INDUSTRIAL GUARD AI JAVASCRIPT
// ============================================================
