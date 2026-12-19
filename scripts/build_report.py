#!/usr/bin/env python3
"""
build_report.py  --  Convert a {Company}_analysis.md file into a styled, self-contained HTML report.

Usage (from workshop root):
    python3 scripts/build_report.py \
        "company docs/{Company}/{Company}_analysis.md" \
        "company docs/{Company}/{Company}_report.html" \
        "{Company}" \
        "#1a1a1a"
"""

import re
import sys
from html import escape
from pathlib import Path


def slugify(text: str) -> str:
    """GitHub-compatible heading slug: lowercase, keep alphanumerics and hyphens."""
    text = text.lower()
    text = re.sub(r'[^\w\s-]', '', text)
    text = re.sub(r'[\s_]+', '-', text)
    text = re.sub(r'-+', '-', text)
    return text.strip('-')


def extract_headings(md: str):
    """Return list of (level, raw_text, slug) for all headings in the markdown."""
    headings = []
    slug_counts: dict = {}
    for line in md.split('\n'):
        m = re.match(r'^(#{1,4})\s+(.*)', line)
        if m:
            level = len(m.group(1))
            raw = m.group(2).strip()
            slug = slugify(raw)
            if slug in slug_counts:
                slug_counts[slug] += 1
                slug = f'{slug}-{slug_counts[slug]}'
            else:
                slug_counts[slug] = 0
            headings.append((level, raw, slug))
    return headings


def inline_md(text):
    text = escape(text)
    text = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', text)
    text = re.sub(r'\*(.+?)\*', r'<em>\1</em>', text)
    text = re.sub(r'`(.+?)`', r'<code>\1</code>', text)
    text = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'<a href="\2">\1</a>', text)
    return text


def md_to_html(md, headings=None):
    # Build a slug lookup from pre-extracted headings so IDs are consistent
    _slug_iter = iter(headings) if headings else None
    lines = md.split("\n")
    out = []
    in_table = False
    in_code = False
    in_list = None
    code_buf = []

    for line in lines:
        # Fenced code blocks
        if line.startswith("```"):
            if not in_code:
                in_code = True
                code_buf = []
            else:
                in_code = False
                code_content = escape("\n".join(code_buf))
                out.append(f'<pre><code>{code_content}</code></pre>')
            continue
        if in_code:
            code_buf.append(line)
            continue

        # Close open list on non-list line
        if in_list and not re.match(r'^(\d+\.|[-*]) ', line) and line.strip():
            out.append(f'</{in_list}>')
            in_list = None

        # Headings
        m = re.match(r'^(#{1,4})\s+(.*)', line)
        if m:
            level = len(m.group(1))
            raw = m.group(2)
            text = inline_md(raw)
            slug = next(_slug_iter)[2] if _slug_iter else slugify(raw)
            out.append(f'<h{level} id="{slug}">{text}</h{level}>')
            continue

        # Horizontal rule
        if re.match(r'^---+$', line.strip()):
            out.append('<hr>')
            continue

        # Tables
        if '|' in line and re.match(r'^\s*\|', line):
            if not in_table:
                in_table = True
                out.append('<table>')
                cells = [c.strip() for c in line.strip().strip('|').split('|')]
                out.append('<thead><tr>' + ''.join(f'<th>{inline_md(c)}</th>' for c in cells) + '</tr></thead><tbody>')
            elif re.match(r'^\s*\|[-| :]+\|', line):
                pass  # separator row
            else:
                cells = [c.strip() for c in line.strip().strip('|').split('|')]
                out.append('<tr>' + ''.join(f'<td>{inline_md(c)}</td>' for c in cells) + '</tr>')
            continue
        else:
            if in_table:
                out.append('</tbody></table>')
                in_table = False

        # Ordered list
        m = re.match(r'^\d+\. (.*)', line)
        if m:
            if in_list != 'ol':
                if in_list:
                    out.append(f'</{in_list}>')
                out.append('<ol>')
                in_list = 'ol'
            out.append(f'<li>{inline_md(m.group(1))}</li>')
            continue

        # Unordered list
        m = re.match(r'^[-*] (.*)', line)
        if m:
            if in_list != 'ul':
                if in_list:
                    out.append(f'</{in_list}>')
                out.append('<ul>')
                in_list = 'ul'
            out.append(f'<li>{inline_md(m.group(1))}</li>')
            continue

        # Blank line
        if not line.strip():
            if in_list:
                out.append(f'</{in_list}>')
                in_list = None
            out.append('')
            continue

        # Paragraph
        out.append(f'<p>{inline_md(line)}</p>')

    if in_table:
        out.append('</tbody></table>')
    if in_list:
        out.append(f'</{in_list}>')

    return '\n'.join(out)


