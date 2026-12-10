import ChoiceInput from "./ChoiceInput.jsx";
import DateInput from "./DateInput.jsx";
import IncomeInput from "./IncomeInput.jsx";
import StateInput from "./StateInput.jsx";
import TextInput from "./TextInput.jsx";
import "./Wizard.css";

/** Picks the right input for the current onboarding question. */
export default function WizardInput({ step, answers, onAnswer, onFreeChat }) {
  const current = answers[step.key] ?? "";
  const props = { step, initial: current, current, onSubmit: onAnswer };

  let input;
  switch (step.type) {
    case "state":
      input = <StateInput {...props} />;
      break;
    case "choice":
      input = <ChoiceInput {...props} />;
      break;
    case "date":
      input = <DateInput {...props} />;
      break;
    case "income":
      input = <IncomeInput {...props} />;
      break;
    case "email":
      input = <TextInput {...props} type="email" onSkip={() => onAnswer("")} />;
      break;
    default:
      input = <TextInput {...props} />;
  }

  return (
    <div className="wizard">
      {/* keyed by question so each input starts fresh */}
      <div key={step.key}>{input}</div>
      {onFreeChat && (
        <p className="wizard-escape">
          Just have a question?{" "}
          <button type="button" className="btn-link" onClick={onFreeChat}>
            Ask without filling this in
          </button>
        </p>
      )}
    </div>
  );
}
