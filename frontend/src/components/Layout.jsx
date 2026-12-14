import { useEffect, useState } from "react";
import { Link, NavLink, Outlet, useNavigate } from "react-router-dom";
import {
  CalendarCheck,
  ChevronLeft,
  ChevronRight,
  Compass,
  Gift,
  Home,
  LayoutDashboard,
  LogIn,
  LogOut,
  Menu,
  MessageSquareText,
  Orbit,
  ShieldCheck,
  Sparkles,
  Stars,
  SunMoon,
  UserCircle,
  UserPlus,
  X,
} from "lucide-react";
import { apiRequest } from "../api";
import { useAuth } from "../context/AuthContext";

const NAV_ITEMS = [
  { to: "/", label: "Home", icon: Home, end: true },
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { to: "/kundli", label: "Birth Kundli", icon: Orbit },
  { to: "/rashi-calculator", label: "Rashi & Nakshatra", icon: Compass },
  { to: "/personal-horoscope", label: "Personal Horoscope", icon: Sparkles },
  { to: "/rashi-predictions-2027", label: "2027 Rashi Predictions", icon: SunMoon },
  { to: "/ai-chat", label: "AI Astrology Chat", icon: MessageSquareText },
  { to: "/book", label: "Bookings", icon: CalendarCheck },
  { to: "/profile", label: "My Profile", icon: UserCircle },
];

