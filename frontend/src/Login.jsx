import { useState } from "react";
import { apiPost, setToken } from "./api";

export default function Login({ onLoggedIn }) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [err, setErr] = useState("");

  async function handleSubmit(e) {
    e.preventDefault();
    setErr("");
    try {
      const data = await apiPost("/login", { username, password });
      setToken(data.access_token);
      onLoggedIn();
    } catch (e2) {
      setErr("Login failed. Check username/password.");
    }
  }

  return (
    <div style={{ maxWidth: 360, margin: "80px auto", fontFamily: "Arial" }}>
      <h2>Login</h2>
      <form onSubmit={handleSubmit}>
        <div style={{ marginBottom: 10 }}>
          <label>Username</label>
          <input value={username} onChange={(e) => setUsername(e.target.value)} style={{ width: "100%" }} />
        </div>
        <div style={{ marginBottom: 10 }}>
          <label>Password</label>
          <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} style={{ width: "100%" }} />
        </div>
        {err && <p style={{ color: "red" }}>{err}</p>}
        <button type="submit" style={{ width: "100%" }}>Sign in</button>
      </form>

      <p style={{ marginTop: 12, fontSize: 12, color: "#555" }}>
        Demo: admin / admin123
      </p>
    </div>
  );
}
