from io import BytesIO
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from pypdf import PdfReader

from asisten_hr.document_intelligence import compare_pdf_pages, document_intelligence_endpoint

THR_PDF = Path(__file__).resolve().parents[1] / "data/raw/Permenaker No. 6 Tahun 2016 - THR.pdf"


def test_analyzes_only_selected_pages_and_keeps_original_citations():
    client = Mock()

    def analyze(model_id, body):
        assert model_id == "prebuilt-layout"
        uploaded = PdfReader(BytesIO(body.read()))
        source = PdfReader(THR_PDF)
        assert [page.extract_text() for page in uploaded.pages] == [
            source.pages[4].extract_text(), source.pages[1].extract_text(),
        ]
        return Mock(result=Mock(return_value=SimpleNamespace(pages=[
            SimpleNamespace(page_number=2, lines=[SimpleNamespace(content="Teks halaman kedua")]),
            SimpleNamespace(page_number=1, lines=[SimpleNamespace(content="Teks halaman kelima")]),
        ])))

    client.begin_analyze_document.side_effect = analyze
    comparisons = compare_pdf_pages(THR_PDF, [5, 2], client)
    for (local, azure), number in zip(comparisons, (5, 2)):
        assert local.metadata == azure.metadata
        assert azure.metadata["source_url"].endswith(f"halaman {number}")
    assert comparisons[0][1].page_content == "Teks halaman kelima"


@pytest.mark.parametrize("pages", [[], [1, 1], [0], [1, 2, 3], [999]])
def test_invalid_pages_do_not_call_azure(pages):
    client = Mock()
    with pytest.raises(ValueError, match="halaman"):
        compare_pdf_pages(THR_PDF, pages, client)
    client.begin_analyze_document.assert_not_called()


def test_incomplete_azure_result_is_rejected():
    client = Mock()
    client.begin_analyze_document.return_value.result.return_value = SimpleNamespace(pages=[])
    with pytest.raises(ValueError, match="semua halaman"):
        compare_pdf_pages(THR_PDF, [5], client)


def test_only_azure_custom_endpoint_is_accepted():
    assert document_intelligence_endpoint("https://demo.cognitiveservices.azure.com/") == (
        "https://demo.cognitiveservices.azure.com"
    )
    with pytest.raises(ValueError, match="AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT"):
        document_intelligence_endpoint("https://demo.cognitiveservices.azure.com.example.org")
