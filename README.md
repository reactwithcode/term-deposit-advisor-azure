# Asisten Deposito Berjangka BCA dengan Microsoft Foundry

Aplikasi menjawab pertanyaan tentang produk deposito berjangka BCA berdasarkan
kutipan dari PDF resmi, dengan sitasi nama dokumen dan halaman. Aplikasi juga
menghitung statistik sederhana dari dataset kampanye telemarketing UCI Bank
Marketing secara lokal. Dataset tersebut berasal dari bank di Portugal, bukan
data nasabah BCA. Versi ini memakai Azure OpenAI di Microsoft Foundry untuk
embedding dan jawaban, Azure AI Search untuk pencarian hybrid, serta Microsoft
Entra ID untuk autentikasi. Document Intelligence F0 tersedia sebagai latihan
OCR terpisah.

## Mulai Belajar

1. Ikuti [setup layanan Azure](docs/azure_services_setup.md) untuk menyiapkan
   deployment model, Azure AI Search Free, izin Entra, dan resource OCR F0 jika diperlukan.
2. Gunakan [code-along siswa](docs/student_code_along.md) untuk membangun dari
   folder kosong. [Urutan implementasi](docs/implementation_guide.md)
   mencantumkan file dan cara memeriksa hasil setiap tahap.
3. Jalankan dan uji aplikasi dengan langkah di bawah.

## Menjalankan Asisten Deposito

1. Buka folder `term-deposit-advisor-azure` dengan Python 3.11 atau 3.12. Buat
   lingkungan dengan `python -m venv .venv`. Aktifkan lewat
   `.\.venv\Scripts\Activate.ps1` di PowerShell atau `source .venv/bin/activate`
   di macOS/Linux. Jalankan `python -m pip install -e ".[pdf,dev]"`.
2. Buat file `.env` di folder proyek dengan variabel berikut. Jangan commit file ini.

   | Variabel | Isi |
   |---|---|
   | `RUN_LIVE` | `true` |
   | `AZURE_OPENAI_ENDPOINT` | endpoint resource Foundry |
   | `AZURE_OPENAI_DEPLOYMENT` | nama deployment model chat |
   | `AZURE_OPENAI_EMBEDDING_DEPLOYMENT` | nama deployment embedding |
   | `AZURE_OPENAI_API_KEY` | kosongkan untuk memakai Entra ID (`az login`) |
   | `AZURE_SEARCH_ENDPOINT` | `https://<nama>.search.windows.net` |
   | `AZURE_SEARCH_ALLOW_INDEXING` | `false`; setel `true` hanya untuk pengindeksan pertama |
   | `DEPOSIT_PDFS` | kosongkan untuk memakai semua PDF di `data/bca` |
   | `DEPOSIT_ADDITIONAL_PDFS` | PDF tambahan, dipisah dengan `|` |

