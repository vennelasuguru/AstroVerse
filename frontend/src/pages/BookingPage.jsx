import { useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { CalendarCheck, CheckCircle2, Clock, User } from "lucide-react";
import { apiRequest } from "../api";
import { useAuth } from "../context/AuthContext";

function todayStr() {
  return new Date().toISOString().slice(0, 10);
}

function maxDateStr() {
  const d = new Date();
  d.setDate(d.getDate() + 21);
  return d.toISOString().slice(0, 10);
}

export default function BookingPage() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const requestedSlug = searchParams.get("service") || "";

  const [services, setServices] = useState([]);
  const [astrologers, setAstrologers] = useState([]);
  const [profiles, setProfiles] = useState([]);
  const [myBookings, setMyBookings] = useState([]);

  const [serviceId, setServiceId] = useState("");
  const [astrologerId, setAstrologerId] = useState("");
  const [birthProfileId, setBirthProfileId] = useState("");
  const [selectedDate, setSelectedDate] = useState(todayStr);
  const [slotsInfo, setSlotsInfo] = useState({ slots: [], closed: false, note: "" });
  const [slotsLoading, setSlotsLoading] = useState(false);
  const [selectedSlot, setSelectedSlot] = useState("");
  const [notes, setNotes] = useState("");

  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [booked, setBooked] = useState(null);

  useEffect(() => {
    Promise.all([
      apiRequest("/api/services", { token: "" }),
      apiRequest("/api/astrologers", { token: "" }),
    ])
      .then(([svcRes, astRes]) => {
        const svcList = svcRes.services || [];
        const astList = astRes.astrologers || [];
        setServices(svcList);
        setAstrologers(astList);
        const matched = svcList.find((s) => s.slug === requestedSlug) || svcList[0];
        if (matched) setServiceId(String(matched.id));
        if (astList[0]) setAstrologerId(String(astList[0].id));
      })
      .catch((err) => setError(err.message));
  }, [requestedSlug]);

  useEffect(() => {
    if (!user) {
      setProfiles([]);
      setMyBookings([]);
      return;
    }
    apiRequest("/api/me/birth-profiles")
      .then((res) => setProfiles(res.profiles || []))
      .catch(() => {});
    apiRequest("/api/bookings")
      .then((res) => setMyBookings(res.bookings || []))
      .catch(() => {});
  }, [user]);

  useEffect(() => {
    if (!selectedDate) return;
    let active = true;
    setSlotsLoading(true);
    setSelectedSlot("");
    apiRequest(`/api/slots?on=${encodeURIComponent(selectedDate)}`, { token: "" })
      .then((res) => {
        if (active) setSlotsInfo(res);
      })
      .catch((err) => {
        if (active) {
          setSlotsInfo({ slots: [], closed: false, note: err.message });
        }
      })
      .finally(() => {
        if (active) setSlotsLoading(false);
      });
    return () => {
      active = false;
    };
  }, [selectedDate]);

  const activeService = services.find((s) => String(s.id) === String(serviceId));

  const handleBook = async (e) => {
    e.preventDefault();
    setError("");
    if (!user) {
      navigate(`/login?redirect=${encodeURIComponent(`/book${requestedSlug ? `?service=${requestedSlug}` : ""}`)}`);
      return;
    }
    if (!serviceId) {
      setError("Please select a consultation service.");
      return;
    }
    if (!selectedSlot) {
      setError("Please select an available time slot.");
      return;
    }

    setSubmitting(true);
    try {
      const payload = {
        service_id: Number(serviceId),
        starts_at: selectedSlot,
        notes: notes.trim(),
        astrologer_id: astrologerId ? Number(astrologerId) : null,
        birth_profile_id: birthProfileId ? Number(birthProfileId) : null,
      };
      const res = await apiRequest("/api/bookings", { method: "POST", body: payload });
      setBooked(res);
      setMyBookings((prev) => [res, ...prev]);
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  if (booked) {
    return (
      <div className="container-page narrow-page">
        <div className="glass-panel confirmation-card">
          <CheckCircle2 size={46} className="success-icon" />
          <span className="section-label">BOOKING CONFIRMED AS PENDING</span>
          <h1>Consultation Request Received</h1>
          <p className="muted-sm">
            Your appointment slot is reserved on the studio calendar. Status is currently{" "}
            <span className={`status-pill status-${booked.status}`}>{booked.status}</span> until studio confirmation.
          </p>

          <div className="summary-list">
            <div><span>Service:</span> <strong>{booked.service.name} (FREE)</strong></div>
            <div><span>Time:</span> <strong>{booked.starts_at_label}</strong></div>
            {booked.astrologer && <div><span>Consultant:</span> <strong>{booked.astrologer.name}</strong></div>}
            {booked.birth_profile && (
              <div><span>Birth Profile:</span> <strong>{booked.birth_profile.label} ({booked.birth_profile.birth_date})</strong></div>
            )}
          </div>

          <div className="hero-buttons">
            <Link to="/dashboard" className="primary-btn">Manage My Bookings</Link>
            <button type="button" className="secondary-btn" onClick={() => setBooked(null)}>
              Book Another Session
            </button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="container-page">
      <div className="page-header">
        <span className="section-label">PRIVATE APPOINTMENTS</span>
        <h1>Book an Astrology Consultation</h1>
        <p>
          Choose a service, preferred practitioner, date, and open studio time slot (Monday to Saturday,
          at least 2 hours ahead).
        </p>
      </div>

      {!user && (
        <div className="info-banner" style={{ marginBottom: 22 }}>
          <span>
            You can browse open slots now.{" "}
            <Link to="/login?redirect=/book" className="inline-link">Sign in</Link> or{" "}
            <Link to="/register?redirect=/book" className="inline-link">create an account</Link> to confirm your booking.
          </span>
        </div>
      )}

      <div className="booking-layout">
        <form className="glass-panel cosmic-form" onSubmit={handleBook}>
          <div className="form-grid-2">
            <div className="field">
              <label htmlFor="bk-service">1. Consultation Service</label>
              <select
                id="bk-service"
                value={serviceId}
                onChange={(e) => setServiceId(e.target.value)}
                required
              >
                {services.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.name} — FREE ({s.duration_minutes}m)
                  </option>
                ))}
              </select>
            </div>

            <div className="field">
              <label htmlFor="bk-astro">2. Preferred Astrologer</label>
              <select
                id="bk-astro"
                value={astrologerId}
                onChange={(e) => setAstrologerId(e.target.value)}
              >
                <option value="">Any available studio consultant</option>
                {astrologers.map((a) => (
                  <option key={a.id} value={a.id}>
                    {a.name} — {a.role_title}
                  </option>
                ))}
              </select>
            </div>

            <div className="field">
              <label htmlFor="bk-date">3. Appointment Date (next 21 days)</label>
              <input
                id="bk-date"
                type="date"
                min={todayStr()}
                max={maxDateStr()}
                value={selectedDate}
                onChange={(e) => setSelectedDate(e.target.value)}
                required
              />
            </div>

            <div className="field">
              <label htmlFor="bk-profile">4. Attach Saved Birth Profile (optional)</label>
              {user ? (
                <select
                  id="bk-profile"
                  value={birthProfileId}
                  onChange={(e) => setBirthProfileId(e.target.value)}
                >
                  <option value="">None / Discuss in session</option>
                  {profiles.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.label} ({p.birth_date} · {p.location_name})
                    </option>
                  ))}
                </select>
              ) : (
                <div className="muted-box">Sign in to attach a saved birth profile.</div>
              )}
            </div>
          </div>

          <div className="field">
            <label>5. Available Time Slots ({slotsInfo.timezone || "Studio Time"})</label>
            {slotsLoading ? (
              <div className="muted-xs">Checking open slots...</div>
            ) : slotsInfo.closed ? (
              <div className="warning-banner">Studio is closed on Sundays. Please pick Monday–Saturday.</div>
            ) : slotsInfo.slots.length === 0 ? (
              <div className="warning-banner">
                No remaining slots on this date (must be at least 2 hours ahead). Try another day.
              </div>
            ) : (
              <div className="slot-grid">
                {slotsInfo.slots.map((slot) => (
                  <button
                    type="button"
                    key={slot.starts_at}
                    className={`slot-btn ${selectedSlot === slot.starts_at ? "selected" : ""}`}
                    onClick={() => setSelectedSlot(slot.starts_at)}
                  >
                    <Clock size={14} />
                    <span>{slot.label.split("·")[1]?.trim() || slot.label}</span>
                  </button>
                ))}
              </div>
            )}
            {slotsInfo.note && <small className="muted-xs">{slotsInfo.note}</small>}
          </div>

          <div className="field">
            <label htmlFor="bk-notes">6. Questions or Focus Areas (optional)</label>
            <textarea
              id="bk-notes"
              rows={3}
              maxLength={500}
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="Share topics you'd like to discuss (e.g., career transition, Kundli overview, relationship timing)..."
            />
          </div>

          {error && <div className="error-banner">{error}</div>}

          <button type="submit" className="primary-btn" disabled={submitting}>
            <CalendarCheck size={16} />
            <span>
              {!user
                ? "Sign in & Confirm Booking"
                : submitting
                  ? "Reserving Slot..."
                  : "Confirm Consultation Booking"}
            </span>
          </button>
        </form>

        {activeService && (
          <aside className="glass-card booking-summary-aside">
            <span className="section-label">SELECTED FREE CONSULTATION</span>
            <h3>{activeService.name}</h3>
            <div className="aside-price">
              FREE
              <span> / {activeService.duration_minutes} mins</span>
            </div>
            <p>{activeService.description}</p>
            <div className="aside-meta">
              <div><User size={14} className="gold" /> Private 1-on-1 studio session · No payment required</div>
              <div><Clock size={14} className="gold" /> Free cancellation &amp; reschedule from Dashboard</div>
            </div>
          </aside>
        )}
      </div>

      {user && myBookings.length > 0 && (
        <section className="section-block" style={{ paddingLeft: 0, paddingRight: 0 }}>
          <div className="section-head-split" style={{ marginBottom: 14 }}>
            <div>
              <span className="section-label">BOOKING HISTORY</span>
              <h2>Your Scheduled Consultations</h2>
            </div>
            <Link to="/dashboard" className="secondary-btn compact-btn">
              Manage / Reschedule on Dashboard
            </Link>
          </div>
          <div className="stack-gap">
            {myBookings.map((b) => (
              <article className="glass-card booking-row-card" key={b.id}>
                <div className="booking-row-main">
                  <div className="badge-row">
                    <span className={`status-pill status-${b.status}`}>{b.status}</span>
                    <span className="badge">FREE · {b.service.duration_minutes}m</span>
                  </div>
                  <h3>{b.service.name}</h3>
                  <p className="muted-sm">{b.starts_at_label}</p>
                  {b.astrologer && <p className="muted-xs">Consultant: {b.astrologer.name}</p>}
                </div>
              </article>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
