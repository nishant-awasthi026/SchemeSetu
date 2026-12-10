import { useMemo, useState } from "react";
import { STATES } from "../../data/options.js";

/** Type to filter, tap to choose. Enter picks the first match. */
export default function StateInput({ step, current, onSubmit }) {
  const [query, setQuery] = useState("");
  const matches = useMemo(() => {
    const q = query.trim().toLowerCase();
    return q ? STATES.filter((s) => s.toLowerCase().includes(q)) : STATES;
  }, [query]);

  return (
    <form
      className="wizard-form"
      onSubmit={(event) => {
        event.preventDefault();
        if (matches.length) onSubmit(matches[0]);
      }}
    >
      <label className="visually-hidden" htmlFor="step-state">
        Search states and union territories
      </label>
      <input
        id="step-state"
        className="field"
        type="search"
        placeholder="Type to search, e.g. Bihar"
        value={query}
        onChange={(e) => setQuery(e.target.value)}
        autoComplete="address-level1"
        autoFocus
      />
      <div className="chips chips-scroll" role="group" aria-label={step.label}>
        {matches.map((state) => (
          <button key={state} type="button" className={`chip${state === current ? " is-current" : ""}`} onClick={() => onSubmit(state)}>
            {state}
          </button>
        ))}
        {!matches.length && <p className="wizard-empty">No state or union territory matches “{query}”.</p>}
      </div>
    </form>
  );
}
