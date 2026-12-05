"""Run the BCA term-deposit assistant with python -m frontend.deposit_assistant."""

import csv
import os
import re
from collections import Counter
from functools import partial
from pathlib import Path
from statistics import median

from .app import build_app

def format_error(error):
    from logging import getLogger

    from azure.core.exceptions import ClientAuthenticationError, HttpResponseError, ServiceRequestError
    from openai import APIConnectionError, APIStatusError, LengthFinishReasonError
    from term_deposit_advisor.generation import GenerationBudgetExceeded
    from term_deposit_advisor.retrieval import QuestionInputError

    if isinstance(error, QuestionInputError):
        return "Masukkan pertanyaan yang lebih singkat, misalnya satu kalimat."
    if isinstance(error, GenerationBudgetExceeded):
        return "Jatah 8 percobaan model untuk sesi demo ini habis. Jalankan ulang Gradio untuk bertanya lagi."
    if isinstance(error, LengthFinishReasonError):
        return "Model berhenti sebelum jawabannya lengkap. Coba ajukan satu pertanyaan yang lebih spesifik."
    if isinstance(error, ClientAuthenticationError) or isinstance(error.__cause__, ClientAuthenticationError):
        return "Sesi Azure CLI belum tersedia. Jalankan az login lalu coba lagi."
    if isinstance(error, APIStatusError):
        if error.status_code == 429:
            return "Deployment Microsoft Foundry sedang membatasi permintaan. Tunggu sebentar lalu coba lagi."
        if error.status_code in {401, 403}:
            return ("Microsoft Foundry menolak akses. Periksa endpoint dan izin akun Azure yang aktif "
                    "atau kunci API jika Anda mengisinya.")
        if error.status_code in {400, 404, 422}:
            return "Microsoft Foundry menolak permintaan. Periksa AZURE_OPENAI_DEPLOYMENT dan dukungan JSON Schema."
        return "Microsoft Foundry sedang gagal memproses jawaban. Coba lagi sebentar."
    if isinstance(error, (APIConnectionError, TimeoutError)):
        return "Koneksi ke Microsoft Foundry terputus atau kehabisan waktu. Periksa koneksi lalu coba lagi."
    if isinstance(error, (HttpResponseError, ServiceRequestError)):
        if isinstance(error, HttpResponseError) and error.status_code in {401, 403}:
            return "Azure AI Search menolak akses. Periksa sesi az login dan peran Search Index Data Reader."
        return "Pencarian dokumen di Azure AI Search gagal. Periksa koneksi dan status indeks lalu coba lagi."
    getLogger(__name__).warning("Jawaban gagal (%s)", type(error).__name__)
    return "Jawaban belum bisa ditampilkan. Coba pertanyaan yang lebih spesifik. Jika berulang, periksa jenis error di terminal Gradio."


# def top_attrition_ages(path):
#     """Hitung jumlah kasus per usia dan pertahankan semua usia yang seri."""
#     with path.open(encoding="utf-8-sig", newline="") as file:
#         rows = csv.DictReader(file)
#         if not rows.fieldnames or not {"Age", "Attrition"} <= set(rows.fieldnames):
#             raise ValueError("CSV harus memiliki kolom Age dan Attrition.")
#         counts = Counter(int(row["Age"]) for row in rows if row["Attrition"] == "Yes")

#     highest = max(counts.values(), default=0)
#     if not highest:
#         return "CSV IBM HR Analytics tidak memuat kasus Attrition=Yes."
#     ages = [str(age) for age in sorted(counts) if counts[age] == highest]
#     cases = f"masing-masing {highest}" if len(ages) > 1 else str(highest)
#     return (f"Usia {' dan '.join(ages)} tahun mencatat jumlah attrition tertinggi, {cases} kasus."
#             "\n\nSumber: CSV IBM HR Analytics, dihitung secara lokal dari baris dengan Attrition=Yes. "
#             "Label tersebut menunjukkan attrition dan tidak merinci apakah kasusnya resign sukarela.")


# def compare_attrition_by_age_and_income(path):
#     """Bandingkan proporsi attrition di kedua sisi median untuk tiap variabel."""
#     with path.open(encoding="utf-8-sig", newline="") as file:
#         reader = csv.DictReader(file)
#         fields = {"Age", "MonthlyIncome", "Attrition"}
#         if not reader.fieldnames or not fields <= set(reader.fieldnames):
#             raise ValueError("CSV harus memiliki kolom Age, MonthlyIncome, dan Attrition.")
#         rows = list(reader)
#     if not rows or any(row["Attrition"] not in {"Yes", "No"} for row in rows):
#         raise ValueError("CSV harus berisi label attrition Yes atau No.")

