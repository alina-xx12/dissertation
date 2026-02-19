import { useState } from "react";
import Login from "./Login";
import Dashboard from "./Dashboard";
import { getToken } from "./api";

export default function App() {
  const [loggedIn, setLoggedIn] = useState(Boolean(getToken()));

  if (!loggedIn) {
    return <Login onLoggedIn={() => setLoggedIn(true)} />;
  }
  return <Dashboard onLogout={() => setLoggedIn(false)} />;
}
