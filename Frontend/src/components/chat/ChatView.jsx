import { useLayoutEffect, useRef } from "react";
import { GENERAL_SUGGESTIONS, schemeFollowUp, schemeSuggestions } from "../../data/suggestions.js";
import Icon from "../common/Icon.jsx";
import WizardInput from "../wizard/WizardInput.jsx";
import Composer from "./Composer.jsx";
import Message from "./Message.jsx";
import TypingDots from "./TypingDots.jsx";
import Welcome from "./Welcome.jsx";
import "./Chat.css";

export default function ChatView({ conversation }) {
  const { state, step, actions } = conversation;
  const { messages, busy, activeScheme, awaiting, stage } = state;
  const threadRef = useRef(null);
  const dockRef = useRef(null);
  const composerRef = useRef(null);
  const pinnedRef = useRef(true); // should the thread stay scrolled to the latest message?
  const last = messages[messages.length - 1];

  // while an answer streams in, follow it only if the user hasn't scrolled up to read
  const onScroll = () => {
    const el = threadRef.current;
    pinnedRef.current = el.scrollHeight - el.scrollTop - el.clientHeight < 160;
  };

  // a new message (or the searching indicator) always brings the latest content into view
  useLayoutEffect(() => {
    const el = threadRef.current;
    if (!el || !last) return;
    if (last.kind === "schemes") {
      // show the carousel from its top rather than jumping past it
      el.querySelector(`[data-msg="${last.id}"]`)?.scrollIntoView({ block: "start" });
      pinnedRef.current = false;
    } else {
      el.scrollTop = el.scrollHeight;
      pinnedRef.current = true;
    }
  }, [messages.length, busy, last?.kind, last?.id]);

  // the dock's height changes per question (e.g. 12 occupation chips), and on phones the thread
  // shrinks when the on-screen keyboard opens; either way keep the latest message visible
  useLayoutEffect(() => {
    const dock = dockRef.current;
    const el = threadRef.current;
    if (!dock || !el || typeof ResizeObserver === "undefined") return undefined;
    const observer = new ResizeObserver(() => {
      if (pinnedRef.current) el.scrollTop = el.scrollHeight;
    });
    observer.observe(dock);
    observer.observe(el);
    return () => observer.disconnect();
  }, []);

  useLayoutEffect(() => {
    const el = threadRef.current;
    if (el && last?.streaming && pinnedRef.current) el.scrollTop = el.scrollHeight;
  }, [last?.text, last?.streaming]);

  // while the assistant waits for a follow-up reply, the message box is the only prompt
  const followUp = activeScheme && !awaiting ? schemeFollowUp(activeScheme) : null;
  const suggestions = awaiting
    ? []
    : activeScheme
      ? schemeSuggestions(activeScheme)
      : stage === "chat" && state.schemes.length
        ? GENERAL_SUGGESTIONS
        : [];

  const askFollowUp = () => {
    actions.askFollowUp(followUp);
    composerRef.current?.focus();
  };

  return (
    <main className="chat">
      <div className="thread" ref={threadRef} onScroll={onScroll} aria-live="polite" aria-relevant="additions">
        <div className="thread-inner">
          <div className="msg-row">
            <Welcome />
          </div>
          {messages.map((message) => (
            <Message key={message.id} message={message} context={{ answers: state.answers, busy, activeScheme, actions }} />
          ))}
          {busy === "searching" && (
            <div className="msg-row msg-assistant">
              <span className="avatar avatar-empty" aria-hidden="true" />
              <div className="msg-body searching">
                <TypingDots label="Finding schemes" />
                <span>Checking central and {state.answers.state} schemes against your details</span>
              </div>
            </div>
          )}
        </div>
      </div>

      <div className="dock" ref={dockRef}>
        <div className="dock-inner">
          {stage === "onboarding" && step ? (
            <WizardInput
              step={step}
              answers={state.answers}
              onAnswer={actions.answer}
              onFreeChat={state.editing ? null : actions.startFreeChat}
            />
          ) : (
            <>
              {activeScheme && (
                <div className="focus-chip">
                  <span>
                    Asking about <strong>{activeScheme.short_name}</strong>
                  </span>
                  <button type="button" onClick={() => actions.focusScheme(null)} aria-label={`Stop asking about ${activeScheme.short_name}`}>
                    <Icon name="close" size={16} />
                  </button>
                </div>
              )}
              {!busy && (followUp || suggestions.length > 0) && (
                <div className="suggestions" role="group" aria-label="Suggested questions">
                  {followUp && (
                    <button type="button" className="suggestion suggestion-lead" onClick={askFollowUp}>
                      {followUp.label}
                    </button>
                  )}
                  {suggestions.map((text) => (
                    <button key={text} type="button" className="suggestion" onClick={() => actions.send(text)}>
                      {text}
                    </button>
                  ))}
                </div>
              )}
              <Composer
                inputRef={composerRef}
                busy={busy}
                onSend={(text) => actions.send(text)}
                onStop={actions.stop}
                placeholder={
                  awaiting
                    ? awaiting.placeholder
                    : activeScheme
                      ? `Ask anything about ${activeScheme.short_name}`
                      : stage === "review"
                        ? "Or ask a question about any scheme"
                        : "Ask about any government scheme"
                }
              />
              {stage === "chat" && !state.profile && (
                <p className="dock-note">
                  <button type="button" className="btn-link" onClick={actions.resumeOnboarding}>
                    Finish your details
                  </button>{" "}
                  to see which schemes you qualify for.
                </p>
              )}
            </>
          )}
        </div>
      </div>
    </main>
  );
}
