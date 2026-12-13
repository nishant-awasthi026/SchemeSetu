// The whole chat flow as one reducer:
//   onboarding (wizard questions) -> review (check answers) -> chat (scheme cards + Q&A)
// State persists to localStorage so a refresh keeps the conversation.
import { useCallback, useEffect, useMemo, useReducer, useRef } from "react";
import { findSchemes, streamChat } from "../api";
import { WIZARD_STEPS, isComplete, profileToAnswers, stepAnswerText, toProfile } from "../data/wizardSteps.js";
import { firstName, uid } from "../utils/format.js";

const STORAGE_KEY = "schemesetu.conversation.v1";

const ask = (index, answers) => ({
  id: uid(),
  role: "assistant",
  kind: "question",
  stepKey: WIZARD_STEPS[index].key,
  text: WIZARD_STEPS[index].question(answers),
  hint: WIZARD_STEPS[index].hint,
});

function initialState() {
  return {
    stage: "onboarding",
    stepIndex: 0,
    editing: false,
    answers: {},
    profile: null,
    schemes: [],
    activeScheme: null,
    awaiting: null, // { placeholder }: the assistant asked a follow-up question and waits for the reply
    messages: [ask(0, {})],
    busy: null, // "searching" | "streaming" | null  (not persisted)
  };
}

function loadState() {
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE_KEY));
    if (!saved?.messages?.length) return initialState();
    // a stream cut off by a reload can't resume; mark it as interrupted
    const messages = saved.messages.map((m) =>
      m.streaming ? { ...m, streaming: false, error: m.text ? null : "This answer was interrupted. Ask again." } : m,
    );
    return { ...initialState(), ...saved, messages, busy: null };
  } catch {
    return initialState();
  }
}

function saveState(state) {
  const { busy, ...rest } = state;
  const messages = rest.messages.map(({ fresh, ...m }) => m);
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify({ ...rest, messages }));
  } catch {
    /* storage full or blocked: the app still works for this session */
  }
}

const withoutReviews = (messages) => messages.filter((m) => m.kind !== "review");

function reducer(state, action) {
  switch (action.type) {
    case "answer": {
      const step = WIZARD_STEPS[state.stepIndex];
      const answers = { ...state.answers, [step.key]: action.value };
      const reply = { id: uid(), role: "user", kind: "text", text: stepAnswerText(step, action.value) };
      const messages = [...state.messages, reply];
      const next = state.stepIndex + 1;
      if (!state.editing && next < WIZARD_STEPS.length) {
        return { ...state, answers, stepIndex: next, messages: [...messages, ask(next, answers)] };
      }
      if (!isComplete(answers)) {
        const missing = WIZARD_STEPS.findIndex((s) => !s.optional && !answers[s.key]);
        return { ...state, answers, editing: false, stepIndex: missing, messages: [...messages, ask(missing, answers)] };
      }
      const intro = {
        id: uid(),
        role: "assistant",
        kind: "text",
        text: state.editing ? "Updated. Here are your details now." : "Thanks. Here's what I have. Check it, then I'll find your schemes.",
      };
      return {
        ...state,
        answers,
        stage: "review",
        editing: false,
        messages: [...withoutReviews(messages), intro, { id: uid(), role: "assistant", kind: "review" }],
      };
    }

    case "edit-field": {
      const index = WIZARD_STEPS.findIndex((s) => s.key === action.key);
      return {
        ...state,
        stage: "onboarding",
        editing: true,
        stepIndex: index,
        messages: [...state.messages, ask(index, state.answers)],
      };
    }

    case "load-profile": {
      const answers = profileToAnswers(action.profile);
      return {
        ...state,
        answers,
        stage: "review",
        editing: false,
        messages: [
          ...withoutReviews(state.messages),
          { id: uid(), role: "assistant", kind: "text", text: `Welcome back, ${firstName(answers.name)}. I loaded the details saved to your account.` },
          { id: uid(), role: "assistant", kind: "review" },
        ],
      };
    }

    case "search-start":
      return {
        ...state,
        busy: "searching",
        messages: [
          ...state.messages.map((m) => (m.kind === "review" ? { ...m, locked: true } : m)),
          { id: uid(), role: "user", kind: "text", text: "Find my schemes" },
        ],
      };

    case "search-done":
      return {
        ...state,
        busy: null,
        stage: "chat",
        profile: action.profile,
        schemes: action.schemes,
        messages: [
          ...state.messages,
          { id: uid(), role: "assistant", kind: "schemes", schemes: action.schemes, aiUsed: action.aiUsed, name: firstName(action.profile.name), fresh: true },
        ],
      };

    case "search-failed":
      return {
        ...state,
        busy: null,
        messages: [
          ...state.messages.map((m) => (m.kind === "review" ? { ...m, locked: false } : m)),
          { id: uid(), role: "assistant", kind: "notice", tone: "error", text: action.message, retry: "search" },
        ],
      };

    case "show-review":
      return {
        ...state,
        stage: "review",
        editing: false,
        messages: [
          ...withoutReviews(state.messages),
          { id: uid(), role: "assistant", kind: "text", text: "Here are your details. Change anything, then search again." },
          { id: uid(), role: "assistant", kind: "review" },
        ],
      };

    case "free-chat":
      return {
        ...state,
        stage: "chat",
        editing: false,
        messages: [
          ...state.messages,
          {
            id: uid(),
            role: "assistant",
            kind: "text",
            text: "Sure. Ask me about any government scheme. Answers get more personal once you finish your details.",
          },
        ],
      };

    case "resume-onboarding": {
      const index = WIZARD_STEPS.findIndex((s) => !s.optional && !state.answers[s.key]);
      const stepIndex = index === -1 ? WIZARD_STEPS.length - 1 : index;
      return { ...state, stage: "onboarding", stepIndex, messages: [...state.messages, ask(stepIndex, state.answers)] };
    }

    case "focus-scheme":
      return { ...state, activeScheme: action.scheme, awaiting: null };

    case "ask-follow-up":
      return {
        ...state,
        awaiting: { placeholder: action.followUp.placeholder },
        messages: [...state.messages, { id: uid(), role: "assistant", kind: "text", text: action.followUp.ask, chat: true }],
      };

    case "send": {
      const user = { id: uid(), role: "user", kind: "text", text: action.text, chat: true };
      const answer = {
        id: action.answerId,
        role: "assistant",
        kind: "answer",
        text: "",
        streaming: true,
        chat: true,
        // label follow-ups with the scheme they refer to (skip when the question already names it)
        about:
          action.scheme && !action.text.toLowerCase().includes(action.scheme.short_name.toLowerCase())
            ? action.scheme.short_name
            : null,
      };
      return {
        ...state,
        busy: "streaming",
        awaiting: null,
        activeScheme: action.scheme ?? state.activeScheme,
        messages: [...state.messages, user, answer],
      };
    }

    case "token":
      return {
        ...state,
        messages: state.messages.map((m) => (m.id === action.id ? { ...m, text: m.text + action.text } : m)),
      };

    case "stream-end":
      return {
        ...state,
        busy: null,
        messages: state.messages.map((m) =>
          m.id === action.id ? { ...m, streaming: false, sources: action.sources ?? m.sources, error: action.error ?? null } : m,
        ),
      };

    case "dismiss":
      return { ...state, messages: state.messages.filter((m) => m.id !== action.id) };

    case "reset":
      return initialState();

    default:
      return state;
  }
}

