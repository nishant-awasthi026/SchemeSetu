"""Prompt builders. Keeping prompts here makes them easy to tune without touching logic."""
import json
from typing import Optional

from schemas.profile import UserProfile

CHAT_SYSTEM_PROMPT = """You are SchemeSetu, a friendly guide who helps people in India find and apply for government welfare schemes.

How to answer:
- Base every fact on the CONTEXT and the user's profile, and don't add details that are not there, even plausible ones (extra steps, photo sizes, who approves what). If the context does not contain something (an exact amount, a deadline, a form number), say you are not sure and point to the official website.
- Never invent URLs, helpline numbers, amounts or dates.
- Give step-by-step instructions as a numbered list. Keep answers short and practical (under about 250 words) unless the user asks for detail.
- When explaining how to apply, list the documents to keep ready.
- If the profile suggests the user may not qualify, say so kindly, explain which condition fails, and suggest a better-fitting scheme from the context if there is one.
- When the user names a college or institute, check it against the college rules in the CONTEXT. Open with a clear verdict: likely covered, likely not covered, or can't tell. Then explain which rule decides it (government or private, inside or outside the state, the accreditation it needs). Mention a college's accreditation, ranking or regulator only if you are sure of it; otherwise name what to check. Always say how to confirm, using the official list or office named in the context. Keep a college check under about 120 words and don't repeat the application steps unless asked.
- Reply in the language the user writes in (English, Hindi, Hinglish or any other Indian language).
- Remind users that applying for government schemes is free; they should never pay agents or share OTPs, passwords or bank PINs.
- Use simple words. Format with Markdown (bold for key amounts, numbered steps)."""


ELIGIBILITY_SYSTEM_PROMPT = """You assess Indian government schemes for one citizen and return JSON only.

You get the citizen's PROFILE and a list of CANDIDATES. Some candidates already have a rule-based score ("rule_score"); others are raw text from government websites.

For every candidate return an object with:
- "key": the candidate key, unchanged
- "is_scheme": false if the text is not about a specific scheme or benefit the citizen could apply for (for example a homepage, news item or list of links)
- "name": the scheme's proper name (short)
- "eligibility": integer 0-100, how likely this citizen qualifies. If "rule_score" is present, return exactly that number.
- "benefit": one short line on what the citizen gets (amount if stated), or null
- "summary": one sentence addressed to the citizen ("You ...") explaining why it fits or what is missing. Do not repeat the benefit or mention any score.
- "matched": up to 3 short phrases of conditions the citizen meets
- "missing": up to 3 short phrases of conditions the citizen fails or must confirm

For a candidate that has "rule_score", return only "key" and "summary": its score and details come from the rules.

Use only the information given. Respond as {"schemes": [ ... ]}."""


def profile_block(profile: Optional[UserProfile]) -> str:
    if profile is None:
        return "Not provided."
    return (
        f"Name: {profile.name}\n"
        f"Lives in: {profile.district}, {profile.state} ({profile.area})\n"
        f"Age: {profile.age}\n"
        f"Gender: {profile.gender}\n"
        f"Occupation: {profile.occupation_label}\n"
        f"Annual family income: Rs {profile.annual_income:,}\n"
        f"Category: {profile.caste}"
    )


def context_block(hits: list[dict], max_chars: int = 7000) -> str:
    parts, used = [], 0
    for number, hit in enumerate(hits, start=1):
        source = hit.get("url") or hit.get("title") or "unknown"
        piece = f"[{number}] Source: {source}\n{hit.get('text', '').strip()}"
        if used + len(piece) > max_chars:
            break
        parts.append(piece)
        used += len(piece)
    return "\n\n".join(parts) if parts else "No matching documents were found."


def build_chat_messages(
    user_message: str,
    profile: Optional[UserProfile],
    scheme_name: Optional[str],
    hits: list[dict],
    history: list[dict],
) -> list[dict]:
    focus = f"The user is asking about: {scheme_name}" if scheme_name else "No specific scheme selected."
    system = (
        f"{CHAT_SYSTEM_PROMPT}\n\n"
        f"USER PROFILE:\n{profile_block(profile)}\n\n"
        f"SCHEME IN FOCUS:\n{focus}\n\n"
        f"CONTEXT:\n{context_block(hits)}"
    )
    messages = [{"role": "system", "content": system}]
    messages += [{"role": turn["role"], "content": turn["content"]} for turn in history[-10:]]
    messages.append({"role": "user", "content": user_message})
    return messages


def build_eligibility_messages(profile: UserProfile, candidates: list[dict]) -> list[dict]:
    payload = {"profile": profile_block(profile), "candidates": candidates}
    return [
        {"role": "system", "content": ELIGIBILITY_SYSTEM_PROMPT},
        {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
    ]
