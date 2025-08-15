from pathlib import Path
from typing import Optional
import pytesseract
from pdfminer.high_level import extract_text
from PIL import Image
import tempfile
import subprocess

def extract_pdf_text(pdf_path: str, ocr: bool = True, languages: str = "ben+eng") -> str:
    """
    Try PDF text extraction; fallback to OCR for scanned PDFs.
    """
    try:
        txt = extract_text(pdf_path)
        if txt and len(txt.strip()) > 50:
            return txt
    except Exception:
        pass

    if not ocr:
        return ""
    # Convert pages to images via pdftoppm (poppler)
    out_text = []
    with tempfile.TemporaryDirectory() as td:
        try:
            subprocess.run(["pdftoppm", "-r", "300", pdf_path, f"{td}/pg", "-png"], check=True)
            for imgp in sorted(Path(td).glob("pg-*.png")):
                img = Image.open(imgp)
                out_text.append(pytesseract.image_to_string(img, lang=languages))
        except Exception:
            return ""
    return "\n".join(out_text)
