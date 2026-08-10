# 🤖 ERP AUTOMATION SUITE V9.3 (Ultimate)

**ERP Automation Suite** adalah bot **RPA (Robotic Process Automation)** untuk mengotomatisasi proses input, audit, dan pengelolaan transaksi pada aplikasi ERP Desktop.

Dilengkapi dengan **OCR, Smart Selector, Batch Processing, Conditional Pricing**, serta **Web Dashboard lokal** untuk mempermudah pengelolaan master data dan transaksi.

---

## ✨ Fitur Utama

### 🎯 Smart Selector

Otomatis mencari dan memilih toko pada dropdown ERP.

* Mendukung cycling antar pilihan.
* Memiliki mekanisme early bailout.
* Mengurangi kebutuhan input manual.

### 👁️ Auto-Audit — "Mata Elang"

Membaca informasi transaksi langsung dari layar menggunakan **OCR (Optical Character Recognition)**.

Sistem dapat melakukan:

* Perhitungan ulang total transaksi.
* Validasi PPN.
* Validasi diskon.
* Mendukung diskon bertingkat hingga 4 level.
* Mendeteksi ketidaksesuaian sebelum transaksi disimpan.

Tujuannya adalah mengurangi risiko **human error** pada proses input transaksi.

### 🏭 Batch Mode — Multi Store

Menjalankan antrean transaksi untuk beberapa toko secara berurutan.

Dilengkapi dengan:

* Sistem antrean transaksi.
* Mekanisme **Strike / Skip** ketika terjadi error.
* Proses otomatis antar toko.
* Recovery terhadap transaksi yang bermasalah.

### 🌐 Web Dashboard — On Demand

Dashboard berbasis web menggunakan **Flask + Bootstrap** yang dapat dijalankan ketika diperlukan.

Digunakan untuk:

* Mengelola database toko.
* Mengelola master data barang.
* Mengubah harga dan diskon.
* Melakukan batch update.
* Mencari dan memfilter data.
* Mengelola data tanpa harus menghentikan bot utama.

### 🧠 Smart Excel Import

Import master data langsung dari file Excel hasil export penjualan.

Sistem menggunakan **Logika Mayoritas (Mode)** untuk menentukan kombinasi:

* Harga.
* Diskon.
* Tipe barang.

Jika sebuah barang memiliki beberapa data berbeda, sistem akan memilih kombinasi yang paling sering muncul sebagai data master.

### 🛡️ Safety Net — Auto Backup

Sebelum `master_data.json` ditimpa oleh data baru, sistem otomatis membuat backup.

Contoh:

```text
backups/
├── master_data_20250101_120000.json
├── master_data_20250102_083000.json
└── ...
```

### ⏱️ Custom Delay

Setiap step bot dapat memiliki delay tersendiri.

Contoh penggunaan:

```python
{
    "action": "click",
    "x": 500,
    "y": 300,
    "custom_delay": 1.5
}
```

Hal ini memungkinkan timing bot disesuaikan dengan kecepatan aplikasi ERP.

### 🧮 Conditional Pricing

Mendukung aturan harga dan diskon berdasarkan kondisi tertentu.

Contoh:

```text
Jika nama barang mengandung "ALUMUNIUM"
dan luas <= 2 m²

→ Terapkan diskon 50%
```

---

## 🛠️ Persyaratan Sistem

| Komponen       | Persyaratan                                |
| -------------- | ------------------------------------------ |
| OS             | Windows 10 / 11                            |
| Python         | 3.10+                                      |
| Tesseract OCR  | Wajib                                      |
| Internet       | Dibutuhkan saat instalasi dependency       |
| Resolusi layar | Sesuaikan dengan konfigurasi koordinat bot |

### Tesseract OCR

Tesseract OCR wajib terinstal dan dapat dipanggil melalui `PATH` Environment Variables.

Verifikasi instalasi:

```bash
tesseract --version
```

Jika command tersebut menampilkan versi Tesseract, berarti instalasi sudah terdeteksi.

---

## 🚀 Instalasi

### 1. Clone Repository

```bash
git clone https://github.com/username-lu/erp-automation.git
cd erp-automation
```

### 2. Jalankan Auto Installer

Untuk Windows, gunakan:

```text
setup_win_auto.bat
```

Klik kanan file tersebut kemudian pilih:

> **Run as Administrator**

Installer akan membantu:

1. Mengecek instalasi Python.
2. Mengecek / menginstal Tesseract OCR.
3. Membuat Virtual Environment.
4. Menginstal dependency Python.
5. Menyiapkan environment aplikasi.

---

## 🎮 Cara Menjalankan

Setelah instalasi selesai:

```bash
python main.py
```

### Menu Utama

