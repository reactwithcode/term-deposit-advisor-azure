"""Compare local extraction with the Document Intelligence F0 layout model."""
import argparse
import json
import os
import re
from io import BytesIO
from pathlib import Path

from .ingestion import pdf_page_document

MAX_PDF_BYTES = 4_000_000


def document_intelligence_endpoint(value):
    endpoint = value.strip().rstrip("/").lower()
    if not re.fullmatch(r"https://[a-z0-9-]+\.cognitiveservices\.azure\.com", endpoint):
        raise ValueError("Isi AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT dengan URL HTTPS resource Azure F0.")
    return endpoint


def compare_pdf_pages(path, page_numbers, client):
    """Return paired local and Azure Documents for one or two original pages."""
    from pypdf import PdfReader, PdfWriter

    if (not 1 <= len(page_numbers) <= 2 or len(set(page_numbers)) != len(page_numbers)
            or any(type(number) is not int or number < 1 for number in page_numbers)):
        raise ValueError("Pilih satu atau dua nomor halaman PDF yang berbeda, mulai dari 1.")
    if path.suffix.lower() != ".pdf" or not path.is_file():
        raise ValueError("Pilih file PDF yang tersedia.")

    # Azure sees a new PDF containing only the requested pages. Keep the original
    # page numbers for citations because Azure numbers the new PDF from 1.
    with path.open("rb") as source, BytesIO() as selected:
        reader = PdfReader(source)
        if max(page_numbers) > len(reader.pages):
            raise ValueError(f"Nomor halaman melebihi jumlah halaman PDF ({len(reader.pages)}).")
        writer = PdfWriter()
        local = []
        for number in page_numbers:
            page = reader.pages[number - 1]
            local.append(pdf_page_document(path, number, page.extract_text().strip()))
            writer.add_page(page, excluded_keys=("/Annots", "/AA", "/B"))
        writer.write(selected)
        if selected.tell() > MAX_PDF_BYTES:
            raise ValueError("PDF hasil pemilihan melebihi batas 4 MB untuk latihan F0.")
        selected.seek(0)
        result = client.begin_analyze_document(
            "prebuilt-layout", selected,
        ).result(timeout=120)

    pages = {page.page_number: page for page in result.pages or []}
    if set(pages) != set(range(1, len(page_numbers) + 1)):
        raise ValueError("Azure tidak mengembalikan semua halaman yang dikirim.")
    azure = []
    for position, number in enumerate(page_numbers, 1):
        text = "\n".join(line.content for line in pages[position].lines or []).strip()
        azure.append(pdf_page_document(path, number, text))
    return list(zip(local, azure))


def main():
    from azure.core.exceptions import AzureError
    from azure.identity import AzureCliCredential
    from dotenv import load_dotenv

    parser = argparse.ArgumentParser(description="Bandingkan pypdf dan Azure Document Intelligence F0.")
    parser.add_argument("pdf", type=Path, help="PDF publik atau PDF yang disetujui untuk diproses di Azure.")
    parser.add_argument("--pages", type=int, nargs="+", required=True, help="Satu atau dua nomor halaman (mulai dari 1).")
    args = parser.parse_args()
    load_dotenv(Path(__file__).resolve().parents[2] / ".env")
    try:
        from pypdf.errors import PdfReadError

        endpoint = document_intelligence_endpoint(os.getenv("AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT", ""))
        from azure.ai.formrecognizer import DocumentAnalysisClient

        # shortcut: This exercise uses v3.1 for az login; revisit v4 when delegated analyze works.
        with AzureCliCredential() as credential, DocumentAnalysisClient(
            endpoint, credential, api_version="2023-07-31",
            retry_total=0, connection_timeout=10, read_timeout=30,
        ) as client:
            comparison = compare_pdf_pages(args.pdf, args.pages, client)
    except ImportError:
        parser.exit(1, 'Pasang dependensi OCR dengan python -m pip install -e ".[pdf,ocr]".\n')
    except (ValueError, PdfReadError, OSError) as error:
        parser.exit(1, f"{error}\n")
    except AzureError as error:
        status = getattr(error, "status_code", None)
        detail = f", HTTP {status}" if status else ""
        parser.exit(1, f"Analisis Azure gagal ({type(error).__name__}{detail}). "
                       "Periksa az login, peran Cognitive Services User, endpoint F0, dan kuota.\n")

    for local, azure in comparison:
        print(local.metadata["source_url"])
        for name, document in (("pypdf", local), ("Azure Layout", azure)):
            text = document.page_content
            preview = json.dumps(" ".join(text.split())[:160], ensure_ascii=False) if text else "(tidak ada teks)"
            print(f"  {name}: {len(text)} karakter. {preview}")


if __name__ == "__main__":
    main()
