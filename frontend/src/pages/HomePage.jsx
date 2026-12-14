import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  CalendarClock,
  Compass,
  Hash,
  Moon,
  Orbit,
  Quote,
  Sparkles,
  Sun,
  UserCheck,
} from "lucide-react";
import { apiRequest } from "../api";

const PILLARS = [
  {
    icon: Orbit,
    title: "South Indian Kundli",
    description: "Calculate Lagna, Rashi, Nakshatra, Pada, Navamsa (D9), Antardasha, and South Indian Rashi charts.",
    label: "LAHIRI SIDEREAL",
    to: "/kundli?tab=chart",
  },
  {
    icon: Sun,
    title: "Western Birth Chart",
    description: "Explore tropical planetary longitudes, Ascendant, Midheaven, equal houses, and lunar nodes.",
    label: "JPL DE421 EPHEMERIS",
    to: "/kundli?tab=chart",
  },
  {
    icon: Compass,
    title: "Sun-Sign Compatibility",
    description: "Compare two birth dates using exact solar longitudes, angular separation, and element notes.",
    label: "RELATIONSHIPS",
    to: "/kundli?tab=compatibility",
  },
  {
    icon: Hash,
    title: "Pythagorean Numerology",
    description: "Step-by-step life path digit reduction preserving master numbers 11, 22, and 33.",
    label: "LIFE PATH",
    to: "/kundli?tab=numerology",
  },
];

