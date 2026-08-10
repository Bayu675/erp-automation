# Catatan Proyek untuk AI / LLM

Beberapa file data berikut **sengaja dikecualikan** dari bundle Repomix untuk menghemat penggunaan token:
- `master_data.json` (Daftar master item, harga dasar, diskon bawaan, dll.)
- `stores.json` (Daftar toko/store)
- `coordinates.json` & `coordinates_phase2.json` (Koordinat UI/klilk untuk otomatisasi)
- `audit_rejects.xlsx` (File Excel output/log audit)

> **Catatan:**
> File-file di atas ada di dalam repositori lokal. Jika kamu (LLM) memerlukan struktur skema/contoh isi dari file JSON tersebut untuk memahami logika pemrosesan data di script Python, beri tahu saya agar saya sediakan file `.example.json` atau cuplikan kodenya.