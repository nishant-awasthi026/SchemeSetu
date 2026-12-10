import { useState } from "react";
import Icon from "../common/Icon.jsx";
import { ageFromDob } from "../../utils/format.js";

const today = () => new Date().toISOString().slice(0, 10);

export default function DateInput({ step, initial = "", onSubmit }) {
  const [value, setValue] = useState(initial);
  const [error, setError] = useState(null);
  const age = value ? ageFromDob(value) : null;

  const submit = (event) => {
    event.preventDefault();
    if (!value) return setError("Choose your date of birth to continue.");
    if (value > today()) return setError("Date of birth can't be in the future.");
    if (age > 120) return setError("Check the year — that's more than 120 years ago.");
    onSubmit(value);
  };

  return (
    <form className="wizard-form" onSubmit={submit} noValidate>
      <label className="visually-hidden" htmlFor="step-dob">
        {step.label}
      </label>
      <div className="wizard-row">
        <input
          id="step-dob"
          className="field"
          type="date"
          min="1900-01-01"
          max={today()}
          value={value}
          aria-invalid={Boolean(error)}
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
      {error ? (
        <p className="field-error" role="alert">
          {error}
        </p>
      ) : (
        age !== null && age >= 0 && <p className="wizard-preview">You are {age} years old.</p>
      )}
    </form>
  );
}
