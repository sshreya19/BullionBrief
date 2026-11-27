import os
import re
import sys
import html
import calendar
import urllib.parse
from datetime import datetime, timedelta, timezone

import feedparser
from fpdf import FPDF
from fpdf.enums import XPos, YPos

COMPANIES = {
    "PC Jeweller": '"PC Jeweller"',
    "Kalyan Jewellers": '"Kalyan Jewellers"',
    "Malabar Gold & Diamonds": '"Malabar Gold"',
}
SITES = []
HOURS_BACK = 24
REGION = "hl=en-IN&gl=IN&ceid=IN:en"
OPEN_WHEN_DONE = True

CATEGORY_KEYWORDS = {
    "Financial": [
        "share", "shares", "stock", "stocks", "bse", "nse", "sensex", "nifty", "market cap",
        "results", "earnings", "profit", "loss", "revenue", "quarter", "quarterly", "q1", "q2", "q3", "q4",
        "fy25", "fy26", "fy27", "ipo", "dividend", "target price", "brokerage", "rating", "upgrade",
        "downgrade", "investor", "investors", "investment", "funding", "valuation", "debt", "loan",
        "crore", "ebitda", "margin", "filing", "sebi", "stake", "rally", "buyback", "qip",
        "block deal", "multibagger", "penny stock", "52-week", "turnover", "sales growth",
    ],
    "Products": [
        "launch", "launches", "launched", "unveil", "unveils", "unveiled", "collection", "collections",
        "jewellery line", "design", "designs", "showroom", "showrooms", "store", "stores", "outlet",
        "opens", "opening", "inaugurates", "inaugurated", "ambassador", "campaign", "festive",
        "offer", "offers", "bridal", "exclusive", "new range", "lightweight",
    ],
}
CATEGORY_ORDER = ["Financial", "Products", "General"]

OUTPUT_DIR = os.path.join(os.path.expanduser("~"), "Downloads", "NewsReports")

PATTERNS = {
    cat: re.compile(r"\b(" + "|".join(re.escape(k) for k in kws) + r")\b", re.IGNORECASE)
    for cat, kws in CATEGORY_KEYWORDS.items()
}


def build_url(query):
    q = query
    if SITES:
        q += " (" + " OR ".join(f"site:{s}" for s in SITES) + ")"
    q += f" when:{max(1, HOURS_BACK // 24)}d"
    return f"https://news.google.com/rss/search?q={urllib.parse.quote(q)}&{REGION}"


def categorize(title):
    for cat in ("Financial", "Products"):
        if PATTERNS[cat].search(title):
            return cat
    return "General"


def clean_title(title, source):
    title = html.unescape(title).strip()
    if source and title.endswith(f" - {source}"):
        title = title[: -len(source) - 3].strip()
    return title


def fetch_news():
    cutoff = datetime.now(timezone.utc) - timedelta(hours=HOURS_BACK)
    items = []
    for company, query in COMPANIES.items():
        print(f"Fetching: {company}")
        feed = feedparser.parse(build_url(query))
        seen = set()
        for e in feed.entries:
            if not getattr(e, "published_parsed", None):
                continue
            published = datetime.fromtimestamp(calendar.timegm(e.published_parsed), tz=timezone.utc)
            if published < cutoff:
                continue
            source = e.get("source", {}).get("title", "") if isinstance(e.get("source"), dict) else ""
            title = clean_title(e.title, source)
            key = title.lower()
            if key in seen:
                continue
            seen.add(key)
            items.append({
                "company": company,
                "title": title,
                "source": source or "Unknown",
                "link": e.link,
                "published": published.astimezone(),
                "category": categorize(title),
            })
    items.sort(key=lambda x: x["published"], reverse=True)
    return items


def group(items):
    out = {cat: {c: [] for c in COMPANIES} for cat in CATEGORY_ORDER}
    for it in items:
        out[it["category"]][it["company"]].append(it)
    return out


def fmt_time(dt):
    return dt.strftime("%d %b %Y, %I:%M %p")


def write_html(items, path, generated):
    grouped = group(items)
    esc = html.escape
    rows = "".join(
        f"<tr><td>{esc(c)}</td>"
        + "".join(f"<td>{len(grouped[cat][c])}</td>" for cat in CATEGORY_ORDER)
        + f"<td><b>{sum(len(grouped[cat][c]) for cat in CATEGORY_ORDER)}</b></td></tr>"
        for c in COMPANIES
    )
    sections = []
    for cat in CATEGORY_ORDER:
        total = sum(len(v) for v in grouped[cat].values())
        parts = [f'<h2 class="{cat.lower()}">{cat} News <span class="count">({total})</span></h2>']
        for company, arts in grouped[cat].items():
            if not arts:
                continue
            parts.append(f"<h3>{esc(company)}</h3><ul>")
            for a in arts:
                parts.append(
                    f'<li><a href="{esc(a["link"])}" target="_blank">{esc(a["title"])}</a>'
                    f'<div class="meta">{esc(a["source"])} &middot; {fmt_time(a["published"])}</div></li>'
                )
            parts.append("</ul>")
        if total == 0:
            parts.append('<p class="none">No news in this category.</p>')
        sections.append("".join(parts))

    doc = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>Jewellery Stocks News Report</title>
