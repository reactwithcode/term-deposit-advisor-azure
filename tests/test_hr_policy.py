import json
from unittest.mock import Mock

import httpx
import pytest
from langchain_core.documents import Document
from openai import RateLimitError

from frontend.app import build_app, render_result
from frontend.hr_policy import answer_policy, format_hr_error, main
from asisten_hr.generation import GenerationBudgetExceeded, azure_base_url, build_chain, make_generator
from asisten_hr.schemas import validate_answer
from asisten_hr.vector_store import search_endpoint


@pytest.mark.parametrize("question", [
    "Umur berapa yang paling banyak resign?",
    "Pada usia berapa karyawan paling sering resign?",
])
def test_attrition_age_paraphrases_stay_local(question, tmp_path):
    dataset = tmp_path / "attrition.csv"
    dataset.write_text("Age,Attrition\n29,Yes\n31,Yes\n29,Yes\n31,Yes\n40,No\n", encoding="utf-8")
    rag = Mock()
    result = answer_policy(question, rag, dataset)
    assert result["mode"] == "local_statistics"
    assert "29 dan 31 tahun" in result["answer"]
    assert "masing-masing 2 kasus" in result["answer"]
    rag.assert_not_called()


@pytest.mark.parametrize("question", [
    "Berapa jumlah karyawan yang resign karena gaji rendah?",
    "Berapa persentase karyawan yang resign karena gaji rendah?",
])
def test_attrition_count_or_rate_by_reason_returns_a_renderable_abstention(question, tmp_path):
    rag = Mock()
    result = answer_policy(question, rag, tmp_path / "unused.csv")
    assert result["mode"] == "local_statistics"
    assert result["status"] == "insufficient_evidence"
    assert "CSV tidak mencatat alasan karyawan keluar" in render_result(result)
    rag.assert_not_called()


def test_attrition_reason_comparison_and_policy_question_keep_their_routes(tmp_path):
    dataset = tmp_path / "attrition.csv"
    dataset.write_text("Age,MonthlyIncome,Attrition\n29,2000,Yes\n31,3000,No\n", encoding="utf-8")
    rag = Mock()
    result = answer_policy("Kenapa resign, apakah karena umur sudah tua atau gaji sedikit?", rag, dataset)
    assert result["status"] == "answered"
    assert "1/1 kasus" in result["answer"] and "0/1 kasus" in result["answer"]
    rag.assert_not_called()
    question = "Apa syarat mengundurkan diri?"
    assert answer_policy(question, rag, dataset) is rag.return_value
    rag.assert_called_once_with(question)


@pytest.mark.parametrize("question", [
    "Pasal berapa tentang pensiun?",
    "Berapa hari pemberitahuan sebelum mengundurkan diri?",
    "Berapa jumlah hari pemberitahuan sebelum mengundurkan diri?",
])
def test_regulatory_question_uses_rag(question, tmp_path):
    rag = Mock()
    assert answer_policy(question, rag, tmp_path / "unused.csv") is rag.return_value
    rag.assert_called_once_with(question)


@pytest.mark.parametrize("url", [
    "http://demo.search.windows.net",
    "https://demo.search.windows.net.example.org",
    "https://user@demo.search.windows.net",
    "https://demo.search.windows.net/indexes",
])
def test_search_endpoint_rejects_wrong_destination(url):
    with pytest.raises(ValueError, match="AZURE_SEARCH_ENDPOINT"):
        search_endpoint(url)


@pytest.mark.parametrize("name, value, expected", [
    ("AZURE_SEARCH_ENDPOINT", " ", "AZURE_SEARCH_ENDPOINT"),
    ("AZURE_OPENAI_EMBEDDING_DEPLOYMENT", " ", "AZURE_OPENAI_EMBEDDING_DEPLOYMENT"),
    ("AZURE_OPENAI_ENDPOINT", "", "AZURE_OPENAI_ENDPOINT"),
    ("AZURE_OPENAI_DEPLOYMENT", "", "AZURE_OPENAI_DEPLOYMENT"),
    ("RUN_LIVE", "false", "RUN_LIVE (setel ke true)"),
])
def test_startup_names_only_incorrect_setting(monkeypatch, name, value, expected):
    monkeypatch.setattr("dotenv.load_dotenv", Mock())
    settings = {
        "HR_HANDBOOK_PDF": "demo.pdf",
        "HR_ADDITIONAL_PDFS": "",
        "AZURE_SEARCH_ENDPOINT": "https://demo.search.windows.net",
        "AZURE_OPENAI_EMBEDDING_DEPLOYMENT": "text-embedding-3-small",
        "AZURE_OPENAI_ENDPOINT": "https://demo.openai.azure.com",
        "AZURE_OPENAI_API_KEY": "",
        "AZURE_OPENAI_DEPLOYMENT": "demo-deployment",
        "RUN_LIVE": "true",
    }
    for setting, configured in {**settings, name: value}.items():
        monkeypatch.setenv(setting, configured)

    with pytest.raises(SystemExit) as error:
        main()
    assert str(error.value) == f"Periksa pengaturan .env berikut: {expected}."