def _hex_to_rgb(hex_color: str):
    h = hex_color.lstrip('#')
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _blend_to_white(r, g, b, factor: float) -> str:
    """Blend RGB toward white by factor (0=original, 1=white)."""
    nr = round(r + (255 - r) * factor)
    ng = round(g + (255 - g) * factor)
    nb = round(b + (255 - b) * factor)
    return f'#{nr:02x}{ng:02x}{nb:02x}'


def _lighten(r, g, b, factor: float) -> str:
    """Lighten by mixing with white."""
    return _blend_to_white(r, g, b, factor)


def _darken(r, g, b, factor: float) -> str:
    """Darken by scaling toward black."""
    nr = round(r * (1 - factor))
    ng = round(g * (1 - factor))
    nb = round(b * (1 - factor))
    return f'#{nr:02x}{ng:02x}{nb:02x}'


def _is_dark(r, g, b) -> bool:
    """True when brand color is dark enough that white text reads on it."""
    luminance = 0.2126 * r + 0.7152 * g + 0.0722 * b
    return luminance < 160


def build_report(md_path: str, html_path: str, company: str, brand_hex: str = '#1a1a1a', skills_count: int = 12) -> None:
    from datetime import date
    md = Path(md_path).read_text(encoding='utf-8')
    headings = extract_headings(md)
    body = md_to_html(md, headings)
    report_date = date.today().strftime("%B %d, %Y")

    # Derive palette from brand color
    r, g, b = _hex_to_rgb(brand_hex)
    brand      = brand_hex
    brand_dk   = _darken(r, g, b, 0.15)
    brand_mid  = _lighten(r, g, b, 0.35)
    brand_lt   = _lighten(r, g, b, 0.90)
    brand_xlt  = _lighten(r, g, b, 0.96)
    brand_text = 'white' if _is_dark(r, g, b) else '#111111'

    # Build sidebar nav from actual headings (h1 = top-level, h2 = sections, h3 = sub)
    nav_lines = []
    current_section = None
    for level, raw, slug in headings:
        label = escape(raw)
        if level == 1:
            nav_lines.append(f'<a class="nav-link nav-h1" href="#{slug}">{label}</a>')
            current_section = None
        elif level == 2:
            nav_lines.append(f'<a class="nav-link nav-h2" href="#{slug}">{label}</a>')
            current_section = slug
        elif level == 3:
            nav_lines.append(f'<a class="nav-link nav-h3" href="#{slug}">{label}</a>')
    nav_html = '\n      '.join(nav_lines)

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{escape(company)} - SEO / AEO Analysis</title>
<style>
  @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

  :root {{
    /* Brand-derived palette */
    --brand:      {brand};
    --brand-dk:   {brand_dk};
    --brand-mid:  {brand_mid};
    --brand-lt:   {brand_lt};
    --brand-xlt:  {brand_xlt};
    --brand-text: {brand_text};

    /* Neutrals */
    --ink:        #111111;
    --ink-mid:    #3d3d3d;
    --ink-soft:   #6b6b6b;
    --bg:         #f7f7f7;
    --surface:    #ffffff;
    --border:     #e0e0e0;
    --border-soft:#eeeeee;

    /* Semantic colours (unchanged - used for step accent cycling) */
    --step-1: #2563eb;
    --step-2: #7c3aed;
    --step-3: #be123c;
    --step-4: #b45309;
    --step-5: #0e7490;
    --step-6: #15803d;
    --step-7: #9333ea;
    --step-8: #c2410c;
    --step-9: #0f766e;
    --step-10:#1d4ed8;
    --step-11:#7e22ce;
  }}

  * {{ box-sizing: border-box; margin: 0; padding: 0; }}

  body {{
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    background: var(--bg);
    color: var(--ink);
    font-size: 14px;
    line-height: 1.75;
  }}

  /* ── Layout ── */
  .page {{ display: flex; min-height: 100vh; }}

  .sidebar {{
    width: 248px;
    min-width: 248px;
    background: var(--brand-dk);
    color: var(--brand-text);
    padding: 32px 20px;
    position: sticky;
    top: 0;
    height: 100vh;
    overflow-y: auto;
    display: flex;
    flex-direction: column;
  }}
  .sidebar-logo {{
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 0.14em;
    text-transform: uppercase;
    opacity: 0.5;
    margin-bottom: 20px;
  }}
  .sidebar-company {{
    font-size: 20px;
    font-weight: 800;
    line-height: 1.2;
    margin-bottom: 4px;
    letter-spacing: -0.3px;
  }}
  .sidebar-date {{
    font-size: 11px;
    opacity: 0.45;
    margin-bottom: 28px;
  }}
  .sidebar-divider {{
    height: 1px;
    background: rgba(255,255,255,0.1);
    margin: 0 0 18px;
  }}
  .sidebar-nav {{ flex: 1; }}
  .nav-link {{
    display: block;
    padding: 5px 10px;
    border-radius: 5px;
    font-size: 11.5px;
    font-weight: 500;
    color: rgba(255,255,255,0.65);
    text-decoration: none;
    margin-bottom: 1px;
    transition: background 0.15s, color 0.15s;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }}
  .nav-link:hover {{
    background: rgba(255,255,255,0.1);
    color: rgba(255,255,255,0.95);
  }}
  .nav-h1 {{
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: rgba(255,255,255,0.85);
    margin-top: 12px;
    padding-left: 10px;
    padding-bottom: 2px;
  }}
  .nav-h2 {{
    font-size: 11.5px;
    font-weight: 500;
    padding-left: 10px;
  }}
  .nav-h3 {{
    font-size: 10.5px;
    font-weight: 400;
    padding-left: 22px;
    color: rgba(255,255,255,0.42);
  }}
  .nav-h3:hover {{ color: rgba(255,255,255,0.8); }}
  .sidebar-badge {{
    margin-top: auto;
    padding-top: 20px;
    font-size: 10px;
    opacity: 0.3;
    letter-spacing: 0.02em;
  }}

  .main {{
    flex: 1;
    min-width: 0;
    padding: 52px 56px 88px;
    max-width: 880px;
  }}

  /* ── Cover ── */
  .cover {{
    background: var(--brand);
    color: {brand_text};
    border-radius: 14px;
    padding: 52px 52px 44px;
    margin-bottom: 56px;
    position: relative;
    overflow: hidden;
  }}
  .cover::before {{
    content: '';
    position: absolute;
    right: -60px; bottom: -80px;
    width: 320px; height: 320px;
    border-radius: 50%;
    background: rgba(255,255,255,0.04);
  }}
  .cover::after {{
    content: '';
    position: absolute;
    right: 80px; top: -100px;
    width: 200px; height: 200px;
    border-radius: 50%;
    background: rgba(255,255,255,0.03);
  }}
  .cover-label {{
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 0.16em;
    text-transform: uppercase;
    opacity: 0.5;
    margin-bottom: 14px;
  }}
  .cover h1 {{
    font-size: 40px;
    font-weight: 800;
    margin: 0 0 8px;
    border: none;
    color: {brand_text};
    letter-spacing: -1px;
    line-height: 1.1;
    padding: 0;
  }}
  .cover-subtitle {{
    font-size: 14px;
    opacity: 0.58;
    margin-top: 8px;
    font-weight: 400;
  }}
  .cover-pills {{
    display: flex;
    gap: 8px;
    margin-top: 28px;
    flex-wrap: wrap;
  }}
  .pill {{
    background: rgba(255,255,255,0.1);
    border: 1px solid rgba(255,255,255,0.2);
    border-radius: 20px;
    padding: 4px 14px;
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.03em;
  }}

  /* ── Headings ── */
  h1 {{
    font-size: 22px;
    font-weight: 800;
    color: var(--brand);
    margin: 52px 0 16px;
    padding-bottom: 10px;
    border-bottom: 2px solid var(--border);
    letter-spacing: -0.3px;
  }}
  h2 {{
    font-size: 15px;
    font-weight: 700;
    color: var(--ink);
    margin: 32px 0 12px;
    padding: 10px 16px 10px 14px;
    background: #f0f0f0;
    border-left: 4px solid #888;
    border-radius: 0 6px 6px 0;
  }}

  /* Step headings - cycle through semantic accent colours (not brand) */
  h2:nth-of-type(1)  {{ border-left-color: var(--step-1);  background: #eff6ff; }}
  h2:nth-of-type(2)  {{ border-left-color: var(--step-2);  background: #f5f3ff; }}
  h2:nth-of-type(3)  {{ border-left-color: var(--step-3);  background: #fff1f3; }}
  h2:nth-of-type(4)  {{ border-left-color: var(--step-4);  background: #fef3e2; }}
  h2:nth-of-type(5)  {{ border-left-color: var(--step-5);  background: #ecfeff; }}
  h2:nth-of-type(6)  {{ border-left-color: var(--step-6);  background: #f0fdf4; }}
  h2:nth-of-type(7)  {{ border-left-color: var(--step-7);  background: #fdf4ff; }}
  h2:nth-of-type(8)  {{ border-left-color: var(--step-8);  background: #fff7ed; }}
  h2:nth-of-type(9)  {{ border-left-color: var(--step-9);  background: #f0fdfa; }}
  h2:nth-of-type(10) {{ border-left-color: var(--step-10); background: #eff6ff; }}
  h2:nth-of-type(11) {{ border-left-color: var(--step-11); background: #faf5ff; }}
  h2:nth-of-type(12) {{ border-left-color: var(--step-1);  background: #eff6ff; }}
  h2:nth-of-type(13) {{ border-left-color: var(--step-2);  background: #f5f3ff; }}

  h3 {{
    font-size: 11px;
    font-weight: 700;
    color: var(--ink-soft);
    margin: 22px 0 8px;
    text-transform: uppercase;
    letter-spacing: 0.08em;
  }}
  h4 {{ font-size: 14px; font-weight: 700; margin: 16px 0 6px; color: var(--ink-mid); }}

  /* ── Body copy ── */
  p {{ margin: 0 0 13px; color: var(--ink-mid); }}
  ul, ol {{ margin: 6px 0 14px 24px; }}
  li {{ margin-bottom: 6px; color: var(--ink-mid); }}
  strong {{ font-weight: 700; color: var(--ink); }}
  em {{ font-style: italic; }}

  a {{ color: var(--brand); text-decoration: none; font-weight: 500; }}
  a:hover {{ text-decoration: underline; opacity: 0.8; }}

  /* ── Code ── */
  code {{
    background: #f2f2f2;
    border: 1px solid var(--border);
    border-radius: 4px;
    padding: 1px 6px;
    font-size: 12px;
    font-family: "SF Mono", "Fira Code", "Consolas", monospace;
    color: #be123c;
  }}
  pre {{
    background: #111111;
    color: #d4d4d4;
    border-radius: 8px;
    padding: 18px 22px;
    overflow-x: auto;
    margin: 12px 0 20px;
    font-size: 12px;
    line-height: 1.65;
    border: 1px solid #2a2a2a;
  }}
  pre code {{
    background: none; padding: 0; border: none;
    color: inherit; font-size: inherit;
  }}

  /* ── Divider ── */
  hr {{
    border: none;
    border-top: 1px solid var(--border-soft);
    margin: 40px 0;
  }}

  /* ── Tables ── */
  table {{
    width: 100%;
    border-collapse: collapse;
    margin: 16px 0 24px;
    font-size: 13px;
    border-radius: 8px;
    overflow: hidden;
    box-shadow: 0 1px 4px rgba(0,0,0,0.06);
  }}
  thead tr {{ background: var(--brand); }}
  th {{
    color: {brand_text};
    font-weight: 600;
    text-align: left;
    padding: 10px 16px;
    font-size: 11px;
    letter-spacing: 0.05em;
    text-transform: uppercase;
  }}
  td {{
    border-bottom: 1px solid var(--border-soft);
    padding: 9px 16px;
    vertical-align: top;
    color: var(--ink-mid);
  }}
  tr:last-child td {{ border-bottom: none; }}
  tbody tr:nth-child(even) {{ background: #fafafa; }}
  tbody tr:hover {{ background: var(--brand-xlt); }}

  /* ── Blockquote ── */
  blockquote {{
    border-left: 4px solid var(--brand);
    background: var(--brand-xlt);
    padding: 12px 18px;
    margin: 16px 0;
    border-radius: 0 6px 6px 0;
    color: var(--ink-mid);
    font-style: normal;
  }}

  /* ── Scroll-to-top ── */
  .back-top {{
    position: fixed;
    bottom: 32px; right: 32px;
    background: var(--brand);
    color: {brand_text};
    border: none;
    border-radius: 50%;
    width: 40px; height: 40px;
    font-size: 18px;
    cursor: pointer;
    box-shadow: 0 4px 14px rgba(0,0,0,0.25);
    display: flex; align-items: center; justify-content: center;
    text-decoration: none;
    opacity: 0.85;
  }}
  .back-top:hover {{ opacity: 1; }}

  @media (max-width: 768px) {{
    .sidebar {{ display: none; }}
    .main {{ padding: 24px 20px 60px; }}
    .cover {{ padding: 36px 24px 28px; }}
    .cover h1 {{ font-size: 28px; }}
  }}
</style>
</head>
<body>
<div class="page">
  <nav class="sidebar">
    <div class="sidebar-logo">SEO / AEO Analysis</div>
    <div class="sidebar-company">{escape(company)}</div>
    <div class="sidebar-date">{report_date}</div>
    <div class="sidebar-divider"></div>
    <div class="sidebar-nav">
      {nav_html}
    </div>
    <div class="sidebar-badge">Powered by Agentiwise &amp; Raygency</div>
  </nav>

  <main class="main">
    <div class="cover">
      <div class="cover-label">SEO / AEO Analysis Report</div>
      <h1>{escape(company)}</h1>
      <div class="cover-subtitle">Full-funnel search and AI visibility audit</div>
      <div class="cover-pills">
        <span class="pill">{skills_count} Skills</span>
        <span class="pill">SEO + AEO</span>
        <span class="pill">{report_date}</span>
      </div>
    </div>

    {body}
  </main>
</div>
<a class="back-top" href="#" title="Back to top">&#8679;</a>
</body>
</html>"""

    Path(html_path).write_text(html, encoding='utf-8')
    size_kb = Path(html_path).stat().st_size / 1024
    print(f"Report written: {html_path}  ({size_kb:.1f} KB)")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: build_report.py <analysis.md> <output.html> [Company Name] [#brand-hex]", file=sys.stderr)
        sys.exit(1)
    md_path      = sys.argv[1]
    html_path    = sys.argv[2]
    company      = sys.argv[3] if len(sys.argv) > 3 else Path(md_path).stem.replace('_analysis', '')
    brand_hex    = sys.argv[4] if len(sys.argv) > 4 else '#1a1a1a'
    skills_count = int(sys.argv[5]) if len(sys.argv) > 5 else 12
    build_report(md_path, html_path, company, brand_hex, skills_count)
