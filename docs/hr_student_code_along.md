# Code Along Asisten Kebijakan HR dengan Microsoft Foundry

Selesaikan [setup layanan Azure](azure_services_setup.md) dan catat endpoint,
deployment, serta peran yang diberikan sebelum membuat folder proyek.
Setiap tahap di bawah menunjuk ke kode lengkap agar peserta dapat mengetik
ulang file dan memeriksa hasilnya.

## 1. Buat Struktur Proyek

```text
asisten-hr_azure/
  .env.example
  .gitignore
  pyproject.toml
  data/raw/
  frontend/
  src/asisten_hr/
  tests/
```

Buat [pyproject.toml](../pyproject.toml) dan [.gitignore](../.gitignore).
Tambahkan [src/asisten_hr/__init__.py](../src/asisten_hr/__init__.py) dan
[frontend/__init__.py](../frontend/__init__.py). Salin PDF dari
[daftar sumber](../data/raw/README.md) ke `data/raw/`.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[hr,dev]"
```

Di PowerShell, aktifkan dengan `.\.venv\Scripts\Activate.ps1`.

## 2. Baca PDF dan Pertahankan Nomor Halaman

Buat [schemas.py](../src/asisten_hr/schemas.py), lalu
[generation.py](../src/asisten_hr/generation.py) karena modul embedding memakai
fungsi konfigurasi endpoint dari `generation.py`. Lanjutkan dengan
[embeddings.py](../src/asisten_hr/embeddings.py) dan
[ingestion.py](../src/asisten_hr/ingestion.py).

Lacak `read_handbooks()` dari halaman PDF hingga ID `hr/...`. Jalankan
potongan kode ini dari folder proyek untuk melihat metadata satu kutipan.
Langkah ini berjalan lokal. Tokenizer mungkin mengunduh data kosakata pada
pemakaian pertama.

```python
from pathlib import Path
from asisten_hr.embeddings import get_tokenizer
from asisten_hr.ingestion import read_handbooks

pdf = Path("data/raw/Permenaker No. 6 Tahun 2016 - THR.pdf")
passages = read_handbooks([pdf], get_tokenizer())
print(len(passages), passages[0].metadata)
```

## 3. Indeks dan Cari Bukti

Buat [vector_store.py](../src/asisten_hr/vector_store.py), lalu
[retrieval.py](../src/asisten_hr/retrieval.py). Ikuti urutan ini dalam
`index_documents()`: validasi panjang kutipan dan periksa apakah indeks
sudah lengkap. Pada pengisian pertama, buat embedding per batch, lalu unggah
teks, vektor, dan metadata. Pengunggahan ulang memakai ID dokumen yang sama.
Di `AzureSearchStore`, cari perbedaan
antara `search_text` dan `vector_queries` dalam permintaan yang sama.

Gunakan [tes simulasi Azure](../tests/test_integration.py) setelah tahap
berikutnya untuk memeriksa bahwa pencarian menjaga judul dan halaman PDF.
Pembuatan vektor nyata memerlukan deployment Azure OpenAI dan menggunakan token.

## 4. Susun Jawaban dari Kutipan

Buka kembali `generation.py` dan `schemas.py`, lalu buat
[pipeline.py](../src/asisten_hr/pipeline.py). Ikuti satu pertanyaan dari
`ask()` ke `retrieve()`, lalu ke `make_generator()` dan `validate_answer()`.
Coba pertanyaan yang bukti relevannya berbeda, misalnya tenggat THR dan usia
pensiun. Ketika sumber ditampilkan, cocokkan isi jawaban dengan teks PDF.
Validasi sitasi memeriksa ID sumber yang dipilih model.

Salin [test_integration.py](../tests/test_integration.py), lalu jalankan
`python -m pytest -q tests/test_integration.py`.

## 5. Jalankan Aplikasi Azure

Buat [frontend/app.py](../frontend/app.py) dan
[frontend/hr_policy.py](../frontend/hr_policy.py). Salin
[.env.example](../.env.example) ke `.env` dan isi nilai yang sudah dicatat.
Ikuti [panduan menjalankan aplikasi](../README.md#menjalankan-asisten-kebijakan-hr).
Gunakan indeks khusus HR yang ditampilkan aplikasi. Pengindeksan pertama
memerlukan izin tulis dan `AZURE_SEARCH_ALLOW_INDEXING=true`. Startup
berikutnya membaca indeks lengkap. Tambahkan [test_core.py](../tests/test_core.py)
dan [test_hr_policy.py](../tests/test_hr_policy.py), lalu jalankan
`python -m pytest -q` sebelum uji langsung.

1. Tanyakan “Kapan THR keagamaan wajib dibayarkan?” dan buka PDF pada halaman
   yang dikutip.
2. Tanyakan “Umur berapa yang paling banyak resign?” setelah meletakkan CSV di
   folder induk. Baca `answer_policy()` untuk melihat bagaimana aplikasi
   memilih perhitungan statistik lokal.
3. Jalankan kembali aplikasi dengan pengindeksan nonaktif. Periksa bahwa
   terminal menampilkan nama indeks Azure AI Search yang sama.

## 6. Bandingkan Ekstraksi PDF Lokal dan Azure

Jika resource OCR F0 sudah disiapkan, tambahkan
[document_intelligence.py](../src/asisten_hr/document_intelligence.py)
dan [test_document_intelligence.py](../tests/test_document_intelligence.py).
Ikuti [latihan Document Intelligence F0](../README.md#latihan-ocr-dengan-document-intelligence-f0).
Bandingkan cuplikan halaman 5 PDF THR. Nomor halaman sumber harus sama walaupun
urutan baris atau spasi dari kedua metode berbeda. Jika memakai satu halaman
PDF publik hasil pindai, amati apakah Azure dapat membaca teks ketika
`pypdf` tidak menemukan lapisan teks. Hasil latihan tampil di terminal.
