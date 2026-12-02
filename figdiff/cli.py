"""figdiff CLI: python -m figdiff.cli figdiff.yaml"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import yaml
from PIL import Image

from figdiff.capture import screenshot
from figdiff.compare import compare, render_overlay
from figdiff.report import write_report


def resolve_design(page: dict, base: Path, work: Path) -> Path:
    if "design" in page:  # a PNG already exported from Figma
        return (base / page["design"]).resolve()
    from figdiff.figma import export_frame

    return export_frame(page["figma"]["file_key"], page["figma"]["node_id"], work / f"{page['name']}-design.png")


def resolve_url(url: str, base: Path) -> str:
    if url.startswith(("http://", "https://", "file://")):
        return url
    return (base / url).resolve().as_uri()


def run(config_path: Path, out_dir: Path) -> int:
    cfg = yaml.safe_load(config_path.read_text())
    base = config_path.parent
    defaults = cfg.get("defaults", {})
    rows, failed = [], 0
    for page in cfg["pages"]:
        opts = {**defaults, **page}
        design = resolve_design(page, base, out_dir)
        width = Image.open(design).width
        actual = screenshot(resolve_url(page["url"], base), out_dir / f"{page['name']}-actual.png", width, hide=opts.get("hide"))
        result = compare(design, actual, tolerance=opts.get("tolerance", 24), min_region_px=opts.get("min_region_px", 40))
        overlay = render_overlay(actual, result, out_dir / f"{page['name']}-diff.png")
        threshold = opts.get("max_mismatch_percent", 0.5)
        passed = result.mismatch_ratio * 100 <= threshold
        failed += not passed
        rows.append({"name": page["name"], "url": page["url"], "design": design, "actual": actual,
                     "overlay": overlay, "result": result.to_dict(), "threshold": threshold, "passed": passed})
        print(f"{'PASS' if passed else 'FAIL'}  {page['name']:<20} {result.mismatch_ratio * 100:6.2f}%  {len(result.regions)} region(s)")
    report = write_report(rows, out_dir / "report.html")
    (out_dir / "results.json").write_text(json.dumps(
        [{k: (str(v) if isinstance(v, Path) else v) for k, v in r.items()} for r in rows], indent=2))
    print(f"\nReport: {report}")
    return 1 if failed else 0


def main() -> None:
    ap = argparse.ArgumentParser(description="Compare Figma frames with live pages.")
    ap.add_argument("config", type=Path)
    ap.add_argument("--out", type=Path, default=Path("figdiff-output"))
    args = ap.parse_args()
    sys.exit(run(args.config, args.out))


if __name__ == "__main__":
    main()