#     lines = ["CSV tidak mencatat alasan keluar. Perbandingan ini menunjukkan pola dalam dataset."]
#     for column, label in (("Age", "Usia (tahun)"), ("MonthlyIncome", "Pendapatan bulanan (satuan CSV)")):
#         values = [int(row[column]) for row in rows]
#         threshold = median(values)
#         groups = {True: [], False: []}
#         # True berarti di bawah median. Simpan kedua label agar penyebut mencakup seluruh kelompok.
#         for row, value in zip(rows, values):
#             groups[value < threshold].append(row["Attrition"] == "Yes")
#         lines.append(f"{label}, median {threshold:g}")
#         for below, group_label in ((True, "Di bawah median"), (False, "Median atau lebih")):
#             outcomes = groups[below]
#             if outcomes:
#                 count = sum(outcomes)
#                 lines.append(f"{group_label} — {count}/{len(outcomes)} kasus ({count / len(outcomes):.1%}).")
#             else:
#                 lines.append(f"{group_label} — tidak ada data.")

#     lines.append("Usia dan pendapatan dibandingkan secara terpisah. Faktor seperti jabatan, "
#                  "masa kerja, dan lembur bisa ikut membentuk pola ini. Dari CSV ini, kita tidak bisa "
#                  "menyimpulkan bahwa usia atau pendapatan menyebabkan seseorang keluar.")
#     return "\n\n".join(lines)


# def answer_policy(question, policy_rag, attrition_csv):
#     """Jawab statistik yang didukung dari CSV lokal dan teruskan pertanyaan regulasi ke RAG."""
#     if not re.search(r"\b(?:resign\w*|attrition|pengunduran diri|mengundurkan diri)\b", question, re.I):
#         return policy_rag(question)

#     # shortcut: Pola kata menangani contoh pertanyaan demo; perluas bersama tes saat ada variasi baru.
#     asks_for_most = re.search(r"\b(?:paling banyak|paling sering|terbanyak|tertinggi)\b", question, re.I)
#     asks_for_rate = re.search(r"\b(?:persentase|tingkat|rasio|proporsi|rate)\b", question, re.I)
#     asks_for_count = re.search(
#         r"\b(?:(?:berapa(?: banyak)?|jumlah)\s+(?:karyawan|pegawai|pekerja|orang|kasus)"
#         r"|berapa banyak\s+yang)\b", question, re.I,
#     )
#     asks_why = re.search(r"\b(?:kenapa|mengapa|alasan|penyebab|karena|faktor)\b", question, re.I)
#     if asks_for_most and not (asks_for_rate or asks_why) and re.search(r"\b(?:usia|umur)\b", question, re.I):
#         return {"mode": "local_statistics", "status": "answered", "answer": top_attrition_ages(attrition_csv)}
#     if asks_for_most or asks_for_rate or asks_for_count:
#         return {"mode": "local_statistics", "status": "insufficient_evidence",
#                 "answer": "Statistik itu belum bisa dijawab dari CSV. Saya bisa menghitung usia "
#                 "dengan jumlah attrition tertinggi atau membandingkan proporsi menurut usia dan pendapatan. "
#                 "CSV tidak mencatat alasan karyawan keluar."}
#     if (asks_why and re.search(r"\b(?:usia|umur|gaji|pendapatan|upah)\b", question, re.I)
#             and not re.search(r"\b(?:prosedur|syarat|hak|wajib|boleh|cara|pesangon)\b", question, re.I)):
#         return {"mode": "local_statistics", "status": "answered",
#                 "answer": compare_attrition_by_age_and_income(attrition_csv)}
#     return policy_rag(question)


# def format_hr_error(error):
#     from logging import getLogger

#     from azure.core.exceptions import ClientAuthenticationError, HttpResponseError, ServiceRequestError
#     from openai import APIConnectionError, APIStatusError, LengthFinishReasonError
#     from term_deposit_advisor.generation import GenerationBudgetExceeded
#     from term_deposit_advisor.retrieval import QuestionInputError

