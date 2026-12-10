import { WIZARD_STEPS, stepAnswerText } from "../../data/wizardSteps.js";
import "./ProfileReview.css";

/** The answers as a form the user can check before searching. */
export default function ProfileReview({ answers, locked, searching, onEdit, onSearch }) {
  return (
    <section className="review" aria-label="Your details">
      <dl className="review-list">
        {WIZARD_STEPS.map((step) => {
          const value = answers[step.key];
          return (
            <div className="review-row" key={step.key}>
              <dt>{step.label}</dt>
              <dd>{value === undefined || value === "" ? <span className="review-empty">Not given</span> : stepAnswerText(step, value)}</dd>
              {!locked && (
                <button type="button" className="btn-link review-change" onClick={() => onEdit(step.key)}>
                  Change<span className="visually-hidden"> {step.label.toLowerCase()}</span>
                </button>
              )}
            </div>
          );
        })}
      </dl>
      {!locked && (
        <div className="review-actions">
          <button type="button" className="btn btn-primary" onClick={onSearch} disabled={searching}>
            {searching ? "Finding schemes…" : "Find my schemes"}
          </button>
          <p>Your answers are only used to match schemes.</p>
        </div>
      )}
    </section>
  );
}
