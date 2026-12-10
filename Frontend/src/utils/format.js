// Formatting helpers for Indian conventions.

const rupees = new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", maximumFractionDigits: 0 });

/** ₹1,50,000 */
export function formatINR(amount) {
  return rupees.format(Number(amount) || 0);
}

/** ₹2.5 lakh / ₹1.2 crore / ₹50,000 */
export function formatINRShort(amount) {
  const n = Number(amount) || 0;
  if (n >= 1e7) return `₹${trim(n / 1e7)} crore`;
  if (n >= 1e5) return `₹${trim(n / 1e5)} lakh`;
  return formatINR(n);
}

function trim(value) {
  return Number(value.toFixed(2)).toString();
}

export function ageFromDob(dob, today = new Date()) {
  const birth = new Date(`${dob}T00:00:00`);
  if (Number.isNaN(birth.getTime())) return null;
  let age = today.getFullYear() - birth.getFullYear();
  const beforeBirthday =
    today.getMonth() < birth.getMonth() || (today.getMonth() === birth.getMonth() && today.getDate() < birth.getDate());
  if (beforeBirthday) age -= 1;
  return age;
}

export function formatDate(dob) {
  const date = new Date(`${dob}T00:00:00`);
  if (Number.isNaN(date.getTime())) return dob;
  return date.toLocaleDateString("en-IN", { day: "numeric", month: "long", year: "numeric" });
}

export function firstName(name = "") {
  return name.trim().split(/\s+/)[0] || "";
}

let counter = 0;
export function uid(prefix = "m") {
  counter += 1;
  return `${prefix}-${Date.now().toString(36)}-${counter}`;
}

/** Stable small rotation (degrees) for a stamp, so it looks hand-pressed but doesn't jump between renders. */
export function stampRotation(seed = "") {
  let hash = 0;
  for (let i = 0; i < seed.length; i += 1) hash = (hash * 31 + seed.charCodeAt(i)) | 0;
  return (Math.abs(hash) % 15) - 9; // -9..+5
}
