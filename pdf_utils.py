"""
File handling / pre-processing — the "Python Processing" stage of the
architecture diagram.

Invoices arrive as either an image (PNG/JPG/...) or a PDF. The vision model
only needs images, so this module's one job is turning whatever file it is
given into a list of PNG page images. PyMuPDF treats both cases uniformly: a
PDF opens as a multi-page document, a plain image opens as a 1-page one.
"""

from pathlib import Path
from typing import List

import pymupdf


def file_to_images(file_path: str, dpi: int = 200) -> List[bytes]:
    """Render every page of `file_path` to PNG bytes.

    Args:
        file_path: path to a .pdf, .png, .jpg/.jpeg, or .webp invoice file.
        dpi: render resolution. 200 is a good balance of legibility vs. the
            token/cost the vision model is charged for larger images.

    Returns:
        A list of PNG-encoded page images, in page order (length 1 for a
        plain image file).
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"No such file: {file_path}")

    doc = pymupdf.open(path)
    try:
        zoom = dpi / 72  # PyMuPDF's base resolution is 72 dpi
        matrix = pymupdf.Matrix(zoom, zoom)
        return [page.get_pixmap(matrix=matrix).tobytes("png") for page in doc]
    finally:
        doc.close()
