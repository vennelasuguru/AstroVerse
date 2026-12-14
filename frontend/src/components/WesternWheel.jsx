const SIGN_SYMBOLS = ["♈", "♉", "♊", "♋", "♌", "♍", "♎", "♏", "♐", "♑", "♒", "♓"];
const PLANET_CODES = {
  Sun: "Su",
  Moon: "Mo",
  Mercury: "Me",
  Venus: "Ve",
  Mars: "Ma",
  Jupiter: "Ju",
  Saturn: "Sa",
  Uranus: "Ur",
  Neptune: "Ne",
  Pluto: "Pl",
};

function polarToCartesian(cx, cy, r, angleDeg) {
  // Place 0 deg Ascendant at 9 o'clock (180 deg SVG) and go counter-clockwise
  const rad = ((180 - angleDeg) * Math.PI) / 180;
  return {
    x: cx + r * Math.cos(rad),
    y: cy + r * Math.sin(rad),
  };
}

export default function WesternWheel({ chart }) {
  if (!chart || !chart.planets?.length) return null;

  const cx = 200;
  const cy = 200;
  const ascLon = chart.angles?.[0]?.longitude ?? 0;

  return (
    <div className="kundli-svg-wrap">
      <svg
        viewBox="0 0 400 400"
        className="kundli-svg"
        role="img"
        aria-label="Western Tropical Natal Chart Wheel"
      >
        <defs>
          <radialGradient id="wheelBgIvory" cx="50%" cy="50%" r="70%">
            <stop offset="0%" stopColor="#FFFEFA" />
            <stop offset="100%" stopColor="#F1EBDD" />
          </radialGradient>
        </defs>

        <circle cx={cx} cy={cy} r="190" fill="url(#wheelBgIvory)" stroke="#B08D45" strokeWidth="2" />
        <circle cx={cx} cy={cy} r="150" fill="none" stroke="rgba(176,141,69,0.5)" strokeWidth="1.2" />
        <circle cx={cx} cy={cy} r="82" fill="none" stroke="rgba(176,141,69,0.4)" strokeWidth="1" />

        {/* 12 Zodiac Sign Segments rotated relative to Ascendant */}
        {SIGN_SYMBOLS.map((sym, idx) => {
          const startAngle = idx * 30 - ascLon;
          const midAngle = startAngle + 15;
          const pOuter = polarToCartesian(cx, cy, 190, startAngle);
          const pInner = polarToCartesian(cx, cy, 150, startAngle);
          const pLabel = polarToCartesian(cx, cy, 170, midAngle);
          return (
            <g key={idx}>
              <line
                x1={pInner.x}
                y1={pInner.y}
                x2={pOuter.x}
                y2={pOuter.y}
                stroke="rgba(176,141,69,0.45)"
                strokeWidth="1"
              />
              <text
                x={pLabel.x}
                y={pLabel.y}
                textAnchor="middle"
                dominantBaseline="middle"
                className="kundli-sign-num"
                fontSize="15"
              >
                {sym}
              </text>
            </g>
          );
        })}

        {/* Equal House Cusps (every 30 deg from Ascendant) */}
        {Array.from({ length: 12 }).map((_, hIdx) => {
          const deg = hIdx * 30;
          const p1 = polarToCartesian(cx, cy, 82, deg);
          const p2 = polarToCartesian(cx, cy, 150, deg);
          return (
            <line
              key={hIdx}
              x1={p1.x}
              y1={p1.y}
              x2={p2.x}
              y2={p2.y}
              stroke={hIdx % 3 === 0 ? "rgba(176,141,69,0.65)" : "rgba(41,39,32,0.14)"}
              strokeDasharray={hIdx % 3 === 0 ? undefined : "3 3"}
              strokeWidth={hIdx % 3 === 0 ? "1.3" : "0.8"}
            />
          );
        })}

        {/* Plot Planets */}
        {chart.planets.map((p, idx) => {
          const relAngle = p.longitude - ascLon;
          const radius = idx % 2 === 0 ? 124 : 104;
          const pos = polarToCartesian(cx, cy, radius, relAngle);
          const tick = polarToCartesian(cx, cy, 148, relAngle);
          return (
            <g key={p.name}>
              <line
                x1={pos.x}
                y1={pos.y}
                x2={tick.x}
                y2={tick.y}
                stroke="rgba(176,141,69,0.45)"
                strokeWidth="0.9"
              />
              <circle cx={pos.x} cy={pos.y} r="11" fill="#FFFEFA" stroke="#B08D45" strokeWidth="1.4" />
              <text
                x={pos.x}
                y={pos.y}
                textAnchor="middle"
                dominantBaseline="middle"
                fill="#292720"
                fontSize="9"
                fontWeight="700"
              >
                {PLANET_CODES[p.name] || p.name.slice(0, 2)}
              </text>
            </g>
          );
        })}

        {/* Center label */}
        <text x={cx} y={cy - 6} textAnchor="middle" className="kundli-lagna-tag">TROPICAL</text>
        <text x={cx} y={cy + 10} textAnchor="middle" className="kundli-planet-text" fontSize="11">
          {chart.angles?.[0] ? `ASC ${chart.angles[0].sign}` : "NATAL SKY"}
        </text>
      </svg>
      <p className="muted-xs center-text">
        Western Tropical Natal Wheel (ASC at 9 o&apos;clock · Outer ring = Zodiac signs · Inner ring = Planets)
      </p>
    </div>
  );
}
