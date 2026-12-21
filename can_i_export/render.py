"""Text rendering. The output is the product: a person has to be able to check it."""
from __future__ import annotations

import textwrap

WIDTH = 88
PAD = 5


def _wrap(text, indent, width=WIDTH):
    return textwrap.fill(
        " ".join(str(text).split()),
        width=width,
        initial_indent=" " * indent,
        subsequent_indent=" " * indent,
    )


def _field(label, text, indent=PAD):
    body = textwrap.fill(
        " ".join(str(text).split()),
        width=WIDTH,
        initial_indent=" " * indent + f"{label:<9}",
        subsequent_indent=" " * (indent + 9),
    )
    return body


def _finding(item):
    if item.get("expired"):
        return "EXPIRED"
    return {
        "required": "REQUIRED",
        "conditional": "CONDITIONAL",
        "check": "CHECK",
        "info": "INFO",
    }.get(item["finding"], item["finding"].upper())


def _row_head(index, item):
    head = f"  {index}  {item['topic']}"
    tag = _finding(item)
    return head + " " * max(2, WIDTH - len(head) - len(tag)) + tag


def _check_block(index, item, captured_on):
    lines = [_row_head(index, item), _wrap(item["statement"], PAD)]
    if item.get("basis"):
        lines.append(_field("Basis", item["basis"]))
    src = item.get("source_detail") or {}
    if src:
        lines.append(_field("Source", f"{src['short']} ({src['document_date'] or 'undated'})"))
        lines.append(" " * (PAD + 9) + src["url"])
        lines.append(_field("", f"captured {captured_on}"))
    if item.get("note"):
        lines.append(_field("Note", item["note"]))
    return lines


def render_text(result):
    out = []
    add = out.append

    title = result.code
    if result.row:
        title += f"   {result.row['desc']}"
    add(title)
    dest = f"to {result.country_name} ({result.country})"
    if "EU" in result.country_groups:
        dest += " - EU member state"
    add(dest)
    add("")

    add(f"VERDICT  {result.verdict}")
    add(_wrap(result.verdict_note, 9))
    add("")

    if result.row is None:
        add(_field("policy", "no row in the base schedule for this code"))
    else:
        line = (
            f"{result.policy} - Schedule-II ITC(HS) p.{result.row['page']}, "
            f"base text of {result.meta['schedule']['document_date']}"
        )
        if result.match_kind == "prefix":
            line += f" (read from the {result.matched_code} row)"
        if result.amendments:
            line += " - amended by " + ", ".join(
                f"Notif {a['notification']} of {a['date']}" for a in result.amendments
            )
        add(_field("policy", line))
    add("")

    must = [c for c in result.checks if c["finding"] == "required"]
    may = [c for c in result.checks if c["finding"] == "conditional"]
    open_items = [c for c in result.checks if c["finding"] == "check"]
    notes = [c for c in result.checks if c["finding"] == "info"]

    if must:
        add("MUST DO")
        for i, item in enumerate(must, 1):
            out.extend(_check_block(i, item, result.meta["captured_on"]))
            add("")
    if may:
        add("MAY APPLY")
        for i, item in enumerate(may, 1):
            out.extend(_check_block(i, item, result.meta["captured_on"]))
            add("")
    if open_items:
        add("OPEN QUESTIONS - this tool could not settle these")
        for item in open_items:
            add(_wrap(f"- {item['topic']}: {item['statement']}", 2))
        add("")
    if notes:
        add("NOTES")
        for item in notes:
            add(_wrap(f"- {item['topic']}: {item['statement']}", 2))
        add("")

    if result.warnings:
        add("WARNINGS")
        for w in result.warnings:
            add(_wrap(f"* {w}", 2))
        add("")

    if result.sources:
        add("SOURCES BEHIND THIS ANSWER")
        for src in result.sources.values():
            add(_wrap(f"- {src['short']}: {src['title']}", 2))
            add(" " * 4 + src["url"])
            add(_wrap(f"read {result.meta['captured_on']}", 4))
        add("")

    add(_wrap(
        "A checking aid, not a ruling. The DGFT notification is the authority. "
        "Where this tool could not determine something it says so rather than guessing.",
        0,
    ))
    return "\n".join(out)


def render_sources(sources_doc):
    out = [f"Sources read on {sources_doc['captured_on']}:", ""]
    for sid, src in sources_doc["sources"].items():
        out.append(f"{src['short']}  [{sid}]")
        out.append(_wrap(f"{src['title']} - {src['issuer']}", 2))
        out.append(_wrap(f"document date: {src['document_date'] or 'undated'}", 2))
        out.append("  " + src["url"])
        if src.get("note"):
            out.append(_wrap(src["note"], 2))
        out.append("")
    return "\n".join(out)
