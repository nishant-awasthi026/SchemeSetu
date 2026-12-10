/** One tap answers the question (gender, work, category, area). */
export default function ChoiceInput({ step, current, onSubmit }) {
  return (
    <div className="chips" role="group" aria-label={step.label}>
      {step.options.map((option) => (
        <button
          key={option.value}
          type="button"
          className={`chip${option.value === current ? " is-current" : ""}`}
          onClick={() => onSubmit(option.value)}
        >
          {option.label}
        </button>
      ))}
    </div>
  );
}
