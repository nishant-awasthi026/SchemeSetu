import { useState } from "react";
import Icon from "../common/Icon.jsx";
import { INCOME_PRESETS } from "../../data/options.js";
import { formatINR, formatINRShort } from "../../utils/format.js";

export default function IncomeInput({ step, initial = "", onSubmit }) {
  const [value, setValue] = useState(initial === "" ? "" : String(initial));
  const [error, setError] = useState(null);
  const amount = Number(value);

  const submit = (event) => {
    event.preventDefault();
    if (value === "" || Number.isNaN(amount) || amount < 0) {
      setError("Enter your family's yearly income in rupees. Enter 0 if there is none.");
      return;
    }
    onSubmit(Math.round(amount));
  };

  return (
    <form className="wizard-form" onSubmit={submit} noValidate>
      <div className="chips" role="group" aria-label="Common amounts">
        {INCOME_PRESETS.map((preset) => (
          <button
            key={preset}
            type="button"
            className={`chip${amount === preset ? " is-current" : ""}`}
            onClick={() => {
              setValue(String(preset));
              setError(null);
            }}
          >
            {formatINRShort(preset)}
          </button>
        ))}
      </div>
      <label className="visually-hidden" htmlFor="step-income">
        Yearly family income in rupees
      </label>
      <div className="wizard-row">
        <div className="field-prefix">
          <span aria-hidden="true">₹</span>
          <input
            id="step-income"
            className="field"
            inputMode="numeric"
            enterKeyHint="next"
            placeholder="Yearly family income"
            value={value}
            aria-invalid={Boolean(error)}
            onChange={(e) => {
              setValue(e.target.value.replace(/[^\d]/g, ""));
              setError(null);
            }}
            autoFocus
          />
        </div>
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
        value !== "" && <p className="wizard-preview">{formatINR(amount)} a year</p>
      )}
    </form>
  );
}