#     if isinstance(error, QuestionInputError):
#         return "Masukkan pertanyaan yang lebih singkat, misalnya satu kalimat."
#     if isinstance(error, GenerationBudgetExceeded):
#         return "Jatah 8 percobaan model untuk sesi demo ini habis. Jalankan ulang Gradio untuk bertanya tentang regulasi. Statistik lokal masih bisa digunakan."
#     if isinstance(error, LengthFinishReasonError):
#         return "Model berhenti sebelum jawabannya lengkap. Coba ajukan satu pertanyaan yang lebih spesifik."
#     if isinstance(error, ClientAuthenticationError) or isinstance(error.__cause__, ClientAuthenticationError):
#         return "Sesi Azure CLI belum tersedia. Jalankan az login lalu coba lagi."
#     if isinstance(error, APIStatusError):
#         if error.status_code == 429:
#             return "Deployment Microsoft Foundry sedang membatasi permintaan. Tunggu sebentar lalu coba lagi."
#         if error.status_code in {401, 403}:
#             return ("Microsoft Foundry menolak akses. Periksa endpoint dan izin akun Azure yang aktif "
#                     "atau kunci API jika Anda mengisinya.")
#         if error.status_code in {400, 404, 422}:
#             return "Microsoft Foundry menolak permintaan. Periksa AZURE_OPENAI_DEPLOYMENT dan dukungan JSON Schema."
#         return "Microsoft Foundry sedang gagal memproses jawaban. Coba lagi sebentar."
#     if isinstance(error, (APIConnectionError, TimeoutError)):
#         return "Koneksi ke Microsoft Foundry terputus atau kehabisan waktu. Periksa koneksi lalu coba lagi."
#     if isinstance(error, (HttpResponseError, ServiceRequestError)):
#         if isinstance(error, HttpResponseError) and error.status_code in {401, 403}:
#             return "Azure AI Search menolak akses. Periksa sesi az login dan peran Search Index Data Reader."
#         return "Pencarian dokumen di Azure AI Search gagal. Periksa koneksi dan status indeks lalu coba lagi."
#     # Catat hanya jenis error karena pesan lengkap bisa memuat isi permintaan.
#     getLogger(__name__).warning("Jawaban HR gagal (%s)", type(error).__name__)
#     return "Jawaban belum bisa ditampilkan. Coba pertanyaan yang lebih spesifik. Jika berulang, periksa jenis error di terminal Gradio."

def answer_policy(question, policy_rag, dataset_csv):
    """Statistik dataset dijawab lokal; pertanyaan produk BCA diteruskan ke RAG."""
    if not re.search(r"\b(?:dataset|kampanye|telemarketing|nasabah|berlangganan|subscribe\w*)\b", question, re.I):
        return policy_rag(question)
    wants_age = re.search(r"\b(?:usia|umur)\b", question, re.I)
    wants_top = re.search(r"\b(?:paling banyak|paling sering|terbanyak|tertinggi)\b", question, re.I)
    wants_bottom = re.search(r"\b(?:paling sedikit|paling jarang|terendah|tersedikit)\b", question, re.I)
    wants_rate = re.search(r"\b(?:persentase|tingkat|rasio|proporsi|rate|bandingkan)\b", question, re.I)
    names_dataset = re.search(r"\b(?:dataset|kampanye|telemarketing|portugal|uci)\b", question, re.I)  

    if wants_age and wants_top and not wants_rate:
        return {"mode": "local_statistics", "status": "answered", "answer": top_subscriber_ages(dataset_csv)}
    if wants_age and wants_bottom and not wants_rate:
        return {"mode": "local_statistics", "status": "answered", "answer": bottom_subscriber_ages(dataset_csv)}
    if wants_age and wants_rate:
        return {"mode": "local_statistics", "status": "answered", "answer": compare_subscription_by_age(dataset_csv)}
    if names_dataset: 
        return {"mode": "local_statistics", "status": "insufficient_evidence",
                "answer": "Statistik itu belum bisa dihitung dari dataset. Saya bisa menghitung usia dengan "
                          "pelanggan deposito terbanyak atau tersedikit, dan membandingkan tingkat berlangganan "
                          "di bawah dan di atas median usia. Dataset berasal dari bank di Portugal, bukan BCA."}
    return policy_rag(question)

def _read_rows(path, needed):
    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file, delimiter=";")
        if not reader.fieldnames or not needed <= set(reader.fieldnames):
            raise ValueError(f"CSV harus memiliki kolom {', '.join(sorted(needed))}.")
        return list(reader)


def top_subscriber_ages(path):
    """Usia dengan jumlah nasabah berlangganan deposito (y=yes) terbanyak; semua yang seri dipertahankan."""
    counts = Counter(int(r["age"]) for r in _read_rows(path, {"age", "y"}) if r["y"] == "yes")
    highest = max(counts.values(), default=0)
    if not highest:
        return "CSV tidak memuat nasabah dengan y=yes."
    ages = [str(a) for a in sorted(counts) if counts[a] == highest]
    cases = f"masing-masing {highest}" if len(ages) > 1 else str(highest)
    return (f"Usia {' dan '.join(ages)} tahun paling banyak berlangganan deposito, {cases} nasabah."
            "\n\nSumber: UCI Bank Marketing (bank Portugal, bukan BCA), dihitung lokal dari baris dengan y=yes.")

