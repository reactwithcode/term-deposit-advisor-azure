# Urutan Implementasi Asisten Kebijakan HR

Selesaikan [setup layanan Azure](azure_services_setup.md) sebelum menulis
kode. Kerjakan file dalam urutan ini. Gunakan satu PDF THR untuk tes lokal
dan lima PDF publik saat mengisi indeks demo utama.

| Tahap | File | Hasil yang diperiksa |
|---|---|---|
| 1. Siapkan proyek | [pyproject.toml](../pyproject.toml), [.env.example](../.env.example) | Python dapat memasang paket proyek. `.env` diabaikan Git. |
| 2. Ekstrak dokumen | [schemas.py](../src/asisten_hr/schemas.py), [generation.py](../src/asisten_hr/generation.py), [embeddings.py](../src/asisten_hr/embeddings.py), [ingestion.py](../src/asisten_hr/ingestion.py) | Buat konfigurasi endpoint yang dipakai klien Azure. Tokenizer menghitung panjang teks secara lokal. Setiap kutipan PDF punya ID, judul, dan halaman. |
| 3. Indeks dan cari | [vector_store.py](../src/asisten_hr/vector_store.py), [retrieval.py](../src/asisten_hr/retrieval.py) | Azure OpenAI membuat vektor. Azure AI Search menggabungkan teks dan vektor dalam satu pencarian. |
| 4. Buat jawaban | Kembali ke [generation.py](../src/asisten_hr/generation.py) dan [schemas.py](../src/asisten_hr/schemas.py) | Deployment chat mengikuti JSON Schema. ID sitasi berasal dari kutipan yang ditemukan. |
| 5. Susun alur RAG | [pipeline.py](../src/asisten_hr/pipeline.py) | Pertanyaan memicu pencarian sebelum generasi. Hasil tanpa kutipan yang memadai dapat menghasilkan status bukti tidak cukup. |
| 6. Tambahkan antarmuka dan statistik | [app.py](../frontend/app.py), [hr_policy.py](../frontend/hr_policy.py) | Gradio menampilkan sumber jawaban. Pertanyaan CSV yang didukung dihitung di komputer siswa. |
| 7. Coba OCR (opsional) | [document_intelligence.py](../src/asisten_hr/document_intelligence.py) | Bandingkan `pypdf` dengan Document Intelligence F0 dan periksa nomor halaman asli. |

## Uji Lokal Sebelum Mengirim Data ke Azure

Pasang `python -m pip install -e ".[hr,dev]"`. Jalankan dari folder proyek.

```bash
python -m pytest -q tests/test_integration.py
python -m pytest -q
```

Tes pertama membaca PDF THR asli dan memakai klien simulasi untuk Azure.
Periksa bahwa PDF menghasilkan kutipan tentang tenggat pembayaran pada
halaman 5 dan bahwa pencarian hybrid mempertahankan metadata sitasi.

## Uji Azure dengan PDF yang Disetujui

Gunakan endpoint dan nama deployment dari setup Azure, lalu ikuti
[panduan menjalankan aplikasi](../README.md#menjalankan-asisten-kebijakan-hr).
Untuk uji satu PDF, setel `HR_HANDBOOK_PDF` ke PDF THR dan kosongkan
`HR_ADDITIONAL_PDFS`. Pengaturan tersebut menghasilkan indeks khusus korpus THR.
Jika kuota hanya menyisakan satu slot dan hasil akhir akan memakai lima PDF,
gunakan kelima PDF sejak uji Azure pertama.

Aktifkan pengindeksan hanya saat mengisi indeks. Di Gradio, tanyakan
“Kapan THR keagamaan wajib dibayarkan?”. Periksa jawaban dan sumbernya dengan
membaca PDF. Hentikan Gradio dan jalankan kembali dengan pengisian indeks
nonaktif untuk memastikan indeks dapat dipakai ulang.

Setelah CSV berada di folder induk, tanyakan “Umur berapa yang paling banyak
resign?”. Lihat [catatan pengujian](../reports/qa/STATUS.md) untuk pemeriksaan
lengkap.

Untuk tahap 7, ikuti [latihan OCR](../README.md#latihan-ocr-dengan-document-intelligence-f0)
dan cocokkan nomor halaman serta teks dari kedua metode. Tidak diperlukan
slot indeks tambahan untuk latihan ini.
