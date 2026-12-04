import os
import base64
import pymupdf as fitz  # PyMuPDF (pour les .pdf)
import docx  # python-docx (pour les .docx)
from odf.opendocument import load
from odf import text, teletype


def _extract_txt(filepath: str) -> tuple[str, int]:
    """Lit les fichiers texte brut (.txt, .md, .csv, .rtf, etc.)."""
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            return f.read(), 0
    except UnicodeDecodeError:
        with open(filepath, "r", encoding="latin-1") as f:
            return f.read(), 0


def _extract_pdf(filepath: str) -> tuple[str, int]:
    """Extrait le texte page par page et compte les images intégrées d'un PDF."""
    pages_text = []
    image_count = 0

    with fitz.open(filepath) as pdf_doc:
        for page_num, page in enumerate(pdf_doc, start=1):
            text_content = page.get_text("text").strip()
            images = page.get_images(full=True)
            image_count += len(images)

            if text_content:
                pages_text.append(f"--- Page {page_num} ---\n{text_content}")

    return "\n\n".join(pages_text), image_count


def extract_pdf_pages_as_base64(filepath: str, max_pages: int = 4) -> list[str]:
    """
    Convertit les premières pages d'un PDF en images PNG encodées en Base64
    pour les envoyer au modèle Vision Groq.
    """
    base64_images = []
    with fitz.open(filepath) as pdf_doc:
        for page_num in range(min(len(pdf_doc), max_pages)):
            page = pdf_doc[page_num]
            # Zoom x1.5 : bon équilibre entre lisibilité du texte et poids de l'image
            pix = page.get_pixmap(matrix=fitz.Matrix(1.5, 1.5))
            img_bytes = pix.tobytes("png")
            b64_str = base64.b64encode(img_bytes).decode("utf-8")
            base64_images.append(b64_str)
    return base64_images


def _extract_docx(filepath: str) -> tuple[str, int]:
    """Extrait les paragraphes, tableaux et le nombre d'images d'un fichier Word (.docx)."""
    doc = docx.Document(filepath)
    content_parts = []

    for para in doc.paragraphs:
        if para.text.strip():
            content_parts.append(para.text.strip())

    for table in doc.tables:
        table_rows = []
        for row in table.rows:
            row_cells = [cell.text.strip().replace("\n", " ") for cell in row.cells]
            table_rows.append(" | ".join(row_cells))
        if table_rows:
            content_parts.append("\n[Tableau]\n" + "\n".join(table_rows))

    image_count = len(doc.inline_shapes)
    return "\n\n".join(content_parts), image_count


def _extract_odt(filepath: str) -> tuple[str, int]:
    """Extrait les titres et paragraphes d'un document LibreOffice Writer (.odt)."""
    doc = load(filepath)
    content_parts = []

    for element in doc.getElementsByType(text.H) + doc.getElementsByType(text.P):
        extracted = teletype.extractText(element).strip()
        if extracted:
            content_parts.append(extracted)

    image_count = sum(1 for key in doc.Pictures.keys()) if hasattr(doc, "Pictures") else 0
    return "\n\n".join(content_parts), image_count


def extract_document_content(filepath: str, max_chars: int = 40000) -> dict:
    """
    Point d'entrée principal pour analyser un document.
    Détecte également si un PDF est composé uniquement d'images (PDF scanné).
    """
    if not os.path.exists(filepath):
        return {"success": False, "error": "Fichier introuvable sur le serveur."}

    filename = os.path.basename(filepath)
    ext = os.path.splitext(filename)[1].lower()

    try:
        if ext in {".txt", ".md", ".csv", ".log", ".json", ".py", ".html", ".css", ".js"}:
            extracted_text, img_count = _extract_txt(filepath)
        elif ext == ".pdf":
            extracted_text, img_count = _extract_pdf(filepath)
        elif ext == ".docx":
            extracted_text, img_count = _extract_docx(filepath)
        elif ext == ".odt":
            extracted_text, img_count = _extract_odt(filepath)
        else:
            return {
                "success": False,
                "error": f"Format '{ext}' non pris en charge. Formats acceptés : .txt, .pdf, .docx, .odt, .md, .csv."
            }

        extracted_text = extracted_text.strip()

        if not extracted_text and img_count == 0:
            return {
                "success": False,
                "error": "Le document semble vide."
            }

        # Si le PDF contient des images mais presque pas de texte vectoriel (ex: PDF scanné / capture)
        page_images_b64 = []
        if ext == ".pdf" and len(extracted_text) < 50 and img_count > 0:
            page_images_b64 = extract_pdf_pages_as_base64(filepath, max_pages=4)

        truncated = False
        if len(extracted_text) > max_chars:
            extracted_text = extracted_text[:max_chars] + "\n\n[... Contenu tronqué pour respecter la limite de taille ...]"
            truncated = True

        return {
            "success": True,
            "filename": filename,
            "extension": ext,
            "text": extracted_text,
            "image_count": img_count,
            "page_images_b64": page_images_b64,
            "truncated": truncated,
            "error": None
        }

    except Exception as e:
        return {
            "success": False,
            "error": f"Erreur lors de la lecture du fichier ({filename}) : {str(e)}"
        }