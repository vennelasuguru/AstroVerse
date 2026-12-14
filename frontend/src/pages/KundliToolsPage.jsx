import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { Compass, Hash, Orbit, Printer, Sparkles, Sun } from "lucide-react";
import { apiRequest } from "../api";
import { useAuth } from "../context/AuthContext";
import BirthDetailsForm from "../components/BirthDetailsForm";
import KundliDiagram from "../components/KundliDiagram";
import WesternWheel from "../components/WesternWheel";

export default function KundliToolsPage() {
  const { user } = useAuth();
  const [searchParams, setSearchParams] = useSearchParams();
  const initialTab = searchParams.get("tab") || "chart";
  const [activeTab, setActiveTab] = useState(
    ["chart", "compatibility", "numerology"].includes(initialTab) ? initialTab : "chart"
  );

  // Chart / Kundli state
  const [savedProfiles, setSavedProfiles] = useState([]);
  const [prefill, setPrefill] = useState(null);
  const [chartResult, setChartResult] = useState(null);
  const [chartView, setChartView] = useState("vedic"); // "vedic" | "western"
  const [kundliSubChart, setKundliSubChart] = useState("rashi"); // "rashi" | "navamsa"
  const [expandedDasha, setExpandedDasha] = useState(null);
  const [chartLoading, setChartLoading] = useState(false);
  const [chartError, setChartError] = useState("");
  const [savedNotice, setSavedNotice] = useState("");

  // Compatibility state
  const [compMode, setCompMode] = useState("ashtakoota"); // "ashtakoota" | "sun"
  const [compForm, setCompForm] = useState({
    name_a: "",
    birth_date_a: "1996-03-25",
    name_b: "",
    birth_date_b: "1997-11-12",
  });
  const [compResult, setCompResult] = useState(null);
  const [compLoading, setCompLoading] = useState(false);
  const [compError, setCompError] = useState("");

  // Ashtakoota Kundli Matching state
  const [matchA, setMatchA] = useState({
    label: "Partner A",
    birth_date: "1996-03-25",
    birth_time: "08:15",
    location_name: "Mumbai",
  });
  const [matchB, setMatchB] = useState({
    label: "Partner B",
    birth_date: "1997-11-12",
    birth_time: "14:40",
    location_name: "New Delhi",
  });
  const [cityOptions, setCityOptions] = useState([]);
  const [matchResult, setMatchResult] = useState(null);
  const [matchLoading, setMatchLoading] = useState(false);
  const [matchError, setMatchError] = useState("");

  // Numerology state
  const [numDate, setNumDate] = useState("1998-05-14");
  const [numResult, setNumResult] = useState(null);
  const [numLoading, setNumLoading] = useState(false);
  const [numError, setNumError] = useState("");

  useEffect(() => {
    apiRequest("/api/locations?q=", { token: "" })
      .then((res) => setCityOptions(res.locations || []))
      .catch(() => {});
  }, []);

  useEffect(() => {
    const t = searchParams.get("tab");
    if (t && ["chart", "compatibility", "numerology"].includes(t)) {
      setActiveTab(t);
    }
  }, [searchParams]);

  useEffect(() => {
    if (!user) {
      setSavedProfiles([]);
      return;
    }
    apiRequest("/api/me/birth-profiles")
      .then((res) => setSavedProfiles(res.profiles || []))
      .catch(() => {});
  }, [user]);

  useEffect(() => {
    const profileId = searchParams.get("profileId");
    if (profileId && savedProfiles.length > 0) {
      const match = savedProfiles.find((p) => String(p.id) === String(profileId));
      if (match) setPrefill(match);
    }
  }, [searchParams, savedProfiles]);

  const switchTab = (tab) => {
    setActiveTab(tab);
    setSearchParams({ tab });
  };

  const handleChartSubmit = async (payload) => {
    setChartLoading(true);
    setChartError("");
    setSavedNotice("");
    try {
      const res = await apiRequest("/api/chart", { method: "POST", body: payload });
      setChartResult(res);
      if (res.saved_profile) {
        setSavedProfiles((prev) => [res.saved_profile, ...prev]);
        setSavedNotice("Birth details and Kundli report saved to your dashboard.");
      }
    } catch (err) {
      setChartError(err.message);
    } finally {
      setChartLoading(false);
    }
  };

  const handleCompSubmit = async (e) => {
    e.preventDefault();
    setCompLoading(true);
    setCompError("");
    try {
      const res = await apiRequest("/api/compatibility", {
        method: "POST",
        body: {
          birth_date_a: compForm.birth_date_a,
          birth_date_b: compForm.birth_date_b,
          name_a: compForm.name_a.trim() || null,
          name_b: compForm.name_b.trim() || null,
        },
        token: "",
      });
      setCompResult(res);
    } catch (err) {
      setCompError(err.message);
    } finally {
      setCompLoading(false);
    }
  };

  const handleMatchSubmit = async (e) => {
    e.preventDefault();
    setMatchLoading(true);
    setMatchError("");
    try {
      const res = await apiRequest("/api/compatibility/kundli", {
        method: "POST",
        body: { person_a: matchA, person_b: matchB },
        token: "",
      });
      setMatchResult(res);
    } catch (err) {
      setMatchError(err.message);
    } finally {
      setMatchLoading(false);
    }
  };

  const handleNumSubmit = async (e) => {
    e.preventDefault();
    setNumLoading(true);
    setNumError("");
    try {
      const res = await apiRequest("/api/numerology", {
        method: "POST",
        body: { birth_date: numDate },
        token: "",
      });
      setNumResult(res);
    } catch (err) {
      setNumError(err.message);
    } finally {
      setNumLoading(false);
    }
  };

  const chart = chartResult?.chart;
  const vedic = chart?.vedic;

  return (
    <div className="container-page">
      <div className="page-header">
        <span className="section-label">COSMIC CALCULATORS</span>
        <h1>Kundli, Birth Chart &amp; Astrology Tools</h1>
        <p>
          Calculate real planetary longitudes using NASA JPL DE421 ephemeris data, generate your
          Vedic Sidereal Kundli &amp; Western Tropical chart, or explore compatibility and life-path numerology.
        </p>
      </div>

      <div className="segmented-tabs wide-tabs">
        <button
          type="button"
          className={`seg-btn ${activeTab === "chart" ? "active" : ""}`}
          onClick={() => switchTab("chart")}
        >
          <Orbit size={16} /> Kundli &amp; Birth Chart
        </button>
        <button
          type="button"
          className={`seg-btn ${activeTab === "compatibility" ? "active" : ""}`}
          onClick={() => switchTab("compatibility")}
        >
          <Compass size={16} /> Compatibility
        </button>
        <button
          type="button"
          className={`seg-btn ${activeTab === "numerology" ? "active" : ""}`}
          onClick={() => switchTab("numerology")}
        >
          <Hash size={16} /> Numerology
        </button>
      </div>

      {activeTab === "chart" && (
        <div className="tool-section">
          <div className="glass-panel">
            <div className="panel-title-row">
              <div>
                <h2>Enter Birth Details</h2>
                <p className="muted-xs">
                  Provide exact date, local birth time, and birthplace to compute your Kundli &amp; Natal Chart.
                </p>
              </div>
              {!user && (
                <Link to="/login?redirect=/kundli" className="secondary-btn compact-btn">
                  Sign in to save charts
                </Link>
              )}
            </div>

            <BirthDetailsForm
              onSubmit={handleChartSubmit}
              loading={chartLoading}
              allowSave={Boolean(user)}
              savedProfiles={savedProfiles}
              initialValues={prefill}
            />

            {chartError && <div className="error-banner" style={{ marginTop: 16 }}>{chartError}</div>}
            {savedNotice && <div className="success-banner" style={{ marginTop: 16 }}>{savedNotice}</div>}
          </div>

          {chartResult && (
            <div className="glass-panel results-panel">
              {chart.status !== "calculated" ? (
                <div className="error-banner">{chart.reason}</div>
              ) : (
                <>
                  <div className="results-header">
                    <div>
                      <span className="section-label">GENERATED REPORT</span>
                      <h2>
                        {chartResult.birth.full_name ? `${chartResult.birth.full_name} · ` : ""}
                        {chartResult.birth.location_name} · {chartResult.birth.birth_date} at {chartResult.birth.birth_time}
                      </h2>
                      <p className="muted-xs">
                        Coords: {chartResult.birth.latitude}°, {chartResult.birth.longitude}° ({chartResult.birth.timezone}{" "}
                        {chartResult.birth.utc_offset_label ? `· ${chartResult.birth.utc_offset_label}` : ""}) · UTC: {chart.utc}
                      </p>
                    </div>
                    <div className="segmented-tabs">
                      <button
                        type="button"
                        className={`seg-btn ${chartView === "vedic" ? "active" : ""}`}
                        onClick={() => setChartView("vedic")}
                      >
                        <Orbit size={15} /> Vedic Kundli (Sidereal)
                      </button>
                      <button
                        type="button"
                        className={`seg-btn ${chartView === "western" ? "active" : ""}`}
                        onClick={() => setChartView("western")}
                      >
                        <Sun size={15} /> Western Chart (Tropical)
                      </button>
                      <button
                        type="button"
                        className="seg-btn no-print"
                        onClick={() => window.print()}
                        title="Print or save report as PDF"
                      >
                        <Printer size={15} /> Print
                      </button>
                    </div>
                  </div>

                  {chartView === "vedic" && vedic && (
                    <div className="vedic-results">
                      <div className="summary-cards-3">
                        <div className="mini-stat-card">
                          <span className="muted-xs">Sidereal Lagna (Ascendant)</span>
                          <strong>{vedic.lagna ? vedic.lagna.sanskrit_sign : "Unavailable"}</strong>
                          <small>{vedic.lagna ? `${vedic.lagna.label} · ${vedic.lagna.nakshatra} (Pada ${vedic.lagna.pada})` : ""}</small>
                        </div>
                        <div className="mini-stat-card">
                          <span className="muted-xs">Janma Rashi (Moon Sign)</span>
                          <strong>{vedic.rashi ? vedic.rashi.sanskrit_sign : "—"}</strong>
                          <small>{vedic.rashi ? `${vedic.rashi.label} · Navamsa: ${vedic.rashi.navamsa_sign}` : ""}</small>
                        </div>
                        <div className="mini-stat-card">
                          <span className="muted-xs">Janma Nakshatra (Birth Star)</span>
                          <strong>{vedic.rashi ? `${vedic.rashi.nakshatra} · Pada ${vedic.rashi.pada}` : "—"}</strong>
                          <small>{vedic.rashi ? `Lord: ${vedic.rashi.nakshatra_lord} · ${vedic.ayanamsa_label}` : ""}</small>
                        </div>
                      </div>

                      <div className="kundli-split">
                        <div className="stack-gap" style={{ alignItems: "center" }}>
                          <div className="segmented-tabs">
                            <button
                              type="button"
                              className={`seg-btn ${kundliSubChart === "rashi" ? "active" : ""}`}
                              onClick={() => setKundliSubChart("rashi")}
                            >
                              Rashi Chart (D1)
                            </button>
                            <button
                              type="button"
                              className={`seg-btn ${kundliSubChart === "navamsa" ? "active" : ""}`}
                              onClick={() => setKundliSubChart("navamsa")}
                            >
                              Navamsa (D9)
                            </button>
                          </div>
                          <KundliDiagram vedic={vedic} mode={kundliSubChart} />
                        </div>

                        <div className="table-scroll">
                          <h3>Navagraha Planetary Positions (Lahiri Sidereal)</h3>
                          <table className="data-table">
                            <thead>
                              <tr>
                                <th>Graha</th>
                                <th>Rashi (Sign)</th>
                                <th>Degree</th>
                                <th>House</th>
                                <th>Nakshatra (Pada)</th>
                                <th>D9 Navamsa</th>
                              </tr>
                            </thead>
                            <tbody>
                              {vedic.planets.map((p) => (
                                <tr key={p.name}>
                                  <td>
                                    <strong>{p.vedic_name}</strong>
                                    {p.retrograde && p.name !== "Rahu" && p.name !== "Ketu" && (
                                      <span className="retro-badge">R</span>
                                    )}
                                  </td>
                                  <td>{p.sanskrit_sign}</td>
                                  <td>{p.degree}° {String(p.arcminute).padStart(2, "0")}&apos;</td>
                                  <td>{p.house ?? "—"}</td>
                                  <td>{p.nakshatra} ({p.pada})</td>
                                  <td>{p.navamsa_sign}</td>
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        </div>
                      </div>

                      <div className="cta-inline-bar no-print">
                        <div>
                          <strong>Explore Personal Horoscope &amp; Free Consultations</strong>
                          <p className="muted-xs">{vedic.disclaimer}</p>
                        </div>
                        <div className="hero-buttons" style={{ marginTop: 0 }}>
                          <Link to="/personal-horoscope" className="secondary-btn compact-btn">
                            Personal Horoscope
                          </Link>
                          <Link to="/book?service=kundli-reading" className="primary-btn compact-btn">
                            Book Free Kundli Reading
                          </Link>
                        </div>
                      </div>

                      {vedic.mahadasha?.length > 0 && (
                        <div className="houses-grid-wrap">
                          <div className="section-head-split" style={{ marginBottom: 10 }}>
                            <div>
                              <h3>Vimshottari Mahadasha &amp; Antardasha (120-Year Cycle)</h3>
                              {vedic.current_dasha && (
                                <p className="muted-xs">
                                  Current Active Dasha: <strong>{vedic.current_dasha.mahadasha} Mahadasha</strong> /{" "}
                                  <strong>{vedic.current_dasha.antardasha} Antardasha</strong> ({vedic.current_dasha.antardasha_start} → {vedic.current_dasha.antardasha_end})
                                </p>
                              )}
                            </div>
                          </div>
                          <div className="houses-grid">
                            {vedic.mahadasha.map((m) => (
                              <button
                                type="button"
                                className={`house-chip ${m.is_current ? "active-dasha" : ""}`}
                                style={{ textAlign: "left" }}
                                key={`${m.lord}-${m.start_date}`}
                                onClick={() => setExpandedDasha(expandedDasha === m.lord ? null : m.lord)}
                              >
                                <span className="muted-xs">
                                  {m.lord} Mahadasha ({m.years} yrs) {m.is_current ? "· CURRENT" : ""}
                                </span>
                                <strong>{m.start_date} → {m.end_date}</strong>
                                <small className="muted-xs">Click for Antardasha</small>
                              </button>
                            ))}
                          </div>

                          {(() => {
                            const activeMd =
                              vedic.mahadasha.find((m) => m.lord === expandedDasha) ||
                              vedic.mahadasha.find((m) => m.is_current) ||
                              vedic.mahadasha[0];
                            if (!activeMd?.antardasha?.length) return null;
                            return (
                              <div className="glass-card" style={{ marginTop: 14 }}>
                                <h4>{activeMd.lord} Mahadasha — Antardasha (Bhukti) Sub-Periods</h4>
                                <div className="houses-grid">
                                  {activeMd.antardasha.map((ad) => (
                                    <div
                                      key={`${ad.mahadasha_lord}-${ad.lord}-${ad.start_date}`}
                                      className={`house-chip ${ad.is_current ? "active-dasha" : ""}`}
                                    >
                                      <span className="muted-xs">
                                        {ad.mahadasha_lord}–{ad.lord} ({ad.years}y) {ad.is_current ? "· NOW" : ""}
                                      </span>
                                      <strong>{ad.start_date} → {ad.end_date}</strong>
                                    </div>
                                  ))}
                                </div>
                              </div>
                            );
                          })()}
                        </div>
                      )}
                    </div>
                  )}

                  {chartView === "western" && (
                    <div className="western-results">
                      <div className="summary-cards-3">
                        {["Sun", "Moon"].map((planetName) => {
                          const p = chart.planets.find((item) => item.name === planetName);
                          return (
                            <div className="mini-stat-card" key={planetName}>
                              <span className="muted-xs">Tropical {planetName}</span>
                              <strong>{p ? p.sign : "—"}</strong>
                              <small>{p ? p.label : ""}</small>
                            </div>
                          );
                        })}
                        <div className="mini-stat-card">
                          <span className="muted-xs">Tropical Ascendant</span>
                          <strong>{chart.angles[0] ? chart.angles[0].sign : "Skipped (>66° lat)"}</strong>
                          <small>{chart.angles[0] ? chart.angles[0].label : chart.angle_note || ""}</small>
                        </div>
                      </div>

                      <div className="kundli-split">
                        <WesternWheel chart={chart} />

                        <div className="table-scroll">
                          <h3>Tropical Planetary Longitudes ({chart.source})</h3>
                          <table className="data-table">
                            <thead>
                              <tr>
                                <th>Body</th>
                                <th>Sign</th>
                                <th>Position</th>
                                <th>Exact Longitude</th>
                                <th>Motion</th>
                              </tr>
                            </thead>
                            <tbody>
                              {chart.planets.map((p) => (
                                <tr key={p.name}>
                                  <td><strong>{p.name}</strong></td>
                                  <td>{p.sign}</td>
                                  <td>{p.label}</td>
                                  <td>{p.longitude}°</td>
                                  <td>{p.retrograde ? <span className="retro-badge">Retrograde</span> : "Direct"}</td>
                                </tr>
                              ))}
                              {chart.nodes.map((n) => (
                                <tr key={n.name}>
                                  <td><strong>{n.name}</strong></td>
                                  <td>{n.sign}</td>
                                  <td>{n.label}</td>
                                  <td>{n.longitude}°</td>
                                  <td>Mean series</td>
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        </div>
                      </div>

                      {chart.aspects?.length > 0 && (
                        <div className="houses-grid-wrap">
                          <h3>Major Planetary Aspects</h3>
                          <div className="houses-grid">
                            {chart.aspects.map((asp, idx) => (
                              <div className="house-chip" key={idx}>
                                <span className="muted-xs">{asp.aspect} (Orb {asp.orb}°) · {asp.nature}</span>
                                <strong>{asp.planet_a} — {asp.planet_b}</strong>
                              </div>
                            ))}
                          </div>
                        </div>
                      )}

                      {chart.houses.length > 0 && (
                        <div className="houses-grid-wrap">
                          <h3>Equal Houses (30° from Tropical Ascendant)</h3>
                          <div className="houses-grid">
                            {chart.houses.map((h) => (
                              <div className="house-chip" key={h.house}>
                                <span className="muted-xs">House {h.house}</span>
                                <strong>{h.label}</strong>
                              </div>
                            ))}
                          </div>
                        </div>
                      )}

                      <div className="disclaimer-box">
                        <strong>Calculation Scope &amp; Boundaries:</strong>
                        <ul>
                          {chart.not_calculated.map((item) => (
                            <li key={item.item}>
                              <strong>{item.item}:</strong> {item.reason}
                            </li>
                          ))}
                        </ul>
                      </div>
                    </div>
                  )}
                </>
              )}
            </div>
          )}
        </div>
      )}

      {activeTab === "compatibility" && (
        <div className="tool-section">
          <div className="glass-panel">
            <div className="panel-title-row">
              <div>
                <h2>Relationship &amp; Kundli Compatibility</h2>
                <p className="muted-sm">
                  Choose Vedic 36-Guna Ashtakoota matching (from exact birth times &amp; places) or quick Sun-sign longitude comparison.
                </p>
              </div>
              <div className="segmented-tabs">
                <button
                  type="button"
                  className={`seg-btn ${compMode === "ashtakoota" ? "active" : ""}`}
                  onClick={() => setCompMode("ashtakoota")}
                >
                  Vedic Ashtakoota (36 Guna)
                </button>
                <button
                  type="button"
                  className={`seg-btn ${compMode === "sun" ? "active" : ""}`}
                  onClick={() => setCompMode("sun")}
                >
                  Sun-Sign Quick Check
                </button>
              </div>
            </div>

            {compMode === "ashtakoota" ? (
              <form className="cosmic-form" onSubmit={handleMatchSubmit}>
                <datalist id="astroverse-cities">
                  {cityOptions.map((c) => (
                    <option key={`${c.name}-${c.region}`} value={c.name}>
                      {c.name}, {c.region}
                    </option>
                  ))}
                </datalist>

                <div className="form-grid-2">
                  <div className="glass-card">
                    <h3>Partner A Birth Details</h3>
                    {savedProfiles.length > 0 && (
                      <select
                        value=""
                        onChange={(e) => {
                          const p = savedProfiles.find((x) => String(x.id) === e.target.value);
                          if (p) {
                            setMatchA({
                              label: p.label,
                              birth_date: p.birth_date,
                              birth_time: p.birth_time,
                              location_name: p.location_name.split(",")[0],
                            });
                          }
                        }}
                      >
                        <option value="">Fill from saved profile...</option>
                        {savedProfiles.map((p) => (
                          <option key={p.id} value={p.id}>{p.label} ({p.birth_date})</option>
                        ))}
                      </select>
                    )}
                    <div className="field">
                      <label>Name / Label</label>
                      <input
                        type="text"
                        value={matchA.label}
                        onChange={(e) => setMatchA({ ...matchA, label: e.target.value })}
                        placeholder="Partner A"
                      />
                    </div>
                    <div className="field">
                      <label>Birth Date</label>
                      <input
                        type="date"
                        min="1900-01-01"
                        max="2050-12-31"
                        value={matchA.birth_date}
                        onChange={(e) => setMatchA({ ...matchA, birth_date: e.target.value })}
                        required
                      />
                    </div>
                    <div className="field">
                      <label>Birth Time</label>
                      <input
                        type="time"
                        value={matchA.birth_time}
                        onChange={(e) => setMatchA({ ...matchA, birth_time: e.target.value })}
                        required
                      />
                    </div>
                    <div className="field">
                      <label>Birth City</label>
                      <input
                        type="text"
                        list="astroverse-cities"
                        value={matchA.location_name}
                        onChange={(e) => setMatchA({ ...matchA, location_name: e.target.value })}
                        placeholder="Mumbai"
                        required
                      />
                    </div>
                  </div>

                  <div className="glass-card">
                    <h3>Partner B Birth Details</h3>
                    {savedProfiles.length > 0 && (
                      <select
                        value=""
                        onChange={(e) => {
                          const p = savedProfiles.find((x) => String(x.id) === e.target.value);
                          if (p) {
                            setMatchB({
                              label: p.label,
                              birth_date: p.birth_date,
                              birth_time: p.birth_time,
                              location_name: p.location_name.split(",")[0],
                            });
                          }
                        }}
                      >
                        <option value="">Fill from saved profile...</option>
                        {savedProfiles.map((p) => (
                          <option key={p.id} value={p.id}>{p.label} ({p.birth_date})</option>
                        ))}
                      </select>
                    )}
                    <div className="field">
                      <label>Name / Label</label>
                      <input
                        type="text"
                        value={matchB.label}
                        onChange={(e) => setMatchB({ ...matchB, label: e.target.value })}
                        placeholder="Partner B"
                      />
                    </div>
                    <div className="field">
                      <label>Birth Date</label>
                      <input
                        type="date"
                        min="1900-01-01"
                        max="2050-12-31"
                        value={matchB.birth_date}
                        onChange={(e) => setMatchB({ ...matchB, birth_date: e.target.value })}
                        required
                      />
                    </div>
                    <div className="field">
                      <label>Birth Time</label>
                      <input
                        type="time"
                        value={matchB.birth_time}
                        onChange={(e) => setMatchB({ ...matchB, birth_time: e.target.value })}
                        required
                      />
                    </div>
                    <div className="field">
                      <label>Birth City</label>
                      <input
                        type="text"
                        list="astroverse-cities"
                        value={matchB.location_name}
                        onChange={(e) => setMatchB({ ...matchB, location_name: e.target.value })}
                        placeholder="New Delhi"
                        required
                      />
                    </div>
                  </div>
                </div>

                {matchError && <div className="error-banner">{matchError}</div>}
                <button type="submit" className="primary-btn" disabled={matchLoading}>
                  <Sparkles size={16} />
                  <span>{matchLoading ? "Calculating 36 Gunas..." : "Calculate Ashtakoota Guna Milan"}</span>
                </button>
              </form>
            ) : (
              <form className="cosmic-form" onSubmit={handleCompSubmit}>
                <div className="form-grid-2">
                  <div className="field">
                    <label htmlFor="comp-name-a">Person A Name (optional)</label>
                    <input
                      id="comp-name-a"
                      type="text"
                      value={compForm.name_a}
                      onChange={(e) => setCompForm({ ...compForm, name_a: e.target.value })}
                      placeholder="Person A"
                    />
                  </div>
                  <div className="field">
                    <label htmlFor="comp-date-a">Person A Birth Date</label>
                    <input
                      id="comp-date-a"
                      type="date"
                      min="1900-01-01"
                      max="2050-12-31"
                      value={compForm.birth_date_a}
                      onChange={(e) => setCompForm({ ...compForm, birth_date_a: e.target.value })}
                      required
                    />
                  </div>
                  <div className="field">
                    <label htmlFor="comp-name-b">Person B Name (optional)</label>
                    <input
                      id="comp-name-b"
                      type="text"
                      value={compForm.name_b}
                      onChange={(e) => setCompForm({ ...compForm, name_b: e.target.value })}
                      placeholder="Person B"
                    />
                  </div>
                  <div className="field">
                    <label htmlFor="comp-date-b">Person B Birth Date</label>
                    <input
                      id="comp-date-b"
                      type="date"
                      min="1900-01-01"
                      max="2050-12-31"
                      value={compForm.birth_date_b}
                      onChange={(e) => setCompForm({ ...compForm, birth_date_b: e.target.value })}
                      required
                    />
                  </div>
                </div>
                {compError && <div className="error-banner">{compError}</div>}
                <button type="submit" className="primary-btn" disabled={compLoading}>
                  <Sparkles size={16} />
                  <span>{compLoading ? "Comparing..." : "Compare Sun Positions"}</span>
                </button>
              </form>
            )}
          </div>

          {compMode === "ashtakoota" && matchResult && (
            <div className="glass-panel results-panel">
              {matchResult.status !== "calculated" ? (
                <div className="error-banner">{matchResult.reason}</div>
              ) : (
                <>
                  <div className="summary-cards-3">
                    <div className="mini-stat-card">
                      <span className="muted-xs">Total Ashtakoota Score</span>
                      <strong>{matchResult.total_score} / {matchResult.max_score}</strong>
                      <small>{matchResult.summary_band}</small>
                    </div>
                    <div className="mini-stat-card">
                      <span className="muted-xs">{matchResult.person_a_label}</span>
                      <strong>{matchResult.person_a_rashi}</strong>
                      <small>Nakshatra: {matchResult.person_a_nakshatra}</small>
                    </div>
                    <div className="mini-stat-card">
                      <span className="muted-xs">{matchResult.person_b_label}</span>
                      <strong>{matchResult.person_b_rashi}</strong>
                      <small>Nakshatra: {matchResult.person_b_nakshatra}</small>
                    </div>
                  </div>

                  <div className="table-scroll">
                    <h3>8-Koota Breakdown</h3>
                    <table className="data-table">
                      <thead>
                        <tr>
                          <th>Koota</th>
                          <th>Score</th>
                          <th>Max</th>
                          <th>Traditional Interpretation</th>
                        </tr>
                      </thead>
                      <tbody>
                        {matchResult.kootas.map((k) => (
                          <tr key={k.name}>
                            <td><strong>{k.name}</strong></td>
                            <td>{k.score}</td>
                            <td>{k.max}</td>
                            <td>{k.note}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>

                  <div className="disclaimer-box">{matchResult.disclaimer}</div>
                </>
              )}
            </div>
          )}

          {compMode === "sun" && compResult && (
            <div className="glass-panel results-panel">
              {compResult.status !== "calculated" ? (
                <div className="error-banner">{compResult.reason}</div>
              ) : (
                <>
                  <div className="summary-cards-3">
                    <div className="mini-stat-card">
                      <span className="muted-xs">{compResult.person_a.name || "Person A"}</span>
                      <strong>{compResult.person_a.sign} ({compResult.person_a.element})</strong>
                      <small>{compResult.person_a.label}</small>
                    </div>
                    <div className="mini-stat-card">
                      <span className="muted-xs">{compResult.person_b.name || "Person B"}</span>
                      <strong>{compResult.person_b.sign} ({compResult.person_b.element})</strong>
                      <small>{compResult.person_b.label}</small>
                    </div>
                    <div className="mini-stat-card">
                      <span className="muted-xs">Angular Separation</span>
                      <strong>{compResult.angular_separation}°</strong>
                      <small>Between noon UTC solar longitudes</small>
                    </div>
                  </div>
                  <div className="reading-highlight-box" style={{ marginTop: 18 }}>
                    <Compass size={18} className="gold" />
                    <p>{compResult.traditional_element_note}</p>
                  </div>
                  <div className="disclaimer-box">
                    <p>{compResult.source} {compResult.boundary_note}</p>
                    <p><strong>Not calculated:</strong> {compResult.not_calculated.join(", ")}.</p>
                  </div>
                </>
              )}
            </div>
          )}
        </div>
      )}

      {activeTab === "numerology" && (
        <div className="tool-section">
          <div className="glass-panel">
            <h2>Pythagorean Life-Path Numerology</h2>
            <p className="muted-sm">
              Reduces the digits of your birth date step by step while preserving master numbers 11, 22, and 33.
            </p>
            <form className="cosmic-form" onSubmit={handleNumSubmit}>
              <div className="form-inline-row">
                <div className="field">
                  <label htmlFor="num-date">Birth Date</label>
                  <input
                    id="num-date"
                    type="date"
                    value={numDate}
                    onChange={(e) => setNumDate(e.target.value)}
                    required
                  />
                </div>
                <button type="submit" className="primary-btn" disabled={numLoading}>
                  <Hash size={16} />
                  <span>{numLoading ? "Calculating..." : "Calculate Life Path"}</span>
                </button>
              </div>
              {numError && <div className="error-banner">{numError}</div>}
            </form>
          </div>

          {numResult && (
            <div className="glass-panel results-panel">
              <div className="numerology-hero">
                <div className="life-path-badge">{numResult.life_path}</div>
                <div>
                  <span className="badge">{numResult.system}</span>
                  <h3>Life Path Number {numResult.life_path}</h3>
                  <p>{numResult.keyword}</p>
                </div>
              </div>
              <div className="steps-list">
                <strong>Reduction Steps:</strong>
                {numResult.steps.map((step, idx) => (
                  <div className="step-pill" key={idx}>
                    <code>{step.from} = {step.total}</code>
                  </div>
                ))}
              </div>
              <div className="disclaimer-box">{numResult.disclaimer}</div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
