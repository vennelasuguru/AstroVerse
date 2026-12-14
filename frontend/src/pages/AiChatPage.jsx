import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { MessageSquareText, Send, Sparkles } from "lucide-react";
import { apiRequest } from "../api";
import { useAuth } from "../context/AuthContext";

const STARTER_PROMPTS = [
  "Summarize my Lagna, Janma Rashi, Nakshatra, and Pada.",
  "What does my current Mahadasha and Antardasha indicate?",
  "What do 2027 transits highlight for my career and finances?",
  "What does my chart say about love and marriage?",
];

function renderInlineMarkdown(text, keyPrefix) {
  const parts = text.split(/(\*\*[^*]+\*\*|__[^_]+__|\*[^*]+\*|_[^_]+_)/g).filter(Boolean);
  return parts.map((part, index) => {
    const key = `${keyPrefix}-${index}`;
    if ((part.startsWith("**") && part.endsWith("**")) || (part.startsWith("__") && part.endsWith("__"))) {
      return <strong key={key}>{part.slice(2, -2)}</strong>;
    }
    if ((part.startsWith("*") && part.endsWith("*")) || (part.startsWith("_") && part.endsWith("_"))) {
      return <em key={key}>{part.slice(1, -1)}</em>;
    }
    return part;
  });
}

