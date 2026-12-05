"""Prepare text and metadata before building the vector index."""


def pdf_page_document(path, page_number, text):
    """Keep citations tied to the original PDF page."""
    from langchain_core.documents import Document

    return Document(page_content=text, metadata={
        "title": path.stem, "source_url": f"{path.stem}, halaman {page_number}",
    })


def split_documents(documents, tokenizer, chunk_size=96, chunk_overlap=16):
    """Use the model tokenizer to measure chunks; final input limits are checked separately."""
    from langchain_text_splitters import RecursiveCharacterTextSplitter

    if not 0 <= chunk_overlap < chunk_size:
        raise ValueError("Overlap must be smaller than chunk size.")
    splitter = RecursiveCharacterTextSplitter(
        length_function=lambda text: len(tokenizer.encode_ordinary(text)),
        chunk_size=chunk_size, chunk_overlap=chunk_overlap)
    return splitter.split_documents(documents)


def read_handbooks(paths, tokenizer):
    """Extract and split Deposit Advisor PDFs while preserving the source page of each passage."""
    from pypdf import PdfReader

    pages = []
    for path in paths:
        if path.suffix.lower() != ".pdf" or not path.is_file():
            raise ValueError(f"Input harus berupa PDF referensi Deposito yang tersedia: {path.name}")
        document_pages = []
        # Simpan nomor halaman sebelum memecah teks agar setiap kutipan tetap bisa dilacak.
        for number, page in enumerate(PdfReader(path).pages, 1):
            if text := page.extract_text().strip():
                document_pages.append(pdf_page_document(path, number, text))
        if not document_pages:
            raise ValueError(f"PDF tidak memiliki teks yang dapat diekstrak: {path.name}")
        pages.extend(document_pages)
    chunks = split_documents(pages, tokenizer)
    # Nomori setelah semua PDF digabung agar ID kutipan unik di seluruh indeks.
    for number, chunk in enumerate(chunks, 1):
        chunk.metadata["chunk_id"] = f"td/{number}"
    return chunks