export default function HomePage() {
  const [signs, setSigns] = useState([]);
  const [selectedSlug, setSelectedSlug] = useState("aries");
  const [dailyPreview, setDailyPreview] = useState(null);
  const [services, setServices] = useState([]);
  const [astrologers, setAstrologers] = useState([]);
  const [testimonials, setTestimonials] = useState([]);

  useEffect(() => {
    apiRequest("/api/horoscope/signs", { token: "" })
      .then((res) => setSigns(res.signs || []))
      .catch(() => { });
    apiRequest("/api/services", { token: "" })
      .then((res) => setServices(res.services || []))
      .catch(() => { });
    apiRequest("/api/astrologers", { token: "" })
      .then((res) => setAstrologers(res.astrologers || []))
      .catch(() => { });
    apiRequest("/api/testimonials", { token: "" })
      .then((res) => setTestimonials(res.testimonials || []))
      .catch(() => { });
  }, []);

  useEffect(() => {
    if (!selectedSlug) return;
    let active = true;
    apiRequest(`/api/horoscope/${selectedSlug}?period=daily`, { token: "" })
      .then((res) => {
        if (active) setDailyPreview(res);
      })
      .catch(() => { });
    return () => {
      active = false;
    };
  }, [selectedSlug]);

  return (
    <div className="home-page">
      <section className="hero">
        <div className="hero-glow" />
        <div className="hero-content">
          <div className="eyebrow">
            <Sparkles size={14} /> YOUR JOURNEY THROUGH THE COSMOS
          </div>
          <h1>
            Discover What the Universe Holds for You✨


          </h1>
          <p>
            Explore Vedic Kundli and Western tropical birth charts powered by JPL DE421
            planetary ephemeris, daily zodiac reflections, and private 1-on-1 consultations.
          </p>
          <div className="hero-buttons">
            <Link to="/kundli" className="primary-btn">
              Generate Your Kundli <ArrowRight size={17} />
            </Link>
            <Link to="/book" className="secondary-btn">
              Book Consultation
            </Link>
          </div>
          <div className="hero-note">
            <Sparkles size={15} /> Traditional astrology &amp; real astronomical positions — never fear-based claims.
          </div>
        </div>

        <div className="zodiac-art" aria-label="Decorative cosmic illustration">
          <div className="orbit orbit-one" />
          <div className="orbit orbit-two" />
          <div className="orbit orbit-three" />
          <div className="orbit-center">
            <Moon size={62} strokeWidth={1} />
            <span>✦</span>
          </div>
          <div className="planet planet-one" />
          <div className="planet planet-two" />
          <div className="planet planet-three" />
          <div className="art-caption">
            <span>✧</span> WRITTEN IN THE STARS <span>✧</span>
          </div>
        </div>
      </section>

      <section className="section-block">
        <div className="section-head">
          <span className="section-label">EXPLORE THE UNIVERSE</span>
          <h2>Ancient Wisdom. Modern Precision.</h2>
          <p>Four integrated astrology &amp; numerology workflows built around transparent calculations.</p>
        </div>
        <div className="features-grid">
          {PILLARS.map((feature) => {
            const Icon = feature.icon;
            return (
              <article className="feature-card" key={feature.title}>
                <div className="feature-icon">
                  <Icon size={27} />
                </div>
                <span className="card-label">{feature.label}</span>
                <h3>{feature.title}</h3>
                <p>{feature.description}</p>
                <Link to={feature.to}>
                  Open Tool <ArrowRight size={15} />
                </Link>
              </article>
            );
          })}
        </div>
      </section>

      {signs.length > 0 && (
        <section className="section-block">
          <div className="section-head-split">
            <div>
              <span className="section-label">TODAY&apos;S REFLECTION</span>
              <h2>Zodiac Signs &amp; Daily Horoscope</h2>
            </div>
            <Link to="/horoscopes" className="text-link">
              All Daily, Weekly &amp; Monthly Readings <ArrowRight size={15} />
            </Link>
          </div>

          <div className="zodiac-strip">
            {signs.map((sign) => (
              <button
                type="button"
                key={sign.slug}
                className={`zodiac-pill ${selectedSlug === sign.slug ? "active" : ""}`}
                onClick={() => setSelectedSlug(sign.slug)}
              >
                <span className="zodiac-symbol">{sign.symbol}</span>
                <span>{sign.name}</span>
              </button>
            ))}
          </div>

          {dailyPreview && (
            <div className="glass-panel daily-preview-card">
              <div className="daily-preview-top">
                <div>
                  <span className="badge">{dailyPreview.sign.element} · {dailyPreview.sign.modality}</span>
                  <h3>
                    {dailyPreview.sign.symbol} {dailyPreview.sign.name} — Daily Reflection
                  </h3>
                  <p className="muted-xs">{dailyPreview.sign.date_range} · {dailyPreview.traditional_ruler}</p>
                </div>
                <Link to={`/horoscopes?sign=${dailyPreview.sign.slug}`} className="secondary-btn">
                  Weekly &amp; Monthly
                </Link>
              </div>
              <p className="reading-body">{dailyPreview.text}</p>
              <p className="disclaimer-note">{dailyPreview.disclaimer}</p>
            </div>
          )}
        </section>
      )}

      {services.length > 0 && (
        <section className="section-block">
          <div className="section-head-split">
            <div>
              <span className="section-label">FREE CONSULTATIONS &amp; STUDIO SESSIONS</span>
              <h2>All Services Completely Free</h2>
            </div>
          </div>
          <div className="cards-grid-3">
            {services.slice(0, 6).map((service) => (
              <article className="glass-card service-card" key={service.id}>
                <div className="service-card-top">
                  <span className="badge">{service.duration_minutes} min</span>
                  <span className="free-tag">FREE</span>
                </div>
                <h3>{service.name}</h3>
                <p>{service.summary}</p>
                <div className="card-actions">
                  <Link to={`/book?service=${service.slug}`} className="primary-btn small-btn">
                    <CalendarClock size={15} /> Book Free Session
                  </Link>
                </div>
              </article>
            ))}
          </div>
        </section>
      )}

      {(astrologers.length > 0 || testimonials.length > 0) && (
        <section className="section-block two-col-showcase">
          {astrologers.length > 0 && (
            <div>
              <span className="section-label">STUDIO CONSULTANTS</span>
              <h2 className="sub-heading">Guided by Experience</h2>
              <div className="stack-gap">
                {astrologers.map((person) => (
                  <article className="glass-card" key={person.id}>
                    <div className="inline-title">
                      <UserCheck size={18} className="gold" />
                      <div>
                        <h3>{person.name}</h3>
                        <span className="muted-xs">{person.role_title}</span>
                      </div>
                    </div>
                    <p>{person.bio}</p>
                  </article>
                ))}
              </div>
            </div>
          )}

          {testimonials.length > 0 && (
            <div>
              <span className="section-label">CLIENT NOTES</span>
              <h2 className="sub-heading">Reflections from Sessions</h2>
              <div className="stack-gap">
                {testimonials.map((item) => (
                  <article className="glass-card" key={item.id}>
                    <Quote size={18} className="gold" />
                    <p className="quote-text">&ldquo;{item.quote}&rdquo;</p>
                    <div className="quote-meta">
                      <strong>{item.author_name}</strong> · <span>{item.service_label}</span>
                    </div>
                  </article>
                ))}
              </div>
            </div>
          )}
        </section>
      )}


    </div>
  );
}