function AssistantMessage({ content }) {
  const normalized = String(content || "")
    .replace(/\\r\\n|\\n/g, "\n")
    .replace(/\\t/g, " ")
    .replace(/\\([\\`*_{}\[\]()#+.!>~-])/g, "$1")
    .replace(/\r\n?/g, "\n")
    .replace(/```/g, "")
    .trim();
  const blocks = [];
  let paragraph = [];
  let list = [];

  const flushParagraph = () => {
    if (paragraph.length) {
      blocks.push({ type: "paragraph", lines: paragraph });
      paragraph = [];
    }
  };
  const flushList = () => {
    if (list.length) {
      blocks.push({ type: "list", items: list });
      list = [];
    }
  };

  normalized.split("\n").forEach((rawLine) => {
    const line = rawLine.trim();
    if (!line) {
      flushParagraph();
      flushList();
      return;
    }
    const heading = line.match(/^#{1,6}\s+(.+)$/);
    if (heading) {
      flushParagraph();
      flushList();
      blocks.push({ type: "heading", text: heading[1].replace(/\s*#+\s*$/, "") });
      return;
    }
    const bullet = line.match(/^(?:[-*+]\s+|\d+[.)]\s+)(.+)$/);
    if (bullet) {
      flushParagraph();
      list.push(bullet[1]);
      return;
    }
    flushList();
    paragraph.push(line);
  });
  flushParagraph();
  flushList();

  return (
    <div className="assistant-message-content">
      {blocks.map((block, index) => {
        if (block.type === "heading") {
          return <h3 key={index}>{renderInlineMarkdown(block.text, `heading-${index}`)}</h3>;
        }
        if (block.type === "list") {
          return (
            <ul key={index}>
              {block.items.map((item, itemIndex) => (
                <li key={itemIndex}>{renderInlineMarkdown(item, `list-${index}-${itemIndex}`)}</li>
              ))}
            </ul>
          );
        }
        return <p key={index}>{renderInlineMarkdown(block.lines.join(" "), `paragraph-${index}`)}</p>;
      })}
    </div>
  );
}

export default function AiChatPage() {
  const { user } = useAuth();
  const [profiles, setProfiles] = useState([]);
  const [selectedProfileId, setSelectedProfileId] = useState("");
  const [chartContext, setChartContext] = useState(null);
  const [messages, setMessages] = useState([
    {
      role: "assistant",
      content:
        "Namaste! I am your AstroVerse AI Astrology Assistant. Ask me anything about your calculated birth chart, Lagna, Rashi, Nakshatra, Pada, houses, Dasha, or 2027 planetary transits.",
    },
  ]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");
  const endRef = useRef(null);

  useEffect(() => {
    if (!user) {
      setProfiles([]);
      return;
    }
    apiRequest("/api/me/birth-profiles")
      .then((res) => {
        const list = res.profiles || [];
        setProfiles(list);
        if (list.length > 0) {
          setSelectedProfileId(String(list[0].id));
        }
      })
      .catch(() => {});
  }, [user]);

  useEffect(() => {
    if (!selectedProfileId) return;
    apiRequest("/api/ai-chat", {
      method: "POST",
      body: {
        question: "Summarize my Lagna, Janma Rashi, Nakshatra, Pada, and current Dasha.",
        birth_profile_id: Number(selectedProfileId),
        history: [],
      },
    })
      .then((res) => {
        if (res.context) setChartContext(res.context);
      })
      .catch(() => {});
  }, [selectedProfileId]);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const sendQuestion = async (questionText) => {
    const trimmed = questionText.trim();
    if (!trimmed || sending) return;

    setError("");
    const userMsg = { role: "user", content: trimmed };
    const nextHistory = [...messages, userMsg];
    setMessages(nextHistory);
    setInput("");
    setSending(true);

    try {
      const res = await apiRequest("/api/ai-chat", {
        method: "POST",
        body: {
          question: trimmed,
          birth_profile_id: selectedProfileId ? Number(selectedProfileId) : null,
          history: nextHistory.slice(-8),
        },
      });
      if (res.context) setChartContext(res.context);
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: res.answer, engine: res.engine },
      ]);
    } catch (err) {
      setError(err.message);
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="container-page">
      <div className="page-header">
        <span className="section-label">CHART-GROUNDED VEDIC ASSISTANT</span>
        <h1>AI Astrology Chat</h1>
        <p>
          Connected directly to your calculated birth details, coordinates, Lagna, Rashi, Nakshatra, Pada,
          planetary houses, Vimshottari Dasha, and 2027 transits. Never fabricates uncalculated details.
        </p>
      </div>

      <div className="chat-layout">
        <aside className="glass-panel stack-gap">
          <div className="inline-title">
            <Sparkles size={18} className="gold" />
            <h2>Active Chart Context</h2>
          </div>

          {!user ? (
            <div className="info-banner">
              <Link to="/login?redirect=/ai-chat" className="inline-link">Sign in</Link> and save a birth profile in{" "}
              <Link to="/kundli" className="inline-link">Birth Kundli</Link> so the AI can read your calculated chart.
            </div>
          ) : profiles.length === 0 ? (
            <div className="warning-banner">
              No saved birth profile yet.{" "}
              <Link to="/kundli" className="inline-link">Generate &amp; save your Kundli</Link> first.
            </div>
          ) : (
            <div className="field">
              <label htmlFor="chat-profile">Select Birth Profile</label>
              <select
                id="chat-profile"
                value={selectedProfileId}
                onChange={(e) => setSelectedProfileId(e.target.value)}
              >
                {profiles.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.full_name || p.label} ({p.birth_date})
                  </option>
                ))}
              </select>
            </div>
          )}

          {chartContext && (
            <div className="stack-gap" style={{ gap: 8 }}>
              <div className="mini-stat-card">
                <span className="muted-xs">Birth Details &amp; Coordinates</span>
                <strong style={{ fontSize: 14 }}>{chartContext.birth_details.full_name}</strong>
                <small>
                  {chartContext.birth_details.birth_date} · {chartContext.birth_details.birth_time}
                </small>
                <small>{chartContext.birth_details.location_name}</small>
                <small>
                  {chartContext.birth_details.latitude}°, {chartContext.birth_details.longitude}° ({chartContext.birth_details.timezone})
                </small>
              </div>
              {chartContext.lagna && (
                <div className="mini-stat-card">
                  <span className="muted-xs">Lagna &amp; Rashi</span>
                  <strong style={{ fontSize: 14 }}>Lagna: {chartContext.lagna.sign}</strong>
                  <small>Rashi: {chartContext.rashi?.sign}</small>
                  <small>Nakshatra: {chartContext.rashi?.nakshatra} (Pada {chartContext.rashi?.pada})</small>
                </div>
              )}
              {chartContext.current_dasha && (
                <div className="mini-stat-card">
                  <span className="muted-xs">Active Vimshottari Dasha</span>
                  <strong style={{ fontSize: 14 }}>
                    {chartContext.current_dasha.mahadasha} – {chartContext.current_dasha.antardasha}
                  </strong>
                  <small>Until {chartContext.current_dasha.antardasha_end}</small>
                </div>
              )}
            </div>
          )}

          <div className="stack-gap" style={{ gap: 8 }}>
            <span className="muted-xs">Quick Prompts:</span>
            {STARTER_PROMPTS.map((q) => (
              <button
                key={q}
                type="button"
                className="chip-btn"
                style={{ textAlign: "left", borderRadius: 8 }}
                onClick={() => sendQuestion(q)}
              >
                {q}
              </button>
            ))}
          </div>
        </aside>

        <section className="glass-panel chat-window">
          <div className="chat-messages">
            {messages.map((m, idx) => (
              <div key={idx} className={`chat-bubble ${m.role}`}>
                {m.role === "assistant" && (
                  <div className="inline-title" style={{ marginBottom: 6 }}>
                    <MessageSquareText size={14} className="gold" />
                    <strong style={{ fontSize: 12, color: "#8F6F2E" }}>AstroVerse Guide</strong>
                  </div>
                )}
                {m.role === "assistant" ? <AssistantMessage content={m.content} /> : <div>{m.content}</div>}
              </div>
            ))}
            <div ref={endRef} />
          </div>

          {error && <div className="error-banner" style={{ margin: "0 16px 8px" }}>{error}</div>}

          <form
            className="chat-input-bar"
            onSubmit={(e) => {
              e.preventDefault();
              sendQuestion(input);
            }}
          >
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask about your career, marriage, Dasha, Nakshatra, or 2027 transits..."
              disabled={sending}
            />
            <button type="submit" className="primary-btn compact-btn" disabled={sending || !input.trim()}>
              <Send size={15} />
              <span>{sending ? "Thinking..." : "Send"}</span>
            </button>
          </form>
        </section>
      </div>
    </div>
  );
}
