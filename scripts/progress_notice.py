"""Render the current mechanical R2 checkpoint on its two registered pages."""
from datetime import date
from html import escape
import json
import re
from urllib.parse import urlsplit

CONFIG = "research/mechanical-r2-progress.json"
ROUTES = ("engineering/solar-cad.html", "engineering/interconnect/index.html")
START = "<!-- mechanical-r2-progress:start -->"
END = "<!-- mechanical-r2-progress:end -->"
BLOCK = re.compile(re.escape(START) + r".*?" + re.escape(END), re.S)
BYTE_BLOCK = re.compile(BLOCK.pattern.encode(), re.S)
H1 = re.compile(r"<h1\b[^>]*>.*?</h1\s*>", re.I | re.S)
HEADINGS = {
    "paused": "IN PROGRESS — checkpoint saved; work paused",
    "resumed": "IN PROGRESS — checkpoint saved; work resumed",
}


def require_https(url):
    parsed = urlsplit(url)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("Progress evidence requires an HTTPS URL")
    return escape(url, quote=True)


def render(record):
    state = record["state"]
    if state not in {*HEADINGS, "completed"}:
        raise ValueError("Unknown mechanical R2 progress state")
    updated = date.fromisoformat(record["updated"])
    final_review = record.get("final_verification")
    delivered = record.get("deliverables_complete", False)
    if not isinstance(delivered, bool):
        raise ValueError("Deliverable completion must be a boolean")
    if state == "completed":
        if not delivered:
            raise ValueError("All original deliverables must be complete before removing the notice")
        require_https(final_review or "")
        return ""
    if delivered or final_review:
        raise ValueError("Completed deliverables and final verification require completed progress")
    sections = "\n".join(
        f"<h3>{escape(row['heading'])}</h3>\n<p>{escape(row['text'])}</p>"
        for row in record["sections"]
    )
    links = " · ".join(
        f'<a href="{require_https(row["url"])}">{escape(row["label"])}</a>'
        for row in record["evidence"]
    )
    formatted_date = f"{updated:%B} {updated.day}, {updated.year}"
    return f"""{START}
<section id="mechanical-r2-progress" role="status" aria-labelledby="mechanical-r2-progress-title" style="border:4px solid #9a6700;background:#fff2cc;color:#332500;padding:1.25rem;margin:1.25rem 0;max-width:70ch;overflow-wrap:anywhere">
<h2 id="mechanical-r2-progress-title">{HEADINGS[state]}</h2>
<p><strong>Updated <time datetime="{updated}">{formatted_date}</time> (America/Chicago).</strong> {escape(record["summary"])}</p>
{sections}
<p>{links}</p>
</section>
{END}"""


def load(root, pages, frozen):
    record = json.loads((root / CONFIG).read_text(encoding="utf-8"))
    if record["routes"] != list(ROUTES):
        raise ValueError("Mechanical R2 progress routes differ from current engineering pages")
    if any(path not in pages or path in frozen or not (root / path).is_file() for path in ROUTES):
        raise ValueError("Mechanical R2 progress needs existing, registered, editable pages")
    return render(record)


def apply(text, path, notice):
    if path not in ROUTES:
        return text
    if text.count(START) != text.count(END) or text.count(START) > 1:
        raise ValueError(f"Malformed mechanical R2 progress annotation in {path}")
    original = BLOCK.sub("", text)
    if START in original or END in original:
        raise ValueError(f"Unclosed mechanical R2 progress annotation in {path}")
    titles = list(H1.finditer(original))
    if len(titles) != 1:
        raise ValueError(f"Expected exactly one page title in {path}")
    end = titles[0].end()
    return original[:end] + notice + original[end:]
