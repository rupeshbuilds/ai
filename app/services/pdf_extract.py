from pypdf import PdfReader

def extract_pages(pdf_path: str) -> tuple[list[dict], int]:
    reader = PdfReader(pdf_path)
    pages = []
    for i, page in enumerate(reader.pages):
        text = page.extract_text() or ""
        pages.append({"page": i + 1, "text": text})
    return pages, len(reader.pages)

