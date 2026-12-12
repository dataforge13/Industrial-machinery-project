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