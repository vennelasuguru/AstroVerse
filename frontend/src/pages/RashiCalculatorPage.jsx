import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { jsPDF } from "jspdf";
import {
  CheckCircle2,
  Download,
  FileText,
  History,
  MapPin,
  Orbit,
  Printer,
  Save,
  Search,
  Sparkles,
  Trash2,
} from "lucide-react";
import { apiRequest } from "../api";
import { useAuth } from "../context/AuthContext";

const LANGUAGES = ["English", "Telugu", "Hindi"];

export default function RashiCalculatorPage() {
  const { user } = useAuth();
  const [activeTab, setActiveTab] = useState("combined"); // "nama" | "birth" | "combined"

  const [reference, setReference] = useState({ rashis: [], nakshatras: [], pronunciation_choices: [] });
  const [history, setHistory] = useState([]);
  const [showHistory, setShowHistory] = useState(false);

  // Tab 1: Nama Rashi state
  const [firstName, setFirstName] = useState("Aarav");
  const [language, setLanguage] = useState("English");
  const [manualSyllable, setManualSyllable] = useState("");
  const [includeInitials, setIncludeInitials] = useState(false);

  // Tab 2 & 3: Birth details state
  const [fullName, setFullName] = useState("Aarav Sharma");
  const [birthDate, setBirthDate] = useState("1998-05-14");
  const [birthTime, setBirthTime] = useState("09:30");
  const [birthCity, setBirthCity] = useState("Mumbai");
  const [stateName, setStateName] = useState("Maharashtra");
  const [country, setCountry] = useState("India");

  // City autocomplete & resolved location
  const [citySuggestions, setCitySuggestions] = useState([]);
  const [showDropdown, setShowDropdown] = useState(false);
  const [searchingCity, setSearchingCity] = useState(false);
  const [resolvedLoc, setResolvedLoc] = useState(null);
  const [geocoding, setGeocoding] = useState(false);

  const [saveOnCalc, setSaveOnCalc] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [result, setResult] = useState(null);

  const loadHistory = useCallback(() => {
    if (!user) {
      setHistory([]);
      return;
    }
    apiRequest("/api/rashi-nakshatra/history")
      .then((res) => setHistory(res.reports || []))
      .catch(() => {});
  }, [user]);

  useEffect(() => {
    apiRequest("/api/rashi-nakshatra/reference", { token: "" })
      .then((res) => setReference(res))
      .catch(() => {});
  }, []);

  useEffect(() => {
    loadHistory();
  }, [loadHistory]);

  useEffect(() => {
    const q = birthCity.trim();
    if (q.length < 2 || !showDropdown) return;
    let active = true;
    const timer = setTimeout(() => {
      setSearchingCity(true);
      apiRequest(`/api/locations/autocomplete?q=${encodeURIComponent(q)}`, { token: "" })
        .then((res) => {
          if (active) setCitySuggestions(res.suggestions || []);
        })
        .catch(() => {
          if (active) setCitySuggestions([]);
        })
        .finally(() => {
          if (active) setSearchingCity(false);
        });
    }, 300);
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [birthCity, showDropdown]);

  const invalidateLoc = () => setResolvedLoc(null);

  const handleSelectSuggestion = async (item) => {
    setShowDropdown(false);
    setBirthCity(item.city || item.display_name.split(",")[0] || "");
    setStateName(item.state || "");
    setCountry(item.country || "");
    setError("");
    try {
      const geo = await apiRequest("/api/locations/geocode", {
        method: "POST",
        body: {
          city: item.city || "",
          state: item.state || "",
          country: item.country || "",
          query: item.display_name || "",
          birth_date: birthDate || null,
          birth_time: birthTime || null,
        },
        token: "",
      });
      setResolvedLoc(geo);
    } catch {
      setResolvedLoc({
        display_name: item.display_name,
        latitude: item.latitude,
        longitude: item.longitude,
        timezone: item.timezone,
        utc_offset_label: "",
      });
    }
  };

  const confirmLocation = async () => {
    setError("");
    if (!birthCity.trim()) {
      setError("Enter a Birth City before confirming location.");
      return null;
    }
    setGeocoding(true);
    try {
      const geo = await apiRequest("/api/locations/geocode", {
        method: "POST",
        body: {
          city: birthCity.trim(),
          state: stateName.trim(),
          country: country.trim(),
          birth_date: birthDate || null,
          birth_time: birthTime || null,
        },
        token: "",
      });
      setResolvedLoc(geo);
      if (!stateName.trim() && geo.state) setStateName(geo.state);
      if (!country.trim() && geo.country) setCountry(geo.country);
      return geo;
    } catch (err) {
      setResolvedLoc(null);
      setError(err.message);
      return null;
    } finally {
      setGeocoding(false);
    }
  };

  const handleCalculateNama = async (e, overrideSyllable = manualSyllable, forceSave = null) => {
    if (e) e.preventDefault();
    setError("");
    setNotice("");
    if (!firstName.trim()) {
      setError("Please enter your First Name.");
      return;
    }
    const shouldSave = forceSave !== null ? forceSave : (Boolean(user) && saveOnCalc);
    setLoading(true);
    try {
      const res = await apiRequest("/api/rashi-nakshatra/nama", {
        method: "POST",
        body: {
          first_name: firstName.trim(),
          language,
          manual_syllable: overrideSyllable || null,
          include_initials: includeInitials,
          save: shouldSave,
        },
      });
      setResult(res);
      if (res.saved_report) {
        setNotice("Nama Rashi report saved to your calculation history.");
        loadHistory();
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleCalculateBirthOrCombined = async (e, mode, overrideSyllable = manualSyllable, forceSave = null) => {
    if (e) e.preventDefault();
    setError("");
    setNotice("");
    if (!fullName.trim()) {
      setError("Please enter Full Name.");
      return;
    }
    if (!birthDate) {
      setError("Please select Date of Birth.");
      return;
    }
    if (!birthTime) {
      setError("Please enter Exact Birth Time.");
      return;
    }
    if (!birthCity.trim() || !country.trim()) {
      setError("Please enter Birth City and Country.");
      return;
    }

    let loc = resolvedLoc;
    if (!loc) {
      loc = await confirmLocation();
      if (!loc) return;
    }

    const shouldSave = forceSave !== null ? forceSave : (Boolean(user) && saveOnCalc);
    const endpoint = mode === "combined" ? "/api/rashi-nakshatra/combined" : "/api/rashi-nakshatra/birth";
    const body = {
      full_name: fullName.trim(),
      birth_date: birthDate,
      birth_time: birthTime,
      birth_city: birthCity.trim(),
      state: stateName.trim(),
      country: country.trim(),
      latitude: loc.latitude,
      longitude: loc.longitude,
      timezone: loc.timezone,
      save: shouldSave,
    };
    if (mode === "combined") {
      body.language = language;
      body.manual_syllable = overrideSyllable || null;
    }

    setLoading(true);
    try {
      const res = await apiRequest(endpoint, { method: "POST", body });
      setResult(res);
      if (res.saved_report) {
        setNotice("Calculation report saved to your calculation history.");
        loadHistory();
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleSaveCurrentReport = async () => {
    if (!user || !result) return;
    if (result.calculation_type === "nama_rashi") {
      await handleCalculateNama(null, result.starting_syllable_key, true);
    } else if (result.calculation_type === "birth_details") {
      await handleCalculateBirthOrCombined(null, "birth", "", true);
    } else if (result.calculation_type === "combined") {
      await handleCalculateBirthOrCombined(null, "combined", result.nama_rashi_result?.starting_syllable_key || "", true);
    }
  };

  const handleLoadReport = async (id) => {
    setError("");
    try {
      const detail = await apiRequest(`/api/rashi-nakshatra/history/${id}`);
      setResult(detail.payload);
      setShowHistory(false);
    } catch (err) {
      setError(err.message);
    }
  };

  const handleDeleteReport = async (id) => {
    try {
      await apiRequest(`/api/rashi-nakshatra/history/${id}`, { method: "DELETE" });
      setHistory((prev) => prev.filter((item) => item.id !== id));
    } catch (err) {
      setError(err.message);
    }
  };

  const handleDownloadPdf = () => {
    if (!result) return;
    const doc = new jsPDF();
    let y = 18;
    const addLine = (text, bold = false, size = 11) => {
      doc.setFont("helvetica", bold ? "bold" : "normal");
      doc.setFontSize(size);
      const wrapped = doc.splitTextToSize(text, 178);
      doc.text(wrapped, 16, y);
      y += wrapped.length * (size * 0.45) + 3;
      if (y > 275) {
        doc.addPage();
        y = 18;
      }
    };

    addLine("ASTROVERSE - VEDIC RASHI & NAKSHATRA REPORT", true, 15);
    addLine(`Generated: ${new Date().toISOString().slice(0, 10)}`, false, 9);
    y += 4;

    if (result.personal) {
      addLine("1. PERSONAL & LOCATION INFORMATION", true, 12);
      addLine(`Full Name: ${result.personal.full_name}`);
      addLine(`Date of Birth: ${result.personal.birth_date}   Exact Birth Time: ${result.personal.birth_time}`);
      addLine(`Birth Place: ${result.personal.birth_city}, ${result.personal.state}, ${result.personal.country}`);
      addLine(`Coordinates: ${result.personal.latitude}, ${result.personal.longitude}   Timezone: ${result.personal.timezone} (${result.personal.utc_offset_label || result.personal.utc_offset})`);
      y += 3;
    }

    const namaBlock = result.calculation_type === "nama_rashi" ? result : result.nama_rashi_result;
    if (namaBlock) {
      addLine("2. NAME-BASED RESULT (NAMA RASHI)", true, 12);
      addLine(`First Name: ${namaBlock.first_name} (${namaBlock.language})`);
      addLine(`Matched Starting Syllable: ${namaBlock.starting_syllable}`);
      addLine(`Nama Rashi: ${namaBlock.nama_rashi} (${namaBlock.english_sign})`);
      addLine(`Nama Rashi Lord: ${namaBlock.nama_rashi_lord}`);
      addLine(`Method: ${namaBlock.method}`);
      y += 3;
    }

    if (result.birth_result) {
      addLine("3. BIRTH-BASED RESULTS (SWISS EPHEMERIS)", true, 12);
      addLine(`Janma Nakshatra: ${result.birth_result.janma_nakshatra} (Pada ${result.birth_result.nakshatra_pada})`);
      addLine(`Janma Nakshatra Lord: ${result.birth_result.janma_nakshatra_lord}`);
      addLine(`Pada Starting Syllable: ${result.birth_result.pada_syllable}`);
      addLine(`Janma Rashi: ${result.birth_result.janma_rashi} (${result.birth_result.janma_rashi_english})`);
      addLine(`Janma Rashi Lord: ${result.birth_result.janma_rashi_lord}`);
      y += 3;
    }

    if (result.astronomical) {
      addLine("4. ASTRONOMICAL DETAILS", true, 12);
      addLine(`Tropical Moon Longitude: ${result.astronomical.tropical_moon_longitude} deg`);
      addLine(`Lahiri Ayanamsa: ${result.astronomical.lahiri_ayanamsa} deg`);
      addLine(`Sidereal Moon Longitude: ${result.astronomical.sidereal_moon_longitude} deg (${result.astronomical.sidereal_degree_label})`);
      addLine(`Julian Day: ${result.astronomical.julian_day}`);
      addLine(`UTC Birth Time: ${result.astronomical.utc_birth_time}`);
      addLine(`Ephemeris Method: ${result.astronomical.ephemeris_method}`);
      y += 3;
    }

    if (result.comparison) {
      addLine("5. NAMA RASHI vs JANMA RASHI COMPARISON", true, 12);
      addLine(result.comparison.explanation);
    }

    doc.save("AstroVerse-Rashi-Nakshatra-Report.pdf");
  };

  const namaData = result?.calculation_type === "nama_rashi" ? result : result?.nama_rashi_result;
  const birthData = result?.birth_result || null;
  const astroData = result?.astronomical || null;
  const personalData = result?.personal || null;

  return (
    <div className="container-page">
      <div className="page-header">
        <div className="section-head-split" style={{ marginBottom: 0 }}>
          <div>
            <span className="section-label">SWISS EPHEMERIS (LAHIRI AYANAMSA) &amp; AKSHARA SYSTEM</span>
            <h1>Vedic Rashi &amp; Nakshatra Calculator</h1>
            <p>
              Calculate your <strong>Nama Rashi (నామ రాశి)</strong> from your spoken first name,
              and your <strong>Janma Nakshatra (జన్మ నక్షత్రం)</strong> &amp; <strong>Janma Rashi (జన్మ రాశి)</strong>{" "}
              from exact Swiss Ephemeris sidereal Moon positions.
            </p>
          </div>
          {user && (
            <button
              type="button"
              className="secondary-btn compact-btn no-print"
              onClick={() => setShowHistory((p) => !p)}
            >
              <History size={15} /> {showHistory ? "Hide History" : `Previous Reports (${history.length})`}
            </button>
          )}
        </div>
      </div>

      {showHistory && user && (
        <div className="glass-panel no-print" style={{ marginBottom: 22 }}>
          <h2 style={{ marginBottom: 12 }}>Saved Calculation History</h2>
          {history.length === 0 ? (
            <p className="muted-sm">No saved Rashi &amp; Nakshatra calculations yet.</p>
          ) : (
            <div className="cards-grid-3">
              {history.map((item) => (
                <article className="glass-card" key={item.id}>
                  <span className="badge">{item.calculation_method?.replace("_", " ").toUpperCase()}</span>
                  <h3>{item.label}</h3>
                  {item.nama_rashi && <p className="muted-xs">Nama Rashi: <strong>{item.nama_rashi}</strong></p>}
                  {item.nakshatra && <p className="muted-xs">Janma Nakshatra: <strong>{item.nakshatra}</strong></p>}
                  {item.janma_rashi && <p className="muted-xs">Janma Rashi: <strong>{item.janma_rashi}</strong></p>}
                  <div className="card-actions-split">
                    <button type="button" className="primary-btn compact-btn" onClick={() => handleLoadReport(item.id)}>
                      <FileText size={14} /> View Report
                    </button>
                    <button type="button" className="danger-btn compact-btn" onClick={() => handleDeleteReport(item.id)}>
                      <Trash2 size={14} />
                    </button>
                  </div>
                </article>
              ))}
            </div>
          )}
        </div>
      )}

      <div className="segmented-tabs wide-tabs no-print">
        <button
          type="button"
          className={`seg-btn ${activeTab === "nama" ? "active" : ""}`}
          onClick={() => {
            setActiveTab("nama");
            setError("");
          }}
        >
          <Sparkles size={15} /> Calculate by Name (Nama Rashi)
        </button>
        <button
          type="button"
          className={`seg-btn ${activeTab === "birth" ? "active" : ""}`}
          onClick={() => {
            setActiveTab("birth");
            setError("");
          }}
        >
          <Orbit size={15} /> Calculate by Birth Details
        </button>
        <button
          type="button"
          className={`seg-btn ${activeTab === "combined" ? "active" : ""}`}
          onClick={() => {
            setActiveTab("combined");
            setError("");
          }}
        >
          <FileText size={15} /> Combined Calculation
        </button>
      </div>

      {/* FORM PANEL */}
      <div className="glass-panel no-print" style={{ marginBottom: 24 }}>
        {activeTab === "nama" && (
          <form className="cosmic-form" onSubmit={(e) => handleCalculateNama(e)}>
            <div>
              <h2>Method A — Calculate Nama Rashi (నామ రాశి) by Name</h2>
              <p className="muted-xs">
                Works independently without DOB or birth city. Surnames and initials are ignored unless requested.
                Only Nama Rashi is calculated for name-based lookup.
              </p>
            </div>

            <div className="form-grid-3">
              <div className="field">
                <label htmlFor="rn-firstname">First Name (English, Telugu, or Hindi) *</label>
                <input
                  id="rn-firstname"
                  type="text"
                  value={firstName}
                  onChange={(e) => {
                    setFirstName(e.target.value);
                    setManualSyllable("");
                  }}
                  placeholder="e.g., Aarav, దీపిక, तरुण"
                  required
                />
              </div>

              <div className="field">
                <label htmlFor="rn-lang">Preferred Language</label>
                <select id="rn-lang" value={language} onChange={(e) => setLanguage(e.target.value)}>
                  {LANGUAGES.map((l) => (
                    <option key={l} value={l}>{l}</option>
                  ))}
                </select>
              </div>

              <div className="field">
                <label htmlFor="rn-pron">Starting Pronunciation Confirmation (Optional)</label>
                <select
                  id="rn-pron"
                  value={manualSyllable}
                  onChange={(e) => setManualSyllable(e.target.value)}
                >
                  <option value="">Auto-detect from spelling</option>
                  {(reference.pronunciation_choices || []).map((c) => (
                    <option key={c.key} value={c.key}>
                      {c.label} → {c.rashi} ({c.english})
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <div className="form-inline-row" style={{ justifyContent: "space-between" }}>
              <label className="checkbox-label">
                <input
                  type="checkbox"
                  checked={includeInitials}
                  onChange={(e) => setIncludeInitials(e.target.checked)}
                />
                <span>Include leading initials (otherwise ignored)</span>
              </label>
              {user && (
                <label className="checkbox-label">
                  <input
                    type="checkbox"
                    checked={saveOnCalc}
                    onChange={(e) => setSaveOnCalc(e.target.checked)}
                  />
                  <span>Save to calculation history</span>
                </label>
              )}
            </div>

            <button type="submit" className="primary-btn" disabled={loading}>
              <Sparkles size={16} />
              <span>{loading ? "Calculating Nama Rashi..." : "Calculate Nama Rashi"}</span>
            </button>
          </form>
        )}

        {(activeTab === "birth" || activeTab === "combined") && (
          <form
            className="cosmic-form"
            onSubmit={(e) => handleCalculateBirthOrCombined(e, activeTab)}
          >
            <div>
              <h2>
                {activeTab === "combined"
                  ? "Method C — Combined Calculation (Nama Rashi + Janma Nakshatra + Janma Rashi)"
                  : "Method B — Calculate Janma Nakshatra & Janma Rashi (Swiss Ephemeris)"}
              </h2>
              <p className="muted-xs">
                Uses Swiss Ephemeris (SIDM_LAHIRI) with historical timezone &amp; Daylight Saving validation.
              </p>
            </div>

            <div className="form-grid-3">
              <div className="field">
                <label htmlFor="rn-fullname">Full Name *</label>
                <input
                  id="rn-fullname"
                  type="text"
                  value={fullName}
                  onChange={(e) => {
                    setFullName(e.target.value);
                    setManualSyllable("");
                  }}
                  placeholder="Aarav Sharma"
                  required
                />
              </div>

              <div className="field">
                <label htmlFor="rn-dob">Date of Birth *</label>
                <input
                  id="rn-dob"
                  type="date"
                  min="1900-01-01"
                  max="2050-12-31"
                  value={birthDate}
                  onChange={(e) => {
                    setBirthDate(e.target.value);
                    invalidateLoc();
                  }}
                  required
                />
              </div>

              <div className="field">
                <label htmlFor="rn-time">Exact Birth Time (local) *</label>
                <input
                  id="rn-time"
                  type="time"
                  step="1"
                  value={birthTime}
                  onChange={(e) => {
                    setBirthTime(e.target.value);
                    invalidateLoc();
                  }}
                  required
                />
              </div>
            </div>

            {activeTab === "combined" && (
              <div className="form-grid-2">
                <div className="field">
                  <label htmlFor="rn-comb-lang">Preferred Name Language</label>
                  <select id="rn-comb-lang" value={language} onChange={(e) => setLanguage(e.target.value)}>
                    {LANGUAGES.map((l) => (
                      <option key={l} value={l}>{l}</option>
                    ))}
                  </select>
                </div>
                <div className="field">
                  <label htmlFor="rn-comb-pron">Starting Pronunciation Confirmation (Optional)</label>
                  <select
                    id="rn-comb-pron"
                    value={manualSyllable}
                    onChange={(e) => setManualSyllable(e.target.value)}
                  >
                    <option value="">Auto-detect from first name</option>
                    {(reference.pronunciation_choices || []).map((c) => (
                      <option key={c.key} value={c.key}>
                        {c.label} → {c.rashi}
                      </option>
                    ))}
                  </select>
                </div>
              </div>
            )}

            <div className="form-grid-3">
              <div className="field city-autocomplete">
                <label htmlFor="rn-city">Birth City *</label>
                <div className="input-with-icon">
                  <Search size={15} className="input-icon" />
                  <input
                    id="rn-city"
                    type="text"
                    value={birthCity}
                    onChange={(e) => {
                      setBirthCity(e.target.value);
                      setShowDropdown(true);
                      invalidateLoc();
                    }}
                    onFocus={() => setShowDropdown(true)}
                    onBlur={() => setTimeout(() => setShowDropdown(false), 220)}
                    placeholder="Type city (e.g., Mumbai, New York, London)"
                    autoComplete="off"
                    required
                  />
                </div>
                {showDropdown && (searchingCity || citySuggestions.length > 0) && (
                  <div className="city-dropdown">
                    {searchingCity && citySuggestions.length === 0 ? (
                      <div className="city-option muted-xs">Searching cities...</div>
                    ) : (
                      citySuggestions.map((item, idx) => (
                        <button
                          type="button"
                          key={`${item.latitude}-${item.longitude}-${idx}`}
                          className="city-option"
                          onMouseDown={() => handleSelectSuggestion(item)}
                        >
                          <span>{item.display_name}</span>
                          <small className="muted-xs">{item.timezone}</small>
                        </button>
                      ))
                    )}
                  </div>
                )}
              </div>

              <div className="field">
                <label htmlFor="rn-state">State / Province</label>
                <input
                  id="rn-state"
                  type="text"
                  value={stateName}
                  onChange={(e) => {
                    setStateName(e.target.value);
                    invalidateLoc();
                  }}
                  placeholder="Maharashtra"
                />
              </div>

              <div className="field">
                <label htmlFor="rn-country">Country *</label>
                <input
                  id="rn-country"
                  type="text"
                  value={country}
                  onChange={(e) => {
                    setCountry(e.target.value);
                    invalidateLoc();
                  }}
                  placeholder="India"
                  required
                />
              </div>
            </div>

            <div className="form-inline-row" style={{ justifyContent: "space-between" }}>
              <button
                type="button"
                className="secondary-btn compact-btn"
                onClick={confirmLocation}
                disabled={geocoding}
              >
                <MapPin size={15} />
                <span>{geocoding ? "Detecting Location & Timezone..." : "Confirm Birth Location & Timezone"}</span>
              </button>

              {user && (
                <label className="checkbox-label">
                  <input
                    type="checkbox"
                    checked={saveOnCalc}
                    onChange={(e) => setSaveOnCalc(e.target.checked)}
                  />
                  <span>Save report to calculation history</span>
                </label>
              )}
            </div>

            {resolvedLoc && (
              <div className="resolved-location-card">
                <div>
                  <div className="inline-title" style={{ marginBottom: 4 }}>
                    <CheckCircle2 size={16} className="gold" />
                    <strong>Confirmed Birthplace &amp; Historical Timezone</strong>
                  </div>
                  <p className="muted-sm">{resolvedLoc.display_name}</p>
                  <p className="muted-xs">
                    Latitude: <strong>{resolvedLoc.latitude}°</strong> · Longitude: <strong>{resolvedLoc.longitude}°</strong> ·
                    Timezone: <strong>{resolvedLoc.timezone}</strong>{" "}
                    {resolvedLoc.utc_offset_label ? `(${resolvedLoc.utc_offset_label})` : ""}
                  </p>
                </div>
              </div>
            )}

            <button type="submit" className="primary-btn" disabled={loading || geocoding}>
              <Orbit size={16} />
              <span>
                {loading
                  ? "Calculating via Swiss Ephemeris..."
                  : activeTab === "combined"
                    ? "Calculate All Three Results"
                    : "Calculate Janma Nakshatra & Janma Rashi"}
              </span>
            </button>
          </form>
        )}

        {error && <div className="error-banner" style={{ marginTop: 16 }}>{error}</div>}
        {notice && <div className="success-banner" style={{ marginTop: 16 }}>{notice}</div>}
      </div>

      {/* AMBIGUOUS PRONUNCIATION CONFIRMATION */}
      {namaData?.is_ambiguous && namaData.pronunciation_options?.length > 1 && (
        <div className="warning-banner no-print" style={{ marginBottom: 20 }}>
          <strong>Ambiguous English Spelling Detected for &ldquo;{namaData.first_name}&rdquo;:</strong>{" "}
          Confirm the exact starting sound to ensure accurate Nama Rashi:
          <div className="chip-row" style={{ marginTop: 10 }}>
            {namaData.pronunciation_options.map((opt) => (
              <button
                type="button"
                key={opt.syllable_key}
                className={`chip-btn ${namaData.starting_syllable_key === opt.syllable_key ? "active-dasha" : ""}`}
                onClick={() => {
                  setManualSyllable(opt.syllable_key);
                  if (result?.calculation_type === "combined") {
                    handleCalculateBirthOrCombined(null, "combined", opt.syllable_key);
                  } else {
                    handleCalculateNama(null, opt.syllable_key);
                  }
                }}
              >
                {opt.syllable_label} → <strong>{opt.nama_rashi} ({opt.english_sign})</strong>
              </button>
            ))}
          </div>
        </div>
      )}

      {/* FINAL RESULT REPORT */}
      {result && (
        <section className="glass-panel report-sheet">
          <div className="results-header">
            <div>
              <span className="section-label">FINAL VEDIC CALCULATION REPORT</span>
              <h2>
                {personalData ? personalData.full_name : namaData?.first_name} —{" "}
                {result.calculation_type === "nama_rashi"
                  ? "Nama Rashi Report"
                  : result.calculation_type === "birth_details"
                    ? "Janma Nakshatra & Rashi Report"
                    : "Combined Rashi & Nakshatra Report"}
              </h2>
            </div>
            <div className="hero-buttons no-print" style={{ marginTop: 0 }}>
              <button type="button" className="secondary-btn compact-btn" onClick={() => window.print()}>
                <Printer size={14} /> Print Report
              </button>
              <button type="button" className="secondary-btn compact-btn" onClick={handleDownloadPdf}>
                <Download size={14} /> Download PDF
              </button>
              {user ? (
                <button type="button" className="primary-btn compact-btn" onClick={handleSaveCurrentReport}>
                  <Save size={14} /> Save History
                </button>
              ) : (
                <Link to="/login?redirect=/rashi-calculator" className="secondary-btn compact-btn">
                  Sign in to Save
                </Link>
              )}
            </div>
          </div>

          {/* THREE MANDATORY CALCULATION RESULT CARDS */}
          <div className="summary-cards-3" style={{ marginBottom: 24 }}>
            {namaData && (
              <div className="mini-stat-card" style={{ borderColor: "#B08D45", background: "#FFFEFA" }}>
                <span className="muted-xs">1. Nama Rashi (నామ రాశి)</span>
                <strong>{namaData.symbol} {namaData.nama_rashi} ({namaData.english_sign})</strong>
                <small>
                  Syllable: <strong>{namaData.starting_syllable}</strong> · Lord: {namaData.nama_rashi_lord}
                </small>
              </div>
            )}
            {birthData && (
              <div className="mini-stat-card" style={{ borderColor: "#B08D45", background: "#FFFEFA" }}>
                <span className="muted-xs">2. Janma Nakshatra (జన్మ నక్షత్రం)</span>
                <strong>{birthData.janma_nakshatra} · Pada {birthData.nakshatra_pada}</strong>
                <small>
                  Lord: {birthData.janma_nakshatra_lord} · Pada Syllable: <strong>{birthData.pada_syllable}</strong>
                </small>
              </div>
            )}
            {birthData && (
              <div className="mini-stat-card" style={{ borderColor: "#B08D45", background: "#FFFEFA" }}>
                <span className="muted-xs">3. Janma Rashi (జన్మ రాశి)</span>
                <strong>{birthData.janma_rashi_symbol} {birthData.janma_rashi} ({birthData.janma_rashi_english})</strong>
                <small>
                  {birthData.janma_rashi_telugu} · Lord: {birthData.janma_rashi_lord}
                </small>
              </div>
            )}
          </div>

          {result.comparison && (
            <div className="reading-highlight-box" style={{ marginBottom: 22 }}>
              <Sparkles size={18} className="gold" />
              <div>
                <strong>Nama Rashi vs. Janma Rashi Comparison:</strong>
                <p style={{ marginTop: 4 }}>{result.comparison.explanation}</p>
              </div>
            </div>
          )}

          <div className="prediction-grid-2">
            {personalData && (
              <div className="prediction-card">
                <h3>Personal Information</h3>
                <div className="summary-list">
                  <div><span>Full Name:</span> <strong>{personalData.full_name}</strong></div>
                  <div><span>Date of Birth:</span> <strong>{personalData.birth_date}</strong></div>
                  <div><span>Exact Birth Time:</span> <strong>{personalData.birth_time}</strong></div>
                  <div><span>Birth City / State / Country:</span> <strong>{personalData.birth_city}{personalData.state ? `, ${personalData.state}` : ""}, {personalData.country}</strong></div>
                  <div><span>Coordinates:</span> <strong>{personalData.latitude}°, {personalData.longitude}°</strong></div>
                  <div><span>Timezone &amp; Offset:</span> <strong>{personalData.timezone} ({personalData.utc_offset_label})</strong></div>
                </div>
              </div>
            )}

            {namaData && (
              <div className="prediction-card">
                <h3>Name-Based Result (Nama Rashi Only)</h3>
                <div className="summary-list">
                  <div><span>First Name:</span> <strong>{namaData.first_name} ({namaData.language})</strong></div>
                  <div><span>Matched Starting Syllable:</span> <strong>{namaData.starting_syllable}</strong></div>
                  <div><span>Nama Rashi (నామ రాశి):</span> <strong>{namaData.nama_rashi} ({namaData.nama_rashi_telugu})</strong></div>
                  <div><span>English Zodiac Sign:</span> <strong>{namaData.english_sign}</strong></div>
                  <div><span>Nama Rashi Lord:</span> <strong>{namaData.nama_rashi_lord}</strong></div>
                  <div><span>Calculation Method:</span> <strong>{namaData.method}</strong></div>
                </div>
              </div>
            )}

            {birthData && (
              <div className="prediction-card">
                <h3>Birth-Based Results</h3>
                <div className="summary-list">
                  <div><span>Janma Nakshatra (జన్మ నక్షత్రం):</span> <strong>{birthData.janma_nakshatra} (#{birthData.janma_nakshatra_number})</strong></div>
                  <div><span>Janma Nakshatra Pada:</span> <strong>Pada {birthData.nakshatra_pada}</strong></div>
                  <div><span>Pada Starting Syllable:</span> <strong>{birthData.pada_syllable}</strong></div>
                  <div><span>Janma Nakshatra Lord:</span> <strong>{birthData.janma_nakshatra_lord}</strong></div>
                  <div><span>Janma Rashi (జన్మ రాశి):</span> <strong>{birthData.janma_rashi} ({birthData.janma_rashi_english})</strong></div>
                  <div><span>Janma Rashi Lord:</span> <strong>{birthData.janma_rashi_lord}</strong></div>
                </div>
              </div>
            )}

            {astroData && (
              <div className="prediction-card">
                <h3>Astronomical Details (Swiss Ephemeris)</h3>
                <div className="summary-list">
                  <div><span>Tropical Moon Longitude:</span> <strong>{astroData.tropical_moon_longitude}°</strong></div>
                  <div><span>Lahiri Ayanamsa:</span> <strong>{astroData.lahiri_ayanamsa}°</strong></div>
                  <div><span>Sidereal Moon Longitude:</span> <strong>{astroData.sidereal_moon_longitude}° ({astroData.sidereal_degree_label})</strong></div>
                  <div><span>Julian Day (UT):</span> <strong>{astroData.julian_day}</strong></div>
                  <div><span>UTC Birth Time:</span> <strong>{astroData.utc_birth_time}</strong></div>
                  <div><span>Ephemeris Method:</span> <strong>{astroData.ephemeris_method}</strong></div>
                </div>
              </div>
            )}
          </div>
        </section>
      )}
    </div>
  );
}
