import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import api from "../api/axios.js";
import { useAuth } from "../context/AuthContext.jsx";

// Demo mode: skip the credential form entirely and let a visitor pick which
// account to view the portal as. The list itself comes from the backend
// (GET /api/auth/demo-users) so newly invited students show up here too.
// Login still goes through the real /api/auth/login flow underneath.
const DEMO_PASSWORD = "password123";

export default function Login() {
  const { login, error } = useAuth();
  const navigate = useNavigate();
  const [users, setUsers] = useState(null);
  const [loadError, setLoadError] = useState(null);
  const [activeEmail, setActiveEmail] = useState(null);

  useEffect(() => {
    api
      .get("/auth/demo-users")
      .then(({ data }) => setUsers(data))
      .catch(() => setLoadError("Couldn't load the account list."));
  }, []);

  async function handlePick(user) {
    setActiveEmail(user.email);
    try {
      await login(user.email, DEMO_PASSWORD);
      navigate("/");
    } catch {
      // error is surfaced via AuthContext's `error` state
      setActiveEmail(null);
    }
  }

  return (
    <div className="auth-screen">
      <div className="auth-card auth-card-wide">
        <div className="auth-brand">
          <div className="auth-brand-mark">RSP</div>
          <h1>Research Supervision Portal</h1>
          <p className="text-muted">This is a live demo — pick who you'd like to look around as.</p>
        </div>

        {error && <div className="auth-error">{error}</div>}
        {loadError && <div className="auth-error">{loadError}</div>}

        {!users && !loadError && <p className="text-muted" style={{ textAlign: "center" }}>Loading accounts…</p>}

        <div className="user-picker">
          {users?.map((user) => (
            <button
              key={user.email}
              type="button"
              className="user-option"
              onClick={() => handlePick(user)}
              disabled={activeEmail !== null}
            >
              <span className="user-option-role">{user.role}</span>
              <span className="user-option-name">{user.full_name}</span>
              <span className="user-option-blurb text-muted">{user.blurb}</span>
              <span className="user-option-cta">
                {activeEmail === user.email ? "Signing in…" : "Continue →"}
              </span>
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