export default function Layout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [health, setHealth] = useState({ status: "checking", ephemeris: "" });

  useEffect(() => {
    let active = true;
    apiRequest("/api/health", { token: "" })
      .then((res) => {
        if (active) {
          setHealth({ status: "connected", ephemeris: res.ephemeris || "ready" });
        }
      })
      .catch(() => {
        if (active) setHealth({ status: "offline", ephemeris: "" });
      });
    return () => {
      active = false;
    };
  }, []);

  const handleLogout = async () => {
    setMobileOpen(false);
    await logout();
    navigate("/login", { replace: true });
  };

  const closeMobile = () => setMobileOpen(false);

  return (
    <div className={`app-shell ${collapsed ? "sidebar-is-collapsed" : ""}`}>
      {/* Mobile-only top header to open slide-out sidebar */}
      <header className="mobile-topbar">
        <button
          type="button"
          className="mobile-menu-btn"
          aria-label={mobileOpen ? "Close sidebar" : "Open sidebar"}
          onClick={() => setMobileOpen((prev) => !prev)}
        >
          {mobileOpen ? <X size={22} /> : <Menu size={22} />}
        </button>
        <Link to="/" className="brand" onClick={closeMobile}>
          <span className="brand-icon"><Stars size={21} /></span>
          <span>ASTRO<span className="gold">VERSE</span></span>
        </Link>
        <span className="free-topbar-pill">ALL FREE</span>
      </header>

      {mobileOpen && (
        <div
          className="sidebar-backdrop"
          onClick={closeMobile}
          aria-hidden="true"
        />
      )}

      {/* Permanent Left-Side Vertical Sidebar */}
      <aside
        className={`sidebar ${collapsed ? "collapsed" : ""} ${mobileOpen ? "mobile-open" : ""}`}
        aria-label="Primary Sidebar Navigation"
      >
        <div className="sidebar-header">
          <Link to="/" className="brand sidebar-brand" onClick={closeMobile} title="AstroVerse Home">
            <span className="brand-icon"><Stars size={22} /></span>
            {!collapsed && (
              <span className="brand-text">
                ASTRO<span className="gold">VERSE</span>
              </span>
            )}
          </Link>

          <button
            type="button"
            className="collapse-btn"
            onClick={() => setCollapsed((prev) => !prev)}
            aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
            title={collapsed ? "Expand sidebar" : "Collapse sidebar"}
          >
            {collapsed ? <ChevronRight size={17} /> : <ChevronLeft size={17} />}
          </button>

          <button
            type="button"
            className="mobile-close-btn"
            onClick={closeMobile}
            aria-label="Close navigation"
          >
            <X size={20} />
          </button>
        </div>

        <nav className="sidebar-nav">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                onClick={closeMobile}
                title={collapsed ? item.label : undefined}
                className={({ isActive }) => `sidebar-link ${isActive ? "active" : ""}`}
              >
                <Icon size={18} className="sidebar-icon" />
                {!collapsed && <span className="sidebar-label">{item.label}</span>}
              </NavLink>
            );
          })}

          {user?.role === "admin" && (
            <NavLink
              to="/admin"
              onClick={closeMobile}
              title={collapsed ? "Admin Dashboard" : undefined}
              className={({ isActive }) => `sidebar-link admin-link ${isActive ? "active" : ""}`}
            >
              <ShieldCheck size={18} className="sidebar-icon" />
              {!collapsed && <span className="sidebar-label">Admin Dashboard</span>}
            </NavLink>
          )}
        </nav>

        <div className="sidebar-footer">
          {!collapsed && user && (
            <div className="sidebar-user-chip">
              <div className="user-avatar-badge">{(user.name || "A").slice(0, 1).toUpperCase()}</div>
              <div className="user-chip-meta">
                <strong>{user.name}</strong>
                <span>{user.role === "admin" ? "Administrator" : "Member"}</span>
              </div>
            </div>
          )}

          {user ? (
            <button
              type="button"
              className="sidebar-link sidebar-logout-btn"
              onClick={handleLogout}
              title={collapsed ? "Logout" : undefined}
            >
              <LogOut size={18} className="sidebar-icon" />
              {!collapsed && <span className="sidebar-label">Logout</span>}
            </button>
          ) : (
            <div className="sidebar-auth-actions">
              <NavLink
                to="/login"
                onClick={closeMobile}
                title={collapsed ? "Log in" : undefined}
                className={({ isActive }) => `sidebar-link ${isActive ? "active" : ""}`}
              >
                <LogIn size={18} className="sidebar-icon" />
                {!collapsed && <span className="sidebar-label">Sign In</span>}
              </NavLink>
              <NavLink
                to="/register"
                onClick={closeMobile}
                title={collapsed ? "Register" : undefined}
                className={({ isActive }) => `sidebar-link ${isActive ? "active" : ""}`}
              >
                <UserPlus size={18} className="sidebar-icon" />
                {!collapsed && <span className="sidebar-label">Create Account</span>}
              </NavLink>
            </div>
          )}

          {!collapsed && (
            <div className="sidebar-status">
              <span className={health.status === "connected" ? "status-dot" : "status-dot offline"} />
              <span>
                {health.status === "connected"
                  ? `DE421: ${health.ephemeris}`
                  : health.status === "checking"
                    ? "Connecting..."
                    : "API Offline"}
              </span>
            </div>
          )}
        </div>
      </aside>

      {/* Right Side Main Workspace */}
      <div className="main-workspace">
        <main className="page-shell">
          <Outlet />
        </main>

        <footer className="site-footer">
          <div className="footer-top">
            <div className="footer-brand-col">
              <Link to="/" className="brand">
                <Stars size={18} className="gold" />
                <span>ASTRO<span className="gold">VERSE</span></span>
              </Link>
              <p className="footer-disclaimer">
                Traditional Vedic Jyotish (Lahiri Chitrapaksha Ayanamsa &amp; South Indian Rashi Kundli)
                calculated with NASA JPL DE421 ephemeris data. All consultations and tools are offered free for personal reflection.
              </p>
            </div>
            <div className="footer-links-col">
              <span className="footer-heading">Vedic Tools</span>
              <Link to="/kundli">Birth Kundli (South Indian)</Link>
              <Link to="/personal-horoscope">Personal Horoscope</Link>
              <Link to="/rashi-predictions-2027">2027 Rashi Predictions</Link>
            </div>
            <div className="footer-links-col">
              <span className="footer-heading">Studio &amp; Account</span>
              <Link to="/ai-chat">AI Astrology Chat</Link>
              <Link to="/book">Book Consultation</Link>
              <Link to="/profile">My Profile</Link>
            </div>
          </div>
          <div className="footer-bottom">
            <span>&copy; 2026–2027 AstroVerse Studio · Royal Ivory Edition.</span>
            <span className="connection">
              <span className={health.status === "connected" ? "status-dot" : "status-dot offline"} />
              {health.status === "connected"
                ? `API: Connected · Ephemeris: ${health.ephemeris}`
                : health.status === "checking"
                  ? "API: Checking..."
                  : "API: Offline"}
            </span>
          </div>
        </footer>
      </div>
    </div>
  );
}
