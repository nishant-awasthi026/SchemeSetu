"""Shared vocabularies used by validation, scraping metadata and eligibility rules.

The Frontend mirrors these values in Frontend/src/data/options.js — keep both in sync.
"""

ALL_INDIA = "All India"

STATES_AND_UTS: list[str] = [
    # States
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
    # Union Territories
    "Andaman and Nicobar Islands",
    "Chandigarh",
    "Dadra and Nagar Haveli and Daman and Diu",
    "Delhi",
    "Jammu and Kashmir",
    "Ladakh",
    "Lakshadweep",
    "Puducherry",
]

GENDERS = ("male", "female", "transgender")

CASTES = ("General", "EWS", "OBC", "SC", "ST")

AREAS = ("rural", "urban")

# key -> human label (labels are reused in eligibility explanations)
OCCUPATIONS: dict[str, str] = {
    "farmer": "Farmer",
    "student": "Student",
    "salaried": "Salaried employee",
    "self_employed": "Self-employed",
    "business_owner": "Business owner",
    "unemployed": "Looking for work",
    "labourer": "Daily-wage or unorganised worker",
    "street_vendor": "Street vendor",
    "artisan": "Artisan or craftsperson",
    "homemaker": "Homemaker",
    "retired": "Retired",
    "other": "Other",
}

# plural phrasing for eligibility checks ("For farmers")
OCCUPATION_GROUP_LABELS: dict[str, str] = {
    "farmer": "farmers",
    "student": "students",
    "salaried": "salaried employees",
    "self_employed": "self-employed people",
    "business_owner": "business owners",
    "unemployed": "people looking for work",
    "labourer": "unorganised workers",
    "street_vendor": "street vendors",
    "artisan": "artisans",
    "homemaker": "homemakers",
    "retired": "retired people",
    "other": "other occupations",
}
