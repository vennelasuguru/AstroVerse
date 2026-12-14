
import loginBg from "../assets/login-bg.jpg";
import { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { Eye, EyeOff, Lock, LogIn, Moon, ShieldCheck, Sparkles, Stars, UserPlus } from "lucide-react";
import { useAuth } from "../context/AuthContext";

function AuthShell({ eyebrow, title, subtitle, children }) {
  return (
    <div className="auth-fullscreen">
      <div className="auth-ambient-glow" aria-hidden="true" />
      <div className="auth-grid-wrap">
        <section className="auth-showcase" aria-label="AstroVerse Studio Overview">





        </section>

        <section className="glass-panel auth-card">

          <span className="section-label">{eyebrow}</span>

          <h1>{title}</h1>
          <p className="muted-sm">{subtitle}</p>
          {children}
        </section>
      </div>

    </div>

  );
}

export function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const redirectParam = searchParams.get("redirect");

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPw, setShowPw] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    const cleanEmail = email.trim();
    if (!cleanEmail || !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(cleanEmail)) {
      setError("Enter a valid email address.");
      return;
    }
    if (!password) {
      setError("Enter your password.");
      return;
    }
    setLoading(true);
    try {
      const loggedInUser = await login(cleanEmail, password);
      const target =
        redirectParam && redirectParam.startsWith("/") && !redirectParam.startsWith("/login")
          ? redirectParam
          : loggedInUser.role === "admin"
            ? "/admin"
            : "/dashboard";
      navigate(target, { replace: true });
    } catch (err) {
      setError(err.message || "Authentication failed. Check your credentials.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <AuthShell
      eyebrow="MEMBER SIGN IN"
      title="Welcome to AstroVerse"
      subtitle="Authenticate to open your Cosmic Dashboard, Rashi & Nakshatra Calculator, and saved reports."
    >
      <form className="cosmic-form" onSubmit={handleSubmit} noValidate>
        <div className="field">
          <label htmlFor="login-email">Email Address</label>
          <input
            id="login-email"
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="you@example.com"
            required
            autoComplete="email"
            autoFocus
          />
        </div>

        <div className="field">
          <label htmlFor="login-password">Password</label>
          <div className="password-wrap">
            <input
              id="login-password"
              type={showPw ? "text" : "password"}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Enter your password"
              required
              autoComplete="current-password"
            />
            <button
              type="button"
              className="icon-toggle"
              onClick={() => setShowPw((p) => !p)}
              aria-label={showPw ? "Hide password" : "Show password"}
            >
              {showPw ? <EyeOff size={16} /> : <Eye size={16} />}
            </button>
          </div>
        </div>

        {error && (
          <div className="error-banner" role="alert">
            {error}
          </div>
        )}

        <button type="submit" className="primary-btn full-width" disabled={loading}>
          <LogIn size={16} />
          <span>{loading ? "Authenticating..." : "Sign In to AstroVerse"}</span>
        </button>
      </form>

      <p className="auth-switch">
        New to AstroVerse?{" "}
        <Link
          to={`/register${redirectParam ? `?redirect=${encodeURIComponent(redirectParam)}` : ""}`}
          className="inline-link"
        >
          Create an account
        </Link>
      </p>
    </AuthShell>
  );
}

export function RegisterPage() {
  const { register } = useAuth();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const redirectParam = searchParams.get("redirect");

  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showPw, setShowPw] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    if (name.trim().length < 2) {
      setError("Please enter your full name (at least 2 characters).");
      return;
    }
    if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email.trim())) {
      setError("Enter a valid email address.");
      return;
    }
    if (password.length < 8) {
      setError("Password must be at least 8 characters long.");
      return;
    }
    if (password !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }
    setLoading(true);
    try {
      await register(name.trim(), email.trim(), password);
      const target =
        redirectParam && redirectParam.startsWith("/") && !redirectParam.startsWith("/login")
          ? redirectParam
          : "/dashboard";
      navigate(target, { replace: true });
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <AuthShell
      eyebrow="CREATE ACCOUNT"
      title="Join AstroVerse Studio"
      subtitle="Create your secure account to save birth profiles, Kundli & Nakshatra reports, and book free consultations."
    >
      <form className="cosmic-form" onSubmit={handleSubmit} noValidate>
        <div className="field">
          <label htmlFor="reg-name">Full Name</label>
          <input
            id="reg-name"
            type="text"
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="Aarav Sharma"
            minLength={2}
            maxLength={80}
            required
          />
        </div>

        <div className="field">
          <label htmlFor="reg-email">Email Address</label>
          <input
            id="reg-email"
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="aarav@example.com"
            required
          />
        </div>

        <div className="field">
          <label htmlFor="reg-password">Password (min 8 characters)</label>
          <div className="password-wrap">
            <input
              id="reg-password"
              type={showPw ? "text" : "password"}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="At least 8 characters"
              minLength={8}
              maxLength={72}
              required
            />
            <button
              type="button"
              className="icon-toggle"
              onClick={() => setShowPw((p) => !p)}
              aria-label={showPw ? "Hide password" : "Show password"}
            >
              {showPw ? <EyeOff size={16} /> : <Eye size={16} />}
            </button>
          </div>
        </div>

        <div className="field">
          <label htmlFor="reg-confirm">Confirm Password</label>
          <input
            id="reg-confirm"
            type={showPw ? "text" : "password"}
            value={confirmPassword}
            onChange={(e) => setConfirmPassword(e.target.value)}
            placeholder="Re-enter password"
            minLength={8}
            maxLength={72}
            required
          />
        </div>

        {error && (
          <div className="error-banner" role="alert">
            {error}
          </div>
        )}

        <button type="submit" className="primary-btn full-width" disabled={loading}>
          <UserPlus size={16} />
          <span>{loading ? "Creating account..." : "Create Account"}</span>
        </button>
      </form>

      <p className="auth-switch">
        Already have an account?{" "}
        <Link
          to={`/login${redirectParam ? `?redirect=${encodeURIComponent(redirectParam)}` : ""}`}
          className="inline-link"
        >
          Sign in
        </Link>
      </p>
    </AuthShell>
  );
}
