"""Gradio presentation for Asisten Kebijakan HR."""
import html
import re


def safe_text(text):
    """Display untrusted generated text as literal text, not links or markup."""
    return re.sub(r"([\\`*_{}\[\]()#+.!|~-])", r"\\\1", html.escape(str(text)))


def render_result(result):
    """Tampilkan sitasi sebelum bagian detail seluruh hasil pencarian."""
    if result["mode"] == "local_statistics":
        return safe_text(result["answer"])
    if result["status"] == "insufficient_evidence":
        return "Dokumen produk deposito yang tersedia belum mendukung jawaban untuk pertanyaan ini."

    lines = [safe_text(result["answer"])]
    sources = dict.fromkeys(citation["source_url"] for citation in result["citations"])
    lines.append("**Sumber jawaban**\n\n" + "\n".join(f"- {safe_text(source)}" for source in sources))
    # Hasil pencarian juga memuat kutipan yang tidak dipakai untuk mendukung jawaban.
    evidence = []
    for document in result["evidence"]:
        source = safe_text(document.metadata["source_url"])
        chunk_id = safe_text(document.metadata["chunk_id"])
        evidence.append(f"- **{chunk_id} · {source}**\n  {safe_text(document.page_content)}")
    if evidence:
        details = "\n\n".join(evidence)
        lines.append(f"<details><summary>Lihat detail hasil pencarian</summary>\n\n{details}\n\n</details>")
    return "\n\n".join(lines)


def build_app(rag, *, title="Asisten Kebijakan HR", description=None, format_error=None, examples=None):
    """Terima fungsi tanya jawab agar tampilan bisa diuji dengan jawaban contoh."""
    import gradio as gr #framework for building web-based user interfaces for machine learning models and data science workflows. It allows users to create interactive demos and applications with minimal code, making it easy to showcase and test models in a user-friendly way.

    def chat(message, history):
        try:
            return render_result(rag(message))
        except Exception as error:
            if format_error:
                return format_error(error)
            return "Jawaban belum bisa ditampilkan. Periksa pertanyaan dan koneksi."

    return gr.ChatInterface(
        fn=chat, title=title, description=description, examples=examples,
        cache_examples=False, run_examples_on_click=False, flagging_mode="never",
        save_history=False, concurrency_limit=1,
    )