<style>
body{{font-family:Segoe UI,Arial,sans-serif;max-width:960px;margin:30px auto;padding:0 20px;color:#222}}
h1{{margin-bottom:4px}} .sub{{color:#666;margin-top:0}}
table{{border-collapse:collapse;margin:16px 0 30px}} th,td{{border:1px solid #ccc;padding:6px 14px;text-align:center}}
th{{background:#f3f3f3}} td:first-child{{text-align:left}}
h2{{border-bottom:3px solid;padding-bottom:4px;margin-top:36px}}
h2.financial{{border-color:#1a7f37}} h2.products{{border-color:#8250df}} h2.general{{border-color:#0969da}}
.count{{color:#888;font-weight:normal;font-size:.8em}}
h3{{margin:18px 0 6px;color:#444}} ul{{padding-left:20px}} li{{margin-bottom:10px}}
a{{color:#0b57d0;text-decoration:none}} a:hover{{text-decoration:underline}}
.meta{{color:#777;font-size:.85em}} .none{{color:#999;font-style:italic}}
</style></head><body>
<h1>Jewellery Stocks &ndash; Daily News Report</h1>
<p class="sub">Last {HOURS_BACK} hours &middot; generated {fmt_time(generated)} &middot; {len(items)} articles</p>
<table><tr><th>Company</th>{"".join(f"<th>{c}</th>" for c in CATEGORY_ORDER)}<th>Total</th></tr>{rows}</table>
{"".join(sections)}
</body></html>"""
    with open(path, "w", encoding="utf-8") as f:
        f.write(doc)


def find_fonts():
    candidates = [
        (r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\arialbd.ttf"),
        ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        ("/System/Library/Fonts/Supplemental/Arial.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
    ]
    for reg, bold in candidates:
        if os.path.exists(reg) and os.path.exists(bold):
            return reg, bold
    return None


def write_pdf(items, path, generated):
    grouped = group(items)
    pdf = FPDF()
    pdf.set_auto_page_break(True, margin=15)
    fonts = find_fonts()
    if fonts:
        pdf.add_font("Body", "", fonts[0])
        pdf.add_font("Body", "B", fonts[1])
        font = "Body"
        safe = lambda s: s
    else:
        font = "helvetica"
        safe = lambda s: s.encode("latin-1", "replace").decode("latin-1")

    colors = {"Financial": (26, 127, 55), "Products": (130, 80, 223), "General": (9, 105, 218)}
    pdf.add_page()
    w = pdf.epw

    pdf.set_font(font, "B", 18)
    pdf.cell(w, 10, safe("Jewellery Stocks - Daily News Report"), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font(font, "", 10)
    pdf.set_text_color(110, 110, 110)
    pdf.cell(w, 6, safe(f"Last {HOURS_BACK} hours | generated {fmt_time(generated)} | {len(items)} articles"),
             new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_text_color(0, 0, 0)
    pdf.ln(4)

    widths = [70] + [28] * len(CATEGORY_ORDER) + [24]
    pdf.set_font(font, "B", 10)
    pdf.set_fill_color(240, 240, 240)
    for txt, cw in zip(["Company"] + CATEGORY_ORDER + ["Total"], widths):
        pdf.cell(cw, 8, txt, border=1, align="C", fill=True)
    pdf.ln()
    pdf.set_font(font, "", 10)
    for c in COMPANIES:
        counts = [len(grouped[cat][c]) for cat in CATEGORY_ORDER]
        pdf.cell(widths[0], 8, safe(c), border=1)
        for n, cw in zip(counts + [sum(counts)], widths[1:]):
            pdf.cell(cw, 8, str(n), border=1, align="C")
        pdf.ln()

    for cat in CATEGORY_ORDER:
        total = sum(len(v) for v in grouped[cat].values())
        pdf.ln(8)
        pdf.set_font(font, "B", 14)
        pdf.set_text_color(*colors[cat])
        pdf.cell(w, 9, f"{cat} News ({total})", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.set_draw_color(*colors[cat])
        pdf.set_line_width(0.6)
        pdf.line(pdf.l_margin, pdf.get_y(), pdf.l_margin + w, pdf.get_y())
        pdf.set_line_width(0.2)
        pdf.set_draw_color(0, 0, 0)
        pdf.set_text_color(0, 0, 0)
        pdf.ln(2)
        if total == 0:
            pdf.set_font(font, "", 10)
            pdf.set_text_color(150, 150, 150)
            pdf.cell(w, 7, "No news in this category.", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            pdf.set_text_color(0, 0, 0)
            continue
        for company, arts in grouped[cat].items():
            if not arts:
                continue
            pdf.ln(2)
            pdf.set_font(font, "B", 11)
            pdf.cell(w, 7, safe(company), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            for i, a in enumerate(arts, 1):
                pdf.set_font(font, "", 10.5)
                pdf.set_text_color(11, 87, 208)
                pdf.multi_cell(w, 5.5, safe(f"{i}. {a['title']}"), link=a["link"],
                               new_x=XPos.LMARGIN, new_y=YPos.NEXT)
                pdf.set_font(font, "", 9)
                pdf.set_text_color(120, 120, 120)
                pdf.cell(w, 5, safe(f"    {a['source']}  |  {fmt_time(a['published'])}"),
                         new_x=XPos.LMARGIN, new_y=YPos.NEXT)
                pdf.set_text_color(0, 0, 0)
                pdf.ln(1.5)
    pdf.output(path)


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    generated = datetime.now().astimezone()
    stamp = generated.strftime("%Y-%m-%d")
    html_path = os.path.join(OUTPUT_DIR, f"News_Report_{stamp}.html")
    pdf_path = os.path.join(OUTPUT_DIR, f"News_Report_{stamp}.pdf")

    items = fetch_news()
    write_html(items, html_path, generated)
    write_pdf(items, pdf_path, generated)
    print(f"Saved {len(items)} articles:\n  {html_path}\n  {pdf_path}")

    if OPEN_WHEN_DONE and hasattr(os, "startfile") and sys.stdout and sys.stdout.isatty():
        os.startfile(html_path)


if __name__ == "__main__":
    main()