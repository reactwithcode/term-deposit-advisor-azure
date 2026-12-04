# Pengujian Asisten Kebijakan HR Azure

## Tes lokal

Dari folder `asisten-hr_azure`, jalankan
`python -m pip install -e ".[hr,dev]"` dan `python -m pytest -q`.

- [Tes RAG dan tampilan](../../tests/test_core.py) memeriksa batas masukan,
  pengutipan sumber, dan pemanggilan chatbot.
- [Tes Azure](../../tests/test_integration.py) memeriksa PDF THR, dimensi vektor,
  izin tulis eksplisit, penggunaan ulang indeks, dan permintaan pencarian hybrid
  dengan klien Azure simulasi.
- [Tes aplikasi HR](../../tests/test_hr_policy.py) memeriksa konfigurasi, autentikasi
  Microsoft Foundry, dan jalur statistik lokal.
- [Tes OCR](../../tests/test_document_intelligence.py) memeriksa batas dua halaman,
  isi PDF yang dikirim, dan pemetaan kembali ke nomor halaman asli.

Tes ini memakai PDF lokal dan pengganti klien Azure. Tidak ada permintaan
ke deployment model, indeks cloud, atau resource OCR saat menjalankan pytest.
Tokenizer dapat mengunduh kosakata pada penggunaan pertama.

## Uji langsung

Selesaikan [setup layanan Azure](../../docs/azure_services_setup.md), lalu
ikuti [panduan menjalankan aplikasi](../../README.md#menjalankan-asisten-kebijakan-hr).

1. Cocokkan nama indeks di terminal dengan portal Azure. Jalankan kembali
   dengan `AZURE_SEARCH_ALLOW_INDEXING=false` dan pastikan nama indeks tetap sama.
2. Tanyakan “Kapan THR keagamaan wajib dibayarkan?” di Gradio. Periksa apakah
   jawaban menyebut batas tujuh hari sebelum hari raya dan mengutip
   Permenaker No. 6 Tahun 2016, halaman 5 PDF.
3. Setelah memasang CSV IBM, tanyakan usia yang mencatat attrition terbanyak.
   Sumber jawaban harus menyebut perhitungan dari CSV lokal.
4. Untuk OCR, ikuti [latihan F0](../../README.md#latihan-ocr-dengan-document-intelligence-f0).
   Pilih halaman 4 dan 5 PDF THR dan pastikan kedua metode menampilkan
   nomor halaman asli. Pada PDF pindai tanpa lapisan teks, Azure dapat
   membaca teks meskipun hasil `pypdf` kosong.
