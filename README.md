# figma-vs-production

[![figdiff](https://github.com/mikaelopes/figma-vs-production/actions/workflows/figdiff.yml/badge.svg)](https://github.com/mikaelopes/figma-vs-production/actions/workflows/figdiff.yml)

**figdiff** compares Figma frames with the pages that are actually live and points out where the implementation drifted from the design.

Design QA is usually a person squinting at two browser tabs. That catches the big stuff, but not a CTA that's one shade off, a heading 4 px smaller or a badge that never shipped. figdiff makes that check repeatable and puts it in CI.

![Example: four planted bugs found on the demo page](docs/example-diff.png)

*The demo page has four planted bugs (wrong CTA shade, smaller heading, wider card gap, missing "NEW" badge), and all four are flagged.*

## How it works

1. **Get the design.** Export the frame through the Figma REST API (`FIGMA_TOKEN`), or point to a PNG you already exported.
2. **Capture the live page.** Playwright loads the page at the frame's width, freezes animations and transitions, waits for fonts, and hides dynamic selectors you list (chat widgets, dates, carousels).
3. **Compare with tolerance.** A per-channel color threshold absorbs anti-aliasing and font-rendering noise, so real differences don't get buried in false alarms.
4. **Group the noise into findings.** Changed pixels are clustered into regions, and touching or nested boxes are merged, so a changed heading shows up as one finding instead of a hundred pixels.
5. **Report.** You get an HTML report with design, live page and highlighted differences side by side, a `results.json` for tooling, and a non-zero exit code when a page goes over its mismatch budget.

## Quick start

```bash
pip install -e .
python -m playwright install chromium

figdiff demo/figdiff.yaml --out figdiff-output   # open figdiff-output/report.html
```

## Config

```yaml
defaults:
  tolerance: 24              # color difference treated as equal
  max_mismatch_percent: 0.5  # page fails above this
  hide: ['.cookie-banner']   # dynamic content to blank out

pages:
  - name: home
    url: https://example.com
    figma: { file_key: AbCdEf123, node_id: "12:345" }   # needs FIGMA_TOKEN
  - name: pricing
    url: https://example.com/pricing
    design: designs/pricing.png                         # pre-exported PNG
```

## Tests

`pytest` covers the comparison engine (identical images, tolerated noise, wrong color, missing element, height drift, 2× exports) plus an end-to-end run against the demo page.

## Known limits

- It's pixel-based, so a design that uses placeholder copy will differ from real content. Compare frames that use production copy, or hide those areas.
- Fonts that are missing on the CI machine cause false positives. Install the brand fonts in CI.
- Next up: a DOM-aware mode that compares computed styles (color, font size, spacing) against Figma's node properties, so findings come with exact values instead of only boxes.
