import Icon from "../common/Icon.jsx";
import CriteriaList from "./CriteriaList.jsx";
import EligibilitySeal from "./EligibilitySeal.jsx";
import "./SchemeCard.css";

function hostOf(url) {
  try {
    return new URL(url).hostname.replace(/^www\./, "");
  } catch {
    return url;
  }
}

/** One scheme as a counterfoil: what you get above the perforation, your conditions below. */
export default function SchemeCard({ scheme, active, animate, delay, onApply }) {
  const headingId = `scheme-${scheme.id}`;
  return (
    <article className={`scheme-card${active ? " is-active" : ""}`} aria-labelledby={headingId}>
      <div className="scheme-top">
        <div className="scheme-head">
          <p className="scheme-where">
            <span className="tag">{scheme.level === "Central" ? "Central scheme" : `${scheme.state} scheme`}</span>
            {scheme.category && <span className="tag tag-plain">{scheme.category}</span>}
          </p>
          <h3 id={headingId}>{scheme.short_name}</h3>
          {scheme.name !== scheme.short_name && <p className="scheme-fullname">{scheme.name}</p>}
        </div>
        <EligibilitySeal
          score={scheme.eligibility}
          verdict={scheme.verdict}
          seed={scheme.id}
          animate={animate}
          delay={delay}
        />
      </div>

      {scheme.benefit && <p className="scheme-benefit">{scheme.benefit}</p>}

      <div className="perforation" aria-hidden="true" />

      <CriteriaList criteria={scheme.criteria} />
      {scheme.summary && <p className="scheme-summary">{scheme.summary}</p>}
      {scheme.source === "web" && scheme.official_url && (
        <p className="scheme-source">Found on {hostOf(scheme.official_url)}</p>
      )}

      <div className="scheme-actions">
        <button type="button" className="btn btn-primary btn-sm" onClick={() => onApply(scheme)}>
          How to apply
        </button>
        {scheme.official_url && (
          <a className="btn btn-quiet btn-sm" href={scheme.official_url} target="_blank" rel="noopener noreferrer">
            Official site
            <Icon name="external" size={16} />
            <span className="visually-hidden">(opens in a new tab)</span>
          </a>
        )}
      </div>
    </article>
  );
}
