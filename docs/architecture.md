# Arsitektur Asisten Kebijakan HR

Aplikasi punya dua jalur. Pertanyaan regulasi memakai RAG, yaitu mencari
kutipan dan memasukkannya ke prompt sebelum model menjawab. Pertanyaan
statistik yang didukung dihitung dari CSV di komputer pengguna. Untuk membuat
resource dan mengatur akses, ikuti [setup layanan Azure](azure_services_setup.md).

## Saat aplikasi dimulai

1. [`frontend/hr_policy.py`](../frontend/hr_policy.py) membaca konfigurasi `.env`
   dan memilih PDF yang akan diindeks.
2. [`ingestion.py`](../src/asisten_hr/ingestion.py) membaca PDF dengan `pypdf`
   dan memecah teks secara lokal. Kutipan menyimpan ID, judul, dan halaman PDF asli.
3. [`vector_store.py`](../src/asisten_hr/vector_store.py) menentukan nama indeks
   dari isi kutipan, versi skema, dan deployment embedding. Pada pengisian awal
   yang diaktifkan secara eksplisit, [`embeddings.py`](../src/asisten_hr/embeddings.py)
   memakai `text-embedding-3-small` untuk membuat vektor 1.536 dimensi. Aplikasi
   mengunggah teks, metadata, dan vektor ke Azure AI Search.
4. Startup berikutnya memeriksa bahwa indeks lengkap dan memakainya ulang.
   Azure AI Search menggunakan sesi Entra dari `az login`. Azure OpenAI juga
   menggunakan sesi tersebut saat variabel kunci API kosong.

## Saat peserta mengirim pertanyaan

```text
Gradio → answer_policy()
  Regulasi → ask() → embedding pertanyaan di Azure OpenAI
                  → cari kutipan secara hybrid di Azure AI Search
                  → kirim pertanyaan dan kutipan ke gpt-5-mini di Foundry
                  → validasi bentuk jawaban dan ID sitasi
  Statistik attrition → baca CSV lokal → hitung agregat
  Hasil → render_result() → tampilkan jawaban di Gradio
```

[`pipeline.ask()`](../src/asisten_hr/pipeline.py) menjalankan jalur regulasi.
Pencarian menggabungkan kecocokan kata kunci dengan kemiripan vektor dan
mengembalikan hingga delapan kutipan. Model menyusun jawaban
berdasarkan kutipan tersebut, lalu [`schemas.py`](../src/asisten_hr/schemas.py)
memastikan ID sitasi berasal dari hasil pencarian. Kecocokan ID dapat
diperiksa otomatis. Kesesuaian isi jawaban dengan kutipan perlu diperiksa
dengan membaca sumber. Jika pencarian tidak menemukan kutipan, aplikasi
langsung menyatakan bukti tidak cukup.

Jalur statistik memakai kata kunci untuk memilih perhitungan yang tersedia.
Jumlah per usia dan perbandingan menurut median usia atau pendapatan dihitung
dari CSV saat pertanyaan diajukan. Jalur ini tidak memanggil Azure AI Search atau Microsoft Foundry.

## Latihan OCR terpisah

[`document_intelligence.py`](../src/asisten_hr/document_intelligence.py)
mengirim satu atau dua halaman terpilih ke model `prebuilt-layout` pada
Document Intelligence F0 dan membandingkan hasilnya dengan ekstraksi lokal.
Kedua hasil memakai nomor halaman PDF asli. Perintah dijalankan tersendiri
dan hanya menampilkan hasil perbandingan di terminal.

## Belajar dari kode

[Urutan implementasi](hr_implementation_guide.md) memandu peserta dari ekstraksi
PDF lokal sampai uji langsung Azure.
