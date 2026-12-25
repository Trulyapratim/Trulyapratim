"""Refresh the profile's public pull request card using GitHub search counts."""
import json
import os
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

CARD = Path(__file__).resolve().parents[1] / "assets/activity.svg"
QUERY = "author:Trulyapratim is:pr is:public"


def count(filters):
    params = urlencode({"q": f"{QUERY} {filters}".strip(), "per_page": 1})
    req = Request("https://api.github.com/search/issues?" + params, headers={
        "Accept": "application/vnd.github+json",
        "Authorization": "Bearer " + os.environ["GITHUB_TOKEN"],
        "User-Agent": "Trulyapratim-profile",
    })
    with urlopen(req, timeout=25) as response:
        result = json.load(response)
    if result["incomplete_results"] or result["total_count"] < 0:
        raise RuntimeError("Incomplete GitHub search. Keeping the last good card.")
    return result["total_count"]


def snapshot(search=count):
    total = search("")
    merged = search("is:merged")
    opened = search("is:open")
    closed = search("is:closed is:unmerged")
    projects = {
        "TeamFlow": search("repo:Trulyapratim/TeamFlow"),
        "OpenELIS": search("repo:DIGI-UW/OpenELIS-Global-2"),
        "MathInk": search("repo:Trulyapratim/MathInk"),
    }
    projects["Other projects"] = total - sum(projects.values())
    if (total <= 0 or merged + opened + closed != total
            or min(projects.values()) < 0 or search("") != total):
        raise RuntimeError("Inconsistent GitHub counts. Keeping the last good card.")
    return {"Merged": merged, "Open": opened, "Closed": closed}, projects


def render(states, projects):
    total = sum(states.values())
    title = f"{total} public pull requests"
    summary = ", ".join(f"{name} {n}" for name, n in [*states.items(), *projects.items()])
    lines = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="202" '
        'viewBox="0 0 1000 202" role="img" aria-labelledby="title desc" '
        'font-family="Arial,Helvetica,sans-serif" fill="#f4f9ff">',
        f'<title id="title">{title}</title><desc id="desc">{summary}</desc>',
        '<rect width="490" height="202" rx="16" fill="#0a1c39"/>',
        '<rect x="506" width="494" height="202" rx="16" fill="#0a1c39"/>',
        '<g font-size="22" font-weight="bold">',
        f'<text x="26" y="40">{title}</text>',
        '<text x="532" y="40">Where I contributed</text></g>',
    ]
    offset = 0
    colors = ["#67e5c5", "#508bff", "#b5c7e9"]
    for i, (label, n) in enumerate(states.items()):
        x = 26 + i * 153
        start = round(440 * offset / total)
        offset += n
        width = round(440 * offset / total) - start
        if width:
            lines.append(f'<rect x="{26+start}" y="67" width="{max(1,width-3)}" '
                         f'height="18" rx="5" fill="{colors[i]}"/>')
        lines.extend([
            f'<text x="{x}" y="135" font-weight="bold" font-size="34" fill="{colors[i]}">{n}</text>',
            f'<text x="{x}" y="168" fill="#d0def4" font-size="20">{label}</text>',
        ])
    largest = max(projects.values())
    for i, (label, n) in enumerate(projects.items()):
        width = max(1, round(223 * n / largest)) if n else 0
        lines.extend([
            f'<g transform="translate(532 {76+i*33})"><text font-size="19">{label}</text>',
            '<rect x="165" y="-13" width="223" height="13" rx="5" fill="#193962"/>',
            f'<rect x="165" y="-13" width="{width}" height="13" rx="5" fill="#75cfff"/>',
            f'<text x="440" text-anchor="end" font-size="19">{n}</text></g>',
        ])
    return "\n".join([*lines, "</svg>", ""])


if __name__ == "__main__":
    svg = render(*snapshot())
    if not CARD.exists() or CARD.read_text(encoding="utf-8") != svg:
        CARD.write_text(svg, encoding="utf-8")