export function useConversation({ onProfileSaved } = {}) {
  const [state, dispatch] = useReducer(reducer, undefined, loadState);
  const abortRef = useRef(null);
  const stateRef = useRef(state);
  stateRef.current = state;

  useEffect(() => {
    if (state.busy !== "streaming") saveState(state);
  }, [state]);

  const answer = useCallback((value) => dispatch({ type: "answer", value }), []);
  const editField = useCallback((key) => dispatch({ type: "edit-field", key }), []);
  const loadProfile = useCallback((profile) => dispatch({ type: "load-profile", profile }), []);
  const startFreeChat = useCallback(() => dispatch({ type: "free-chat" }), []);
  const resumeOnboarding = useCallback(() => dispatch({ type: "resume-onboarding" }), []);
  const editDetails = useCallback(
    () => dispatch({ type: isComplete(stateRef.current.answers) ? "show-review" : "resume-onboarding" }),
    [],
  );
  const focusScheme = useCallback((scheme) => dispatch({ type: "focus-scheme", scheme }), []);
  const askFollowUp = useCallback((followUp) => dispatch({ type: "ask-follow-up", followUp }), []);
  const dismiss = useCallback((id) => dispatch({ type: "dismiss", id }), []);

  const search = useCallback(async () => {
    const { answers } = stateRef.current;
    dispatch({ type: "search-start" });
    try {
      const result = await findSchemes(toProfile(answers));
      dispatch({ type: "search-done", profile: result.profile, schemes: result.schemes, aiUsed: result.ai_used });
      onProfileSaved?.(result.profile);
    } catch (error) {
      dispatch({ type: "search-failed", message: error.message });
    }
  }, [onProfileSaved]);

  const send = useCallback(async (text, scheme) => {
    const message = text.trim();
    if (!message || stateRef.current.busy) return;
    const current = stateRef.current;
    const focus = scheme ?? current.activeScheme;
    const history = current.messages
      .filter((m) => m.chat && m.text && !m.error)
      .slice(-10)
      .map((m) => ({ role: m.role, content: m.text }));

    const answerId = uid();
    dispatch({ type: "send", text: message, scheme: focus, answerId });

    const controller = new AbortController();
    abortRef.current = controller;
    let ended = false;
    const end = (extra = {}) => {
      if (ended) return;
      ended = true;
      dispatch({ type: "stream-end", id: answerId, ...extra });
    };
    try {
      await streamChat(
        {
          message,
          profile: current.profile,
          history,
          scheme: focus ? { id: focus.id, source_id: focus.source_id, name: focus.name, official_url: focus.official_url } : null,
        },
        {
          signal: controller.signal,
          onToken: (piece) => dispatch({ type: "token", id: answerId, text: piece }),
          onDone: (event) => end({ sources: event.sources }),
          onError: (messageText) => end({ error: messageText }),
        },
      );
      end();
    } catch (error) {
      end({ error: error.name === "AbortError" ? "Stopped." : error.message });
    } finally {
      abortRef.current = null;
    }
  }, []);

  const askAboutScheme = useCallback(
    (scheme) => send(`How do I apply for ${scheme.short_name}?`, scheme),
    [send],
  );

  const stop = useCallback(() => abortRef.current?.abort(), []);

  const reset = useCallback(() => {
    abortRef.current?.abort();
    localStorage.removeItem(STORAGE_KEY);
    dispatch({ type: "reset" });
  }, []);

  const actions = useMemo(
    () => ({
      answer,
      editField,
      loadProfile,
      search,
      send,
      askAboutScheme,
      focusScheme,
      askFollowUp,
      startFreeChat,
      resumeOnboarding,
      editDetails,
      dismiss,
      stop,
      reset,
    }),
    [answer, editField, loadProfile, search, send, askAboutScheme, focusScheme, askFollowUp, startFreeChat, resumeOnboarding, editDetails, dismiss, stop, reset],
  );

  return {
    state,
    step: state.stage === "onboarding" ? WIZARD_STEPS[state.stepIndex] : null,
    actions,
  };
}