def bottom_subscriber_ages(path):
    counts = Counter(int(r["age"]) for r in _read_rows(path, {"age", "y"}) if r["y"] == "yes")
    lowest = min(counts.values(), default=0)
    if not lowest:
        return "CSV tidak memuat nasabah dengan y=yes."
    ages = [str(a) for a in sorted(counts) if counts[a] == lowest]
    return (f"Usia {' dan '.join(ages)} tahun paling sedikit berlangganan deposito, {lowest} nasabah masing-masing."
            "\n\nSumber: UCI Bank Marketing (bank Portugal, bukan BCA), dihitung lokal dari baris dengan y=yes.")

def compare_subscription_by_age(path):
    """Bandingkan tingkat berlangganan di bawah dan di atas median usia."""
    rows = _read_rows(path, {"age", "y"})
    threshold = median(int(r["age"]) for r in rows)
    lines = [f"Perbandingan tingkat berlangganan menurut usia (median {threshold:g} tahun)."]
    for below, label in ((True, "Di bawah median"), (False, "Median atau lebih")):
        group = [r["y"] == "yes" for r in rows if (int(r["age"]) < threshold) == below]
        if group:
            lines.append(f"{label} — {sum(group)}/{len(group)} nasabah ({sum(group) / len(group):.1%}).")
    lines.append("Ini pola dalam dataset kampanye telemarketing bank Portugal; "
                 "tidak menunjukkan sebab dan tidak berlaku untuk nasabah BCA.")
    return "\n\n".join(lines)

def _read_rows(path, needed):
    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file, delimiter=";")
        if not reader.fieldnames or not needed <= set(reader.fieldnames):
            raise ValueError(f"CSV harus memiliki kolom {', '.join(sorted(needed))}.")
        return list(reader)


def top_subscriber_ages(path):
    """Usia dengan jumlah nasabah berlangganan deposito (y=yes) terbanyak; semua yang seri dipertahankan."""
    counts = Counter(int(r["age"]) for r in _read_rows(path, {"age", "y"}) if r["y"] == "yes")
    highest = max(counts.values(), default=0)
    if not highest:
        return "CSV tidak memuat nasabah dengan y=yes."
    ages = [str(a) for a in sorted(counts) if counts[a] == highest]
    cases = f"masing-masing {highest}" if len(ages) > 1 else str(highest)
    return (f"Usia {' dan '.join(ages)} tahun paling banyak berlangganan deposito, {cases} nasabah."
            "\n\nSumber: UCI Bank Marketing (bank Portugal, bukan BCA), dihitung lokal dari baris dengan y=yes.")


def compare_subscription_by_age(path):
    """Bandingkan tingkat berlangganan di bawah dan di atas median usia."""
    rows = _read_rows(path, {"age", "y"})
    threshold = median(int(r["age"]) for r in rows)
    lines = [f"Perbandingan tingkat berlangganan menurut usia (median {threshold:g} tahun)."]
    for below, label in ((True, "Di bawah median"), (False, "Median atau lebih")):
        group = [r["y"] == "yes" for r in rows if (int(r["age"]) < threshold) == below]
        if group:
            lines.append(f"{label} — {sum(group)}/{len(group)} nasabah ({sum(group) / len(group):.1%}).")
    lines.append("Ini pola dalam dataset kampanye telemarketing bank Portugal; "
                 "tidak menunjukkan sebab dan tidak berlaku untuk nasabah BCA.")
    return "\n\n".join(lines)


