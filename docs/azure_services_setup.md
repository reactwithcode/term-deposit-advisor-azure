# Siapkan Layanan Azure Sebelum Menulis Kode

Panduan ini menyiapkan akun, layanan, dan izin untuk Asisten HR. Kerjakan tahap
1–3 untuk chatbot RAG. Tambahkan tahap 4 jika kelas akan mencoba OCR PDF.
Setelah pemeriksaan pada tahap 5 selesai, mulai [code-along](hr_student_code_along.md)
atau ikuti [urutan implementasi](hr_implementation_guide.md).
Gunakan akun dan resource milik kelas yang ditunjuk instruktur.

| Yang disiapkan | Pilihan untuk kelas | Biaya |
|---|---|---|
| Microsoft Entra ID | Akun Azure yang sama di portal dan `az login` | Autentikasi yang dipakai aplikasi |
| Azure OpenAI di Microsoft Foundry | `gpt-5-mini` dan `text-embedding-3-small`, masing-masing deployment Global Standard jika tersedia | Input dan output model ditagihkan sesuai pemakaian |
| Azure AI Search | Free selama kuota indeks dan penyimpanan tersedia | Tidak ada tagihan untuk tier Free |
| Azure AI Document Intelligence | Resource mandiri F0 untuk latihan OCR | Kuota F0 berlaku, termasuk batas dua halaman per permintaan |

