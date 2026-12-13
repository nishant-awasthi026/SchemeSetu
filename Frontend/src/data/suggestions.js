// Follow-up questions offered above the message box.

export function schemeSuggestions(scheme) {
  return [
    `What documents do I need for ${scheme.short_name}?`,
    "Where can I apply offline?",
    "How much money will I get?",
    "Why might I not qualify?",
  ];
}

// Follow-ups that need one more detail first: the chip makes the assistant ask for it,
// and the user's reply goes to the chat with that question in the history.
const SCHEME_FOLLOW_UPS = {
  "br-student-credit-card": {
    label: "Is my target college covered?",
    ask: "Tell me your target college, with its city. I'll tell you whether it's covered under BSCC, so the DRCC can approve your loan for it.",
    placeholder: "College name and city, e.g. NIT Patna",
  },
};

export function schemeFollowUp(scheme) {
  return SCHEME_FOLLOW_UPS[scheme.id] ?? null;
}

export const GENERAL_SUGGESTIONS = [
  "Which scheme should I apply for first?",
  "Are there scholarships I can get?",
  "Is there a pension scheme for me?",
];