def test_hr_rate_limit_and_demo_budget_have_different_messages():
    response = httpx.Response(429, request=httpx.Request("POST", "https://demo.openai.azure.com/openai/v1/chat/completions"))
    rate = RateLimitError("detail provider", response=response, body=None)
    assert "Tunggu sebentar" in format_hr_error(rate)
    assert "Jalankan ulang Gradio" in format_hr_error(GenerationBudgetExceeded())


@pytest.mark.parametrize("endpoint", [
    "http://demo.openai.azure.com",
    "https://demo.openai.azure.com.example.org",
    "https://demo.services.ai.azure.com/api/projects/project",
    "https://demo.openai.azure.com/openai/v1/?api-version=2025-01-01",
])
def test_azure_endpoint_rejects_wrong_destination(endpoint):
    with pytest.raises(ValueError, match="AZURE_OPENAI_ENDPOINT"):
        azure_base_url(endpoint)


@pytest.mark.parametrize("endpoint, host", [
    ("https://demo.openai.azure.com", "demo.openai.azure.com"),
    ("https://demo.services.ai.azure.com/openai/v1/", "demo.services.ai.azure.com"),
])
@pytest.mark.parametrize("api_key", ["", "azure-test-key"])
def test_foundry_chat_sends_schema_and_returns_validated_citation(monkeypatch, endpoint, host, api_key):
    from azure.core.credentials import AccessToken
    from langchain_openai import ChatOpenAI

    credential = Mock(spec=["get_token"])
    credential.get_token.return_value = AccessToken("entra-test-token", 4102444800)
    create_credential = Mock(return_value=credential)
    monkeypatch.setattr("azure.identity.AzureCliCredential", create_credential)

    def respond(request):
        assert str(request.url) == f"https://{host}/openai/v1/chat/completions"
        assert request.headers["Authorization"] == f"Bearer {api_key or 'entra-test-token'}"
        payload = json.loads(request.content)
        assert payload["model"] == "hr-deployment"
        assert payload["response_format"]["type"] == "json_schema"
        assert payload["response_format"]["json_schema"]["strict"] is True
        assert "provider" not in payload
        assert "hr/1" in payload["messages"][-1]["content"]
        return httpx.Response(200, json={
            "id": "test-completion", "object": "chat.completion", "created": 0, "model": "hr-deployment",
            "choices": [{"index": 0, "finish_reason": "stop", "message": {
                "role": "assistant", "content": json.dumps({
                    "status": "answered", "answer": "Jawaban uji.", "citation_ids": ["hr/1"],
                }),
            }}],
        })

    with httpx.Client(transport=httpx.MockTransport(respond)) as http:
        monkeypatch.setattr("langchain_openai.ChatOpenAI", lambda **kwargs: ChatOpenAI(http_client=http, **kwargs))
        chain = build_chain("hr-deployment", api_key, endpoint=endpoint)
        generate = make_generator(chain, include_sources=True)
        evidence = [Document(page_content="Kutipan uji.", metadata={
            "chunk_id": "hr/1", "source_url": "PDF uji, halaman 2",
        })]
        result = validate_answer(generate("Apa bunyi kutipan?", evidence), evidence)
    assert result["citation_ids"] == ["hr/1"]
    assert result["citations"] == [evidence[0].metadata]
    if api_key:
        create_credential.assert_not_called()
    else:
        assert credential.get_token.call_args.args == ("https://cognitiveservices.azure.com/.default",)


def test_missing_cli_session_prompts_login_without_showing_provider_error():
    from azure.identity import CredentialUnavailableError
    from openai import APIConnectionError

    error = APIConnectionError(request=httpx.Request("POST", "https://demo.openai.azure.com"))
    error.__cause__ = CredentialUnavailableError("detail provider")
    assert format_hr_error(error) == "Sesi Azure CLI belum tersedia. Jalankan az login lalu coba lagi."


def test_hr_chat_shows_examples_and_cited_sources_before_details():
    cited = Document(page_content="Syarat THR", metadata={
        "chunk_id": "hr/1", "title": "Permenaker 6/2016", "source_url": "Permenaker 6/2016, halaman 4",
    })
    retrieved = Document(page_content="<script>alert(1)</script>", metadata={
        "chunk_id": "hr/2", "title": "Dokumen lain", "source_url": "Dokumen lain, halaman 3",
    })
    demo = build_app(lambda _: {
        "mode": "live", "status": "answered", "answer": "Jawaban THR.",
        "citations": [cited.metadata], "evidence": [retrieved, cited],
    }, examples=["Kapan THR dibayar?"])
    try:
        assert demo.examples == ["Kapan THR dibayar?"]
        answer, details = demo.fn("Kapan THR dibayar?", []).split("<details>", 1)
        assert "Permenaker 6/2016, halaman 4" in answer
        assert "Dokumen lain" not in answer and "hr/1" not in answer
        assert "Dokumen lain" in details and "<script>" not in details
        assert "</details>" in details
    finally:
        demo.close()
