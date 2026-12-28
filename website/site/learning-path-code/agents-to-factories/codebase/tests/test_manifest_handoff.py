"""Verify manifest.json, all 16:9 SVGs, all 17 phase-<n>/<lab-slug> labs, and zero em/en dashes."""
import json
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST_PATH = ROOT / "manifest.json"

def check_no_dashes(path: Path):
    text = path.read_text(encoding="utf-8")
    assert "\u2014" not in text, f"Em dash found in {path}"
    assert "\u2013" not in text, f"En dash found in {path}"

def main():
    assert MANIFEST_PATH.exists(), "manifest.json missing"
    check_no_dashes(MANIFEST_PATH)
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))

    for key in ("id", "title", "lead", "theme", "phases"):
        assert key in manifest, f"Missing top-level key {key}"
    assert manifest["theme"] in ("signal", "loam", "harbor")

    checked_svgs = set()
    def check_svg(rel_path: str):
        if rel_path in checked_svgs:
            return
        svg_path = ROOT / rel_path
        assert svg_path.exists(), f"SVG missing: {rel_path}"
        check_no_dashes(svg_path)
        tree = ET.fromstring(svg_path.read_text(encoding="utf-8"))
        assert tree.attrib.get("viewBox") == "0 0 1280 720", f"Bad viewBox in {rel_path}"
        checked_svgs.add(rel_path)

    if "overview_diagram" in manifest:
        check_svg(manifest["overview_diagram"])

    lab_count = 0
    for phase in manifest["phases"]:
        check_svg(phase["diagram"])
        for lab in phase["labs"]:
            lab_count += 1
            check_svg(lab["diagram"])
            code_path = ROOT / lab["code_path"]
            assert code_path.exists(), f"Code file missing: {lab['code_path']}"
            check_no_dashes(code_path)
            readme = code_path.parent / "README.md"
            assert readme.exists(), f"README missing: {readme}"
            check_no_dashes(readme)

            cmd = [sys.executable] + lab["run_cmd"].split()[1:]
            proc = subprocess.run(
                cmd,
                cwd=str(ROOT),
                capture_output=True,
                text=True,
                timeout=30,
            )
            assert proc.returncode == 0, f"Lab {lab['id']} failed: {proc.stderr}"
            assert lab["expected_output"] in proc.stdout, (
                f"Lab {lab['id']} output mismatch: expected {lab['expected_output']!r} in {proc.stdout!r}"
            )

    assert lab_count == 17, f"Expected 17 labs in manifest, got {lab_count}"
    print(f"Handoff OK: {len(checked_svgs)} SVGs (1280x720), {lab_count} labs executed & verified, 0 em/en dashes.")

if __name__ == "__main__":
    main()
