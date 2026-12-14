import { useEffect, useState } from "react";
import { useSearchParams, Link } from "react-router-dom";
import { Calendar, Moon, Sparkles } from "lucide-react";
import { apiRequest } from "../api";

const PERIODS = [
  { id: "daily", label: "Daily" },
  { id: "weekly", label: "Weekly" },
  { id: "monthly", label: "Monthly" },
];

export default function HoroscopesPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const initialSign = searchParams.get("sign") || "aries";

  const [signs, setSigns] = useState([]);
  const [selectedSlug, setSelectedSlug] = useState(initialSign);
  const [period, setPeriod] = useState("daily");
  const [selectedDate, setSelectedDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [reading, setReading] = useState(null);
  const [sky, setSky] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    apiRequest("/api/horoscope/signs", { token: "" })
      .then((res) => setSigns(res.signs || []))
      .catch((err) => setError(err.message));
    apiRequest("/api/sky/today", { token: "" })
      .then((res) => setSky(res))
      .catch(() => {});
  }, []);

  useEffect(() => {
    if (!selectedSlug) return;
    let active = true;
    setLoading(true);
    setError("");
    apiRequest(
      `/api/horoscope/${encodeURIComponent(selectedSlug)}?period=${period}&on=${encodeURIComponent(selectedDate)}`,
      { token: "" }
    )
      .then((res) => {
        if (active) setReading(res);
      })
      .catch((err) => {
        if (active) setError(err.message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [selectedSlug, period, selectedDate]);

  const handleSelectSign = (slug) => {
    setSelectedSlug(slug);
    setSearchParams({ sign: slug });
  };

  return (
    <div className="container-page">
      <div className="page-header">
        <span className="section-label">ZODIAC DIRECTORY</span>
        <h1>Zodiac Signs &amp; Horoscopes</h1>
        <p>
          Browse all twelve tropical zodiac signs and read daily, weekly, or monthly reflections.
          For astronomical planet positions at your exact birth time, use the{" "}
          <Link to="/kundli" className="inline-link">Kundli &amp; Birth Chart Generator</Link>.
        </p>
      </div>

      {sky && sky.status === "calculated" && (
        <div className="glass-panel" style={{ marginBottom: 24 }}>
          <div className="section-head-split" style={{ marginBottom: 14 }}>
            <div>
              <span className="section-label">LIVE CELESTIAL SNAPSHOT (JPL DE421)</span>
              <h2 style={{ fontSize: 22, marginTop: 4 }}>
                <Moon size={18} className="gold" style={{ verticalAlign: "middle", marginRight: 8 }} />
                {sky.lunar.phase} ({sky.lunar.illumination_percent}% illuminated)
              </h2>
              <p className="muted-xs">
                {sky.lunar.paksha} · Tithi {sky.lunar.tithi_number} · Moon Rashi: {sky.moon_rashi} · Nakshatra: {sky.moon_nakshatra}
              </p>
            </div>
            {sky.retrograde_planets?.length > 0 && (
              <span className="badge">Retrograde now: {sky.retrograde_planets.join(", ")}</span>
            )}
          </div>
          <div className="chip-row">
            {sky.planets.map((p) => (
              <span className="chip-btn" key={p.name}>
                {p.name}: {p.tropical_sign} / {p.sidereal_sign.split(" ")[0]}
                {p.retrograde && p.name !== "Sun" && p.name !== "Moon" ? " (R)" : ""}
              </span>
            ))}
          </div>
        </div>
      )}

      <div className="zodiac-grid-12">
        {signs.map((sign) => (
          <button
            type="button"
            key={sign.slug}
            className={`zodiac-tile ${selectedSlug === sign.slug ? "active" : ""}`}
            onClick={() => handleSelectSign(sign.slug)}
          >
            <span className="zodiac-tile-symbol">{sign.symbol}</span>
            <strong>{sign.name}</strong>
            <small>{sign.element} · {sign.date_range}</small>
          </button>
        ))}
      </div>

      <div className="glass-panel reading-workspace">
        <div className="reading-controls">
          <div className="segmented-tabs">
            {PERIODS.map((p) => (
              <button
                type="button"
                key={p.id}
                className={`seg-btn ${period === p.id ? "active" : ""}`}
                onClick={() => setPeriod(p.id)}
              >
                {p.label}
              </button>
            ))}
          </div>

          <div className="date-picker-inline">
            <Calendar size={16} className="gold" />
            <input
              type="date"
              min="1900-01-01"
              max="2100-12-31"
              value={selectedDate}
              onChange={(e) => setSelectedDate(e.target.value)}
            />
          </div>
        </div>

        {error && <div className="error-banner">{error}</div>}

        {loading ? (
          <div className="loading-state">Loading celestial reading...</div>
        ) : reading ? (
          <div className="reading-content">
            <div className="reading-title-row">
              <div className="reading-symbol-circle">{reading.sign.symbol}</div>
              <div>
                <div className="badge-row">
                  <span className="badge">{reading.sign.element}</span>
                  <span className="badge">{reading.sign.modality}</span>
                  <span className="badge">{reading.period.toUpperCase()}</span>
                </div>
                <h2>{reading.sign.name}</h2>
                <p className="muted-xs">
                  {reading.sign.date_range} · {reading.traditional_ruler} · Window: {reading.period_start} to {reading.period_end}
                </p>
              </div>
            </div>

            <p className="sign-blurb">{reading.sign.blurb}</p>
            <div className="reading-highlight-box">
              <Sparkles size={18} className="gold" />
              <p>{reading.text}</p>
            </div>

            <div className="disclaimer-box">
              <p>{reading.calendar_range_note}</p>
              <p><strong>Note:</strong> {reading.disclaimer}</p>
            </div>
          </div>
        ) : null}
      </div>
    </div>
  );
}
