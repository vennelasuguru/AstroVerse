import { useCallback, useEffect, useState } from "react";
import { Navigate } from "react-router-dom";
import { Edit3, Plus, ShieldCheck, Trash2 } from "lucide-react";
import { apiRequest } from "../api";
import { useAuth } from "../context/AuthContext";

const EMPTY_SERVICE = {
  name: "",
  slug: "",
  summary: "",
  description: "",
  duration_minutes: 45,
  price_rupees: 0,
  tool: "",
  active: true,
};

export default function AdminPage() {
  const { user, loading: authLoading } = useAuth();
  const [tab, setTab] = useState("bookings");
  const [banner, setBanner] = useState({ type: "", text: "" });
  const [loading, setLoading] = useState(true);

  const [stats, setStats] = useState(null);
  const [bookings, setBookings] = useState([]);
  const [bookingFilter, setBookingFilter] = useState("all");
  const [services, setServices] = useState([]);
  const [users, setUsers] = useState([]);
  const [astrologers, setAstrologers] = useState([]);
  const [testimonials, setTestimonials] = useState([]);

  // Service editor state
  const [editingServiceId, setEditingServiceId] = useState(null);
  const [serviceForm, setServiceForm] = useState(EMPTY_SERVICE);
  const [showServiceForm, setShowServiceForm] = useState(false);

  // Astrologer form
  const [editingAstroId, setEditingAstroId] = useState(null);
  const [astroForm, setAstroForm] = useState({ name: "", role_title: "", bio: "", active: true });

  // Testimonial form
  const [testForm, setTestForm] = useState({ author_name: "", service_label: "", quote: "", published: true });

  const loadAll = useCallback(async () => {
    setLoading(true);
    try {
      const [st, bk, sv, us, ast, ts] = await Promise.all([
        apiRequest("/api/admin/stats"),
        apiRequest("/api/admin/bookings"),
        apiRequest("/api/admin/services"),
        apiRequest("/api/admin/users"),
        apiRequest("/api/admin/astrologers"),
        apiRequest("/api/admin/testimonials"),
      ]);
      setStats(st);
      setBookings(bk.bookings || []);
      setServices(sv.services || []);
      setUsers(us.users || []);
      setAstrologers(ast.astrologers || []);
      setTestimonials(ts.testimonials || []);
    } catch (err) {
      setBanner({ type: "error", text: err.message });
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (user?.role === "admin") {
      loadAll();
    }
  }, [user, loadAll]);

  if (authLoading) {
    return <div className="container-page"><div className="loading-state">Loading admin console...</div></div>;
  }
  if (!user) {
    return <Navigate to="/login?redirect=/admin" replace />;
  }
  if (user.role !== "admin") {
    return (
      <div className="container-page">
        <div className="error-banner">Admin access required to view this page.</div>
      </div>
    );
  }

  const updateBookingStatus = async (bookingId, status) => {
    setBanner({ type: "", text: "" });
    try {
      const updated = await apiRequest(`/api/admin/bookings/${bookingId}`, {
        method: "PATCH",
        body: { status },
      });
      setBookings((prev) => prev.map((b) => (b.id === bookingId ? updated : b)));
      const st = await apiRequest("/api/admin/stats");
      setStats(st);
      setBanner({ type: "success", text: `Booking #${bookingId} marked as ${status}.` });
    } catch (err) {
      setBanner({ type: "error", text: err.message });
    }
  };

  const openNewService = () => {
    setEditingServiceId(null);
    setServiceForm(EMPTY_SERVICE);
    setShowServiceForm(true);
  };

  const openEditService = (svc) => {
    setEditingServiceId(svc.id);
    setServiceForm({
      name: svc.name,
      slug: svc.slug,
      summary: svc.summary,
      description: svc.description,
      duration_minutes: svc.duration_minutes,
      price_rupees: svc.price_rupees,
      tool: svc.tool || "",
      active: svc.active,
    });
    setShowServiceForm(true);
  };

  const handleServiceSubmit = async (e) => {
    e.preventDefault();
    setBanner({ type: "", text: "" });
    const payload = {
      ...serviceForm,
      duration_minutes: Number(serviceForm.duration_minutes),
      price_rupees: Number(serviceForm.price_rupees),
      tool: serviceForm.tool || null,
    };
    try {
      if (editingServiceId) {
        const updated = await apiRequest(`/api/admin/services/${editingServiceId}`, {
          method: "PATCH",
          body: payload,
        });
        setServices((prev) => prev.map((s) => (s.id === editingServiceId ? updated : s)));
        setBanner({ type: "success", text: `Updated service "${updated.name}".` });
      } else {
        const created = await apiRequest("/api/admin/services", {
          method: "POST",
          body: payload,
        });
        setServices((prev) => [...prev, created]);
        setBanner({ type: "success", text: `Created service "${created.name}".` });
      }
      setShowServiceForm(false);
    } catch (err) {
      setBanner({ type: "error", text: err.message });
    }
  };

  const toggleUserRole = async (targetUser) => {
    const nextRole = targetUser.role === "admin" ? "user" : "admin";
    setBanner({ type: "", text: "" });
    try {
      const updated = await apiRequest(`/api/admin/users/${targetUser.id}`, {
        method: "PATCH",
        body: { role: nextRole },
      });
      setUsers((prev) => prev.map((u) => (u.id === targetUser.id ? { ...u, role: updated.role } : u)));
      setBanner({ type: "success", text: `Updated ${updated.email} role to ${updated.role}.` });
    } catch (err) {
      setBanner({ type: "error", text: err.message });
    }
  };

  const handleCreateAstrologer = async (e) => {
    e.preventDefault();
    try {
      if (editingAstroId) {
        const updated = await apiRequest(`/api/admin/astrologers/${editingAstroId}`, {
          method: "PATCH",
          body: astroForm,
        });
        setAstrologers((prev) => prev.map((a) => (a.id === editingAstroId ? updated : a)));
        setEditingAstroId(null);
        setAstroForm({ name: "", role_title: "", bio: "", active: true });
        setBanner({ type: "success", text: `Updated consultant "${updated.name}".` });
      } else {
        const created = await apiRequest("/api/admin/astrologers", {
          method: "POST",
          body: astroForm,
        });
        setAstrologers((prev) => [...prev, created]);
        setAstroForm({ name: "", role_title: "", bio: "", active: true });
        setBanner({ type: "success", text: `Added consultant "${created.name}".` });
      }
    } catch (err) {
      setBanner({ type: "error", text: err.message });
    }
  };

  const toggleAstrologerActive = async (astro) => {
    try {
      const updated = await apiRequest(`/api/admin/astrologers/${astro.id}`, {
        method: "PATCH",
        body: {
          name: astro.name,
          role_title: astro.role_title,
          bio: astro.bio,
          active: !astro.active,
        },
      });
      setAstrologers((prev) => prev.map((a) => (a.id === astro.id ? updated : a)));
    } catch (err) {
      setBanner({ type: "error", text: err.message });
    }
  };

  const handleCreateTestimonial = async (e) => {
    e.preventDefault();
    try {
      await apiRequest("/api/admin/testimonials", { method: "POST", body: testForm });
      const ts = await apiRequest("/api/admin/testimonials");
      setTestimonials(ts.testimonials || []);
      setTestForm({ author_name: "", service_label: "", quote: "", published: true });
      setBanner({ type: "success", text: "Testimonial added." });
    } catch (err) {
      setBanner({ type: "error", text: err.message });
    }
  };

  const toggleTestimonialPublish = async (item) => {
    try {
      const res = await apiRequest(`/api/admin/testimonials/${item.id}`, {
        method: "PATCH",
        body: { published: !item.published },
      });
      setTestimonials((prev) => prev.map((t) => (t.id === item.id ? { ...t, published: res.published } : t)));
    } catch (err) {
      setBanner({ type: "error", text: err.message });
    }
  };

  const deleteTestimonial = async (id) => {
    try {
      await apiRequest(`/api/admin/testimonials/${id}`, { method: "DELETE" });
      setTestimonials((prev) => prev.filter((t) => t.id !== id));
    } catch (err) {
      setBanner({ type: "error", text: err.message });
    }
  };

  const filteredBookings =
    bookingFilter === "all" ? bookings : bookings.filter((b) => b.status === bookingFilter);

  return (
    <div className="container-page">
      <div className="dashboard-header">
        <div>
          <span className="section-label">STUDIO MANAGEMENT</span>
          <h1 className="inline-title">
            <ShieldCheck size={28} className="gold" /> Admin Dashboard
          </h1>
          <p className="muted-xs">Manage studio bookings, consultation services &amp; pricing, users, and practitioners.</p>
        </div>
      </div>

      {stats && (
        <div className="stats-strip admin-stats">
          <div className="mini-stat-card">
            <span className="muted-xs">Total Users</span>
            <strong>{stats.total_users}</strong>
          </div>
          <div className="mini-stat-card">
            <span className="muted-xs">Total Bookings</span>
            <strong>{stats.total_bookings}</strong>
          </div>
          <div className="mini-stat-card">
            <span className="muted-xs">Pending Approvals</span>
            <strong>{stats.bookings_by_status?.pending || 0}</strong>
          </div>
          <div className="mini-stat-card">
            <span className="muted-xs">Service Tier</span>
            <strong>ALL FREE</strong>
          </div>
          <div className="mini-stat-card">
            <span className="muted-xs">Active Services</span>
            <strong>{stats.active_services}</strong>
          </div>
        </div>
      )}

      {banner.text && (
        <div className={banner.type === "error" ? "error-banner" : "success-banner"} style={{ marginBottom: 18 }}>
          {banner.text}
        </div>
      )}

      <div className="segmented-tabs wide-tabs">
        <button type="button" className={`seg-btn ${tab === "bookings" ? "active" : ""}`} onClick={() => setTab("bookings")}>
          Bookings ({bookings.length})
        </button>
        <button type="button" className={`seg-btn ${tab === "services" ? "active" : ""}`} onClick={() => setTab("services")}>
          Free Services ({services.length})
        </button>
        <button type="button" className={`seg-btn ${tab === "users" ? "active" : ""}`} onClick={() => setTab("users")}>
          Users ({users.length})
        </button>
        <button type="button" className={`seg-btn ${tab === "studio" ? "active" : ""}`} onClick={() => setTab("studio")}>
          Astrologers &amp; Notes
        </button>
      </div>

      {loading ? (
        <div className="loading-state">Loading admin records...</div>
      ) : (
        <>
          {tab === "bookings" && (
            <div className="glass-panel">
              <div className="section-head-split" style={{ marginBottom: 16 }}>
                <h2>Booking Desk</h2>
                <select
                  className="compact-select"
                  value={bookingFilter}
                  onChange={(e) => setBookingFilter(e.target.value)}
                >
                  <option value="all">All statuses</option>
                  <option value="pending">Pending</option>
                  <option value="confirmed">Confirmed</option>
                  <option value="completed">Completed</option>
                  <option value="cancelled">Cancelled</option>
                </select>
              </div>

              {filteredBookings.length === 0 ? (
                <p className="muted-sm">No bookings match this filter.</p>
              ) : (
                <div className="table-scroll">
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>ID</th>
                        <th>Client</th>
                        <th>Service</th>
                        <th>Appointment</th>
                        <th>Details / Notes</th>
                        <th>Status</th>
                      </tr>
                    </thead>
                    <tbody>
                      {filteredBookings.map((b) => (
                        <tr key={b.id}>
                          <td>#{b.id}</td>
                          <td>
                            <strong>{b.user.name}</strong>
                            <div className="muted-xs">{b.user.email}</div>
                          </td>
                          <td>
                            {b.service.name}
                            <div className="muted-xs">FREE</div>
                          </td>
                          <td>{b.starts_at_label}</td>
                          <td>
                            {b.astrologer && <div className="muted-xs">Astrologer: {b.astrologer.name}</div>}
                            {b.birth_profile && (
                              <div className="muted-xs">
                                Birth: {b.birth_profile.birth_date} {b.birth_profile.birth_time} ({b.birth_profile.location_name})
                              </div>
                            )}
                            {b.notes && <div className="muted-xs">&ldquo;{b.notes}&rdquo;</div>}
                          </td>
                          <td>
                            <select
                              className={`status-select status-${b.status}`}
                              value={b.status}
                              onChange={(e) => updateBookingStatus(b.id, e.target.value)}
                            >
                              <option value="pending">pending</option>
                              <option value="confirmed">confirmed</option>
                              <option value="completed">completed</option>
                              <option value="cancelled">cancelled</option>
                            </select>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          )}

          {tab === "services" && (
            <div className="stack-gap">
              <div className="section-head-split" style={{ marginBottom: 4 }}>
                <h2>Manage Services &amp; Pricing</h2>
                <button type="button" className="primary-btn compact-btn" onClick={openNewService}>
                  <Plus size={15} /> Add New Service
                </button>
              </div>

              {showServiceForm && (
                <form className="glass-panel cosmic-form" onSubmit={handleServiceSubmit}>
                  <h3>{editingServiceId ? "Edit Service" : "Create New Service"}</h3>
                  <div className="form-grid-2">
                    <div className="field">
                      <label>Service Name</label>
                      <input
                        type="text"
                        required
                        minLength={3}
                        value={serviceForm.name}
                        onChange={(e) => setServiceForm({ ...serviceForm, name: e.target.value })}
                      />
                    </div>
                    <div className="field">
                      <label>URL Slug (e.g., transit-review)</label>
                      <input
                        type="text"
                        required
                        minLength={3}
                        value={serviceForm.slug}
                        onChange={(e) => setServiceForm({ ...serviceForm, slug: e.target.value })}
                      />
                    </div>
                    <div className="field">
                      <label>Duration (minutes)</label>
                      <input
                        type="number"
                        min={15}
                        max={180}
                        required
                        value={serviceForm.duration_minutes}
                        onChange={(e) => setServiceForm({ ...serviceForm, duration_minutes: e.target.value })}
                      />
                    </div>
                    <div className="field">
                      <label>Pricing Tier</label>
                      <input type="text" value="FREE (₹0 — All services complimentary)" disabled />
                    </div>
                    <div className="field">
                      <label>Linked Free Tool</label>
                      <select
                        value={serviceForm.tool}
                        onChange={(e) => setServiceForm({ ...serviceForm, tool: e.target.value })}
                      >
                        <option value="">None</option>
                        <option value="birth-chart">birth-chart</option>
                        <option value="compatibility">compatibility</option>
                        <option value="numerology">numerology</option>
                      </select>
                    </div>
                    <div className="field" style={{ justifyContent: "flex-end" }}>
                      <label className="checkbox-label">
                        <input
                          type="checkbox"
                          checked={serviceForm.active}
                          onChange={(e) => setServiceForm({ ...serviceForm, active: e.target.checked })}
                        />
                        <span>Active (visible for public booking)</span>
                      </label>
                    </div>
                  </div>
                  <div className="field">
                    <label>Short Summary (min 10 chars)</label>
                    <input
                      type="text"
                      required
                      minLength={10}
                      maxLength={240}
                      value={serviceForm.summary}
                      onChange={(e) => setServiceForm({ ...serviceForm, summary: e.target.value })}
                    />
                  </div>
                  <div className="field">
                    <label>Full Description (min 20 chars)</label>
                    <textarea
                      rows={3}
                      required
                      minLength={20}
                      value={serviceForm.description}
                      onChange={(e) => setServiceForm({ ...serviceForm, description: e.target.value })}
                    />
                  </div>
                  <div className="hero-buttons">
                    <button type="submit" className="primary-btn compact-btn">
                      {editingServiceId ? "Save Changes" : "Create Service"}
                    </button>
                    <button type="button" className="secondary-btn compact-btn" onClick={() => setShowServiceForm(false)}>
                      Cancel
                    </button>
                  </div>
                </form>
              )}

              <div className="glass-panel table-scroll">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Name</th>
                      <th>Slug</th>
                      <th>Duration</th>
                      <th>Price</th>
                      <th>Status</th>
                      <th>Action</th>
                    </tr>
                  </thead>
                  <tbody>
                    {services.map((s) => (
                      <tr key={s.id}>
                        <td><strong>{s.name}</strong></td>
                        <td><code>{s.slug}</code></td>
                        <td>{s.duration_minutes}m</td>
                        <td><span className="free-tag">FREE</span></td>
                        <td>
                          <span className={`status-pill ${s.active ? "status-confirmed" : "status-cancelled"}`}>
                            {s.active ? "Active" : "Hidden"}
                          </span>
                        </td>
                        <td>
                          <button type="button" className="secondary-btn compact-btn" onClick={() => openEditService(s)}>
                            <Edit3 size={13} /> Edit
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {tab === "users" && (
            <div className="glass-panel table-scroll">
              <h2>Registered Accounts</h2>
              <table className="data-table" style={{ marginTop: 14 }}>
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>Name</th>
                    <th>Email</th>
                    <th>Birth Profiles</th>
                    <th>Bookings</th>
                    <th>Role</th>
                    <th>Manage</th>
                  </tr>
                </thead>
                <tbody>
                  {users.map((u) => (
                    <tr key={u.id}>
                      <td>#{u.id}</td>
                      <td><strong>{u.name}</strong></td>
                      <td>{u.email}</td>
                      <td>{u.birth_profile_count}</td>
                      <td>{u.booking_count}</td>
                      <td>
                        <span className={`status-pill ${u.role === "admin" ? "status-confirmed" : "status-pending"}`}>
                          {u.role}
                        </span>
                      </td>
                      <td>
                        <button
                          type="button"
                          className="secondary-btn compact-btn"
                          disabled={u.id === user.id}
                          onClick={() => toggleUserRole(u)}
                        >
                          {u.role === "admin" ? "Make User" : "Promote Admin"}
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {tab === "studio" && (
            <div className="two-col-showcase">
              <div className="glass-panel">
                <h2>Astrologers</h2>
                <div className="stack-gap" style={{ margin: "14px 0 22px" }}>
                  {astrologers.map((a) => (
                    <div className="glass-card" key={a.id}>
                      <div className="section-head-split" style={{ marginBottom: 6 }}>
                        <strong>{a.name}</strong>
                        <div className="booking-row-actions">
                          <button
                            type="button"
                            className="secondary-btn compact-btn"
                            onClick={() => {
                              setEditingAstroId(a.id);
                              setAstroForm({
                                name: a.name,
                                role_title: a.role_title,
                                bio: a.bio,
                                active: a.active,
                              });
                            }}
                          >
                            <Edit3 size={13} /> Edit
                          </button>
                          <button type="button" className="secondary-btn compact-btn" onClick={() => toggleAstrologerActive(a)}>
                            {a.active ? "Active" : "Inactive"}
                          </button>
                        </div>
                      </div>
                      <p className="muted-xs">{a.role_title}</p>
                      <p className="muted-sm">{a.bio}</p>
                    </div>
                  ))}
                </div>
                <form className="cosmic-form" onSubmit={handleCreateAstrologer}>
                  <h3>{editingAstroId ? "Edit Consultant" : "Add Consultant"}</h3>
                  <div className="field">
                    <label>Name</label>
                    <input
                      type="text"
                      required
                      minLength={2}
                      value={astroForm.name}
                      onChange={(e) => setAstroForm({ ...astroForm, name: e.target.value })}
                    />
                  </div>
                  <div className="field">
                    <label>Role Title</label>
                    <input
                      type="text"
                      required
                      minLength={2}
                      value={astroForm.role_title}
                      onChange={(e) => setAstroForm({ ...astroForm, role_title: e.target.value })}
                    />
                  </div>
                  <div className="field">
                    <label>Bio (min 20 chars)</label>
                    <textarea
                      rows={2}
                      required
                      minLength={20}
                      value={astroForm.bio}
                      onChange={(e) => setAstroForm({ ...astroForm, bio: e.target.value })}
                    />
                  </div>
                  <div className="hero-buttons">
                    <button type="submit" className="primary-btn compact-btn">
                      {editingAstroId ? "Save Consultant" : "Add Consultant"}
                    </button>
                    {editingAstroId && (
                      <button
                        type="button"
                        className="secondary-btn compact-btn"
                        onClick={() => {
                          setEditingAstroId(null);
                          setAstroForm({ name: "", role_title: "", bio: "", active: true });
                        }}
                      >
                        Cancel
                      </button>
                    )}
                  </div>
                </form>
              </div>

              <div className="glass-panel">
                <h2>Client Testimonials</h2>
                <div className="stack-gap" style={{ margin: "14px 0 22px" }}>
                  {testimonials.map((t) => (
                    <div className="glass-card" key={t.id}>
                      <div className="section-head-split" style={{ marginBottom: 6 }}>
                        <strong>{t.author_name} · <small>{t.service_label}</small></strong>
                        <div className="booking-row-actions">
                          <button type="button" className="secondary-btn compact-btn" onClick={() => toggleTestimonialPublish(t)}>
                            {t.published ? "Published" : "Draft"}
                          </button>
                          <button type="button" className="danger-btn compact-btn" onClick={() => deleteTestimonial(t.id)}>
                            <Trash2 size={13} />
                          </button>
                        </div>
                      </div>
                      <p className="muted-sm">&ldquo;{t.quote}&rdquo;</p>
                    </div>
                  ))}
                </div>
                <form className="cosmic-form" onSubmit={handleCreateTestimonial}>
                  <h3>Add Client Note</h3>
                  <div className="field">
                    <label>Author Name</label>
                    <input
                      type="text"
                      required
                      minLength={2}
                      value={testForm.author_name}
                      onChange={(e) => setTestForm({ ...testForm, author_name: e.target.value })}
                    />
                  </div>
                  <div className="field">
                    <label>Service Label</label>
                    <input
                      type="text"
                      required
                      minLength={2}
                      value={testForm.service_label}
                      onChange={(e) => setTestForm({ ...testForm, service_label: e.target.value })}
                    />
                  </div>
                  <div className="field">
                    <label>Quote (min 10 chars)</label>
                    <textarea
                      rows={2}
                      required
                      minLength={10}
                      value={testForm.quote}
                      onChange={(e) => setTestForm({ ...testForm, quote: e.target.value })}
                    />
                  </div>
                  <button type="submit" className="primary-btn compact-btn">Save Testimonial</button>
                </form>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}
