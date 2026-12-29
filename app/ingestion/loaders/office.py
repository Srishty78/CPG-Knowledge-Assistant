import os

import logfire
from docx import Document
from pptx import Presentation


def parse_office(file_path: str) -> str:
    ext = os.path.splitext(file_path)[1].lower()
    text_parts: list[str] = []

    if ext == ".docx":
        document = Document(file_path)
        for para in document.paragraphs:
            if para.text.strip():
                text_parts.append(para.text.strip())
        for table in document.tables:
            for row in table.rows:
                cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                if cells:
                    text_parts.append(" | ".join(cells))
    elif ext == ".pptx":
        presentation = Presentation(file_path)
        for slide in presentation.slides:
            for shape in slide.shapes:
                if shape.has_text_frame:
                    for para in shape.text_frame.paragraphs:
                        if para.text.strip():
                            text_parts.append(para.text.strip())
                if shape.has_table:
                    for row in shape.table.rows:
                        cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                        if cells:
                            text_parts.append(" | ".join(cells))
    else:
        raise ValueError(f"Unsupported office file type: {ext}")

    full_text = "\n\n".join(text_parts)
    if not full_text.strip():
        logfire.warning(f"No text extracted from office file: {file_path}")
    else:
        logfire.info(f"Extracted {len(full_text)} characters from office file.")
    return full_text
