# Data Hasil Pemrosesan Asisten Kebijakan HR

Saat startup, aplikasi membaca [PDF referensi](../raw/README.md) dan
memecahnya menjadi kutipan di memori. Indeks Azure AI Search menyimpan kutipan,
metadata halaman, dan embedding Azure OpenAI. Perubahan korpus menghasilkan
nama indeks baru. Pengisian indeks baru memerlukan
`AZURE_SEARCH_ALLOW_INDEXING=true` dan kapasitas indeks yang tersedia.

Unduh [CSV IBM HR Analytics](https://www.kaggle.com/datasets/pavansubhasht/ibm-hr-analytics-attrition-dataset)
dan simpan `WA_Fn-UseC_-HR-Employee-Attrition.csv` di folder induk
`asisten-hr_azure`. Aplikasi membaca file itu di komputer pengguna
saat pertanyaan statistik diajukan.

Folder ini tersedia untuk hasil ekstraksi yang ingin disimpan secara manual.
Latihan Document Intelligence F0 menampilkan perbandingan di terminal.
Lihat [arsitektur aplikasi](../../docs/architecture.md) untuk alur lengkap.
