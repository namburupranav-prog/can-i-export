"""Load the data files, resolve an HS code, and build the checklist for a shipment."""
from __future__ import annotations

import datetime as dt
import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from . import countries

DATA = Path(__file__).resolve().parent.parent / "data"

VERDICTS = {
    "prohibited": ("NOT ALLOWED", "the export policy for this code is Prohibited"),
    "restricted": ("LICENCE REQUIRED", "the export policy for this code is Restricted"),
    "ste": ("STATE TRADING ENTERPRISE", "this code is reserved for an STE canalising agency"),
    "free_conditions": ("ALLOWED, WITH CONDITIONS", "the policy is Free but checks below apply"),
    "free": ("ALLOWED AS FAR AS THIS TOOL CAN SEE", "the policy is Free and no check in this tool's data applies"),
    "unknown": ("NOT DETERMINED", "this tool has no policy row for this code"),
}


@dataclass
class Result:
    code: str
    matched_code: str | None
    match_kind: str | None
    row: dict | None
    country: str
    country_name: str
    country_groups: list[str]
    policy: str | None
    verdict_key: str
    checks: list[dict] = field(default_factory=list)
    amendments: list[dict] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    sources: dict = field(default_factory=dict)
    meta: dict = field(default_factory=dict)

    @property
    def verdict(self):
        return VERDICTS[self.verdict_key][0]

    @property
    def verdict_note(self):
        return VERDICTS[self.verdict_key][1]


def load():
    with open(DATA / "schedule2.json") as fh:
        schedule = json.load(fh)
    with open(DATA / "checks.json") as fh:
        checks = json.load(fh)
    with open(DATA / "sources.json") as fh:
        sources = json.load(fh)
    with open(DATA / "amendments.json") as fh:
        amendments = json.load(fh)
    rows = {r["code"]: r for r in schedule["rows"]}
    return rows, schedule["meta"], checks, sources, amendments


def normalise_code(raw):
    digits = re.sub(r"\D", "", raw or "")
    if not digits:
        raise ValueError("no HS code given")
    if len(digits) < 4 or len(digits) > 10:
        raise ValueError(
            f"{raw!r} is not an ITC(HS) code: expected 4 to 10 digits, got {len(digits)}"
        )
    return digits


def find_row(rows, code):
    """Exact code first, then the 8/6/4-digit prefix it falls under."""
    if code in rows:
        return rows[code], code, "exact"
    for n in (8, 6, 4):
        if len(code) > n:
            prefix = code[:n]
            if prefix in rows:
                return rows[prefix], prefix, "prefix"
    return None, None, None


def _check_applies(check, code, chapter, country):
    applies = check.get("applies", {})
    tokens = applies.get("countries", "all")
    if tokens != "all":
        allowed = set()
        for token in tokens:
            allowed |= countries.expand(token)
        if country not in allowed:
            return False
    prefixes = applies.get("hs") or []
    chapters = applies.get("chapters") or []
    if not prefixes and not chapters:
        return True  # country-scoped only, applies to every code
    if any(code.startswith(p) for p in prefixes):
        return True
    if chapter is not None and any(lo <= chapter <= hi for lo, hi in chapters):
        return True
    return False


def build(code_raw, country_raw, today=None):
    today = today or dt.date.today()
    code = normalise_code(code_raw)
    country = countries.resolve(country_raw)
    rows, schedule_meta, checks, sources_doc, amendments_doc = load()

    row, matched, kind = find_row(rows, code)
    chapter = row["ch"] if row else int(code[:2])
    policy = row["policy"] if row else None

    applied = []
    for amd in amendments_doc["amendments"]:
        if matched in amd["codes"] or code in amd["codes"]:
            if policy and policy == amd["from"]:
                policy = amd["to"]
            applied.append(amd)

    matched_checks = []
    for check in checks["checks"]:
        if not _check_applies(check, code, chapter, country):
            continue
        item = dict(check)
        item["source_detail"] = sources_doc["sources"].get(check.get("source") or "")
        expires = check.get("expires")
        if expires and dt.date.fromisoformat(expires) < today:
            item["expired"] = True
            item["finding"] = "check"
            item["note"] = (
                f"Expired on {expires}: the condition this row describes has lapsed. "
                + (item.get("note") or "")
            ).strip()
        matched_checks.append(item)

    required = [c for c in matched_checks if c["finding"] in ("required", "conditional")]
    if row is None:
        verdict_key = "unknown"
    elif policy == "Prohibited":
        verdict_key = "prohibited"
    elif policy == "Restricted":
        verdict_key = "restricted"
    elif policy == "STE":
        verdict_key = "ste"
    elif required:
        verdict_key = "free_conditions"
    else:
        verdict_key = "free"

    warnings = []
    if row is None:
        warnings.append(
            "no row for this code in the base schedule. Look the code up in DGFT's "
            "ITC(HS) schedule (https://www.dgft.gov.in) and read the entry for the "
            "exact 8-digit code before you quote."
        )
    if row and row.get("wrapped"):
        warnings.append(
            f"the policy word for {matched} sits on a wrapped line of the source table "
            f"(page {row['page']}); the row was reconstructed, so confirm it in the schedule"
        )
    if row and row.get("cond") and not required:
        warnings.append(
            f"the source row for {matched} carries a policy condition that this tool has "
            f"not parsed (page {row['page']}); read it before you rely on the Free entry"
        )
    if applied:
        warnings.append(
            "policy row updated by a later notification: "
            + "; ".join(f"{a['notification']} dated {a['date']} ({a['item']})" for a in applied)
        )
    base_date = dt.date.fromisoformat(schedule_meta["document_date"])
    age = (today - base_date).days
    if age > 180:
        warnings.append(
            f"the base schedule was captured on {schedule_meta['document_date']} "
            f"({age} days ago); only the amendments in data/amendments.json are applied"
        )

    used = {}
    for item in matched_checks:
        sid = item.get("source")
        if sid and sid in sources_doc["sources"]:
            used[sid] = sources_doc["sources"][sid]
    if row:
        used["sched2"] = sources_doc["sources"]["sched2"]

    return Result(
        code=code,
        matched_code=matched,
        match_kind=kind,
        row=row,
        country=country,
        country_name=countries.name(country),
        country_groups=countries.groups_for(country),
        policy=policy,
        verdict_key=verdict_key,
        checks=matched_checks,
        amendments=applied,
        warnings=warnings,
        sources=used,
        meta={"schedule": schedule_meta, "captured_on": sources_doc["captured_on"]},
    )
