#!/usr/bin/env python3
"""Generate README visuals and Shields endpoint payloads from planning JSON."""
import argparse
from datetime import date, datetime
from html import escape
import json
from pathlib import Path
import re
from textwrap import wrap
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "visuals" / "project.json"
OUTPUT = ROOT / "visuals" / "generated"


def rgb(color):
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", color):
        raise ValueError("Colors must use #RRGGBB.")
    return color


def endpoint(label, message, color):
    return json.dumps(
        {"schemaVersion": 1, "label": label, "message": message, "color": color},
        ensure_ascii=False, indent=2,
    ) + "\n"


def relevance(plan, day):
    months = plan["priority_months"]
    if any(type(month) is not int or not 1 <= month <= 12 for month in months):
        raise ValueError("Priority months must be integers from 1 to 12.")
    seasonal = 40 if day.month in months else 0
    if plan["start"] is None and plan["end"] is None:
        return "Dates pending", "low", "Pending", seasonal
    start, end = date.fromisoformat(plan["start"]), date.fromisoformat(plan["end"])
    if end < start:
        raise ValueError("The implementation window ends before it starts.")
    implementation = 60 if start <= day <= end else 0
    score = implementation + seasonal
    level = "High" if score == 100 else "Moderate" if score == 60 else "Low"
    return f"{level} · {score}/100", level.lower(), f"{implementation}/60", seasonal


def demographic_outputs(project):
    data = project["demographics"]
    accent = rgb(data["accent"])
    title = "Demographic suitability"
    description = "Target population for " + project["project"] + ". " + data["source"]
    elements = []

    def add_text(x, y, value, size=15, color="#334155", weight=400, anchor="start"):
        elements.append(
            f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
            f'font-weight="{weight}" text-anchor="{anchor}">{escape(value)}</text>'
        )

    add_text(32, 48, title, 26, "#0f172a", 700)
    y = 78
    for line in wrap(project["audience"], width=62):
        add_text(32, y, line, 17, "#0f172a", 600)
        y += 23
    for line in wrap(data["source"], width=68):
        add_text(32, y, line)
        y += 21

    def cell(value):
        return escape(value).replace("|", "&#124;").replace("\n", " ")

    table = [
        "# Demographic suitability", "", cell(project["audience"]), "",
        f"**Source**  {cell(data['source'])}", "",
        "| Dimension | Target category | Planned share |", "| --- | --- | ---: |",
    ]

    for dimension in data["dimensions"]:
        label = dimension["label"]
        categories = dimension["categories"]
        shares = [category["percent"] for category in categories]
        if not shares:
            raise ValueError(f"{label} needs at least one category.")
        quantified = any(share is not None for share in shares)
        if quantified and (
            any(type(share) is not int or not 0 <= share <= 100 for share in shares)
            or sum(shares) != 100
        ):
            raise ValueError(f"{label} must use whole percentages totaling 100, or all nulls.")

        y += 26
        elements.append(f'<path d="M32 {y - 17}H648" stroke="#cbd5e1"/>')
        add_text(32, y + 5, label, 18, "#0f172a", 700)
        y += 32
        for category in categories:
            name, share = category["label"], category["percent"]
            for line in wrap(name, width=56):
                add_text(32, y, line)
                y += 20
            share_label = f"{share}%" if quantified else "Unspecified"
            table.append(f"| {cell(label)} | {cell(name)} | {share_label} |")
            if quantified:
                add_text(648, y - 20, share_label, 15, "#0f172a", 700, "end")
                elements.append(f'<rect x="32" y="{y - 7}" width="616" height="10" rx="5" fill="#dbe4ec"/>')
                elements.append(f'<rect x="32" y="{y - 7}" width="{616 * share / 100:.2f}" height="10" rx="5" fill="{accent}"/>')
                y += 22
        if not quantified:
            add_text(32, y, "Target category · share unspecified", 14)
            y += 16

    y += 18
    add_text(32, y, "Shares are shown separately for each dimension.", 14)
    height = y + 25
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="680" height="{height}" '
        f'viewBox="0 0 680 {height}" role="img" aria-labelledby="title desc">\n'
        f'<title id="title">{title}</title><desc id="desc">{escape(description)}</desc>\n'
        f'<rect width="680" height="{height}" rx="16" fill="#f8fafc"/>\n'
        '<g font-family="system-ui, sans-serif">\n'
        + "\n".join(elements) + "\n</g>\n</svg>\n"
    )
    return svg, "\n".join(table) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--as-of", type=date.fromisoformat, help="Preview a date (YYYY-MM-DD).")
    parser.add_argument("--output", type=Path, default=OUTPUT, help="Output directory.")
    args = parser.parse_args()

    try:
        project = json.loads(CONFIG.read_text(encoding="utf-8"))
        timezone = ZoneInfo(project["timezone"])
        day = args.as_of or datetime.now(timezone).date()
        plan = project["relevancy"]
        status, color_key, implementation, seasonal = relevance(plan, day)
        sdgs = project["sdg"]
        if any(type(goal) is not int or not 1 <= goal <= 17 for goal in sdgs):
            raise ValueError("SDG numbers must be between 1 and 17.")
        svg, table = demographic_outputs(project)
        outputs = {
            "relevancy.json": endpoint(plan["label"], status, rgb(plan["colors"][color_key])),
            "sdg.json": endpoint("Planned SDG alignment", ", ".join(map(str, sdgs)) or "Pending", "#2563eb"),
            "demographics.svg": svg,
            "demographics.md": table,
            "assessment.md": (
                "# Planning relevancy assessment\n\n"
                f"**Assessment date**  {day} ({project['timezone']})\n\n"
                f"**Planning relevancy**  {status}\n\n"
                f"| Component | Points |\n| --- | ---: |\n"
                f"| Implementation window | {implementation} |\n"
                f"| Priority month | {seasonal}/40 |\n\n"
                f"**Calendar basis**  {plan['basis']}\n\n"
                f"See the [scoring guide](../../VISUALIZATION.md) and [project inputs](../project.json).\n"
            ),
        }
        args.output.mkdir(parents=True, exist_ok=True)
        for filename, content in outputs.items():
            (args.output / filename).write_text(content, encoding="utf-8")
    except (OSError, ValueError, KeyError, TypeError, ZoneInfoNotFoundError) as error:
        parser.exit(1, f"Visual generation failed: {error}\n")


if __name__ == "__main__":
    main()
