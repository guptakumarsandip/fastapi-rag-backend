from pathlib import Path
import fitz

def extract_text(filename: str, content: bytes) -> str:
    suffix = Path(filename).suffix.lower()
    if suffix == ".txt":
        text = content.decode("utf-8-sig", errors="replace")
    elif suffix == ".pdf":
        with fitz.open(stream=content, filetype="pdf") as pdf:
            text = "\n".join(page.get_text("text") for page in pdf)
    else:
        raise ValueError("Only PDF and TXT files are supported.")
    text = text.strip()
    if not text:
        raise ValueError("No extractable text found. Scanned PDFs require OCR and are not supported in this version.")
    return text
