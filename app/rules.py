"""A keyword-based triager. It needs no API key, so the API, tests and demo all work offline,
and it gives the LLM a baseline to beat in the evals."""
import re

from .models import Contact, Enquiry, Triage

EMERGENCY = ("leak", "flood", "water coming", "locked myself out", "smell gas", "no heating", "no hot water", "gas", "smell of gas", "locked out", "lockout",
             "boiler", "electric", "power cut", "sparking", "burst", "fire", "carbon monoxide", "smoke alarm")
RULES = [
    ("complaint", ("complain", "complaint", "disgusted", "unacceptable", "ombudsman", "deposit back", "solicitor")),
    ("maintenance", ("repair", "broken", "fix", "leak", "boiler", "heating", "mould", "damp", "not working", "locked out",
                     "locked myself out", "toilet", "burst", "smell gas", "smell of gas", "water coming", "ceiling")),
    ("valuation", ("valuation", "value my", "what is my house worth", "sell my", "selling my", "market appraisal", "how much is my")),
    ("landlord_enquiry", ("landlord", "let my property", "manage my property", "management fee", "rent out my", "letting my")),
    ("viewing_request", ("viewing", "view the", "see the property", "look round", "look around", "available to view", "still available")),
    ("tenancy_question", ("tenancy", "deposit", "rent due", "rent is due", "notice", "renew", "end of my lease", "inventory", "move out")),
]
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE = re.compile(r"(?:\+44\s?7\d{3}|\b07\d{3})\s?\d{3}\s?\d{3}\b")
POSTCODE = re.compile(r"\b[A-Z]{1,2}\d[A-Z\d]?\s?\d[A-Z]{2}\b", re.I)
TIME = re.compile(r"\b(?:mon|tues?|wed(?:nes)?|thur?s?|fri|sat(?:ur)?|sun)(?:day)?\b[^.,;?!\n]{0,25}|\b\d{1,2}(?::\d{2})?\s?(?:am|pm)\b", re.I)
REPLIES = {
    "viewing_request": "Hi{name}, thanks for your interest. I'd be happy to arrange a viewing. Could you confirm a couple of times that suit you and I'll get it booked in.",
    "maintenance": "Hi{name}, thanks for letting us know. We've logged this and will be in touch shortly to arrange a repair.",
    "valuation": "Hi{name}, thanks for getting in touch. We'd be glad to give you a free valuation. What days suit you for us to pop round?",
    "landlord_enquiry": "Hi{name}, thanks for your enquiry about letting your property. We'd love to talk you through our services. When's a good time to call?",
    "tenancy_question": "Hi{name}, thanks for your message. We'll check your tenancy details and come back to you shortly.",
    "complaint": "Hi{name}, thank you for raising this, and I'm sorry to hear about the problem. A member of the team will look into it and contact you directly.",
    "other": "Hi{name}, thanks for your message. A member of the team will get back to you shortly.",
}


def triage_rules(e: Enquiry) -> Triage:
    low = e.text.lower()
    category = next((cat for cat, words in RULES if any(w in low for w in words)), "other")
    emergency = any(w in low for w in EMERGENCY)
    if category == "maintenance":
        urgency = "high" if emergency else "medium"
    elif category == "complaint":
        urgency = "high"
    elif category in ("viewing_request", "valuation", "landlord_enquiry"):
        urgency = "medium"
    else:
        urgency = "low"
    email = e.sender_email or (EMAIL.search(e.text).group(0) if EMAIL.search(e.text) else None)
    phone = PHONE.search(e.text).group(0) if PHONE.search(e.text) else None
    postcode = POSTCODE.search(e.text)
    name = e.sender_name
    first = f" {name.split()[0]}" if name else ""
    return Triage(
        category=category,
        urgency=urgency,
        needs_human=category in ("complaint", "other") or (category == "maintenance" and emergency),
        summary=(e.text.strip().replace("\n", " ")[:157] + "...") if len(e.text) > 160 else e.text.strip().replace("\n", " "),
        contact=Contact(name=name, email=email, phone=phone),
        property_reference=postcode.group(0).upper() if postcode else None,
        requested_times=[m.group(0).strip() for m in TIME.finditer(e.text)][:5],
        reply_draft=REPLIES[category].format(name=first),
        confidence=0.5 if category != "other" else 0.2,
        engine="rules",
    )
