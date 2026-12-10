export default function TypingDots({ label = "Working" }) {
  return (
    <span className="typing" role="status">
      <span className="visually-hidden">{label}…</span>
      <span className="typing-dot" />
      <span className="typing-dot" />
      <span className="typing-dot" />
    </span>
  );
}
