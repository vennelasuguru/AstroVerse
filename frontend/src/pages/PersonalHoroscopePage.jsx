import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Clock,
  Compass,
  MessageSquareText,
  Moon,
  Orbit,
  RefreshCw,
  Sparkles,
  UserCheck,
} from "lucide-react";
import { apiRequest } from "../api";
import { useAuth } from "../context/AuthContext";
import BirthDetailsForm from "../components/BirthDetailsForm";

export default function PersonalHoroscopePage() {
  const { user } = useAuth();
  const [profiles, setProfiles] = useState([]);
  const [selectedProfileId, setSelectedProfileId] = useState("");
  const [showCustomForm, setShowCustomForm] = useState(false);

  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState("");
  const [planetTab, setPlanetTab] = useState("transit"); // "transit" | "natal"

  const fetchHoroscopeForProfile = useCallback(async (profileId, isRefresh = false) => {
    if (isRefresh) {
      setRefreshing(true);
    } else {
      setLoading(true);
    }
    setError("");
    try {
      const res = profileId
        ? await apiRequest("/api/personal-horoscope", {
            method: "POST",
            body: { birth_profile_id: Number(profileId), refresh: isRefresh },
          })
        : await apiRequest("/api/personal-horoscope");
      setData(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    let active = true;
    setProfiles([]);
    setSelectedProfileId("");
    setData(null);
    setError("");
    setShowCustomForm(false);

    if (!user) {
      return () => {
        active = false;
      };
    }

    setLoading(true);
    apiRequest("/api/me/birth-profiles")
      .then((res) => {
        if (!active) return;
        const list = res.profiles || [];
        setProfiles(list);
        if (list.length > 0) {
          const defaultId = String(list[0].id);
          setSelectedProfileId(defaultId);
        } else {
          fetchHoroscopeForProfile(null, false);
        }
      })
      .catch((err) => {
        if (active) {
          setError(err.message);
          setLoading(false);
        }
      });

    return () => {
      active = false;
    };
  }, [user?.id, fetchHoroscopeForProfile]);

  useEffect(() => {
    if (!user || !selectedProfileId) return;
    fetchHoroscopeForProfile(selectedProfileId, false);
  }, [user, selectedProfileId, fetchHoroscopeForProfile]);

  const handleRefresh = () => {
    if (!selectedProfileId && profiles.length === 0) {
      fetchHoroscopeForProfile(null, true);
      return;
    }
    fetchHoroscopeForProfile(selectedProfileId, true);
  };

  const handleCustomBirthSubmit = async (birthPayload) => {
    setLoading(true);
    setError("");
    try {
      const res = await apiRequest("/api/personal-horoscope", {
        method: "POST",
        body: { birth: birthPayload, refresh: true },
      });
      setData(res);
      if (res.saved_profile) {
        setProfiles((prev) => [res.saved_profile, ...prev]);
        setSelectedProfileId(String(res.saved_profile.id));
        setShowCustomForm(false);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const summary = data?.profile_summary;
  const fav = data?.favorable_influences;
  const liveSky = data?.live_sky;
  const transitPlanets = data?.current_planetary_positions || [];
  const natalPlanets = data?.natal_planetary_positions || [];

  return (
    <div className="container-page">
      <div className="page-header">
        <span className="section-label">INDIVIDUAL NATAL CHART ANALYSIS</span>
        <h1>Personal Horoscope</h1>
        <p>
          Genuinely individualized daily horoscope and chart insights calculated from your saved birth profile,
          NASA JPL DE421 ephemeris, Lahiri Chitrapaksha ayanamsa, Vimshottari Dasha, and live planetary transits.
        </p>
      </div>

      <div className="glass-panel" style={{ marginBottom: 24 }}>
        <div className="panel-title-row">
          <div>
            <h2>{profiles.length > 0 ? "Your Birth Profile" : "Birth Profile Status"}</h2>
            <p className="muted-xs">
              {profiles.length > 0
                ? `Showing personalized horoscope for ${user?.name || "your account"} using your saved birth details.`
                : "Your account does not have saved birth details yet. Complete your profile to unlock your personalized horoscope."}
            </p>
          </div>

          <div className="hero-buttons" style={{ marginTop: 0 }}>
            {profiles.length > 0 && (
              <select
                className="compact-select"
                aria-label="Select your saved birth profile"
                value={selectedProfileId}
                onChange={(e) => {
                  setSelectedProfileId(e.target.value);
                  setShowCustomForm(false);
                }}
              >
                {profiles.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.full_name || p.label} ({p.birth_date} · {p.location_name})
                  </option>
                ))}
              </select>
            )}
            {profiles.length > 0 && (
              <button
                type="button"
                className="primary-btn compact-btn"
                onClick={handleRefresh}
                disabled={loading || refreshing}
              >
                <RefreshCw size={15} />
                <span>{refreshing ? "Refreshing..." : "Refresh Horoscope"}</span>
              </button>
            )}
            <Link to="/profile" className="secondary-btn compact-btn">
              <UserCheck size={15} /> {profiles.length > 0 ? "Manage Profile" : "Complete Profile"}
            </Link>
            {profiles.length > 0 && (
              <button
                type="button"
                className="secondary-btn compact-btn"
                onClick={() => setShowCustomForm((prev) => !prev)}
              >
                {showCustomForm ? "Hide Form" : "Test Another Chart"}
              </button>
            )}
          </div>
        </div>

        {showCustomForm && (
          <div style={{ marginTop: 18 }}>
            <BirthDetailsForm
              onSubmit={handleCustomBirthSubmit}
              submitLabel={profiles.length === 0 ? "Save Profile & Generate Horoscope" : "Calculate Horoscope"}
              loading={loading}
              allowSave={true}
              defaultSave={profiles.length === 0}
              emptyDefaults={profiles.length === 0}
              savedProfiles={profiles}
            />
          </div>
        )}
      </div>

      {error && <div className="error-banner" style={{ marginBottom: 20 }}>{error}</div>}
      {loading && <div className="loading-state">Computing your Personal Horoscope from NASA JPL DE421...</div>}

      {!loading && data && data.status === "chart_required" && (
        <div className="glass-panel">
          <div className="info-banner" style={{ marginBottom: 16 }}>
            <strong>Birth Details Required:</strong> {data.reason}
          </div>
          <p className="muted-sm" style={{ marginBottom: 16 }}>
            To avoid generic or inaccurate predictions, AstroVerse requires your <strong>Full Name</strong>,{" "}
            <strong>Date of Birth</strong>, <strong>Exact Birth Time</strong>, <strong>Birth Place</strong>, and optional{" "}
            <strong>Gender</strong> before generating a Personal Horoscope.
          </p>
          <div className="hero-buttons">
            <Link to="/profile" className="primary-btn compact-btn">
              <UserCheck size={15} /> Complete Your Profile
            </Link>
            <button
              type="button"
              className="secondary-btn compact-btn"
              onClick={() => setShowCustomForm(true)}
            >
              <Sparkles size={15} /> Enter &amp; Save Birth Details Here
            </button>
          </div>
        </div>
      )}

      {!loading && data && data.status === "unavailable" && (
        <div className="error-banner">{data.reason}</div>
      )}

      {!loading && data && data.status === "calculated" && summary && (
        <div className="stack-gap">
          <div className="glass-panel">
            <div className="section-head-split" style={{ marginBottom: 14 }}>
              <div>
                <span className="section-label">PERSONALIZED NATAL &amp; TRANSIT BASIS</span>
                <h2>{summary.full_name}</h2>
                <p className="muted-xs">
                  <strong>DOB:</strong> {summary.birth_date} at {summary.birth_time} ·{" "}
                  <strong>Place:</strong> {summary.location_name} ({summary.latitude}°, {summary.longitude}° · {summary.timezone}
                  {summary.utc_offset_label ? ` ${summary.utc_offset_label}` : ""})
                  {summary.gender ? (
                    <>
                      {" "}· <strong>Gender:</strong> {summary.gender}
                    </>
                  ) : null}
                </p>
                <p className="muted-xs" style={{ marginTop: 4 }}>
                  Calculated for {data.calculated_date_local} · Updated {new Date(data.calculated_at_utc).toLocaleTimeString()} ·{" "}
                  {summary.ayanamsa}
                </p>
              </div>
              <div className="hero-buttons" style={{ marginTop: 0 }}>
                <button
                  type="button"
                  className="secondary-btn compact-btn"
                  onClick={handleRefresh}
                  disabled={refreshing}
                >
                  <RefreshCw size={15} /> {refreshing ? "Refreshing..." : "Refresh Horoscope"}
                </button>
                <Link to="/ai-chat" className="secondary-btn compact-btn">
                  <MessageSquareText size={15} /> Ask AI Chat
                </Link>
              </div>
            </div>

            <div className="summary-cards-3" style={{ marginBottom: 12 }}>
              <div className="mini-stat-card">
                <span className="muted-xs">Lagna (Ascendant)</span>
                <strong>{summary.lagna}</strong>
                <small>{summary.lagna_detail || summary.ayanamsa}</small>
              </div>
              <div className="mini-stat-card">
                <span className="muted-xs">Janma Rashi (Moon Sign)</span>
                <strong>{summary.rashi}</strong>
                <small>{summary.rashi_detail}</small>
              </div>
              <div className="mini-stat-card">
                <span className="muted-xs">Janma Nakshatra &amp; Pada</span>
                <strong>{summary.nakshatra}</strong>
                <small>
                  Lord: {summary.nakshatra_lord}
                  {summary.tara_bala?.name ? ` · ${summary.tara_bala.name} (${summary.tara_bala.quality})` : ""}
                </small>
              </div>
            </div>

            <div className="summary-cards-3" style={{ marginBottom: 0 }}>
              <div className="mini-stat-card">
                <span className="muted-xs">Current Vimshottari Dasha</span>
                <strong>
                  {summary.current_dasha.mahadasha} – {summary.current_dasha.antardasha}
                </strong>
                <small>
                  Antardasha: {summary.current_dasha.antardasha_start} → {summary.current_dasha.antardasha_end}
                </small>
              </div>
              <div className="mini-stat-card">
                <span className="muted-xs">Today&apos;s Chandra Bala (Moon Transit)</span>
                <strong>{summary.chandra_bala?.status || "Calculated"}</strong>
                <small>
                  {summary.chandra_bala?.transit_moon_rashi} · House {summary.chandra_bala?.house_from_moon} from Rashi / House{" "}
                  {summary.chandra_bala?.house_from_lagna} from Lagna
                </small>
              </div>
              <div className="mini-stat-card">
                <span className="muted-xs">Live Lunar Panchang (DE421)</span>
                <strong>{liveSky?.lunar?.phase || "Calculated"}</strong>
                <small>
                  {liveSky?.lunar ? `${liveSky.lunar.paksha} · Tithi ${liveSky.lunar.tithi_number} (${liveSky.lunar.illumination_percent}%)` : ""}
                </small>
              </div>
            </div>
          </div>

          <div className="prediction-grid-2">
            {data.sections.map((sec) => (
              <article
                className="prediction-card"
                key={sec.key}
                style={sec.key === "daily_horoscope" ? { gridColumn: "1 / -1" } : undefined}
              >
                <div className="inline-title">
                  <Sparkles size={17} className="gold" />
                  <h3>{sec.title}</h3>
                </div>
                <div className="prediction-basis">{sec.basis}</div>
                <p className="reading-body" style={{ fontSize: 14.2 }}>{sec.prediction}</p>
              </article>
            ))}
          </div>

          {fav && (
            <div className="glass-panel">
              <div className="section-head-split" style={{ marginBottom: 14 }}>
                <div>
                  <span className="section-label">TIMING &amp; PLANETARY ALIGNMENT</span>
                  <h2>Favorable Time &amp; Planetary Influences Today</h2>
                  <p className="muted-xs">
                    Vara (Day Lord): <strong>{fav.vara_lord}</strong> · Sunrise: {fav.sunrise} · Solar Noon: {fav.solar_noon} ·
                    Sunset: {fav.sunset} ({fav.timezone_label})
                  </p>
                </div>
                <div className="badge-row">
                  {fav.favorable_days?.length > 0 && (
                    <span className="badge">Favorable Days: {fav.favorable_days.join(", ")}</span>
                  )}
                  {fav.favorable_colors?.length > 0 && (
                    <span className="badge">Colors: {fav.favorable_colors.slice(0, 2).join(" · ")}</span>
                  )}
                </div>
              </div>

              <div className="summary-cards-3" style={{ marginBottom: 16 }}>
                {fav.windows?.map((w, idx) => (
                  <div className="mini-stat-card" key={`${w.label}-${idx}`}>
                    <span className="muted-xs">
                      <Clock size={12} style={{ verticalAlign: "middle", marginRight: 4 }} />
                      {w.label}
                    </span>
                    <strong>{w.window}</strong>
                    <small>{w.reason}</small>
                  </div>
                ))}
              </div>

              <div className="prediction-grid-2">
                <div className="glass-card">
                  <h3>Supportive Planetary Influences</h3>
                  {fav.benefic_transits?.length > 0 ? (
                    <div className="chip-row" style={{ marginTop: 10 }}>
                      {fav.benefic_transits.map((item) => (
                        <span className="chip-btn" key={item}>{item}</span>
                      ))}
                    </div>
                  ) : (
                    <p className="muted-sm" style={{ marginTop: 8 }}>
                      Favorable Grahas for your Lagna: {fav.favorable_grahas?.join(", ")}.
                    </p>
                  )}
                </div>
                <div className="glass-card">
                  <h3>Active Transit Graha Drishti (Aspects)</h3>
                  {fav.active_drishti?.length > 0 ? (
                    <div className="chip-row" style={{ marginTop: 10 }}>
                      {fav.active_drishti.map((item) => (
                        <span className="chip-btn" key={item}>{item}</span>
                      ))}
                    </div>
                  ) : (
                    <p className="muted-sm" style={{ marginTop: 8 }}>
                      No major transit aspects hitting natal planets closely today.
                    </p>
                  )}
                </div>
              </div>
            </div>
          )}

          <div className="glass-panel">
            <div className="section-head-split" style={{ marginBottom: 14 }}>
              <div>
                <span className="section-label">NASA JPL DE421 · LAHIRI CHITRAPAKSHA AYANAMSA</span>
                <h2>
                  {planetTab === "transit"
                    ? "Current Planetary Positions & Your Chart Houses"
                    : "Your Natal Birth Chart Planetary Positions"}
                </h2>
                <p className="muted-xs">
                  {planetTab === "transit"
                    ? `Live sidereal longitudes computed at ${liveSky?.timestamp_utc || data.calculated_at_utc} mapped to your ${summary.lagna} Lagna & ${summary.rashi} Rashi.`
                    : `Birth chart sidereal longitudes for ${summary.full_name} (${summary.birth_date} at ${summary.birth_time}).`}
                </p>
              </div>
              <div className="segmented-tabs">
                <button
                  type="button"
                  className={`seg-btn ${planetTab === "transit" ? "active" : ""}`}
                  onClick={() => setPlanetTab("transit")}
                >
                  <Moon size={15} /> Current Transits ({transitPlanets.length})
                </button>
                <button
                  type="button"
                  className={`seg-btn ${planetTab === "natal" ? "active" : ""}`}
                  onClick={() => setPlanetTab("natal")}
                >
                  <Compass size={15} /> Natal Chart ({natalPlanets.length})
                </button>
              </div>
            </div>

            {planetTab === "transit" ? (
              <div className="table-scroll">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Graha</th>
                      <th>Current Rashi</th>
                      <th>Degree</th>
                      <th>Nakshatra (Pada)</th>
                      <th>From Lagna</th>
                      <th>From Rashi</th>
                      <th>Gochara</th>
                      <th>Personalized Influence</th>
                    </tr>
                  </thead>
                  <tbody>
                    {transitPlanets.map((p) => (
                      <tr key={p.name}>
                        <td>
                          <strong>{p.vedic_name}</strong>
                          {p.retrograde && p.name !== "Rahu" && p.name !== "Ketu" && (
                            <span className="retro-badge">R</span>
                          )}
                        </td>
                        <td>{p.sidereal_sign}</td>
                        <td>{p.degree}° {String(p.arcminute).padStart(2, "0")}&apos;</td>
                        <td>{p.nakshatra} ({p.pada})</td>
                        <td>House {p.house_from_lagna}</td>
                        <td>House {p.house_from_moon}</td>
                        <td>
                          <span className="badge">{p.gochara_status}</span>
                        </td>
                        <td style={{ minWidth: 240, fontSize: 13 }}>{p.influence}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className="table-scroll">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Graha</th>
                      <th>Natal Rashi</th>
                      <th>Degree</th>
                      <th>House</th>
                      <th>Nakshatra (Pada)</th>
                      <th>D9 Navamsa</th>
                    </tr>
                  </thead>
                  <tbody>
                    {natalPlanets.map((p) => (
                      <tr key={p.name}>
                        <td>
                          <strong>{p.vedic_name}</strong>
                          {p.retrograde && p.name !== "Rahu" && p.name !== "Ketu" && (
                            <span className="retro-badge">R</span>
                          )}
                        </td>
                        <td>{p.sidereal_sign}</td>
                        <td>{p.degree}° {String(p.arcminute).padStart(2, "0")}&apos;</td>
                        <td>House {p.house ?? "—"}</td>
                        <td>{p.nakshatra} ({p.pada})</td>
                        <td>{p.navamsa_sign || "—"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>

          <div className="disclaimer-box">
            <p>{data.disclaimer}</p>
            <p style={{ marginTop: 6 }}>
              Want to inspect the South Indian Rashi &amp; Navamsa charts directly?{" "}
              <Link to="/kundli" className="inline-link"><Orbit size={13} /> Open Birth Kundli</Link>
            </p>
          </div>
        </div>
      )}
    </div>
  );
}
