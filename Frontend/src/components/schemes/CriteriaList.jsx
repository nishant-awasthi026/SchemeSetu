import { useState } from "react";
import Icon from "../common/Icon.jsx";
import "./CriteriaList.css";

const STATUS = {
  met: { icon: "check", spoken: "Met" },
  unmet: { icon: "cross", spoken: "Not met" },
  check: { icon: "question", spoken: "Confirm yourself" },
};
const VISIBLE = 4;

export default function CriteriaList({ criteria }) {
  const [expanded, setExpanded] = useState(false);
  if (!criteria?.length) return null;
  const shown = expanded ? criteria : criteria.slice(0, VISIBLE);
  const hidden = criteria.length - VISIBLE;

  return (
    <div className="criteria">
      <ul>
        {shown.map((item) => (
          <li key={item.label} className={`criterion criterion-${item.status}`}>
            <span className="criterion-icon">
              <Icon name={STATUS[item.status].icon} size={14} strokeWidth={2.6} />
            </span>
            <span>
              <span className="visually-hidden">{STATUS[item.status].spoken}: </span>
              {item.label}
            </span>
          </li>
        ))}
      </ul>
      {hidden > 0 && (
        <button type="button" className="btn-link criteria-more" onClick={() => setExpanded((v) => !v)} aria-expanded={expanded}>
          {expanded ? "Show fewer conditions" : `Show ${hidden} more condition${hidden > 1 ? "s" : ""}`}
        </button>
      )}
    </div>
  );
}
