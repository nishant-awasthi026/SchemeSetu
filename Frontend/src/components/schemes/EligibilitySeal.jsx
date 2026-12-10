import { stampRotation } from "../../utils/format.js";
import "./EligibilitySeal.css";

const TICKS = 24;
const SHORT_VERDICT = {
  "Highly eligible": "Highly",
  "Likely eligible": "Likely",
  "Partly eligible": "Partly",
  Unlikely: "Unlikely",
};

/**
 * A rubber stamp showing the match percentage. The ring of 24 ticks fills in
 * proportion to the score; stamps below 60% use red ink.
 */
export default function EligibilitySeal({ score, verdict, seed, size = 104, animate = false, delay = 0 }) {
  const filled = Math.round((score / 100) * TICKS);
  const tone = score >= 60 ? "violet" : "red";
  const rotation = stampRotation(seed);

  return (
    <div
      className={`seal seal-${tone}${animate ? " seal-animate" : ""}`}
      style={{ "--rot": `${rotation}deg`, "--delay": `${delay}ms`, width: size, height: size }}
      role="img"
      aria-label={`${score}% match, ${verdict.toLowerCase()}`}
    >
      <svg viewBox="0 0 120 120" width={size} height={size} aria-hidden="true">
        <g filter="url(#ink-press)" fill="none" stroke="currentColor">
          <circle cx="60" cy="60" r="56" strokeWidth="3.2" />
          <circle cx="60" cy="60" r="41" strokeWidth="1.6" />
          {Array.from({ length: TICKS }, (_, i) => {
            const angle = (i / TICKS) * Math.PI * 2 - Math.PI / 2;
            const x1 = 60 + Math.cos(angle) * 45;
            const y1 = 60 + Math.sin(angle) * 45;
            const x2 = 60 + Math.cos(angle) * 52;
            const y2 = 60 + Math.sin(angle) * 52;
            return (
              <line
                key={i}
                x1={x1}
                y1={y1}
                x2={x2}
                y2={y2}
                strokeWidth="3.4"
                strokeLinecap="round"
                opacity={i < filled ? 1 : 0.2}
              />
            );
          })}
        </g>
        <g filter="url(#ink-text)" fill="currentColor">
          <text x="60" y="64" textAnchor="middle" className="seal-number">
            {score}
            <tspan className="seal-percent">%</tspan>
          </text>
          <text x="60" y="83" textAnchor="middle" className="seal-word">
            {SHORT_VERDICT[verdict] ?? verdict}
          </text>
        </g>
      </svg>
    </div>
  );
}
