import { useEffect, useState } from "react";
import { CalendarRange, Sparkles, SunMoon } from "lucide-react";
import { apiRequest } from "../api";

export default function RashiPredictions2027Page() {
  const [rashis, setRashis] = useState([]);
  const [selectedSlug, setSelectedSlug] = useState("mesha");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [disclaimer, setDisclaimer] = useState("");

  useEffect(() => {
    setLoading(true);
    apiRequest("/api/rashi-predictions/2027", { token: "" })
      .then((res) => {
        setRashis(res.rashis || []);
        setDisclaimer(res.disclaimer || "");
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  const current = rashis.find((r) => r.rashi.slug === selectedSlug) || rashis[0];

  const categoryList = current
    ? [
        { key: "love", title: "Love" },
        { key: "marriage", title: "Marriage" },
        { key: "career", title: "Career" },
        { key: "business", title: "Business" },
        { key: "finance", title: "Finance" },
        { key: "family", title: "Family" },
        { key: "health", title: "Health" },
        { key: "education", title: "Education" },
      ]
    : [];

  return (
    <div className="container-page">
      <div className="page-header">
        <span className="section-label">GENERAL GOCHARA TRANSITS — ALL 12 RASHIS</span>
        <h1>2027 Rashi Predictions</h1>
        <p>
          General 2027 predictions for all twelve Vedic Rashis based on 2027 sidereal planetary transits.
          This general forecast is based on Moon-sign transits and does not use your individual birth chart.
        </p>
        <p className="muted-xs">JPL DE421 positions with Lahiri ayanamsa; Rahu and Ketu use the mean lunar node pair.</p>
      </div>

      {error && <div className="error-banner" style={{ marginBottom: 18 }}>{error}</div>}
      {loading && <div className="loading-state">Loading 2027 Gochara predictions for all 12 Rashis...</div>}

      {!loading && rashis.length > 0 && (
        <>
          <div className="zodiac-grid-12">
            {rashis.map((item) => (
              <button
                type="button"
                key={item.rashi.slug}
                className={`zodiac-tile ${selectedSlug === item.rashi.slug ? "active" : ""}`}
                onClick={() => setSelectedSlug(item.rashi.slug)}
              >
                <span className="zodiac-tile-symbol">{item.rashi.symbol}</span>
                <strong>{item.rashi.number}. {item.rashi.label}</strong>
                <small>{item.rashi.element} · Lord: {item.rashi.ruler}</small>
              </button>
            ))}
          </div>

          {current && (
            <div className="stack-gap">
              <div className="glass-panel">
                <div className="reading-title-row">
                  <div className="reading-symbol-circle">{current.rashi.symbol}</div>
                  <div>
                    <div className="badge-row">
                      <span className="badge">Rashi #{current.rashi.number}</span>
                      <span className="badge">{current.rashi.element}</span>
                      <span className="badge">Lord: {current.rashi.ruler}</span>
                    </div>
                    <h2>{current.rashi.label} — 2027 Forecast</h2>
                  </div>
                </div>

                <div className="reading-highlight-box" style={{ marginBottom: 18 }}>
                  <SunMoon size={19} className="gold" />
                  <p>{current.overall_2027}</p>
                </div>

                <div className="summary-cards-3" style={{ marginBottom: 0 }}>
                  <div className="mini-stat-card">
                    <span className="muted-xs">2027 Jupiter Transit</span>
                    <strong>{current.transit_highlights.jupiter}</strong>
                  </div>
                  <div className="mini-stat-card">
                    <span className="muted-xs">2027 Saturn Transit</span>
                    <strong>{current.transit_highlights.saturn}</strong>
                  </div>
                  <div className="mini-stat-card">
                    <span className="muted-xs">2027 Rahu / Ketu Axis</span>
                    <strong>{current.transit_highlights.rahu_ketu}</strong>
                  </div>
                </div>
              </div>

              <div className="prediction-grid-2">
                {categoryList.map((cat) => (
                  <article className="prediction-card" key={cat.key}>
                    <div className="inline-title">
                      <Sparkles size={16} className="gold" />
                      <h3>{cat.title} (2027)</h3>
                    </div>
                    <p className="reading-body" style={{ fontSize: 14 }}>{current.categories[cat.key]}</p>
                  </article>
                ))}
              </div>

              <div className="section-head-split" style={{ marginTop: 10, marginBottom: 4 }}>
                <div>
                  <span className="section-label">JANUARY TO DECEMBER 2027</span>
                  <h2>Monthly Predictions for {current.rashi.label}</h2>
                </div>
              </div>

              <div className="months-grid-12">
                {current.monthly_predictions.map((m) => (
                  <article className="month-card" key={m.month}>
                    <div className="month-card-head">
                      <h3>{m.label}</h3>
                      <CalendarRange size={15} className="gold" />
                    </div>
                    <div className="prediction-basis">{m.transit_summary}</div>
                    {m.transit_changes?.length > 0 && (
                      <p className="muted-xs">
                        <strong>Exact sign ingresses (UTC):</strong> {m.transit_changes.join(" · ")}
                      </p>
                    )}
                    <p className="muted-sm" style={{ color: "#292720" }}>{m.prediction}</p>
                    <p className="muted-xs"><strong>Guidance:</strong> {m.advice}</p>
                  </article>
                ))}
              </div>

              {disclaimer && <div className="disclaimer-box">{disclaimer}</div>}
            </div>
          )}
        </>
      )}
    </div>
  );
}