[Biaya Foundry](https://learn.microsoft.com/en-us/azure/foundry/concepts/manage-costs) · [Batas Azure AI Search](https://learn.microsoft.com/en-us/azure/search/search-limits-quotas-capacity) · [Batas Document Intelligence F0](https://learn.microsoft.com/en-us/azure/ai-services/document-intelligence/service-limits?view=doc-intel-3.1.0)

## 1. Pilih Subscription dan Resource Group

1. Siapkan subscription Azure aktif dan instal [Azure CLI](https://learn.microsoft.com/en-us/cli/azure/install-azure-cli).
   Untuk membuat resource dan memberikan peran IAM, gunakan akun yang memiliki
   izin yang sesuai atau minta instruktur menyiapkannya. Peserta yang hanya memakai
   resource kelas cukup menerima peran data pada layanan yang diperlukan.
2. Masuk dan periksa subscription aktif. Jika nama yang tampil berbeda dari
   subscription kelas, jalankan `az account set --subscription "<nama-atau-id>"`
   lalu ulangi pemeriksaan.

   ```bash
   az login
   az account show --query "{subscription:name,status:state}" --output table
   ```

3. Di [Azure Portal](https://portal.azure.com/), buat atau pilih satu **resource
   group** untuk praktikum. Gunakan region yang mendukung model, tipe deployment,
   dan tier yang akan dipakai. Jika portal melaporkan provider belum terdaftar,
   minta pengelola subscription memeriksa `Microsoft.CognitiveServices` dan
   `Microsoft.Search`. Buka halaman resource group untuk memastikan lokasinya.
4. Sebelum membuat deployment yang ditagihkan, cek harga atau kredit yang
   tersedia. Jika subscription mendukungnya, buat budget dan alert di
   **Cost Management > Budgets**. Alert memberi pemberitahuan dan tidak
   otomatis menghentikan pemakaian.

Saat menambahkan peran pada tahap berikutnya, buka resource yang disebut,
pilih **Access control (IAM) > Add > Add role assignment**, pilih peran, lalu
di **Members** pilih akun Entra yang menjalankan `az login`. Selesaikan dengan
**Review + assign**. Lakukan penetapan di lingkup resource terkait agar akses
tidak meluas ke seluruh subscription.

[Login Azure CLI](https://learn.microsoft.com/en-us/cli/azure/authenticate-azure-cli-interactively) · [Resource provider](https://learn.microsoft.com/en-us/azure/azure-resource-manager/management/resource-providers-and-types) · [Budget dan alert](https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/tutorial-acm-create-budgets)

## 2. Siapkan Azure OpenAI di Microsoft Foundry

1. Di Azure Portal, buat **Azure OpenAI** atau gunakan resource Foundry yang sudah
   disetujui untuk kelas. Pilih subscription dan resource group dari tahap 1.
2. Buka resource tersebut di [Microsoft Foundry](https://ai.azure.com/). Dari
   halaman **Models**, pilih **Deploy > Deploy a base model**. Siapkan dua
   deployment pada resource yang sama.

   | Model | Nama deployment yang disarankan | Pemeriksaan |
   |---|---|---|
   | `gpt-5-mini` | `gpt-5-mini` | Mendukung Chat Completions dan structured outputs dengan JSON Schema. |
   | `text-embedding-3-small` | `text-embedding-3-small` | Menghasilkan embedding 1.536 dimensi untuk skema indeks aplikasi. |

   Pilih **Global Standard** jika tersedia dan diizinkan untuk praktikum.
   Periksa kuota sebelum menyimpan. Jika opsi ini tidak tersedia, bicarakan
   pilihan region atau deployment dengan instruktur sebelum memakai SKU berbayar lain.
3. Di **Access control (IAM)** pada resource Azure OpenAI, berikan peran
   **Cognitive Services OpenAI User** kepada akun yang akan menjalankan
   aplikasi. Untuk deployment yang dikelola di resource Foundry, ikuti
   pengaturan akses model pada resource tersebut.
4. Salin endpoint resource, misalnya
   `https://<nama-resource>.openai.azure.com`, dan catat **nama deployment**
   persis seperti yang tampil. Jika portal memberikan endpoint resource
   `https://<nama-resource>.services.ai.azure.com/openai/v1/`, URL itu juga
   didukung. URL yang berisi `/api/projects/...` adalah endpoint proyek dan
   tidak cocok untuk konfigurasi aplikasi ini.
5. Pastikan kedua deployment berstatus **Succeeded**. Di playground chat,
   kirim satu pertanyaan singkat tanpa data pribadi untuk memeriksa akses.
   Permintaan playground juga memakai token.

[Quickstart Foundry dan deployment model](https://learn.microsoft.com/en-us/azure/foundry/tutorials/quickstart-create-foundry-resources) · [RBAC Azure OpenAI](https://learn.microsoft.com/en-us/azure/foundry-classic/openai/how-to/role-based-access-control) · [Structured outputs](https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/structured-outputs)

## 3. Siapkan Azure AI Search Free

1. Di Azure Portal, buka **Azure AI Search** dan pilih **Create**. Gunakan
   subscription dan resource group yang benar, lalu pilih tier **Free**.
   Microsoft membatasi satu layanan Free per subscription. Jika sudah ada
   layanan yang disetujui instruktur, gunakan layanan tersebut.
2. Pada layanan Search, buka **Settings > Keys** dan aktifkan **Role-based
   access control**. Untuk layanan baru yang khusus kelas, pilih mode berbasis
   peran saja. Pada layanan bersama, pilihan **Both** memungkinkan aplikasi
   ini memakai Entra ID sambil mempertahankan akses klien lain yang memakai kunci.
3. Di **Access control (IAM)**, pasang peran pada lingkup layanan Search.

   | Akun atau tugas | Peran |
   |---|---|
   | Pembuat indeks | **Search Service Contributor** |
   | Pengunggah kutipan | **Search Index Data Contributor** |
   | Pengguna indeks yang sudah lengkap | **Search Index Data Reader** atau **Search Index Data Contributor** |

   Akun yang menjalankan pengisian pertama memerlukan dua peran pertama.
   Pengguna yang hanya menjalankan chatbot dapat memakai **Search Index Data
   Reader**. Peran pengelola resource Azure tidak otomatis memberi akses ke isi indeks.
4. Salin URL layanan dari **Overview**, misalnya
   `https://<nama-search>.search.windows.net`. Di **Indexes**, periksa kuota.
   Tier Free menyediakan maksimal **tiga indeks** dan **50 MB** penyimpanan
   per layanan. Sisakan satu slot untuk korpus kelas. Jika indeks HR untuk
   korpus dan deployment yang sama sudah lengkap, aplikasi akan memakainya ulang.
   Biarkan aplikasi membuat indeks khususnya pada pengisian pertama.

[Azure AI Search Free](https://learn.microsoft.com/en-us/azure/search/search-try-for-free) · [Mode autentikasi](https://learn.microsoft.com/en-us/azure/search/search-security-enable-roles) · [Peran Search](https://learn.microsoft.com/en-us/azure/search/search-security-rbac)

## 4. Siapkan Document Intelligence F0 untuk OCR

1. Di Azure Portal, cari **Document Intelligence**, pilih resource mandiri,
   lalu buat dengan pricing tier **Free F0** di region yang mendukungnya.
   Pilih nama yang menghasilkan subdomain khusus, misalnya
   `https://<nama-ocr>.cognitiveservices.azure.com`. Jika F0 tidak tersedia
   pada subscription atau region tersebut, gunakan resource F0 kelas yang
   sudah tersedia atau lanjutkan materi RAG sampai resource siap.
2. Untuk resource baru khusus latihan, gunakan Microsoft Entra ID dan
   nonaktifkan autentikasi kunci lokal sesuai panduan Microsoft. Jika memakai
   resource bersama, koordinasikan perubahan autentikasi dengan pengelolanya.
   Untuk resource khusus latihan, instruktur dapat menyalin **Resource ID**
   dari portal dan menggunakan Azure CLI.

   ```bash
   az resource patch --ids "<resource-id-document-intelligence-f0>" \
     --api-version 2024-10-01 --properties '{"disableLocalAuth":true}' \
     --query "{sku:sku.name,keyAuthDisabled:properties.disableLocalAuth}" --output table
   ```

   Di **Access control (IAM)**, berikan **Cognitive Services User** pada akun
   yang akan menganalisis PDF.
3. Catat endpoint subdomain khusus dan pastikan SKU **F0**. Pilih satu atau
   dua halaman dari PDF publik untuk uji setelah implementasi. Latihan
   mengirim halaman terpilih ke model `prebuilt-layout` melalui API v3.1
   untuk sesi `az login`. Hasilnya ditampilkan di terminal tanpa ditulis
   ke indeks chatbot.

[Setup Document Intelligence](https://learn.microsoft.com/en-us/azure/ai-services/document-intelligence/quickstarts/get-started-studio) · [Nonaktifkan autentikasi lokal](https://learn.microsoft.com/en-us/azure/ai-services/disable-local-auth) · [Batas F0](https://learn.microsoft.com/en-us/azure/ai-services/document-intelligence/service-limits?view=doc-intel-3.1.0)

## 5. Periksa Konfigurasi dan Catat Nilai untuk Implementasi

Pastikan resource dan kedua deployment siap, peran ditetapkan ke akun yang sama
dengan `az login`, dan kapasitas Search mencukupi. Perubahan IAM dapat
memerlukan beberapa menit sebelum berlaku. Jika akses ditolak, periksa dahulu
akun, endpoint, dan peran yang sesuai dengan operasi.

Instruktur juga dapat memeriksa status dan SKU dengan perintah baca berikut.
Ganti teks di antara tanda `<` dan `>` dengan nama resource serta resource
group yang benar. Jalankan perintah terakhir hanya jika latihan OCR dipakai.

```bash
az cognitiveservices account deployment list -g "<resource-group>" -n "<nama-foundry>" \
  --query "[].{deployment:name,model:properties.model.name,status:properties.provisioningState}" -o table

az search service show -g "<resource-group>" -n "<nama-search>" \
  --query "{layanan:name,tier:sku.name}" -o table

az cognitiveservices account show -g "<resource-group>" -n "<nama-ocr>" \
  --query "{tier:sku.name,status:properties.provisioningState,keyAuthDisabled:properties.disableLocalAuth}" -o table
```

Salin [`.env.example`](../.env.example) menjadi `.env` setelah folder proyek
dibuat. Pertahankan path PDF yang disediakan template. Isi nilai berikut dengan
endpoint dan nama deployment milik kelas. Contoh ini memakai nama deployment
yang disarankan pada tahap 2.

```dotenv
AZURE_OPENAI_ENDPOINT=https://<nama-resource>.openai.azure.com
AZURE_OPENAI_DEPLOYMENT=gpt-5-mini
AZURE_OPENAI_EMBEDDING_DEPLOYMENT=text-embedding-3-small
AZURE_OPENAI_API_KEY=
AZURE_SEARCH_ENDPOINT=https://<nama-search>.search.windows.net
AZURE_SEARCH_ALLOW_INDEXING=false
AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT=https://<nama-ocr>.cognitiveservices.azure.com
RUN_LIVE=false
```

Biarkan `AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT` kosong jika tahap 4 dilewati.
`AZURE_OPENAI_API_KEY` kosong membuat aplikasi memakai Entra ID. Simpan
`.env` di komputer dan periksa bahwa Git mengabaikannya. Setelah implementasi
siap diuji, ikuti [langkah menjalankan aplikasi](../README.md#menjalankan-asisten-kebijakan-hr)
untuk mengaktifkan `RUN_LIVE=true` dan memberi izin pengisian indeks satu kali.

## 6. Periksa Tagihan Setelah Uji Langsung

Di Azure Portal, buka **Cost Management > Cost analysis** dan filter berdasarkan
resource group kelas. Pilih **Actual cost** untuk biaya yang sudah tercatat.
Data biaya dapat tertunda. Penggunaan token dapat terlihat lebih awal di
metrik resource Foundry. Jika resource dipakai bersama, totalnya dapat mencakup
aplikasi lain. Periksa siapa pemilik resource sebelum menghapus apa pun di akhir kelas.

[Memahami data biaya Azure](https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/understand-cost-mgt-data)
