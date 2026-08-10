# 📚 Technical Documentation — ERP Automation Suite

**ERP Automation Suite V9.3 Ultimate**

Dokumen ini menjelaskan arsitektur sistem, workflow automation, struktur modul, mekanisme OCR dan audit, format data, serta panduan maintenance dan troubleshooting.

---

## 📑 Daftar Isi

* [1. Overview](#1-overview)
* [2. Arsitektur Sistem](#2-arsitektur-sistem)
* [3. Alur Kerja Utama](#3-alur-kerja-utama)

  * [Single Transaction](#31-single-transaction)
  * [Audit Only](#32-audit-only)
  * [Batch Mode](#33-batch-mode)
* [4. Struktur Project](#4-struktur-project)
* [5. Penjelasan Modul](#5-penjelasan-modul)

  * [Executor](#51-executor)
  * [Auditor](#52-auditor)
  * [Web Server](#53-web-server)
  * [Store Selector](#54-store-selector)
  * [Batch Manager](#55-batch-manager)
  * [Calibrator](#56-calibrator)
* [6. OCR & Computer Vision](#6-ocr--computer-vision)
* [7. Audit & Calculation Engine](#7-audit--calculation-engine)
* [8. Database & Configuration](#8-database--configuration)
* [9. Conditional Pricing](#9-conditional-pricing)
* [10. Error Handling](#10-error-handling)
* [11. Maintenance](#11-maintenance)
* [12. Troubleshooting](#12-troubleshooting)
* [13. Development Notes](#13-development-notes)

---

# 1. Overview

ERP Automation Suite adalah aplikasi **RPA (Robotic Process Automation)** berbasis Python yang dirancang untuk mengotomatisasi proses input dan validasi transaksi pada aplikasi ERP Desktop.

Sistem menggabungkan beberapa teknologi:

| Teknologi     | Fungsi                                  |
| ------------- | --------------------------------------- |
| Python        | Core application                        |
| PyAutoGUI     | Mouse & keyboard automation             |
| OpenCV        | Computer Vision / image processing      |
| Tesseract OCR | Membaca teks dari layar                 |
| Flask         | Local Web Dashboard                     |
| JSON          | Penyimpanan konfigurasi dan master data |
| Excel         | Import master data                      |

Arsitektur aplikasi dibagi menjadi dua fase utama:

```text
┌─────────────────────────────────────────┐
│          ERP AUTOMATION SUITE           │
└───────────────────┬─────────────────────┘
                    │
          ┌─────────┴─────────┐
          │                   │
          ▼                   ▼
┌───────────────────┐ ┌───────────────────┐
│    PHASE 1        │ │     PHASE 2       │
│   INPUT LOGIC     │ │    AUDIT LOGIC    │
├───────────────────┤ ├───────────────────┤
│ PyAutoGUI         │ │ OpenCV            │
│ Mouse             │ │ Tesseract OCR     │
│ Keyboard          │ │ Image Processing  │
│ ERP Interaction   │ │ Calculation       │
└───────────────────┘ └───────────────────┘
```

### Phase 1 — Input Logic

Mengendalikan aplikasi ERP menggunakan:

* Mouse.
* Keyboard.
* Koordinat layar.
* Konfigurasi step.
* Custom delay.

Komponen utama:

```text
Executor
```

### Phase 2 — Audit Logic

Membaca kondisi layar dan melakukan validasi menggunakan:

* Screenshot.
* OpenCV.
* Image preprocessing.
* Tesseract OCR.
* Master data.
* Calculation engine.

Komponen utama:

```text
Auditor
```

---

# 2. Arsitektur Sistem

Secara konseptual, sistem terdiri dari beberapa layer:

```text
                    ┌───────────────────┐
                    │      main.py      │
                    │ Application Entry │
                    └─────────┬─────────┘
                              │
              ┌───────────────┼───────────────┐
              │               │               │
              ▼               ▼               ▼
       ┌────────────┐  ┌────────────┐  ┌────────────┐
       │  Executor  │  │  Auditor   │  │   Batch    │
       │  Phase 1   │  │  Phase 2   │  │  Manager   │
       └─────┬──────┘  └─────┬──────┘  └─────┬──────┘
             │               │               │
             ▼               ▼               ▼
       ┌────────────┐  ┌────────────┐  ┌────────────┐
       │  PyAutoGUI │  │ OpenCV/OCR │  │   Store    │
       │            │  │            │  │  Selector  │
       └────────────┘  └─────┬──────┘  └────────────┘
                             │
                             ▼
                    ┌─────────────────┐
                    │  Master Data    │
                    │     JSON        │
                    └─────────────────┘

                    ┌─────────────────┐
                    │  Flask Web UI   │
                    │  Management     │
                    └─────────────────┘
```

`main.py` berfungsi sebagai orchestration layer yang menghubungkan seluruh komponen.

---

# 3. Alur Kerja Utama

## 3.1 Single Transaction

Single Transaction merupakan workflow utama untuk satu transaksi.

### Flow

```text
START
  │
  ▼
Load Configuration
  │
  ▼
Select Store
  │
  ▼
Execute Phase 1
  │
  ├── Click Dropdown
  ├── Select Customer
  ├── Add Sales Order
  ├── Input Item
  └── Input Quantity / Pricing
  │
  ▼
Phase Gap
  │
  ▼
Start Audit
  │
  ├── Screenshot
  ├── Detect Active Row
  ├── OCR Item
  ├── OCR Qty
  ├── OCR Price
  └── OCR Discount
  │
  ▼
Calculation Engine
  │
  ▼
Compare With ERP
  │
  ├───────────────┐
  │               │
  ▼               ▼
VALID           INVALID
  │               │
  ▼               ▼
Save            Reset
(F3)            Form
  │               │
  ▼               ▼
DONE        audit_rejects.csv
```

### Detail Workflow

1. `Executor` membaca `PHASE_1_STEPS`.
2. Executor menjalankan setiap step secara berurutan.
3. Mouse dan keyboard dikontrol menggunakan PyAutoGUI.
4. Setiap step dapat menggunakan `custom_delay`.
5. Setelah Phase 1 selesai, sistem menunggu `phase_gap`.
6. `Auditor` mengambil screenshot layar.
7. OpenCV mencari area/baris transaksi.
8. OCR membaca data transaksi.
9. Data OCR dinormalisasi.
10. Item dicocokkan dengan `master_data.json`.
11. Harga dan diskon dihitung ulang.
12. Hasil perhitungan dibandingkan dengan nilai pada ERP.
13. Jika valid, bot melakukan Save.
14. Jika tidak valid, bot melakukan reset dan mencatat rejection.

### Validation Tolerance

Validasi menggunakan batas toleransi:

```text
|Calculated Total - ERP Total| < Rp 100
```

Jika selisih berada di bawah tolerance, transaksi dianggap valid.

Jika melebihi tolerance:

```text
Transaction → REJECT
```

dan informasi error dicatat ke:

```text
audit_rejects.csv
```

---

## 3.2 Audit Only

Mode Audit Only digunakan ketika transaksi sudah berada di layar ERP dan sistem hanya perlu melakukan validasi.

```text
ERP Transaction
      │
      ▼
Screenshot
      │
      ▼
OpenCV Detection
      │
      ▼
OCR Extraction
      │
      ▼
Master Data Matching
      │
      ▼
Recalculate
      │
      ▼
Validation
   ┌──┴──┐
   │     │
 VALID INVALID
   │     │
   ▼     ▼
 Save   Reject
```

Mode ini tidak menjalankan seluruh proses input dari awal.

---

## 3.3 Batch Mode

Batch Mode digunakan untuk memproses banyak toko secara berurutan.

### Flow

```text
Load stores.json
      │
      ▼
Filter Active Stores
      │
      ▼
Store Selector
      │
      ▼
Find Store
  ┌───┴────┐
  │        │
Found    Not Found
  │        │
  │        ▼
  │      Skip
  │
  ▼
Single Transaction
      │
      ▼
Audit Result
  ┌───┴──────┐
  │          │
Success    Failed
  │          │
  ▼          ▼
Reset      Strike +1
  │          │
  │       Strike >= 3
  │          │
  │          ▼
  │        Skip Store
  │
  └──────► Next Store
```

### Store Cycling

`StoreSelector` mencoba mencari toko pada dropdown ERP.

Jika toko belum ditemukan, selector melakukan cycling sampai batas percobaan tertentu.

Default:

```text
Maximum Attempts = 25
```

Jika toko tidak ditemukan setelah 25 percobaan:

```text
Store → SKIPPED
```

---

# 4. Struktur Project

Struktur project secara umum:

```text
erp-automation/
│
├── main.py
├── generate_master.py
├── setup_win_auto.bat
├── requirements.txt
│
├── core/
│   ├── executor.py
│   ├── auditor.py
│   ├── web_server.py
│   ├── batch_manager.py
│   ├── store_selector.py
│   ├── calibrator.py
│   ├── calibrator_v2.py
│   └── ...
│
├── config/
│   ├── steps_config.py
│   ├── coordinates.json
│   └── ...
│
├── backups/
│   └── master_data_*.json
│
├── logs/
│   ├── *.log
│   └── screenshots/
│
├── debug_images/
│   └── *.png
│
├── master_data.json
├── stores.json
├── audit_rejects.csv
└── README.md
```

> Struktur aktual dapat berubah mengikuti perkembangan versi aplikasi.

---

# 5. Penjelasan Modul

## 5.1 `executor.py`

`Executor` bertanggung jawab terhadap seluruh interaksi fisik dengan aplikasi ERP.

Teknologi utama:

```text
PyAutoGUI
```

### Tanggung Jawab

* Click.
* Double click.
* Keyboard input.
* Hotkey.
* Mouse movement.
* Menjalankan sequence.
* Reset form.
* Mengontrol delay.

### Configuration

Executor membaca koordinat dari:

```text
config/coordinates.json
```

dan step definition dari:

```text
config/steps_config.py
```

### Custom Delay

Setiap step dapat memiliki delay khusus:

```python
{
    "id": "4_btn_add_customer",
    "action": "click",
    "msg": "Klik Tombol Add Customer",
    "custom_delay": 3.0
}
```

Jika `custom_delay` tidak diberikan, sistem menggunakan default delay.

### Reset Sequence

Ketika terjadi error, Executor dapat menjalankan:

```text
run_reset_sequence()
```

Tujuannya mengembalikan ERP ke kondisi yang siap menerima transaksi berikutnya.

---

# 5.2 `auditor.py`

`Auditor` merupakan komponen utama untuk validasi transaksi.

Tugas utama Auditor:

1. Mengambil screenshot.
2. Mendeteksi area transaksi.
3. Melakukan preprocessing image.
4. Menjalankan OCR.
5. Membersihkan hasil OCR.
6. Mencocokkan item.
7. Mengambil harga referensi.
8. Menghitung ulang transaksi.
9. Membandingkan hasil dengan ERP.

---

## 5.2.1 Image Preprocessing

OCR sangat bergantung pada kualitas gambar.

Pipeline secara umum:

```text
Screenshot
    │
    ▼
Crop Region
    │
    ▼
Resize / Upscale
    │
    ▼
Grayscale
    │
    ▼
Threshold
    │
    ▼
Noise Removal
    │
    ▼
Table Line Removal
    │
    ▼
OCR
```

Preprocessing dapat digunakan untuk:

* Mengubah gambar menjadi grayscale.
* Memperbesar teks.
* Mengurangi noise.
* Menghilangkan garis tabel.
* Meningkatkan kontras.

---

## 5.2.2 OCR Normalization

Hasil OCR tidak selalu sempurna.

Contoh:

```text
OCR:
ALUMUN1UM BLINDS

Master:
ALUMUNIUM BLINDS
```

Sistem melakukan normalisasi sebelum matching.

Contoh karakter yang dapat dinormalisasi:

```text
8 → B
0 → O
1 → I
```

Tujuannya bukan mengubah data asli, tetapi meningkatkan kemungkinan pencocokan antara OCR dan master data.

---

## 5.2.3 String Matching

Auditor menggunakan kombinasi:

* Normalisasi string.
* Exact matching.
* Fuzzy matching.
* `difflib`.

Secara konseptual:

```text
OCR Text
   │
   ▼
Normalize
   │
   ▼
Exact Match?
 ┌─┴─┐
Yes  No
 │    │
 ▼    ▼
Use  Fuzzy Match
      │
      ▼
   Confidence
      │
      ▼
 Best Candidate
```

---

## 5.2.4 Interactive Add

Jika item tidak ditemukan pada master data, sistem dapat melakukan pause dan meminta user memasukkan informasi yang diperlukan melalui terminal.

Contoh workflow:

```text
Unknown Item
     │
     ▼
Pause Bot
     │
     ▼
Ask User
     │
     ├── Price
     ├── Discount
     └── Item Type
     │
     ▼
Continue Audit
```

---

# 5.3 `web_server.py`

`web_server.py` menjalankan dashboard lokal menggunakan Flask.

Web server berjalan pada background thread sehingga dapat digunakan bersamaan dengan aplikasi utama.

### Komponen Dashboard

#### Store Manager

Digunakan untuk:

* Menambah toko.
* Menghapus toko.
* Mengaktifkan toko.
* Menonaktifkan toko.
* Memilih toko yang akan digunakan Batch Mode.

#### Master Data Manager

Digunakan untuk:

* Melihat master data.
* Mencari barang.
* Mengubah harga.
* Mengubah diskon.
* Mengubah tipe barang.
* Melakukan batch update.

#### Rules Manager

Digunakan untuk mengelola conditional pricing.

Contoh:

```text
Item contains "ALUMUNIUM"
       │
       ▼
Check m²
       │
       ▼
m² <= 2
       │
       ▼
Multiply Price × 0.5
```

---

# 5.4 `store_selector.py`

`StoreSelector` bertanggung jawab mencari dan memilih toko pada dropdown ERP.

### Mekanisme

```text
Target Store
     │
     ▼
Open Dropdown
     │
     ▼
Type / Navigate
     │
     ▼
Check Current Selection
     │
  ┌──┴──┐
  │     │
Match  No Match
  │     │
  ▼     ▼
Done   Cycle
         │
         ▼
      Attempt +1
         │
         ▼
     Attempt < 25?
```

Jika jumlah percobaan mencapai batas:

```text
Store → SKIP
```

---

# 5.5 `batch_manager.py`

`BatchManager` mengatur workflow antar toko.

Tanggung jawab utama:

* Membaca `stores.json`.
* Memfilter toko aktif.
* Menjalankan Store Selector.
* Menjalankan transaction workflow.
* Menghitung strike.
* Melakukan skip terhadap toko bermasalah.
* Melanjutkan ke toko berikutnya.

---

## Strike System

Setiap kegagalan transaksi meningkatkan counter:

```text
Strike = Strike + 1
```

Jika:

```text
Strike >= 3
```

maka toko dianggap bermasalah dan dilewati.

Contoh:

```text
Store A
│
├── Transaction 1 → FAIL → Strike 1
├── Transaction 2 → FAIL → Strike 2
├── Transaction 3 → FAIL → Strike 3
│
└── STORE SKIPPED
```

Tujuannya mencegah bot terjebak terus-menerus pada toko yang mengalami masalah.

---

# 5.6 `calibrator.py` & `calibrator_v2.py`

Calibrator digunakan untuk menyesuaikan automation terhadap layout ERP pada komputer tertentu.

## `calibrator.py`

Digunakan untuk Phase 1.

Merekam koordinat:

* Button.
* Dropdown.
* Checkbox.
* Input field.
* Elemen UI lainnya.

Output utamanya digunakan oleh:

```text
config/coordinates.json
```

## `calibrator_v2.py`

Digunakan untuk Phase 2.

Digunakan untuk menentukan:

* Area tabel.
* Batas kolom.
* Area footer.
* Region OCR.
* Padding OCR.

---

# 6. OCR & Computer Vision

OCR merupakan bagian penting karena bot tidak hanya melakukan click automation, tetapi juga harus memahami informasi yang tampil di layar.

## Detection Pipeline

```text
ERP Screen
    │
    ▼
Screenshot
    │
    ▼
OpenCV
    │
    ├── Detect Table
    ├── Detect Active Row
    └── Determine Regions
    │
    ▼
Crop OCR Areas
    │
    ▼
Preprocessing
    │
    ▼
Tesseract
    │
    ▼
Raw OCR Result
    │
    ▼
Normalization
    │
    ▼
Structured Data
```

### Active Row Detection

Auditor dapat menggunakan informasi visual pada ERP, seperti warna baris aktif, untuk menentukan baris transaksi yang sedang diproses.

Secara konsep:

```text
┌─────────────────────────────────────┐
│ Item 1                              │
├─────────────────────────────────────┤
│ Item 2                              │
├═════════════════════════════════════┤
│ ACTIVE ROW                          │
├═════════════════════════════════════┤
│ Item 4                              │
└─────────────────────────────────────┘
```

OpenCV digunakan untuk mendeteksi area tersebut sebelum OCR dilakukan.

---

# 7. Audit & Calculation Engine

Auditor tidak hanya membaca angka dari layar, tetapi juga melakukan perhitungan ulang.

Data yang dapat divalidasi meliputi:

```text
Quantity
Price
Discount 1
Discount 2
Discount 3
Discount 4
Net Price
PPN
Total
```

---

## 7.1 Multi-Level Discount

Sistem mendukung hingga 4 level diskon.

Contoh:

```text
Base Price
    │
    ▼
Discount 1
    │
    ▼
Discount 2
    │
    ▼
Discount 3
    │
    ▼
Discount 4
    │
    ▼
Net Price
```

Diskon bertingkat dihitung secara sequential, bukan dijumlahkan secara langsung.

---

## 7.2 Price Validation

Jika item memiliki:

```json
"price_validation": true
```

maka harga pada ERP akan dibandingkan dengan harga referensi pada master data.

Jika tidak sesuai, transaksi dapat dianggap invalid tergantung konfigurasi audit.

---

## 7.3 Netto Item

Item tertentu dapat ditandai:

```json
"is_netto": true
```

yang menunjukkan bahwa harga item menggunakan mekanisme netto sesuai konfigurasi aplikasi.

---

# 8. Database & Configuration

Sistem menggunakan file-based storage berbasis JSON untuk data konfigurasi dan master.

---

## 8.1 `master_data.json`

Berisi:

* Master item.
* Harga referensi.
* Default discount.
* Status price validation.
* Tipe netto.
* Service item.
* Conditional pricing rules.

Contoh:

```json
{
    "items": {
        "ALUMUNIUM BLINDS": {
            "base_price": 522523.0,
            "default_discs": [
                45.0,
                10.0,
                10.0,
                0.0
            ],
            "price_validation": true,
            "is_netto": false
        }
    },
    "rules": {
        "service_items": [
            "BIAYA",
            "ONGKOS"
        ],
        "conditional_pricing": [
            {
                "contains": "ALUMUNIUM",
                "check_field": "m2",
                "operator": "<=",
                "threshold": 2.0,
                "action": "multiply_price",
                "factor": 0.5
            }
        ]
    }
}
```

---

## 8.2 `stores.json`

Menyimpan daftar toko yang digunakan oleh Batch Mode.

Contoh struktur:

```json
{
    "stores": [
        {
            "name": "TOKO A",
            "active": true
        },
        {
            "name": "TOKO B",
            "active": false
        }
    ]
}
```

Hanya toko dengan:

```text
active = true
```

yang diproses oleh Batch Manager.

---

## 8.3 `config/steps_config.py`

Mendefinisikan urutan automation pada Phase 1.

Contoh:

```python
{
    "id": "4_btn_add_customer",
    "action": "click",
    "msg": "Klik Tombol Add Customer",
    "custom_delay": 3.0
}
```

### Parameter Umum

| Parameter      | Fungsi            |
| -------------- | ----------------- |
| `id`           | Identifier step   |
| `action`       | Jenis action      |
| `msg`          | Deskripsi step    |
| `custom_delay` | Delay khusus step |

`custom_delay` bersifat opsional.

Jika tidak diberikan, sistem menggunakan delay default.

---

## 8.4 `coordinates.json`

Menyimpan koordinat layar yang digunakan Executor.

Contoh:

```json
{
    "btn_add_customer": {
        "x": 500,
        "y": 300
    }
}
```

Koordinat sangat bergantung pada environment komputer.

---

# 9. Conditional Pricing

Conditional Pricing memungkinkan sistem menentukan harga berdasarkan kondisi tertentu.

Format rule secara umum:

```text
IF condition
THEN action
```

Contoh:

```json
{
    "contains": "ALUMUNIUM",
    "check_field": "m2",
    "operator": "<=",
    "threshold": 2.0,
    "action": "multiply_price",
    "factor": 0.5
}
```

Rule tersebut dapat dibaca sebagai:

```text
Jika nama item mengandung "ALUMUNIUM"
dan nilai m² <= 2

maka:

Harga × 0.5
```

### Operator

Rules Manager mendukung operator seperti:

```text
<=
>=
<
>
==
```

Operator yang tersedia dapat berkembang mengikuti implementasi `auditor.py`.

---

# 10. Error Handling

Automation harus mampu menangani kondisi tidak normal tanpa membuat proses berhenti secara keseluruhan.

## Error Categories

### 10.1 Store Not Found

Jika toko tidak ditemukan setelah maximum cycling:

```text
STORE → SKIP
```

### 10.2 OCR Failure

Jika OCR gagal membaca informasi:

```text
OCR Failure
    │
    ▼
Retry / Debug
    │
    ▼
Audit Reject
```

Gambar debug dapat disimpan untuk analisis.

### 10.3 Unknown Item

Jika item tidak ditemukan:

```text
Unknown Item
     │
     ▼
Interactive Add
     │
     ▼
User Input
     │
     ▼
Continue
```

### 10.4 Audit Reject

Jika hasil kalkulasi tidak sesuai:

```text
Audit Reject
     │
     ├── Reset ERP
     └── Write audit_rejects.csv
```

---

# 11. Maintenance

## 11.1 Recalibration

Kalibrasi ulang diperlukan jika terjadi perubahan:

* Resolusi layar.
* Display scaling.
* Posisi window ERP.
* Ukuran window.
* Layout aplikasi ERP.
* Posisi button.

Jalankan:

```text
main.py
    │
    └── [3] KALIBRASI
```

---

## 11.2 Master Data Update

Master data dapat diperbarui melalui:

```text
[4] UPDATE MASTER DATA
```

atau melalui:

```text
WEB DASHBOARD
```

Sebelum update, sistem akan membuat backup.

Pastikan folder berikut tidak dihapus:

```text
backups/
```

---

## 11.3 Log Maintenance

Periksa folder:

```text
logs/
```

ketika terjadi masalah.

Informasi yang berguna antara lain:

* Timestamp.
* Transaction state.
* Error message.
* OCR result.
* Screenshot error.

---

## 11.4 Debug Images

Ketika troubleshooting OCR, periksa:

```text
debug_images/
```

Gambar preprocessing dapat membantu menentukan apakah masalah berasal dari:

* Crop area.
* Padding.
* Resolusi.
* Threshold.
* Font.
* Posisi teks.

---

# 12. Troubleshooting

## Bot Sering Salah Klik

### Gejala

Bot mengklik posisi yang salah atau tidak menemukan button.

### Kemungkinan Penyebab

* Resolusi berubah.
* Windows scaling berubah.
* Window ERP bergeser.
* Koordinat lama sudah tidak relevan.

### Solusi

Jalankan:

```text
[3] KALIBRASI
```

Kemudian rekam ulang koordinat.

---

## OCR Salah Membaca Angka

### Gejala

Contoh:

```text
OCR membaca:
1 → I
0 → O
8 → B
```

### Solusi

Periksa:

```text
debug_images/
```

Pastikan:

* Teks tidak terpotong.
* Crop region benar.
* Padding cukup.
* Image preprocessing menghasilkan teks yang jelas.

Jika diperlukan, sesuaikan:

```text
ocr_padding
```

melalui konfigurasi Phase 2.

---

## OCR Tidak Menemukan Item

### Kemungkinan Penyebab

* Nama item berbeda dari master.
* OCR menghasilkan typo.
* Master data belum memiliki item.
* Threshold fuzzy matching terlalu ketat.

### Solusi

1. Periksa raw OCR.
2. Periksa hasil normalization.
3. Periksa `master_data.json`.
4. Gunakan Interactive Add jika tersedia.

---

## Web Dashboard Tidak Bisa Dibuka

### Gejala

Browser tidak dapat mengakses dashboard.

### Pemeriksaan

Pastikan Flask server berhasil berjalan.

Default:

```text
http://127.0.0.1:5000
```

Kemudian periksa apakah port `5000` sedang digunakan aplikasi lain.

Jika server crash:

```text
Ctrl + C
```

kemudian jalankan aplikasi kembali.

---

## Master Data Hilang Setelah Update

Jangan langsung melakukan overwrite ulang.

Periksa:

```text
backups/
```

Cari backup berdasarkan timestamp.

Contoh:

```text
backups/
└── master_data_20250115_143022.json
```

Gunakan file backup yang sesuai untuk melakukan recovery.

---

## Batch Mode Berhenti pada Satu Toko

Periksa:

```text
Strike Count
```

Jika mencapai:

```text
3 Strikes
```

sistem memang dirancang untuk melakukan skip terhadap toko tersebut.

Periksa juga:

* `logs/`
* `audit_rejects.csv`
* Screenshot error.
* Kondisi ERP pada toko tersebut.

---

# 13. Development Notes

## Prinsip Pengembangan

Modul sebaiknya tetap memiliki tanggung jawab yang terpisah.

```text
main.py
   │
   ├── Orchestration
   │
   ├── Executor
   │      └── UI Automation
   │
   ├── Auditor
   │      └── OCR / Calculation
   │
   ├── BatchManager
   │      └── Multi-store Workflow
   │
   ├── StoreSelector
   │      └── Store Selection
   │
   └── WebServer
          └── Data Management
```

Hindari memasukkan seluruh business logic ke `main.py`.

---

## Configuration vs Logic

Konfigurasi sebaiknya tetap berada di:

```text
config/
```

sedangkan logic aplikasi berada di:

```text
core/
```

Contoh:

```text
GOOD:

config/
└── steps_config.py

core/
└── executor.py
```

Tujuannya agar perubahan koordinat atau delay tidak membutuhkan perubahan pada logic utama.

---

## Adding a New Automation Step

Untuk menambahkan step baru:

1. Tentukan action.
2. Rekam koordinat menggunakan calibrator.
3. Tambahkan step ke `steps_config.py`.
4. Tentukan `custom_delay` jika diperlukan.
5. Test pada environment non-production.
6. Jalankan workflow secara manual.
7. Pastikan reset sequence tetap aman jika step gagal.

Contoh:

```python
{
    "id": "new_step",
    "action": "click",
    "msg": "Klik tombol baru",
    "custom_delay": 1.5
}
```

---

## Adding a New Pricing Rule

Tambahkan rule pada bagian:

```text
master_data.json
└── rules
    └── conditional_pricing
```

Contoh:

```json
{
    "contains": "ALUMUNIUM",
    "check_field": "m2",
    "operator": "<=",
    "threshold": 2.0,
    "action": "multiply_price",
    "factor": 0.5
}
```

Pastikan rule telah diuji dengan beberapa skenario sebelum digunakan pada transaksi production.

---

# 14. Operational Safety

Karena aplikasi berinteraksi langsung dengan software ERP dan dapat melakukan perubahan transaksi secara otomatis, testing harus dilakukan secara bertahap.

### Recommended Testing Flow

```text
Development
     │
     ▼
Manual Test
     │
     ▼
Audit Only
     │
     ▼
Single Transaction
     │
     ▼
Small Batch
     │
     ▼
Production Batch
```

Hindari langsung menjalankan Batch Mode dalam jumlah besar setelah melakukan perubahan pada:

* Executor.
* Coordinates.
* Auditor.
* Pricing Rules.
* Master Data.
* OCR preprocessing.

---

# 15. Emergency Stop

## Soft Stop

Tekan:

```text
F9
```

Bot akan menghentikan proses setelah kondisi transaksi saat ini memungkinkan untuk dihentikan dengan aman.

## Hard Stop

Gerakkan cursor ke:

```text
(0, 0)
```

Digunakan sebagai emergency kill switch.

> ⚠️ Hard Stop dapat menghentikan automation ketika ERP berada pada kondisi intermediate. Setelah hard stop, selalu periksa kondisi transaksi secara manual sebelum menjalankan bot kembali.

---

# 16. Data Flow Summary

Secara keseluruhan:

```text
                ┌──────────────┐
                │ stores.json  │
                └──────┬───────┘
                       │
                       ▼
                ┌──────────────┐
                │ BatchManager │
                └──────┬───────┘
                       │
                       ▼
                ┌──────────────┐
                │StoreSelector │
                └──────┬───────┘
                       │
                       ▼
                ┌──────────────┐
                │   Executor   │
                │   Phase 1    │
                └──────┬───────┘
                       │
                       ▼
                  ERP Desktop
                       │
                       ▼
                ┌──────────────┐
                │   Auditor    │
                │   Phase 2    │
                └──────┬───────┘
                       │
             ┌─────────┴─────────┐
             ▼                   ▼
      ┌──────────────┐    ┌──────────────┐
      │ Master Data  │    │ OCR / OpenCV │
      └──────┬───────┘    └──────┬───────┘
             │                   │
             └─────────┬─────────┘
                       ▼
                ┌──────────────┐
                │ Calculation  │
                │   Engine     │
                └──────┬───────┘
                       │
                       ▼
                  Validation
                  ┌────┴────┐
                  │         │
                VALID     INVALID
                  │         │
                  ▼         ▼
                SAVE      REJECT
                            │
                  ┌─────────┴─────────┐
                  ▼                   ▼
          audit_rejects.csv       logs/
```

---

# 17. Version Information

Current documentation target:

```text
ERP Automation Suite V9.3 Ultimate
```

Dokumentasi ini mengikuti arsitektur dan fitur yang tersedia pada release **V9.3 Ultimate**.

Untuk perubahan fitur antar versi, lihat:

```text
CHANGELOG.md
```

---

## 👨‍💻 Author

**Bayu A.K.A Ryu**

ERP Automation Suite — V9.3 Ultimate

---

> **Internal Technical Documentation**
>
> Dokumentasi ini ditujukan untuk developer, maintainer, dan operator yang bertanggung jawab terhadap deployment serta maintenance ERP Automation Suite.
