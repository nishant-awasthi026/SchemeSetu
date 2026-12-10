// The onboarding conversation. Each step asks one profile field (the fields the
// /api/service route validates). `answerText` turns the stored value into the
// user's chat bubble.
import { AREAS, CASTES, GENDERS, OCCUPATIONS, labelFor } from "./options.js";
import { ageFromDob, firstName, formatDate, formatINR } from "../utils/format.js";

export const WIZARD_STEPS = [
  {
    key: "name",
    type: "text",
    label: "Name",
    question: () => "To start, what should I call you?",
    placeholder: "Your name",
    autoComplete: "name",
    validate: (v) => (v.trim().length ? null : "Enter your name to continue."),
  },
  {
    key: "state",
    type: "state",
    label: "State",
    question: (a) => `Nice to meet you, ${firstName(a.name)}. Which state or union territory do you live in?`,
    hint: "State schemes depend on where you live. Central schemes apply everywhere.",
  },
  {
    key: "district",
    type: "text",
    label: "District",
    question: (a) => `Which district in ${a.state}?`,
    placeholder: "District",
    autoComplete: "address-level2",
    validate: (v) => (v.trim().length ? null : "Enter your district to continue."),
  },
  {
    key: "dob",
    type: "date",
    label: "Date of birth",
    question: () => "What is your date of birth?",
    hint: "Many schemes have age limits.",
    answerText: (v) => {
      const age = ageFromDob(v);
      return `${formatDate(v)}${age !== null ? ` (${age} years)` : ""}`;
    },
  },
  {
    key: "gender",
    type: "choice",
    label: "Gender",
    question: () => "What is your gender?",
    options: GENDERS,
    answerText: (v) => labelFor(GENDERS, v),
  },
  {
    key: "occupation",
    type: "choice",
    label: "Work",
    question: () => "What do you do for a living?",
    options: OCCUPATIONS,
    answerText: (v) => labelFor(OCCUPATIONS, v),
  },
  {
    key: "annual_income",
    type: "income",
    label: "Family income",
    question: () => "Roughly how much does your whole family earn in a year?",
    hint: "Add up everyone's income. An estimate is fine.",
    answerText: (v) => `${formatINR(v)} a year`,
  },
  {
    key: "caste",
    type: "choice",
    label: "Category",
    question: () => "Which social category do you belong to?",
    hint: "Some scholarships and loans are set aside for specific categories.",
    options: CASTES,
    answerText: (v) => labelFor(CASTES, v),
  },
  {
    key: "area",
    type: "choice",
    label: "Area",
    question: () => "Do you live in a village or in a town or city?",
    options: AREAS,
    answerText: (v) => labelFor(AREAS, v),
  },
  {
    key: "email",
    type: "email",
    label: "Email",
    optional: true,
    question: () => "Last one: your email address. This is optional.",
    placeholder: "you@example.com",
    autoComplete: "email",
    validate: (v) => (!v || /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v) ? null : "That email doesn't look right. Check it or skip."),
    answerText: (v) => v || "Skipped",
  },
];

export function stepAnswerText(step, value) {
  return step.answerText ? step.answerText(value) : String(value);
}

/** Answers object -> payload for POST /api/service */
export function toProfile(answers) {
  return {
    name: answers.name?.trim(),
    state: answers.state,
    district: answers.district?.trim(),
    dob: answers.dob,
    gender: answers.gender,
    email: answers.email || null,
    occupation: answers.occupation,
    annual_income: Number(answers.annual_income),
    caste: answers.caste,
    area: answers.area,
  };
}

export function profileToAnswers(profile) {
  return {
    name: profile.name ?? "",
    state: profile.state ?? "",
    district: profile.district ?? "",
    dob: profile.dob ?? "",
    gender: profile.gender ?? "",
    occupation: profile.occupation ?? "",
    annual_income: profile.annual_income ?? "",
    caste: profile.caste ?? "",
    area: profile.area ?? "",
    email: profile.email ?? "",
  };
}

export function isComplete(answers) {
  return WIZARD_STEPS.every((step) => step.optional || (answers[step.key] !== undefined && answers[step.key] !== ""));
}
