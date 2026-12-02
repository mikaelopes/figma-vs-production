"""Single-file HTML report: design, live page and highlighted differences side by side."""
from __future__ import annotations

import base64
import html
from pathlib import Path


def _img(path: Path) -> str:
    return "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode()


def write_report(rows: list[dict], out: Path) -> Path:
    cards = []
    for r in rows:
        status = "pass" if r["passed"] else "fail"
        regions = "".join(
            f"<li>#{i}: x={g['x']} y={g['y']} · {g['width']}×{g['height']} px</li>"
            for i, g in enumerate(r["result"]["regions"][:10], start=1)
        ) or "<li>No differences above tolerance</li>"
        height = r["result"]["height_delta"]
        height_note = f"<p class=warn>Page is {abs(height)} px {'taller' if height > 0 else 'shorter'} than the design.</p>" if abs(height) > 4 else ""
        cards.append(f"""
<section class="{status}">
  <h2>{html.escape(r['name'])} <span>{status.upper()} · {r['result']['mismatch_percent']}% mismatch (limit {r['threshold']}%)</span></h2>
  <p class=url>{html.escape(r['url'])}</p>{height_note}
  <div class=grid>
    <figure><figcaption>Design (Figma)</figcaption><img src="{_img(r['design'])}"></figure>
    <figure><figcaption>Live page</figcaption><img src="{_img(r['actual'])}"></figure>
    <figure><figcaption>Differences</figcaption><img src="{_img(r['overlay'])}"></figure>
  </div>
  <details open><summary>{len(r['result']['regions'])} region(s)</summary><ul>{regions}</ul></details>
</section>""")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(f"""<!doctype html><meta charset=utf-8><title>figdiff report</title>
<style>
body{{font:14px/1.4 system-ui,sans-serif;margin:24px;color:#1f2937;background:#f8fafc}}
section{{background:#fff;border-radius:10px;padding:16px 20px;margin-bottom:24px;border-left:6px solid #16a34a}}
section.fail{{border-left-color:#dc2626}} h2{{margin:0 0 4px;font-size:18px}} h2 span{{font-weight:500;font-size:13px;color:#6b7280;margin-left:8px}}
.url{{color:#6b7280;margin:0 0 12px}} .warn{{color:#b45309}}
.grid{{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}} figure{{margin:0}} figcaption{{font-weight:600;margin-bottom:4px}}
img{{width:100%;border:1px solid #e5e7eb;border-radius:6px}}
</style>
<h1>Figma vs production</h1>
{''.join(cards)}""", encoding="utf-8")
    return out
