const PLANET_ABBR = {
  Sun: "Su",
  Moon: "Mo",
  Mars: "Ma",
  Mercury: "Me",
  Jupiter: "Ju",
  Venus: "Ve",
  Saturn: "Sa",
  Rahu: "Ra",
  Ketu: "Ke",
};

const RASHI_LABELS = [
  "Mesha",
  "Vrishabha",
  "Mithuna",
  "Karka",
  "Simha",
  "Kanya",
  "Tula",
  "Vrischika",
  "Dhanu",
  "Makara",
  "Kumbha",
  "Meena",
];

// Traditional South Indian Rashi grid coordinates (4x4 outer ring, clockwise from Pisces top-left)
const SOUTH_INDIAN_CELLS = [
  { signIndex: 11, row: 1, col: 1 }, // Meena (Pisces)
  { signIndex: 0, row: 1, col: 2 },  // Mesha (Aries)
  { signIndex: 1, row: 1, col: 3 },  // Vrishabha (Taurus)
  { signIndex: 2, row: 1, col: 4 },  // Mithuna (Gemini)
  { signIndex: 3, row: 2, col: 4 },  // Karka (Cancer)
  { signIndex: 4, row: 3, col: 4 },  // Simha (Leo)
  { signIndex: 5, row: 4, col: 4 },  // Kanya (Virgo)
  { signIndex: 6, row: 4, col: 3 },  // Tula (Libra)
  { signIndex: 7, row: 4, col: 2 },  // Vrischika (Scorpio)
  { signIndex: 8, row: 4, col: 1 },  // Dhanu (Sagittarius)
  { signIndex: 9, row: 3, col: 1 },  // Makara (Capricorn)
  { signIndex: 10, row: 2, col: 1 }, // Kumbha (Aquarius)
];

export default function KundliDiagram({ vedic, mode = "rashi" }) {
  if (!vedic || !vedic.houses || vedic.houses.length === 0) {
    return null;
  }

  const isNavamsa = mode === "navamsa" && vedic.navamsa_houses?.length === 12;
  const houseList = isNavamsa ? vedic.navamsa_houses : vedic.houses;
  const lagnaSignIndex = isNavamsa
    ? vedic.lagna?.navamsa_sign_index
    : vedic.lagna?.sign_index;

  const retroSet = new Set(
    (vedic.planets || []).filter((p) => p.retrograde).map((p) => p.name)
  );

  const bySign = {};
  houseList.forEach((h) => {
    bySign[h.sign_index] = h;
  });

  return (
    <div className="kundli-svg-wrap">
      <div
        className="south-kundli-grid"
        role="img"
        aria-label={isNavamsa ? "South Indian Navamsa D9 Kundli Chart" : "South Indian Rashi D1 Vedic Kundli Chart"}
      >
        {SOUTH_INDIAN_CELLS.map(({ signIndex, row, col }) => {
          const houseData = bySign[signIndex];
          const isLagna = signIndex === lagnaSignIndex;
          const occupants = houseData?.planets || [];

          return (
            <div
              key={signIndex}
              className={`south-cell ${isLagna ? "is-lagna" : ""}`}
              style={{ gridRow: row, gridColumn: col }}
            >
              <div className="south-cell-head">
                <span className="south-rashi-name">{RASHI_LABELS[signIndex]}</span>
                {houseData && <span className="south-house-tag">H{houseData.house}</span>}
              </div>

              {isLagna && <span className="south-lagna-pill">LAGNA</span>}

              <div className="south-planets-wrap">
                {occupants.map((name) => {
                  const abbr = PLANET_ABBR[name] || name.slice(0, 2);
                  const isRetro = retroSet.has(name) && name !== "Rahu" && name !== "Ketu";
                  return (
                    <span
                      key={name}
                      className={`south-planet-chip ${isRetro ? "retro" : ""}`}
                      title={`${name}${isRetro ? " (Retrograde)" : ""}`}
                    >
                      {abbr}{isRetro ? "*" : ""}
                    </span>
                  );
                })}
              </div>
            </div>
          );
        })}

        <div className="south-center-box">
          <h4>{isNavamsa ? "NAVAMSA (D9)" : "RASHI KUNDLI (D1)"}</h4>
          <p><strong>South Indian Chart</strong></p>
          {vedic.lagna && (
            <p>
              Lagna:{" "}
              <strong>
                {isNavamsa
                  ? vedic.lagna.navamsa_sanskrit_sign || vedic.lagna.navamsa_sign
                  : vedic.lagna.rashi_short || vedic.lagna.sign}
              </strong>
            </p>
          )}
          {!isNavamsa && vedic.rashi && (
            <p>
              Rashi: <strong>{vedic.rashi.rashi_short || vedic.rashi.sign}</strong>
            </p>
          )}
          {!isNavamsa && vedic.rashi && (
            <p>
              {vedic.rashi.nakshatra} (P{vedic.rashi.pada})
            </p>
          )}
          <p className="muted-xs" style={{ fontSize: 10 }}>{vedic.ayanamsa_label}</p>
        </div>
      </div>

      <p className="muted-xs center-text">
        Traditional South Indian {isNavamsa ? "Navamsa (D9)" : "Rashi (D1)"} Chart · Fixed clockwise Rashis (Meena top-left) · * = Retrograde
      </p>
    </div>
  );
}
