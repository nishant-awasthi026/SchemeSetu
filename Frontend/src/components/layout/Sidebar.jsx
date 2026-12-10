import { useEffect, useRef } from "react";
import { useAuth } from "../../hooks/useAuth.jsx";
import { WIZARD_STEPS, stepAnswerText } from "../../data/wizardSteps.js";
import Icon from "../common/Icon.jsx";
import Logo from "../common/Logo.jsx";
import "./Sidebar.css";

const SUMMARY_KEYS = ["state", "dob", "occupation", "annual_income", "caste", "area"];

function ProfileSummary({ answers, onEdit }) {
  const filled = SUMMARY_KEYS.filter((key) => answers[key] !== undefined && answers[key] !== "");
  return (
    <section className="side-section" aria-labelledby="side-profile">
      <div className="side-heading">
        <h2 id="side-profile">{answers.name ? answers.name : "Your details"}</h2>
        {filled.length > 0 && (
          <button type="button" className="side-icon-btn" onClick={onEdit} aria-label="Edit your details">
            <Icon name="edit" size={16} />
          </button>
        )}
      </div>
      {filled.length === 0 ? (
        <p className="side-empty">Answer the questions in the chat and your details will appear here.</p>
      ) : (
        <dl className="side-facts">
          {filled.map((key) => {
            const step = WIZARD_STEPS.find((s) => s.key === key);
            const value = key === "state" && answers.district ? `${answers.district}, ${answers.state}` : stepAnswerText(step, answers[key]);
            return (
              <div key={key}>
                <dt>{key === "state" ? "Lives in" : step.label}</dt>
                <dd>{value}</dd>
              </div>
            );
          })}
        </dl>
      )}
    </section>
  );
}

function MatchList({ schemes, activeId, onPick }) {
  if (!schemes.length) return null;
  return (
    <section className="side-section side-matches" aria-labelledby="side-matches">
      <h2 id="side-matches">Your matches</h2>
      <ul>
        {schemes.map((scheme) => (
          <li key={scheme.id}>
            <button
              type="button"
              className={`match${scheme.id === activeId ? " is-active" : ""}`}
              onClick={() => onPick(scheme)}
              aria-current={scheme.id === activeId ? "true" : undefined}
            >
              <span className="match-name">{scheme.short_name}</span>
              <span className={`match-score${scheme.eligibility >= 60 ? "" : " is-low"}`}>{scheme.eligibility}%</span>
            </button>
          </li>
        ))}
      </ul>
    </section>
  );
}

function ServerStatus({ health }) {
  if (health.state === "checking") return <p className="side-status">Connecting to the server…</p>;
  if (health.state === "offline") {
    return (
      <p className="side-status is-off">
        <span className="dot" aria-hidden="true" />
        Server not reachable. Start it from the Backend folder with <code>py -3.12 app.py</code>.
      </p>
    );
  }
  const ai = health.llm?.available;
  return (
    <p className={`side-status${ai ? "" : " is-warn"}`} title={ai ? health.llm.model : health.llm?.reason}>
      <span className="dot" aria-hidden="true" />
      {ai ? "AI answers on" : "AI answers off: add GROQ_APIKEY to Backend/.env"}
    </p>
  );
}

export default function Sidebar({ conversation, health, open, onClose, onSignIn }) {
  const { user, logout } = useAuth();
  const { state, actions } = conversation;
  const closeRef = useRef(null);

  // small screens: the drawer opens over the chat, so move focus into it
  useEffect(() => {
    if (open) closeRef.current?.focus();
  }, [open]);

  return (
    <aside
      className={`sidebar${open ? " is-open" : ""}`}
      aria-label="Your profile and matches"
      onKeyDown={(event) => {
        if (open && event.key === "Escape") onClose();
      }}
    >
      <div className="side-top">
        <Logo />
        <button type="button" className="side-icon-btn side-close" ref={closeRef} onClick={onClose} aria-label="Close menu">
          <Icon name="close" />
        </button>
      </div>
      <p className="side-tagline">Government schemes, matched to you</p>

      <div className="side-scroll">
        <ProfileSummary
          answers={state.answers}
          onEdit={() => {
            actions.editDetails();
            onClose();
          }}
        />
        <MatchList
          schemes={state.schemes}
          activeId={state.activeScheme?.id}
          onPick={(scheme) => {
            actions.focusScheme(scheme);
            onClose();
          }}
        />
      </div>

      <div className="side-foot">
        {user ? (
          <div className="side-account">
            <span className="side-user">
              <Icon name="user" size={18} />
              <span>
                {user.name}
                <span className="side-user-note">Details saved to your account</span>
              </span>
            </span>
            <button type="button" className="btn-link side-link" onClick={logout}>
              Sign out
            </button>
          </div>
        ) : (
          <button type="button" className="btn side-btn" onClick={onSignIn}>
            <Icon name="user" size={18} />
            Sign in to save your details
          </button>
        )}
        <button
          type="button"
          className="btn-link side-link"
          onClick={() => {
            if (window.confirm("Start over? This clears your answers and the conversation on this device.")) {
              actions.reset();
              onClose();
            }
          }}
        >
          Start over
        </button>
        <ServerStatus health={health} />
      </div>
    </aside>
  );
}
