import { useState } from "react";
import Icon from "../common/Icon.jsx";

/** Free-text answer (name, district, email). */
export default function TextInput({ step, initial = "", onSubmit, onSkip, type = "text" }) {
  const [value, setValue] = useState(initial);
  const [error, setError] = useState(null);

  const submit = (event) => {
    event.preventDefault();
    const problem = step.validate?.(value.trim());
    if (problem) {
      setError(problem);
      return;
    }
    onSubmit(value.trim());
  };

  return (
    <form className="wizard-form" onSubmit={submit} noValidate>
      <label className="visually-hidden" htmlFor={`step-${step.key}`}>
        {step.label}
      </label>
      <div className="wizard-row">
        <input
          id={`step-${step.key}`}
          className="field"
          type={type}
          value={value}
          placeholder={step.placeholder}
          autoComplete={step.autoComplete}
          autoCapitalize={type === "text" ? "words" : "off"}
          enterKeyHint="next"
          aria-invalid={Boolean(error)}
          aria-describedby={error ? `step-${step.key}-error` : undefined}
          onChange={(e) => {
            setValue(e.target.value);
            setError(null);
          }}
          autoFocus
        />
        <button type="submit" className="btn btn-primary wizard-next">
          <span>Next</span>
          <Icon name="send" size={18} />
        </button>
      </div>
      {error && (
        <p className="field-error" id={`step-${step.key}-error`} role="alert">
          {error}
        </p>
      )}
      {onSkip && (
        <button type="button" className="btn-link wizard-skip" onClick={onSkip}>
          Skip this question
        </button>
      )}
    </form>
  );
}
