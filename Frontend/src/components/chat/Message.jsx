import Icon from "../common/Icon.jsx";
import { BridgeMark } from "../common/Logo.jsx";
import Markdown from "../common/Markdown.jsx";
import SchemeCarousel from "../schemes/SchemeCarousel.jsx";
import ProfileReview from "../wizard/ProfileReview.jsx";
import TypingDots from "./TypingDots.jsx";

function Avatar() {
  return (
    <span className="avatar" aria-hidden="true">
      <BridgeMark size={18} />
    </span>
  );
}

function Sources({ sources }) {
  if (!sources?.length) return null;
  return (
    <div className="sources">
      <span className="sources-label">Sources</span>
      <ul>
        {sources.map((source) => (
          <li key={source.url}>
            <a href={source.url} target="_blank" rel="noopener noreferrer" title={source.title}>
              {source.title.replace(/\s*\(.*\)\s*$/, "")}
            </a>
          </li>
        ))}
      </ul>
    </div>
  );
}

/** Renders one message by its kind. */
export default function Message({ message, context }) {
  const { answers, busy, activeScheme, actions } = context;

  if (message.role === "user") {
    return (
      <div className="msg-row msg-user" data-msg={message.id}>
        <p className="bubble-user">{message.text}</p>
      </div>
    );
  }

  if (message.kind === "schemes") {
    return (
      <div className="msg-row is-wide" data-msg={message.id}>
        <SchemeCarousel
          schemes={message.schemes}
          name={message.name}
          aiUsed={message.aiUsed}
          animate={message.fresh}
          activeId={activeScheme?.id}
          onApply={actions.askAboutScheme}
        />
      </div>
    );
  }

  let body;
  switch (message.kind) {
    case "review":
      body = (
        <ProfileReview
          answers={answers}
          locked={message.locked}
          searching={busy === "searching"}
          onEdit={actions.editField}
          onSearch={actions.search}
        />
      );
      break;
    case "notice":
      body = (
        <div className={`notice notice-${message.tone}`} role="alert">
          <p>{message.text}</p>
          {message.retry === "search" && (
            <button
              type="button"
              className="btn btn-quiet btn-sm"
              onClick={() => {
                actions.dismiss(message.id);
                actions.search();
              }}
            >
              <Icon name="restart" size={16} />
              Try again
            </button>
          )}
        </div>
      );
      break;
    case "answer":
      body = (
        <div className="answer" aria-busy={message.streaming}>
          {message.about && <p className="answer-about">About {message.about}</p>}
          {message.text ? <Markdown>{message.text}</Markdown> : message.streaming && <TypingDots label="Writing an answer" />}
          {message.error && <p className="answer-error">{message.error}</p>}
          {!message.streaming && <Sources sources={message.sources} />}
        </div>
      );
      break;
    case "question":
      body = (
        <div className="question">
          <p>{message.text}</p>
          {message.hint && <p className="question-hint">{message.hint}</p>}
        </div>
      );
      break;
    default:
      body = <p>{message.text}</p>;
  }

  return (
    <div className="msg-row msg-assistant" data-msg={message.id}>
      <Avatar />
      <div className="msg-body">{body}</div>
    </div>
  );
}
