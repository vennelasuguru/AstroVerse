import { useCallback, useEffect, useState } from "react";
import { Link, Navigate } from "react-router-dom";
import {
  CalendarClock,
  Edit3,
  KeyRound,
  MessageSquarePlus,
  Orbit,
  Plus,
  RefreshCw,
  Trash2,
  User,
  XCircle,
} from "lucide-react";
import { apiRequest } from "../api";
import { useAuth } from "../context/AuthContext";
import BirthDetailsForm from "../components/BirthDetailsForm";
import KundliDiagram from "../components/KundliDiagram";

function todayStr() {
  return new Date().toISOString().slice(0, 10);
}

function maxDateStr() {
  const d = new Date();
  d.setDate(d.getDate() + 21);
  return d.toISOString().slice(0, 10);
}

export default function DashboardPage({ initialTab = "bookings" }) {
  const { user, loading: authLoading, setUser } = useAuth();
  const [tab, setTab] = useState(initialTab);

  useEffect(() => {
    setTab(initialTab);
  }, [initialTab]);

  const [bookings, setBookings] = useState([]);
  const [profiles, setProfiles] = useState([]);
  const [reports, setReports] = useState([]);
  const [activeReport, setActiveReport] = useState(null);
  const [dataLoading, setDataLoading] = useState(true);
  const [banner, setBanner] = useState({ type: "", text: "" });

  // Reschedule state
  const [rescheduleBooking, setRescheduleBooking] = useState(null);
  const [rescheduleDate, setRescheduleDate] = useState(todayStr);
  const [rescheduleSlots, setRescheduleSlots] = useState([]);
  const [rescheduleSlot, setRescheduleSlot] = useState("");
  const [rescheduleBusy, setRescheduleBusy] = useState(false);

  // Add / Edit Birth Profile toggle
  const [showAddProfile, setShowAddProfile] = useState(false);
  const [editingProfile, setEditingProfile] = useState(null);
  const [addingProfile, setAddingProfile] = useState(false);

  // Account profile & password state
  const [accountForm, setAccountForm] = useState({ name: "", phone: "", gender: "" });
  const [savingAccount, setSavingAccount] = useState(false);
  const [pwForm, setPwForm] = useState({ current_password: "", new_password: "", confirm_password: "" });
  const [savingPw, setSavingPw] = useState(false);

  // Client review form
  const [reviewForm, setReviewForm] = useState({ service_label: "Kundli reading", quote: "" });
  const [savingReview, setSavingReview] = useState(false);

  const loadDashboardData = useCallback(async () => {
    setDataLoading(true);
    try {
      const [bkRes, prRes, chRes] = await Promise.all([
        apiRequest("/api/bookings"),
        apiRequest("/api/me/birth-profiles"),
        apiRequest("/api/me/charts"),
      ]);
      setBookings(bkRes.bookings || []);
      setProfiles(prRes.profiles || []);
      setReports(chRes.reports || []);
    } catch (err) {
      setBanner({ type: "error", text: err.message });
    } finally {
      setDataLoading(false);
    }
  }, []);

  useEffect(() => {
    if (user) {
      setAccountForm({ name: user.name || "", phone: user.phone || "", gender: user.gender || "" });
      loadDashboardData();
    }
  }, [user, loadDashboardData]);

  useEffect(() => {
    if (!rescheduleBooking || !rescheduleDate) return;
    apiRequest(`/api/slots?on=${encodeURIComponent(rescheduleDate)}`, { token: "" })
      .then((res) => {
        setRescheduleSlots(res.slots || []);
        setRescheduleSlot("");
      })
      .catch(() => setRescheduleSlots([]));
  }, [rescheduleBooking, rescheduleDate]);

  if (authLoading) {
    return <div className="container-page"><div className="loading-state">Loading dashboard...</div></div>;
  }
  if (!user) {
    return <Navigate to="/login?redirect=/dashboard" replace />;
  }

  const handleCancelBooking = async (bookingId) => {
    setBanner({ type: "", text: "" });
    try {
      const updated = await apiRequest(`/api/bookings/${bookingId}/cancel`, { method: "PATCH" });
      setBookings((prev) => prev.map((b) => (b.id === bookingId ? updated : b)));
      setBanner({ type: "success", text: "Booking cancelled and slot released." });
    } catch (err) {
      setBanner({ type: "error", text: err.message });
    }
  };

  const handleRescheduleSubmit = async (e) => {
    e.preventDefault();
    if (!rescheduleSlot || !rescheduleBooking) return;
    setRescheduleBusy(true);
    try {
      const updated = await apiRequest(`/api/bookings/${rescheduleBooking.id}/reschedule`, {
        method: "PATCH",
        body: { starts_at: rescheduleSlot },
      });
      setBookings((prev) => prev.map((b) => (b.id === updated.id ? updated : b)));
      setRescheduleBooking(null);
      setBanner({ type: "success", text: "Booking rescheduled. Status reset to pending confirmation." });
    } catch (err) {
      setBanner({ type: "error", text: err.message });
    } finally {
      setRescheduleBusy(false);
    }
  };

  const handleCreateProfile = async (payload) => {
    setAddingProfile(true);
    setBanner({ type: "", text: "" });
    try {
      if (editingProfile) {
        const updated = await apiRequest(`/api/me/birth-profiles/${editingProfile.id}`, {
          method: "PATCH",
          body: payload,
        });
        setProfiles((prev) => prev.map((p) => (p.id === updated.id ? updated : p)));
        setEditingProfile(null);
        setShowAddProfile(false);
        setBanner({ type: "success", text: `Updated birth profile "${updated.label}".` });
      } else {
        const created = await apiRequest("/api/me/birth-profiles", {
          method: "POST",
          body: payload,
        });
        setProfiles((prev) => [created, ...prev]);
        setShowAddProfile(false);
        setBanner({ type: "success", text: `Saved birth profile "${created.label}".` });
      }
    } catch (err) {
      setBanner({ type: "error", text: err.message });
    } finally {
      setAddingProfile(false);
    }
  };

  const handleDeleteProfile = async (id) => {
    try {
      await apiRequest(`/api/me/birth-profiles/${id}`, { method: "DELETE" });
      setProfiles((prev) => prev.filter((p) => p.id !== id));
      setBanner({ type: "success", text: "Birth profile deleted." });
    } catch (err) {
      setBanner({ type: "error", text: err.message });
    }
  };

  const handleInspectReport = async (id) => {
    try {
      const detail = await apiRequest(`/api/me/charts/${id}`);
      setActiveReport(detail);
    } catch (err) {
      setBanner({ type: "error", text: err.message });
    }
  };

  const handleDeleteReport = async (id) => {
    try {
      await apiRequest(`/api/me/charts/${id}`, { method: "DELETE" });
      setReports((prev) => prev.filter((r) => r.id !== id));
      if (activeReport?.id === id) setActiveReport(null);
      setBanner({ type: "success", text: "Chart report deleted." });
    } catch (err) {
      setBanner({ type: "error", text: err.message });
    }
  };

  const handleAccountSave = async (e) => {
    e.preventDefault();
    setSavingAccount(true);
    setBanner({ type: "", text: "" });
    try {
      const updated = await apiRequest("/api/me", {
        method: "PATCH",
        body: {
          name: accountForm.name.trim(),
          phone: accountForm.phone.trim() || null,
          gender: accountForm.gender || null,
        },
      });
      setUser(updated);
      setBanner({ type: "success", text: "Profile details updated." });
    } catch (err) {
      setBanner({ type: "error", text: err.message });
    } finally {
      setSavingAccount(false);
    }
  };

  const handlePasswordChange = async (e) => {
    e.preventDefault();
    setBanner({ type: "", text: "" });
    if (pwForm.new_password !== pwForm.confirm_password) {
      setBanner({ type: "error", text: "New passwords do not match." });
      return;
    }
    setSavingPw(true);
    try {
      await apiRequest("/api/me/password", {
        method: "PATCH",
        body: {
          current_password: pwForm.current_password,
          new_password: pwForm.new_password,
        },
      });
      setPwForm({ current_password: "", new_password: "", confirm_password: "" });
      setBanner({ type: "success", text: "Password updated successfully." });
    } catch (err) {
      setBanner({ type: "error", text: err.message });
    } finally {
      setSavingPw(false);
    }
  };

  const handleReviewSubmit = async (e) => {
    e.preventDefault();
    setSavingReview(true);
    setBanner({ type: "", text: "" });
    try {
      await apiRequest("/api/testimonials", {
        method: "POST",
        body: {
          service_label: reviewForm.service_label.trim(),
          quote: reviewForm.quote.trim(),
        },
      });
      setReviewForm({ service_label: "Kundli reading", quote: "" });
      setBanner({ type: "success", text: "Thank you! Your session reflection has been submitted for studio review." });
    } catch (err) {
      setBanner({ type: "error", text: err.message });
    } finally {
      setSavingReview(false);
    }
  };

  return (
    <div className="container-page">
      <div className="dashboard-header">
        <div>
          <span className="section-label">PERSONAL PORTAL</span>
          <h1>Welcome, {user.name}</h1>
          <p className="muted-xs">{user.email} · Role: {user.role}</p>
        </div>
        <div className="hero-buttons" style={{ marginTop: 0 }}>
          <Link to="/personal-horoscope" className="secondary-btn compact-btn">
            Personal Horoscope
          </Link>
          <Link to="/kundli" className="secondary-btn compact-btn">
            <Orbit size={15} /> Birth Kundli
          </Link>
          <Link to="/book" className="primary-btn compact-btn">
            <CalendarClock size={15} /> Book Free Session
          </Link>
        </div>
      </div>

      <div className="stats-strip">
        <div className="mini-stat-card">
          <span className="muted-xs">Consultations</span>
          <strong>{bookings.length}</strong>
        </div>
        <div className="mini-stat-card">
          <span className="muted-xs">Saved Birth Profiles</span>
          <strong>{profiles.length}</strong>
        </div>
        <div className="mini-stat-card">
          <span className="muted-xs">Saved Kundli Reports</span>
          <strong>{reports.length}</strong>
        </div>
      </div>

      {banner.text && (
        <div className={banner.type === "error" ? "error-banner" : "success-banner"} style={{ marginBottom: 18 }}>
          {banner.text}
        </div>
      )}

      <div className="segmented-tabs wide-tabs">
        <button type="button" className={`seg-btn ${tab === "bookings" ? "active" : ""}`} onClick={() => setTab("bookings")}>
          My Bookings ({bookings.length})
        </button>
        <button type="button" className={`seg-btn ${tab === "profiles" ? "active" : ""}`} onClick={() => setTab("profiles")}>
          Birth Profiles ({profiles.length})
        </button>
        <button type="button" className={`seg-btn ${tab === "reports" ? "active" : ""}`} onClick={() => setTab("reports")}>
          Kundli History ({reports.length})
        </button>
        <button type="button" className={`seg-btn ${tab === "account" ? "active" : ""}`} onClick={() => setTab("account")}>
          Account Settings
        </button>
      </div>

      {dataLoading ? (
        <div className="loading-state">Loading your records...</div>
      ) : (
        <>
          {tab === "bookings" && (
            <div className="stack-gap">
              {rescheduleBooking && (
                <div className="glass-panel">
                  <h3>Reschedule: {rescheduleBooking.service.name}</h3>
                  <p className="muted-xs">Current time: {rescheduleBooking.starts_at_label}</p>
                  <form className="cosmic-form" onSubmit={handleRescheduleSubmit} style={{ marginTop: 14 }}>
                    <div className="form-inline-row">
                      <div className="field">
                        <label>New Date</label>
                        <input
                          type="date"
                          min={todayStr()}
                          max={maxDateStr()}
                          value={rescheduleDate}
                          onChange={(e) => setRescheduleDate(e.target.value)}
                          required
                        />
                      </div>
                    </div>
                    <div className="slot-grid">
                      {rescheduleSlots.length === 0 ? (
                        <span className="muted-xs">No open slots on this date.</span>
                      ) : (
                        rescheduleSlots.map((slot) => (
                          <button
                            type="button"
                            key={slot.starts_at}
                            className={`slot-btn ${rescheduleSlot === slot.starts_at ? "selected" : ""}`}
                            onClick={() => setRescheduleSlot(slot.starts_at)}
                          >
                            {slot.label.split("·")[1]?.trim() || slot.label}
                          </button>
                        ))
                      )}
                    </div>
                    <div className="hero-buttons">
                      <button type="submit" className="primary-btn compact-btn" disabled={!rescheduleSlot || rescheduleBusy}>
                        {rescheduleBusy ? "Updating..." : "Save New Slot"}
                      </button>
                      <button type="button" className="secondary-btn compact-btn" onClick={() => setRescheduleBooking(null)}>
                        Cancel
                      </button>
                    </div>
                  </form>
                </div>
              )}

              {bookings.length === 0 ? (
                <div className="glass-panel empty-state">
                  <p>You have not booked any consultations yet.</p>
                  <Link to="/book" className="primary-btn compact-btn">Book Your First Session</Link>
                </div>
              ) : (
                bookings.map((b) => (
                  <article className="glass-card booking-row-card" key={b.id}>
                    <div className="booking-row-main">
                      <div className="badge-row">
                        <span className={`status-pill status-${b.status}`}>{b.status}</span>
                        <span className="badge">FREE · {b.service.duration_minutes}m</span>
                      </div>
                      <h3>{b.service.name}</h3>
                      <p className="muted-sm">{b.starts_at_label}</p>
                      {b.astrologer && <p className="muted-xs">Consultant: {b.astrologer.name}</p>}
                      {b.birth_profile && (
                        <p className="muted-xs">
                          Attached Birth Profile: {b.birth_profile.label} ({b.birth_profile.birth_date})
                        </p>
                      )}
                      {b.notes && <p className="muted-xs">Notes: {b.notes}</p>}
                    </div>

                    {["pending", "confirmed"].includes(b.status) && (
                      <div className="booking-row-actions">
                        <button
                          type="button"
                          className="secondary-btn compact-btn"
                          onClick={() => setRescheduleBooking(b)}
                        >
                          <RefreshCw size={14} /> Reschedule
                        </button>
                        <button
                          type="button"
                          className="danger-btn compact-btn"
                          onClick={() => handleCancelBooking(b.id)}
                        >
                          <XCircle size={14} /> Cancel
                        </button>
                      </div>
                    )}
                  </article>
                ))
              )}
            </div>
          )}

          {tab === "profiles" && (
            <div className="stack-gap">
              <div className="section-head-split" style={{ marginBottom: 4 }}>
                <h2>Saved Birth Details</h2>
                <button
                  type="button"
                  className="primary-btn compact-btn"
                  onClick={() => {
                    setEditingProfile(null);
                    setShowAddProfile((p) => !p);
                  }}
                >
                  <Plus size={15} /> {showAddProfile ? "Close Form" : "Add Birth Profile"}
                </button>
              </div>

              {showAddProfile && (
                <div className="glass-panel">
                  <h3 style={{ marginBottom: 12 }}>
                    {editingProfile ? `Edit "${editingProfile.label}"` : "Add New Birth Profile"}
                  </h3>
                  <BirthDetailsForm
                    onSubmit={handleCreateProfile}
                    submitLabel={editingProfile ? "Save Changes" : "Save Birth Profile"}
                    loading={addingProfile}
                    initialValues={editingProfile}
                  />
                </div>
              )}

              {profiles.length === 0 ? (
                <div className="glass-panel empty-state">
                  <p>No saved birth profiles yet. Add one above or save from the Kundli generator.</p>
                </div>
              ) : (
                <div className="cards-grid-3">
                  {profiles.map((p) => (
                    <article className="glass-card" key={p.id}>
                      <h3>{p.full_name || p.label}</h3>
                      <p className="muted-sm">
                        {p.birth_date} at {p.birth_time}
                        {p.gender ? ` · ${p.gender}` : ""}
                      </p>
                      <p className="muted-xs">{p.location_name}</p>
                      <p className="muted-xs">
                        {p.latitude}°, {p.longitude}° · {p.timezone}{" "}
                        {p.utc_offset_label ? `(${p.utc_offset_label})` : ""}
                      </p>
                      <div className="card-actions-split">
                        <Link to={`/kundli?profileId=${p.id}`} className="primary-btn compact-btn">
                          <Orbit size={14} /> Kundli
                        </Link>
                        <div className="booking-row-actions">
                          <button
                            type="button"
                            className="secondary-btn compact-btn"
                            onClick={() => {
                              setEditingProfile(p);
                              setShowAddProfile(true);
                            }}
                            aria-label={`Edit ${p.label}`}
                          >
                            <Edit3 size={14} />
                          </button>
                          <button
                            type="button"
                            className="danger-btn compact-btn"
                            onClick={() => handleDeleteProfile(p.id)}
                            aria-label={`Delete ${p.label}`}
                          >
                            <Trash2 size={14} />
                          </button>
                        </div>
                      </div>
                    </article>
                  ))}
                </div>
              )}
            </div>
          )}

          {tab === "reports" && (
            <div className="stack-gap">
              {activeReport && activeReport.payload?.chart?.vedic && (
                <div className="glass-panel">
                  <div className="section-head-split">
                    <div>
                      <span className="section-label">SAVED KUNDLI REPORT</span>
                      <h2>{activeReport.label} ({activeReport.birth_date})</h2>
                      <p className="muted-xs">
                        Lagna: {activeReport.vedic_lagna} · Rashi: {activeReport.vedic_rashi} · Nakshatra: {activeReport.nakshatra}
                      </p>
                    </div>
                    <button type="button" className="secondary-btn compact-btn" onClick={() => setActiveReport(null)}>
                      Close View
                    </button>
                  </div>
                  <div className="kundli-split" style={{ marginTop: 18 }}>
                    <KundliDiagram vedic={activeReport.payload.chart.vedic} />
                    <div className="table-scroll">
                      <table className="data-table">
                        <thead>
                          <tr>
                            <th>Graha</th>
                            <th>Rashi</th>
                            <th>House</th>
                            <th>Nakshatra</th>
                          </tr>
                        </thead>
                        <tbody>
                          {activeReport.payload.chart.vedic.planets.map((p) => (
                            <tr key={p.name}>
                              <td><strong>{p.vedic_name}</strong></td>
                              <td>{p.sanskrit_sign}</td>
                              <td>{p.house ?? "—"}</td>
                              <td>{p.nakshatra} ({p.pada})</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                </div>
              )}

              {reports.length === 0 ? (
                <div className="glass-panel empty-state">
                  <p>No saved Kundli reports yet. Check &ldquo;Save birth details &amp; chart report&rdquo; when generating a chart.</p>
                  <Link to="/kundli" className="primary-btn compact-btn">Generate Kundli</Link>
                </div>
              ) : (
                <div className="cards-grid-3">
                  {reports.map((r) => (
                    <article className="glass-card" key={r.id}>
                      <span className="badge">{r.birth_date} · {r.birth_time}</span>
                      <h3 style={{ marginTop: 10 }}>{r.label}</h3>
                      <p className="muted-xs">{r.location_name}</p>
                      <p className="muted-sm">
                        Lagna: <strong>{r.vedic_lagna || "—"}</strong><br />
                        Rashi: <strong>{r.vedic_rashi || "—"}</strong><br />
                        Nakshatra: <strong>{r.nakshatra || "—"}</strong>
                      </p>
                      <div className="card-actions-split">
                        <button type="button" className="primary-btn compact-btn" onClick={() => handleInspectReport(r.id)}>
                          View Chart
                        </button>
                        <button type="button" className="danger-btn compact-btn" onClick={() => handleDeleteReport(r.id)}>
                          <Trash2 size={14} />
                        </button>
                      </div>
                    </article>
                  ))}
                </div>
              )}
            </div>
          )}

          {tab === "account" && (
            <div className="two-col-showcase">
              <div className="stack-gap">
                <div className="glass-panel">
                  <div className="inline-title" style={{ marginBottom: 18 }}>
                    <User size={22} className="gold" />
                    <h2>Account Details</h2>
                  </div>
                  <form className="cosmic-form" onSubmit={handleAccountSave}>
                    <div className="field">
                      <label htmlFor="acc-email">Email (read-only)</label>
                      <input id="acc-email" type="email" value={user.email} disabled />
                    </div>
                    <div className="field">
                      <label htmlFor="acc-name">Full Name</label>
                      <input
                        id="acc-name"
                        type="text"
                        minLength={2}
                        maxLength={80}
                        value={accountForm.name}
                        onChange={(e) => setAccountForm({ ...accountForm, name: e.target.value })}
                        required
                      />
                    </div>
                    <div className="field">
                      <label htmlFor="acc-phone">Phone Number (optional)</label>
                      <input
                        id="acc-phone"
                        type="text"
                        value={accountForm.phone}
                        onChange={(e) => setAccountForm({ ...accountForm, phone: e.target.value })}
                        placeholder="+91 98765 43210"
                      />
                    </div>
                    <div className="field">
                      <label htmlFor="acc-gender">Gender (optional)</label>
                      <select
                        id="acc-gender"
                        value={accountForm.gender}
                        onChange={(e) => setAccountForm({ ...accountForm, gender: e.target.value })}
                      >
                        <option value="">Prefer not to specify</option>
                        <option value="Female">Female</option>
                        <option value="Male">Male</option>
                        <option value="Non-binary">Non-binary</option>
                        <option value="Other">Other</option>
                      </select>
                    </div>
                    <button type="submit" className="primary-btn" disabled={savingAccount}>
                      {savingAccount ? "Saving..." : "Update Profile"}
                    </button>
                  </form>
                </div>

                <div className="glass-panel">
                  <div className="inline-title" style={{ marginBottom: 18 }}>
                    <KeyRound size={20} className="gold" />
                    <h2>Change Password</h2>
                  </div>
                  <form className="cosmic-form" onSubmit={handlePasswordChange}>
                    <div className="field">
                      <label htmlFor="pw-curr">Current Password</label>
                      <input
                        id="pw-curr"
                        type="password"
                        value={pwForm.current_password}
                        onChange={(e) => setPwForm({ ...pwForm, current_password: e.target.value })}
                        required
                      />
                    </div>
                    <div className="field">
                      <label htmlFor="pw-new">New Password (min 8 chars)</label>
                      <input
                        id="pw-new"
                        type="password"
                        minLength={8}
                        maxLength={72}
                        value={pwForm.new_password}
                        onChange={(e) => setPwForm({ ...pwForm, new_password: e.target.value })}
                        required
                      />
                    </div>
                    <div className="field">
                      <label htmlFor="pw-conf">Confirm New Password</label>
                      <input
                        id="pw-conf"
                        type="password"
                        minLength={8}
                        maxLength={72}
                        value={pwForm.confirm_password}
                        onChange={(e) => setPwForm({ ...pwForm, confirm_password: e.target.value })}
                        required
                      />
                    </div>
                    <button type="submit" className="secondary-btn" disabled={savingPw}>
                      {savingPw ? "Updating..." : "Update Password"}
                    </button>
                  </form>
                </div>
              </div>

              <div className="glass-panel">
                <div className="inline-title" style={{ marginBottom: 14 }}>
                  <MessageSquarePlus size={20} className="gold" />
                  <h2>Share a Consultation Reflection</h2>
                </div>
                <p className="muted-sm" style={{ marginBottom: 16 }}>
                  Had a session with AstroVerse? Submit your note for review — approved reflections appear on the homepage.
                </p>
                <form className="cosmic-form" onSubmit={handleReviewSubmit}>
                  <div className="field">
                    <label htmlFor="rev-service">Service / Topic</label>
                    <input
                      id="rev-service"
                      type="text"
                      minLength={2}
                      maxLength={120}
                      value={reviewForm.service_label}
                      onChange={(e) => setReviewForm({ ...reviewForm, service_label: e.target.value })}
                      required
                    />
                  </div>
                  <div className="field">
                    <label htmlFor="rev-quote">Your Reflection (10–600 characters)</label>
                    <textarea
                      id="rev-quote"
                      rows={4}
                      minLength={10}
                      maxLength={600}
                      value={reviewForm.quote}
                      onChange={(e) => setReviewForm({ ...reviewForm, quote: e.target.value })}
                      placeholder="Share how the consultation helped you reflect..."
                      required
                    />
                  </div>
                  <button type="submit" className="primary-btn" disabled={savingReview}>
                    {savingReview ? "Submitting..." : "Submit Reflection"}
                  </button>
                </form>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}
