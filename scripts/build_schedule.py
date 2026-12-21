#!/usr/bin/env python3
"""Build data/schedule2.json from the DGFT Schedule-II (Export Policy) text.

Input: the "Harmonisation of Schedule-II (Export Policy), ITC(HS) 2022" PDF
(1009 pages, Directorate General of Foreign Trade, Government of India; the copy
read here was the one published on 15 November 2024). Convert it to layout text:

    pdftotext -layout harmonisation.pdf harmonisation.txt
    python3 scripts/build_schedule.py harmonisation.txt

The script parses each row line: chapter, ITC(HS) code, description, the policy
word, and the PDF page. It does NOT parse the policy-condition column: in this
PDF a row's condition cell is drawn across several lines and interleaves with
neighbouring rows, so a machine extraction of it would be guesswork. Instead each
row carries `raw` (the row line exactly as captured) and `cond` (true when text
beyond the policy word landed on the row line, which is the safe signal that the
row has a condition somewhere). Read the condition in the source before relying
on it.
"""
import json
import re
import sys
from pathlib import Path

POLICY = re.compile(r"\b(Prohibited|Restricted|Free|STE)\b")
ROW = re.compile(r"^\s*(\d{1,2})\s+(\d{4,8})\s+(.*\S)\s*$")
UNIT = re.compile(r"\s{2,}-{1,4}\s{2,}")
NOTIF = re.compile(r"\b\d{1,3}/\d{4}-\d{2,4}\b")
DATE = re.compile(r"\b\d{2}\.\d{2}\.\d{4}\b")
HEADER = re.compile(
    r"^(Sl\. No\.|Chapter Number|Chapter ITC-HS|Description\s+Dashes|"
    r"Notification No|Notification Date|Policy Condition|Dashes\s+Export Policy)")


def parse(text):
    rows = {}
    page = 0
    lines = text.split("\n")
    for idx, line in enumerate(lines):
        if "\f" in line:
            page += line.count("\f")
            line = line.split("\f")[-1]
        stripped = line.strip()
        if not stripped or HEADER.match(stripped) or "taxguru.in" in line:
            continue
        m = ROW.match(line)
        if not m:
            continue
        chapter, code, rest = m.group(1), m.group(2), m.group(3)
        pm = POLICY.search(rest)
        wrapped = False
        cont = []
        if not pm:
            # the description wrapped onto following lines and the policy word sits
            # at the end of one of them, with no new row starting in between
            for extra in lines[idx + 1: idx + 5]:
                extra = extra.split("\f")[-1]
                if ROW.match(extra):
                    break
                cont.append(extra.strip())
                em = POLICY.search(extra)
                if em and not extra[em.end():].strip(" ."):
                    rest = rest + " " + " ".join(cont)
                    pm = POLICY.search(rest)
                    wrapped = True
                    break
            if not pm:
                continue  # heading row, no policy
        head, tail = rest[: pm.start()], rest[pm.end():]
        if wrapped:
            desc = re.sub(r"-{1,4}", " ", head)
        else:
            um = UNIT.search(head)
            desc = head[: um.start()] if um else re.split(r"\s{2,}", head)[0]
        desc = re.sub(r"\s{2,}", " ", desc).strip(" .:-")
        tail_clean = NOTIF.sub(" ", DATE.sub(" ", tail))
        has_cond = bool(re.sub(r"[\s.,;:()]+", "", tail_clean))
        row = {
            "ch": int(chapter),
            "code": code,
            "desc": desc,
            "policy": pm.group(1),
            "cond": has_cond,
            "wrapped": wrapped,
            "page": page,
            "raw": re.sub(r"\s{2,}", " ", stripped)[:200],
        }
        prev = rows.get(code)
        if prev is None or (has_cond and not prev["cond"]):
            rows[code] = row
    return rows


def main():
    src = Path(sys.argv[1] if len(sys.argv) > 1 else "harmonisation.txt")
    rows = parse(src.read_text(errors="ignore"))
    out = Path(__file__).resolve().parent.parent / "data" / "schedule2.json"
    payload = {
        "meta": {
            "document": "Schedule-II (Export Policy), ITC(HS) 2022 - harmonised text",
            "publisher": "Directorate General of Foreign Trade, Government of India",
            "document_date": "2024-11-15",
            "captured_on": "2026-12-21",
            "row_count": len(rows),
            "parsed": ["chapter", "code", "desc", "policy", "pdf page", "raw row line"],
            "not_parsed": "policy-condition column; see README 'What this does not do'",
        },
        "rows": sorted(rows.values(), key=lambda r: (r["ch"], r["code"])),
    }
    out.write_text(json.dumps(payload, separators=(",", ":")) + "\n")
    print(f"rows: {len(rows)} -> {out} ({out.stat().st_size/1e6:.2f} MB)")
    from collections import Counter
    print(Counter(r["policy"] for r in rows.values()))
    print("wrapped rows:", sum(1 for r in rows.values() if r["wrapped"]))
    for code in ("10063020", "10063090", "07132010", "84818030", "04090000", "17019990", "11010000"):
        print(code, rows.get(code))


if __name__ == "__main__":
    main()
