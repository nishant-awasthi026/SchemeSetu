import { useEffect, useImperativeHandle, useRef, useState } from "react";
import Icon from "../common/Icon.jsx";

/** Free-text message box. Enter sends, Shift+Enter adds a line. `inputRef.current.focus()` focuses it. */
export default function Composer({ busy, onSend, onStop, placeholder, inputRef }) {
  const [text, setText] = useState("");
  const ref = useRef(null);
  const streaming = busy === "streaming";

  useImperativeHandle(inputRef, () => ({ focus: () => ref.current?.focus() }), []);

  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 168)}px`;
  }, [text]);

  const submit = (event) => {
    event?.preventDefault();
    if (!text.trim() || busy) return;
    onSend(text);
    setText("");
  };

  return (
    <form className="composer" onSubmit={submit}>
      <label className="visually-hidden" htmlFor="composer-input">
        Message
      </label>
      <textarea
        id="composer-input"
        ref={ref}
        rows={1}
        enterKeyHint="send"
        value={text}
        placeholder={placeholder}
        onChange={(e) => setText(e.target.value)}
        onKeyDown={(e) => {
          if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) submit(e);
        }}
        maxLength={2000}
      />
      {streaming ? (
        <button type="button" className="composer-btn" onClick={onStop} aria-label="Stop answering">
          <Icon name="stop" size={18} />
        </button>
      ) : (
        <button type="submit" className="composer-btn" disabled={!text.trim() || Boolean(busy)} aria-label="Send message">
          <Icon name="send" size={18} />
        </button>
      )}
    </form>
  );
}
