import { useEffect, useState } from "react";
import { apiGet, clearToken } from "./api";

export default function Dashboard({ onLogout }) {
  const [latest, setLatest] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [err, setErr] = useState("");

  async function load() {
    setErr("");
    try {
      const latestData = await apiGet("/patients/latest-readings");
      setLatest(latestData.latest || []);

      const alertData = await apiGet("/alerts?limit=50");
      setAlerts(alertData || []);
    } catch (e) {
      setErr("Failed to load data from API.");
    }
  }

  useEffect(() => {
    load();
    const t = setInterval(load, 5000); // refresh every 5s (monitoring vibe)
    return () => clearInterval(t);
  }, []);

  function logout() {
    clearToken();
    onLogout();
  }

  return (
    <div style={{ maxWidth: 1000, margin: "30px auto", fontFamily: "Arial" }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <h2>Monitoring Dashboard</h2>
        <button onClick={logout}>Logout</button>
      </div>

      {err && <p style={{ color: "red" }}>{err}</p>}

      <h3>Patients (latest readings)</h3>
      <table width="100%" cellPadding="8" style={{ borderCollapse: "collapse" }}>
        <thead>
          <tr style={{ borderBottom: "1px solid #ccc" }}>
            <th align="left">Patient</th>
            <th align="left">Heart Rate</th>
            <th align="left">Temp</th>
            <th align="left">Time</th>
          </tr>
        </thead>
        <tbody>
          {latest.map((p) => (
            <tr key={p.patient_id} style={{ borderBottom: "1px solid #eee" }}>
              <td>{p.patient_id}</td>
              <td>{p.heart_rate}</td>
              <td>{p.temperature}</td>
              <td style={{ fontSize: 12, color: "#555" }}>{p.created_at}</td>
            </tr>
          ))}
        </tbody>
      </table>

      <h3 style={{ marginTop: 24 }}>Alerts</h3>
      <table width="100%" cellPadding="8" style={{ borderCollapse: "collapse" }}>
        <thead>
          <tr style={{ borderBottom: "1px solid #ccc" }}>
            <th align="left">Active</th>
            <th align="left">Patient</th>
            <th align="left">Type</th>
            <th align="left">Message</th>
          </tr>
        </thead>
        <tbody>
          {alerts.map((a) => (
            <tr
              key={a.id}
              style={{
                borderBottom: "1px solid #eee",
                background: a.is_active ? "#fff3f3" : "transparent",
              }}
            >
              <td>{a.is_active ? "YES" : "no"}</td>
              <td>{a.patient_id}</td>
              <td>{a.alert_type}</td>
              <td>{a.message}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