| Menu  | Fungsi                                                                |
| ----- | --------------------------------------------------------------------- |
| `[1]` | **START FULL TRANSACTION** — Input → Audit → Save                     |
| `[2]` | **START AUDIT ONLY** — Audit transaksi tanpa proses input penuh       |
| `[3]` | **KALIBRASI** — Menyesuaikan koordinat mouse dengan resolusi layar    |
| `[4]` | **UPDATE MASTER DATA** — Import data dari Excel / Raw Text            |
| `[5]` | **START BATCH MODE** — Menjalankan transaksi untuk banyak toko        |
| `[8]` | **BUKA WEB DASHBOARD** — Membuka dashboard management melalui browser |

---

## 🛑 Emergency Stop

### Soft Stop — `F9`

Tekan:

```text
F9
```

Bot akan menerima perintah stop dan menyelesaikan siklus transaksi yang sedang berjalan sebelum berhenti.

### Hard Stop — Mouse Kill Switch

Gerakkan kursor mouse dengan cepat ke:

```text
Koordinat: (0, 0)
```

Bot akan melakukan **hard stop / kill** terhadap proses automation.

> ⚠️ Gunakan Hard Stop hanya ketika diperlukan karena proses transaksi dapat terhenti di tengah jalan.

---

## 📂 Struktur Project

Struktur utama repository:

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
│   └── ...
│
├── config/
│   ├── steps_config.py
│   └── ...
│
├── backups/
│   └── master_data_*.json
│
├── logs/
│   ├── *.log
│   └── screenshots/
│
├── master_data.json
└── README.md
```

### Komponen Penting

**`main.py`**

Entry point utama aplikasi dan menu kontrol bot.

**`core/`**

Berisi logic utama aplikasi, seperti:

* Executor automation.
* OCR Auditor.
* Web Server.
* Processing transaksi.
* Logic pricing.

**`config/`**

Berisi konfigurasi automation, termasuk:

* Step configuration.
* Koordinat.
* Delay.
* Parameter bot.

**`backups/`**

Menyimpan backup otomatis dari `master_data.json`.

**`logs/`**

Menyimpan:

* Log aktivitas.
* Error log.
* Screenshot ketika terjadi error.

---

## ⚙️ Konfigurasi

Sebelum menjalankan automation pada komputer baru, lakukan **kalibrasi koordinat** terlebih dahulu.

Gunakan menu:

```text
[3] KALIBRASI
```

Hal ini penting karena automation berbasis koordinat layar dapat dipengaruhi oleh:

* Resolusi monitor.
* Display scaling Windows.
* Ukuran window ERP.
* Posisi window.
* Perubahan layout aplikasi ERP.

---

## 📊 Workflow Automation

Secara umum, workflow bot:

```text
┌──────────────────────┐
│     START BOT        │
└──────────┬───────────┘
           │
           ▼
┌──────────────────────┐
│ Select Store         │
│ Smart Selector       │
└──────────┬───────────┘
           │
           ▼
┌──────────────────────┐
│ Input Transaction    │
└──────────┬───────────┘
           │
           ▼
┌──────────────────────┐
│ OCR / Auto Audit     │
│ Total / Tax / Disc.  │
└──────────┬───────────┘
           │
           ▼
      ┌────┴────┐
      │ Valid?  │
      └────┬────┘
        Yes│  │No
           │  └──────────────┐
           ▼                 ▼
┌──────────────────┐   ┌─────────────┐
│ Save Transaction │   │ Error / Skip│
└────────┬─────────┘   └─────────────┘
         │
         ▼
┌──────────────────┐
│ Next Transaction │
└──────────────────┘
```

---

## 🔐 Data Safety

Aplikasi menyediakan mekanisme backup sebelum perubahan master data dilakukan.

**Jangan menghapus folder `backups/`** jika backup historis masih dibutuhkan.

Untuk deployment production, disarankan melakukan backup repository dan database secara berkala.

---

## 📝 Changelog

Riwayat perubahan versi tersedia pada:

```text
CHANGELOG.md
```

Versi saat ini:

```text
V9.3 Ultimate
```

---

## ⚠️ Catatan Penggunaan

Automation berbasis desktop sangat bergantung pada kondisi environment.

Pastikan:

* Window ERP berada pada posisi yang sesuai.
* Resolusi layar sesuai konfigurasi.
* Windows display scaling tidak mengubah koordinat.
* Tesseract OCR dapat dipanggil dari terminal.
* Jangan menggerakkan mouse secara manual ketika bot sedang melakukan proses kritis.
* Pastikan data transaksi telah diverifikasi sebelum digunakan pada environment production.

---

## 👨‍💻 Author

**Bayu A.K.A Ryu**

ERP Automation Suite — V9.3 Ultimate

---

## 📄 License

Tambahkan informasi license repository di bagian ini jika project akan didistribusikan secara publik.

Contoh:

```text
Copyright © 2025 Bayu A.K.A Ryu
All rights reserved.
```
