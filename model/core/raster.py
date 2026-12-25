"""Turns SVG drawings into images with rsvg-convert."""

import subprocess
from pathlib import Path


def raster(svg: str, path: Path, width: int) -> str:
    """Write the drawing next to its image and return the path of the image."""
    source = path.with_suffix(".svg")
    source.write_text(svg)
    subprocess.run(["rsvg-convert", "-w", str(width), str(source), "-o", str(path)], check=True)
    return str(path)
