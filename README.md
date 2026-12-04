# Asisten Kebijakan HR dengan Microsoft Foundry

Proyek ide nomor 6 dari AI Engineer Batch 1. Aplikasi menjawab pertanyaan
regulasi ketenagakerjaan Indonesia berdasarkan kutipan PDF dan menghitung
statistik attrition dari CSV lokal. Versi ini memakai Azure OpenAI di Microsoft
Foundry untuk embedding dan jawaban, Azure AI Search untuk pencarian hybrid,
serta Microsoft Entra ID untuk autentikasi. Document Intelligence F0 tersedia
sebagai latihan OCR terpisah.

## Mulai Belajar

1. Ikuti [setup layanan Azure](docs/azure_services_setup.md) untuk menyiapkan
   deployment model, Azure AI Search Free, izin Entra, dan resource OCR F0 jika diperlukan.
2. Gunakan [code-along siswa](docs/hr_student_code_along.md) untuk membangun dari
   folder kosong. [Urutan implementasi](docs/hr_implementation_guide.md)
   mencantumkan file dan cara memeriksa hasil setiap tahap.
3. Jalankan dan uji aplikasi dengan langkah di bawah.

## Menjalankan Asisten Kebijakan HR

1. Buka folder `asisten-hr_azure` dengan Python 3.11 atau 3.12. Buat lingkungan dengan
   `python -m venv .venv`. Aktifkan lewat `.\.venv\Scripts\Activate.ps1` di
   PowerShell atau `source .venv/bin/activate` di macOS/Linux. Jalankan
   `python -m pip install -e ".[hr]"`.
2. Jika belum punya `.env`, salin `.env.example` menjadi `.env`. Lima path PDF
   demo sudah tersedia di template.
