import { Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext.jsx";

export default function Header({ crumb }) {
  const { user, logout } = useAuth();

  return (
    <header className="app-header">
      <Link to="/" className="app-header-brand">
        <span className="app-header-mark">RSP</span>
        <span>Research Supervision Portal</span>
      </Link>
      <div className="app-header-right">
        {crumb && <span className="app-header-crumb">{crumb}</span>}
        <span className="text-muted">{user?.full_name}</span>
        <button className="btn btn-ghost btn-sm" onClick={logout}>
          Log out
        </button>
      </div>
    </header>
  );
}