def main():
    from azure.core.exceptions import AzureError
    from azure.identity import AzureCliCredential
    from azure.search.documents import SearchClient
    from azure.search.documents.indexes import SearchIndexClient
    from dotenv import load_dotenv
    from openai import APIError

    root = Path(__file__).resolve().parents[1]
    # Gunakan folder proyek untuk path relatif dan utamakan variabel yang sudah disetel di terminal.
    load_dotenv(root / ".env", override=False)
    configured = os.getenv("DEPOSIT_PDFS", ""), *os.getenv("DEPOSIT_ADDITIONAL_PDFS", "").split("|")
    pdfs = list(dict.fromkeys((root / value.strip()).resolve() for value in configured if value.strip()))
    if not pdfs:
        pdfs = sorted((root / "data" / "bca").glob("*.pdf"))
    if not pdfs:
        raise SystemExit("Isi DEPOSIT_PDFS atau DEPOSIT_ADDITIONAL_PDFS dengan PDF referensi deposito yang disetujui.")
    required = ("AZURE_SEARCH_ENDPOINT", "AZURE_OPENAI_ENDPOINT",
                "AZURE_OPENAI_DEPLOYMENT", "AZURE_OPENAI_EMBEDDING_DEPLOYMENT")
    settings = {name: os.getenv(name, "").strip() for name in required}
    invalid = [name for name, value in settings.items() if not value]
    if os.getenv("RUN_LIVE", "").strip().lower() != "true":
        invalid.append("RUN_LIVE (setel ke true)")
    if invalid:
        raise SystemExit(f"Periksa pengaturan .env berikut: {', '.join(invalid)}.")

    # Setel sebelum mengimpor SDK agar tracing dan telemetri opsional tetap nonaktif.
    os.environ.update(LANGSMITH_TRACING="false", LANGCHAIN_TRACING_V2="false",
                      GRADIO_ANALYTICS_ENABLED="False")
    from term_deposit_advisor.embeddings import open_embedding_client, get_tokenizer
    from term_deposit_advisor.generation import azure_base_url, build_chain, make_generator
    from term_deposit_advisor.ingestion import read_handbooks
    from term_deposit_advisor.pipeline import ask
    from term_deposit_advisor.vector_store import AzureSearchStore, term_deposit_index_name, index_documents, search_endpoint

    endpoint = settings["AZURE_OPENAI_ENDPOINT"]
    deployment = settings["AZURE_OPENAI_EMBEDDING_DEPLOYMENT"]
    api_key = os.getenv("AZURE_OPENAI_API_KEY", "")
    try:
        search_url = search_endpoint(settings["AZURE_SEARCH_ENDPOINT"])
        chain = build_chain(
            settings["AZURE_OPENAI_DEPLOYMENT"], api_key, endpoint=endpoint, max_tokens=2048,
        )
        tokenizer = get_tokenizer()
        documents = read_handbooks(pdfs, tokenizer)
    except ValueError as error:
        raise SystemExit(str(error)) from None
    generate = make_generator(chain, include_sources=True)
    index_name = term_deposit_index_name(documents, azure_base_url(endpoint), deployment)
    allow_indexing = os.getenv("AZURE_SEARCH_ALLOW_INDEXING", "").strip().lower() == "true"
    with (AzureCliCredential() as credential,
          open_embedding_client(endpoint, api_key) as embeddings,
          SearchClient(search_url, index_name, credential, retry_total=3,
                       connection_timeout=10, read_timeout=120) as search,
          SearchIndexClient(search_url, credential, retry_total=0,
                            connection_timeout=10, read_timeout=120) as indexes):
        store = AzureSearchStore(search, embeddings, deployment)
        try:
            indexed = index_documents(store, indexes, index_name, documents, tokenizer, allow_indexing=allow_indexing)
        except (AzureError, APIError) as error:
            status = getattr(error, "status_code", None)
            detail = f", HTTP {status}" if status else ""
            raise SystemExit(f"Inisialisasi Azure gagal ({type(error).__name__}{detail}). "
                             "Periksa az login, izin Search, deployment embedding, dan kuota indeks.") from None
        except (ValueError, RuntimeError) as error:
            raise SystemExit(str(error)) from None
        print(f"Indeks Azure AI Search aktif: {index_name}")
        print(f"Azure AI Search siap dengan {indexed} kutipan dari {len(pdfs)} PDF.")
        # Siapkan indeks dan model sekali. Gradio kemudian hanya memberikan pertanyaan ke callback.
        rag = partial(ask, store=store, tokenizer=tokenizer, generate=generate, k=8)
        dataset_csv = root / "data" / "bank_marketing" / "bank-additional-full.csv"
        chat = partial(answer_policy, policy_rag=rag, dataset_csv=dataset_csv)
        app = build_app(chat, title="Asisten Deposito BCA — Azure",
                        description="Tanyakan syarat dan ketentuan deposito berjangka BCA, atau pola "
                        "berlangganan deposito pada dataset kampanye bank Portugal (bukan data BCA). "
                        "Pertanyaan produk diproses oleh Microsoft Foundry. Jangan masukkan data pribadi.",
                        examples=[
                            "Berapa nominal minimum deposito berjangka?",
                            "Bagaimana ketentuan pencairan sebelum jatuh tempo?",
                            "Usia berapa yang paling banyak berlangganan deposito di dataset?",
                        ],
                        format_error=format_error)
        app.launch(server_name="127.0.0.1", share=False, show_error=False)


if __name__ == "__main__":
    main()
