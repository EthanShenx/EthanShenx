"""Optional build step for changed headlines. Needs local Impact and HarfBuzz's hb-view."""
from pathlib import Path
import json
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

FONT = sys.argv[1] if len(sys.argv) > 1 else "/System/Library/Fonts/Supplemental/Impact.ttf"
TITLES = ["Yuchen Shen", "Contributions", "Languages by Repository", "Languages by Commit",
          "GitHub Stats", "Commits by Hour", "Selected Projects", "DensiCell", "scDECODE", "BenchPlot",
          "Commit Streaks", "Commits per Day", "Most Used Languages", "Recently Used Languages",
          "Commit Activity"]


def outline(label):
    svg = subprocess.check_output(["hb-view", FONT, label, "--font-size=100", "--margin=0", "-O", "svg"])
    root = ET.fromstring(svg)
    shapes = {g.get("id"): next((p.get("d") for p in g), "") for g in root.findall(".//{*}g[@id]")}
    paths = []
    for i, use in enumerate(root.findall(".//{*}use")):
        offset = float(use.get("x")) + i*1.1
        d = shapes[use.get("{http://www.w3.org/1999/xlink}href")[1:]]
        # Cairo emits absolute coordinates in pairs. Bring them onto the same baseline.
        if not re.fullmatch(r"[MLCQZ0-9. -]*", d):
            raise ValueError("Expected absolute outline coordinates")
        axis = 0
        for token in d.split():
            if token.isalpha():
                paths.append(token)
            else:
                value = float(token) + (offset if axis == 0 else 0)
                paths.append(f"{value:.2f}".rstrip("0").rstrip("."))
                axis = 1 - axis
    return " ".join(paths)


if __name__ == "__main__":
    titles = {title: outline(title) for title in TITLES}
    Path(__file__).with_name("impact-titles.json").write_text(json.dumps(titles, indent=2) + "\n")
