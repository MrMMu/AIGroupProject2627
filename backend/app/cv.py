"""Turn an uploaded CV file into plain text.

Supported: .txt, .md, .pdf and .docx. The text is kept with the conversation
and passed to the model as background. Nothing is written to disk.

This only extracts the words. Working out what they MEAN (skills, experience,
gaps) is the CV reader you build in week 2.
"""
import io
import zipfile

from . import config


class CvError(Exception):
    """Raised when a CV cannot be read. The message is safe to show on the page."""


def _decode(data: bytes) -> str:
    """Text files are not all saved the same way. Try the common ones in turn."""
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):  # saved as UTF-16, as Windows Notepad can
        return data.decode("utf-16", errors="replace")
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("cp1252", errors="replace")  # older Windows files


def extract_text(filename: str, data: bytes) -> str:
    if len(data) > config.MAX_CV_BYTES:
        raise CvError("That file is too large. The limit is 2 MB.")
    name = (filename or "").lower()

    if name.endswith((".txt", ".md")):
        text = _decode(data)
    elif name.endswith(".pdf"):
        try:
            from pypdf import PdfReader

            reader = PdfReader(io.BytesIO(data))
            text = "\n".join((page.extract_text() or "") for page in reader.pages)
        except Exception as error:
            raise CvError(f"That PDF could not be read: {error}") from error
    elif name.endswith(".docx"):
        try:
            # A Word file is a zip. A small one can unpack to something enormous.
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                unpacked = sum(item.file_size for item in archive.infolist())
            if unpacked > config.MAX_CV_UNPACKED_BYTES:
                raise CvError("That Word file is too large once it is unpacked.")
            from docx import Document

            document = Document(io.BytesIO(data))
            parts = [p.text for p in document.paragraphs]
            for table in document.tables:
                for row in table.rows:
                    parts.append(" | ".join(cell.text for cell in row.cells))
            text = "\n".join(parts)
        except CvError:
            raise
        except Exception as error:
            raise CvError(f"That Word file could not be read: {error}") from error
    else:
        raise CvError("Please upload a .txt, .md, .pdf or .docx file.")

    text = text.replace("\x00", "").strip()
    if not text:
        raise CvError(
            "No text could be found in that file. If it is a scanned image, "
            "save it as text or Word first."
        )
    return text[: config.MAX_CV_CHARS]
