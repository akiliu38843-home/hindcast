"""Rule-based event tagger — classify EventRecord by keyword patterns
and infer signal_impacts on Level 0/1/2 variables.

Why rule-based (not LLM):
  - Deterministic & cheap (~10µs per event)
  - Auditable: every tag traces to a regex
  - Sufficient for ~10 canonical tags from authoritative sources

Each rule is (tag, list-of-regex-patterns). A pattern hit on headline
OR body assigns the tag. Multiple tags per event allowed.

After tagging, `infer_impacts` populates signal_impacts based on tag set
and headline keywords (hawkish/dovish, raise/lower, etc).
"""

from __future__ import annotations

import re

from .schema import EventRecord, EventTag


# (tag, [patterns]) — patterns are case-insensitive regex
TAG_RULES: list[tuple[EventTag, list[str]]] = [
    ("rate_decision", [
        r"\b(raises?|lowers?|cuts?|hikes?|holds?|keeps?)\s+(the\s+)?(federal|bank|interest)\s*(funds|rate)",
        r"\bFOMC\s+(decision|statement|holds?|raises?|cuts?)",
        r"\bECB\s+(raises?|lowers?|cuts?|holds?).*?rate",
        r"\bdeposit\s+facility\s+rate",
        r"\bbasis\s+point[s]?\b.*?(increase|decrease|cut|raise)",
        r"\bmonetary\s+policy\s+(decision|statement|announcement)",
    ]),
    ("qe_change", [
        r"\b(quantitative\s+(easing|tightening)|QE|QT)\b",
        r"\b(asset|securities|treasury)\s+purchase\s+program",
        r"\b(balance\s+sheet|System\s+Open\s+Market\s+Account|SOMA)",
        r"\b(taper|tapering)",
        r"\bAPP\b|\bPEPP\b|\bTLTRO\b",
    ]),
    ("forward_guidance", [
        r"\b(forward\s+guidance|projection[s]?|dot[\s-]plot)",
        r"\bSummary\s+of\s+Economic\s+Projections",
    ]),
    ("cb_speech", [
        r"\b(Powell|Yellen|Lagarde|Lane|Schnabel|Elderson|Bailey|Cunliffe|Ueda|Kuroda|Yi\s+Gang)",
        r"\b(speech|address|remarks|keynote)\b",
        r"\b(testimony|appearance|interview)\b.*\b(Congress|Senate|House|Parliament)",
    ]),
    ("sanctions", [
        r"\b(sanction[s]?|designate[s]?|designation|SDN)",
        r"\b(Specially\s+Designated\s+Nationals|blocking\s+order)",
        r"\b(asset\s+freeze|secondary\s+sanction)",
        r"\bExecutive\s+Order\s+\d+.*?(sanction|prohibit)",
    ]),
    ("tariff", [
        r"\btariff[s]?\b",
        r"\bSection\s+(301|232|201)\b",
        r"\b(countervailing|antidumping)\s+(duty|duties)",
        r"\bduties\b.*\bimport[s]?",
    ]),
    ("trade_action", [
        r"\b(WTO\s+(case|dispute))|\bTPP\b|\bUSMCA\b|\bCPTPP\b",
        r"\b(export\s+control[s]?|entity\s+list)",
        r"\b(trade\s+agreement|free\s+trade\s+area)",
    ]),
    ("fiscal_policy", [
        r"\b(stimulus|fiscal\s+package|recovery\s+plan)\b",
        r"\b(debt\s+ceiling|budget\s+resolution|continuing\s+resolution)",
        r"\b(deficit|surplus)\s+(reduction|expansion)",
    ]),
    ("geopolitical", [
        r"\b(Russia|Ukraine|Iran|China|Taiwan|Israel|Gaza|Hamas|Hezbollah|Yemen|Houthi)",
        r"\b(war|conflict|invasion|attack|missile|strike)",
        r"\b(NATO|G7|G20|BRICS)\s+(summit|meeting|declaration)",
    ]),
    ("regulatory", [
        r"\b(rule[s]?\s+(finaliz|propos)|regulation|enforcement\s+action)",
        r"\b(supervisory|stress\s+test|capital\s+requirement)",
    ]),
    ("disaster", [
        r"\b(earthquake|hurricane|typhoon|pandemic|flood|wildfire)",
    ]),
]


# Signal impacts inferred from tag + sentiment cue in headline
# Format: tag → list of (regex on headline, dict of impacts)
# A '+' means "this event likely pushes the var up"; '-' down; '++' strong up
IMPACT_RULES: dict[EventTag, list[tuple[str, dict[str, str]]]] = {
    "rate_decision": [
        (r"\b(raises?|hikes?|increase[s]?)\b", {"fed_funds_rate": "+", "us_10y_yield": "+"}),
        (r"\b(lowers?|cuts?|decrease[s]?)\b", {"fed_funds_rate": "-", "us_10y_yield": "-"}),
        (r"\bholds?\b", {}),
    ],
    "qe_change": [
        (r"\b(taper|tightening|reduction|QT)\b", {"fed_balance_sheet": "-", "us_10y_yield": "+"}),
        (r"\b(easing|expansion|purchase|QE)\b", {"fed_balance_sheet": "+", "us_10y_yield": "-", "xau_usd_spot": "+"}),
    ],
    "sanctions": [
        # OFAC actions push C3 (weaponization), GPR baseline, often XAU
        (r".", {"ofac_sdn_count": "+", "C3_weaponization": "+", "gpr_index": "+"}),
    ],
    "tariff": [
        (r".", {"TPU": "+", "us_cpi_yoy": "+", "D1_invoicing": "-"}),
    ],
    "geopolitical": [
        (r"\b(invasion|attack|strike|war)\b", {"gpr_index": "++", "xau_usd_spot": "+", "wti_crude": "+"}),
        (r"\b(ceasefire|truce|peace|deal)\b", {"gpr_index": "-", "xau_usd_spot": "-"}),
    ],
    "fiscal_policy": [
        (r"\b(stimulus|expansion|package)\b", {"us_fiscal_deficit_pct_gdp": "+", "us_public_debt_pct_gdp": "+"}),
        (r"\b(reduction|cut|austerity)\b", {"us_fiscal_deficit_pct_gdp": "-"}),
    ],
}


def tag(event: EventRecord) -> EventRecord:
    """Mutate-and-return: assign tags + signal_impacts based on text rules."""
    text = (event.headline + "\n" + event.body).lower()

    matched_tags: list[EventTag] = []
    for tag_name, patterns in TAG_RULES:
        for p in patterns:
            if re.search(p, text, re.IGNORECASE):
                matched_tags.append(tag_name)
                break
    event.tags = sorted(set(matched_tags))

    # Infer impacts
    impacts: dict[str, str] = {}
    for t in event.tags:
        rules = IMPACT_RULES.get(t, [])
        for pat, deltas in rules:
            if re.search(pat, event.headline, re.IGNORECASE) or pat == ".":
                impacts.update(deltas)
    event.signal_impacts = impacts
    return event


def tag_all(events: list[EventRecord]) -> list[EventRecord]:
    return [tag(e) for e in events]
