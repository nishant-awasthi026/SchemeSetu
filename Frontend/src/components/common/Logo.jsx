import "./Logo.css";

// Setu = bridge: a deck over an arch.
export function BridgeMark({ size = 28 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" aria-hidden="true">
      <g fill="none" stroke="currentColor" strokeWidth="2.6" strokeLinecap="round">
        <path d="M4 11h24" />
        <path d="M8 11v13M24 11v13" />
        <path d="M8 24a8 8 0 0 1 16 0" />
      </g>
    </svg>
  );
}

export default function Logo() {
  return (
    <span className="logo">
      <BridgeMark />
      <span className="logo-word">SchemeSetu</span>
    </span>
  );
}
