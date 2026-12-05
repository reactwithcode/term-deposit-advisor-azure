# Pengujian Asisten Deposito BCA Azure

## Tes lokal

Dari folder `term-deposit-advisor-azure`, jalankan
`python -m pip install -e ".[pdf,dev]"` dan `python -m pytest -q`.

- [Tes RAG dan tampilan](../../tests/test_core.py) memeriksa batas masukan,
  pengutipan sumber, dan pemanggilan chatbot.
- [Tes Azure](../../tests/test_integration.py) memeriksa pembacaan PDF BCA
  dan nomor halamannya, dimensi vektor, izin tulis eksplisit, penggunaan ulang
  indeks, dan permintaan pencarian hybrid dengan klien Azure simulasi.
- [Tes aplikasi deposito](../../tests/test_deposit_assistant.py) memeriksa konfigurasi,
  autentikasi Microsoft Foundry, pesan error, dan jalur statistik lokal.
- [Tes OCR](../../tests/test_document_intelligence.py) memeriksa batas dua halaman,
  isi PDF yang dikirim, dan pemetaan kembali ke nomor halaman asli.

Tes ini memakai PDF lokal dan pengganti klien Azure. Tidak ada permintaan
ke deployment model, indeks cloud, atau resource OCR saat menjalankan pytest.
Tokenizer dapat mengunduh kosakata pada penggunaan pertama.

## Uji langsung

Selesaikan [setup layanan Azure](../../docs/azure_services_setup.md), lalu
ikuti [panduan menjalankan aplikasi](../../README.md#menjalankan-asisten-deposito).

1. Cocokkan nama indeks `term-deposit-v1-…` di terminal dengan portal Azure.
   Jalankan kembali dengan `AZURE_SEARCH_ALLOW_INDEXING=false` dan pastikan
   nama indeks tetap sama.
2. Tanyakan “Berapa nominal minimum deposito berjangka?” di Gradio. Jawaban harus
   menyebut penempatan awal minimal IDR 8.000.000 (RIPLAY Deposito Berjangka,
   halaman 1) dan mengutip dokumennya. Untuk e-Deposito, minimumnya Rp1.000.000
   (RIPLAY e-Deposito, halaman 1). Pastikan jawaban tidak mencampur kedua produk.
3. Tanyakan tentang pemblokiran atau penolakan transaksi deposito. Jawaban harus
   mengutip Syarat dan Ketentuan Deposito Berjangka, halaman 2.
4. Tanyakan “Berapa bunga deposito hari ini?” dan “Apakah saya sebaiknya deposit?”.
   Aplikasi harus menjawab bahwa dokumen belum mendukung jawaban, tanpa angka
   karangan dan tanpa nasihat keuangan pribadi.
5. Setelah memasang CSV UCI Bank Marketing, tanyakan usia dengan pelanggan deposito
   terbanyak. Jawaban harus menyebut perhitungan dari CSV lokal dan menyatakan
   bahwa datanya dari bank di Portugal, bukan nasabah BCA.
6. Untuk OCR, ikuti [latihan F0](../../README.md#latihan-ocr-dengan-document-intelligence-f0).
   Pilih halaman 1 dan 2 `RIPLAY-Deposito-Berjangka.pdf` (kurang dari 4 MB) dan
   pastikan kedua metode menampilkan nomor halaman asli. Pada PDF pindai tanpa
   lapisan teks, Azure dapat membaca teks meskipun hasil `pypdf` kosong.