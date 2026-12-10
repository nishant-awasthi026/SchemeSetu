// Mirrors Backend/schemas/constants.py — keep both in sync.

export const STATES = [
  "Andhra Pradesh",
  "Arunachal Pradesh",
  "Assam",
  "Bihar",
  "Chhattisgarh",
  "Goa",
  "Gujarat",
  "Haryana",
  "Himachal Pradesh",
  "Jharkhand",
  "Karnataka",
  "Kerala",
  "Madhya Pradesh",
  "Maharashtra",
  "Manipur",
  "Meghalaya",
  "Mizoram",
  "Nagaland",
  "Odisha",
  "Punjab",
  "Rajasthan",
  "Sikkim",
  "Tamil Nadu",
  "Telangana",
  "Tripura",
  "Uttar Pradesh",
  "Uttarakhand",
  "West Bengal",
  "Andaman and Nicobar Islands",
  "Chandigarh",
  "Dadra and Nagar Haveli and Daman and Diu",
  "Delhi",
  "Jammu and Kashmir",
  "Ladakh",
  "Lakshadweep",
  "Puducherry",
];

export const GENDERS = [
  { value: "female", label: "Female" },
  { value: "male", label: "Male" },
  { value: "transgender", label: "Transgender" },
];

export const OCCUPATIONS = [
  { value: "farmer", label: "Farmer" },
  { value: "student", label: "Student" },
  { value: "salaried", label: "Salaried employee" },
  { value: "self_employed", label: "Self-employed" },
  { value: "business_owner", label: "Business owner" },
  { value: "unemployed", label: "Looking for work" },
  { value: "labourer", label: "Daily-wage worker" },
  { value: "street_vendor", label: "Street vendor" },
  { value: "artisan", label: "Artisan or craftsperson" },
  { value: "homemaker", label: "Homemaker" },
  { value: "retired", label: "Retired" },
  { value: "other", label: "Something else" },
];

export const CASTES = [
  { value: "General", label: "General" },
  { value: "EWS", label: "EWS" },
  { value: "OBC", label: "OBC" },
  { value: "SC", label: "SC" },
  { value: "ST", label: "ST" },
];

export const AREAS = [
  { value: "rural", label: "Village (rural)" },
  { value: "urban", label: "Town or city (urban)" },
];

export const INCOME_PRESETS = [50000, 100000, 250000, 500000, 800000, 1200000];

export function labelFor(options, value) {
  return options.find((option) => option.value === value)?.label ?? value;
}