3. Jalankan `az login`. Nilai endpoint dan deployment ada di
   [setup layanan Azure](docs/azure_services_setup.md#5-periksa-konfigurasi-dan-catat-nilai-untuk-implementasi).
   Search selalu memakai akun dari `az login`. Kunci Azure OpenAI, jika diisi,
   hanya dipakai untuk kedua deployment OpenAI.
4. Jika indeks untuk korpus ini sudah lengkap, lanjut ke langkah 5. Untuk
   mengindeks PDF pertama kali, jalankan dari folder proyek:

   ```bash
   AZURE_SEARCH_ALLOW_INDEXING=true python -m frontend.deposit_assistant
   ```

   Di PowerShell, jalankan `$env:AZURE_SEARCH_ALLOW_INDEXING = "true"` sebelum
   perintah tersebut, lalu `Remove-Item Env:AZURE_SEARCH_ALLOW_INDEXING` setelah
   aplikasi dihentikan. Pengindeksan memerlukan **Search Service Contributor**
   dan **Search Index Data Contributor**, dengan akses berbasis peran aktif
   pada layanan Search.
5. Untuk memakai indeks yang sudah lengkap, jalankan
   `python -m frontend.deposit_assistant` dengan peran **Search Index Data Reader**
   atau **Search Index Data Contributor**, lalu buka URL lokal yang tampil di
   terminal.

Azure AI Search Free dapat dipakai untuk demo jika kuota indeks (3 indeks) dan
penyimpanan masih tersedia. Azure OpenAI menghitung token untuk embedding
dokumen, embedding pertanyaan, dan penyusunan jawaban. Startup dengan indeks
lengkap tidak mengulang embedding dokumen. Jika pengindeksan terhenti, ulangi
langkah 4 dengan korpus yang sama untuk melanjutkan dari kutipan yang tersimpan.

Jika startup meminta pengaturan `.env`, isi variabel yang disebut di terminal
lalu jalankan ulang. Jika deployment membatasi permintaan, coba lagi setelah
beberapa saat. Jatah delapan percobaan generasi berlaku per proses; hentikan
dengan Ctrl+C dan jalankan lagi jika habis.

### Sumber data

- [Dokumen produk BCA](data/bca/README.md): PDF deposito berjangka dan
  e-Deposito yang dijadikan korpus. Jawaban produk menyebut dokumen dan halaman.
- [UCI Bank Marketing](data/bank_marketing/README.md): dataset kampanye bank di
  Portugal, hanya untuk statistik lokal seperti usia dengan jumlah pelanggan
  deposito terbanyak. Unduh `bank-additional-full.csv` sesuai README tersebut.
  CSV tidak dikirim ke Azure AI Search atau Microsoft Foundry. Hasilnya tidak
  menggambarkan nasabah BCA.

Untuk mengganti sumber PDF, setel `DEPOSIT_PDFS` atau `DEPOSIT_ADDITIONAL_PDFS`.
Path relatif dihitung dari folder proyek. Gunakan PDF berteks yang disetujui
untuk diproses di Azure AI Search dan Microsoft Foundry. Jika mengganti model
Foundry, pilih model yang mendukung JSON Schema.

Azure OpenAI menerima kutipan untuk pengindeksan dan pertanyaan saat pencarian.
Azure AI Search menyimpan teks, vektor, dan metadata sitasi. Model chat menerima
pertanyaan dan kutipan yang ditemukan. Ajukan pertanyaan produk umum tanpa data
pribadi. Gradio berjalan di localhost.

### Mengenali indeks Azure AI Search aktif

Terminal menampilkan **Indeks Azure AI Search aktif**. Cari nama lengkap
`term-deposit-v1-…` di portal Azure. Perubahan PDF, skema, atau deployment
embedding menghasilkan nama indeks baru. Pastikan kuota tersedia sebelum
mengindeks ulang. Aplikasi mempertahankan indeks sebelumnya.

## Pengujian

```bash
python -m pytest -q
```

Pengujian memakai klien tiruan dan tidak memanggil Azure.

## Latihan OCR dengan Document Intelligence F0

Latihan opsional ini membandingkan ekstraksi lokal `pypdf` dengan model
`prebuilt-layout` di Azure. Pilih maksimal dua halaman dari satu PDF. Latihan
tidak mengunggah hasil ke Azure AI Search.

1. Pasang `python -m pip install -e ".[pdf,ocr]"`.
2. Lengkapi [setup Document Intelligence F0](docs/azure_services_setup.md#4-siapkan-document-intelligence-f0-untuk-ocr),
   isi `AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT` di `.env`, dan jalankan `az login`.
3. Dari folder proyek, jalankan:

   ```bash
   python -m term_deposit_advisor.document_intelligence "data/bca/RIPLAY-Deposito-Berjangka.pdf" --pages 1
   ```

   Untuk dua halaman, gunakan `--pages 1 2`. Hanya halaman yang dipilih dikirim
   ke Azure, dengan batas 4 MB. `SnK-Deposito.pdf` terlalu besar (5,9 MB), jadi
   gunakan file RIPLAY. Latihan memakai API Document Intelligence v3.1 karena
   permintaan dengan token Azure CLI dapat ditolak di v4.

   [Batas Document Intelligence F0](https://learn.microsoft.com/en-us/azure/ai-services/document-intelligence/service-limits?view=doc-intel-3.1.0) · [Laporan masalah autentikasi v4](https://github.com/Azure/azure-sdk-for-js/issues/38322)

## Struktur proyek

- [Arsitektur aplikasi](docs/architecture.md) mengikuti alur PDF, pencarian, dan jawaban.
- [Dokumen produk BCA](data/bca/README.md) merinci PDF yang dipakai.
- [Data hasil pemrosesan](data/processed/README.md) menjelaskan penyimpanan kutipan.
- [Catatan QA](reports/qa/STATUS.md) menjelaskan pengujian aplikasi.

`term-deposit-advisor-azure` adalah nama folder dan distribusi Python, dan
`term_deposit_advisor` adalah nama modul impor.