3. Jalankan `az login`. Masukkan endpoint dan nama deployment dari
   [setup layanan Azure](docs/azure_services_setup.md#5-periksa-konfigurasi-dan-catat-nilai-untuk-implementasi).
   Biarkan `AZURE_OPENAI_API_KEY` kosong untuk menggunakan Entra ID, lalu
   setel `RUN_LIVE=true` dan pertahankan `AZURE_SEARCH_ALLOW_INDEXING=false`
   di `.env`. Jika memakai kunci Azure OpenAI, kunci tersebut digunakan
   untuk kedua deployment OpenAI. Search tetap memakai akun dari `az login`.
4. Jika indeks untuk korpus ini sudah lengkap, lanjut ke langkah 5. Untuk
   mengindeks lima PDF pertama kali, jalankan perintah berikut dari folder proyek.

   ```bash
   AZURE_SEARCH_ALLOW_INDEXING=true python -m frontend.hr_policy
   ```

   Di PowerShell, jalankan `$env:AZURE_SEARCH_ALLOW_INDEXING = "true"` sebelum
   `python -m frontend.hr_policy`, lalu hapus variabel sesi dengan
   `Remove-Item Env:AZURE_SEARCH_ALLOW_INDEXING` setelah aplikasi dihentikan.
   Pengindeksan memerlukan **Search Service Contributor** dan **Search Index Data
   Contributor**. Akses berbasis peran harus aktif pada layanan Search.
5. Untuk memakai indeks yang sudah lengkap, jalankan `python -m frontend.hr_policy`
   dengan peran **Search Index Data Reader** atau **Search Index Data Contributor**.
   Jika proses pengisian pertama masih berjalan di langkah 4, gunakan URL dari
   proses tersebut. Buka URL lokal yang tampil di terminal. Port default Azure
   adalah `7861`.

Azure AI Search Free dapat dipakai untuk demo jika kuota indeks dan penyimpanan
masih tersedia. Azure OpenAI menghitung token untuk embedding dokumen, embedding
pertanyaan, dan saat menyusun jawaban. Startup yang memakai indeks lengkap tidak
mengulang embedding dokumen. Jika pengindeksan terhenti, ulangi langkah 4 dengan
korpus yang sama untuk melanjutkan dari kutipan yang sudah tersimpan.

Jika startup meminta pengaturan `.env`, isi nama variabel yang disebut di terminal,
lalu jalankan ulang aplikasi.

Jika deployment membatasi permintaan, coba lagi setelah beberapa saat atau pilih
contoh statistik yang dihitung lokal. Jika jatah delapan percobaan generasi
habis, hentikan proses dengan Ctrl+C dan jalankan kembali aplikasi.
Jatah tersebut berlaku untuk generasi jawaban. Embedding pertanyaan ditagihkan
terpisah saat pencarian dijalankan.

Unduh [CSV IBM HR Analytics](https://www.kaggle.com/datasets/pavansubhasht/ibm-hr-analytics-attrition-dataset)
untuk mencoba statistik. Letakkan `WA_Fn-UseC_-HR-Employee-Attrition.csv` di
folder induk `asisten-hr_azure`. Pertanyaan seperti “umur berapa yang paling banyak
resign” menghitung jumlah `Attrition=Yes` per usia dari file tersebut.
Untuk pertanyaan tentang usia atau gaji sebagai alasan keluar, chatbot
membandingkan proporsi `Attrition=Yes` di bawah dan di atas atau sama dengan
median masing-masing variabel. Perbandingan tersebut tidak menetapkan penyebab.
Perhitungan dilakukan lokal, dan CSV tidak dikirim ke Azure AI Search atau Microsoft Foundry.

Jawaban regulasi menyebut dokumen dan halaman dari [lima PDF referensi](data/raw/README.md).

Untuk mengganti sumber, setel `HR_HANDBOOK_PDF` dan pisahkan path di
`HR_ADDITIONAL_PDFS` dengan `|`. Path relatif dihitung dari folder `asisten-hr_azure`.
Gunakan PDF berteks yang disetujui untuk diproses di Azure AI Search dan Microsoft Foundry.
Simpan handbook internal di luar repositori. Jika mengganti model Microsoft Foundry,
pilih model yang mendukung JSON Schema.

Azure OpenAI menerima kutipan untuk pengindeksan dan pertanyaan regulasi saat
pencarian. Azure AI Search menyimpan teks, vektor, dan metadata sitasi.
Model chat menerima pertanyaan dan kutipan yang ditemukan. Ajukan pertanyaan
kebijakan umum tanpa data pribadi. Gradio berjalan di localhost.

### Mengenali indeks Azure AI Search aktif

Terminal menampilkan **Indeks Azure AI Search aktif**. Gunakan nama lengkap
`asisten-hr-v1-…` di portal Azure untuk menemukan indeks aplikasi.
Perubahan PDF, skema, atau deployment embedding menghasilkan nama indeks baru.
Pastikan kuota tersedia sebelum menjalankan pengindeksan kembali. Aplikasi
mempertahankan indeks sebelumnya dan semua indeks workshop.

## Latihan OCR dengan Document Intelligence F0

Latihan opsional ini membandingkan ekstraksi lokal `pypdf` dengan model
`prebuilt-layout` di Azure. Pilih maksimal dua halaman dari satu PDF publik
atau PDF yang sudah disetujui. Latihan memakai endpoint Document Intelligence
dan tidak mengunggah hasil ke Azure AI Search.

1. Pasang `python -m pip install -e ".[hr,ocr]"`.
2. Lengkapi [setup Document Intelligence F0](docs/azure_services_setup.md#4-siapkan-document-intelligence-f0-untuk-ocr).
   Masukkan endpoint subdomain khusus ke `AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT`
   di `.env` dan masuk dengan `az login`.
3. Dari folder `asisten-hr_azure`, jalankan contoh berikut.

   ```bash
   python -m asisten_hr.document_intelligence "data/raw/Permenaker No. 6 Tahun 2016 - THR.pdf" --pages 5
   ```

   Untuk dua halaman, gunakan `--pages 4 5`. Perintah mencetak jumlah karakter
   dan cuplikan teks dari kedua metode. Nomor sitasi berasal dari PDF asli.
   Hanya halaman yang dipilih dikirim ke Azure, dengan batas ukuran 4 MB
   untuk latihan ini. Gunakan F0 agar pemrosesan mengikuti kuota gratis.
   Latihan menggunakan API Document Intelligence v3.1 karena permintaan
   analisis dengan token pengguna Azure CLI dapat ditolak di v4.

   [Batas Document Intelligence F0](https://learn.microsoft.com/en-us/azure/ai-services/document-intelligence/service-limits?view=doc-intel-3.1.0) · [Laporan masalah autentikasi v4](https://github.com/Azure/azure-sdk-for-js/issues/38322)

## Struktur proyek

- [Arsitektur aplikasi](docs/architecture.md) mengikuti alur PDF, pencarian, dan jawaban.
- [Dokumen referensi](data/raw/README.md) merinci lima PDF regulasi.
- [Data hasil pemrosesan](data/processed/README.md) menjelaskan penyimpanan kutipan dan statistik.
- [Catatan QA](reports/qa/STATUS.md) menjelaskan pengujian aplikasi HR.

`asisten-hr_azure` adalah nama folder, `asisten-hr-azure` adalah nama
distribusi Python, dan `asisten_hr` adalah nama modul impor. Pakai virtual
environment terpisah untuk versi Azure karena kedua versi memakai nama impor
yang sama.
