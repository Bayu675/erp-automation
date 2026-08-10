# erp-automation/generate_master.py
import json
import re
import os
import shutil
import datetime
import time
import pandas as pd

# ==========================================
# ⚠️ AREA PASTE DATA (LEGACY MODE)
# ==========================================
RAW_DATA = """
AB-NO DRILL SYSTEM		180180
ALM SLIDE BAR BROWN @6,6M	45+10+10+15%	22522
# ... (Bisa lu isi raw data lama lu di sini kalau masih butuh) ...
"""

def clear_screen():
    os.system('cls' if os.name == 'nt' else 'clear')

def backup_master_data():
    """Fungsi Safety Net: Backup data lama sebelum ditimpa"""
    if not os.path.exists('master_data.json'):
        return True # Gak ada yang perlu dibackup
        
    if not os.path.exists('backups'):
        os.makedirs('backups')
        
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = f"backups/master_data_backup_{timestamp}.json"
    
    try:
        shutil.copy('master_data.json', backup_path)
        print(f"✅ SAFETY NET: Backup data lama berhasil disimpan di '{backup_path}'")
        return True
    except Exception as e:
        print(f"❌ Gagal membuat backup: {e}")
        return False

def save_to_json(master_db):
    """Fungsi untuk menyimpan dictionary ke format JSON ERP Bot"""
    final_structure = {
        "items": master_db,
        "rules": {
            "service_items": ["BIAYA", "ONGKOS", "PACKING", "SERVICE", "FAST ORDER"],
            "no_discount_items": [],
            "conditional_pricing": []
        }
    }

    with open('master_data.json', 'w') as f:
        json.dump(final_structure, f, indent=4)
    
    print(f"🎉 SUKSES! {len(master_db)} barang berhasil disimpan ke 'master_data.json'.")

def generate_from_excel():
    """Fungsi Baru: Import dari Excel dengan Logika Mayoritas"""
    print("\n📊 IMPORT DATA DARI EXCEL")
    print("-" * 30)
    print("Pastikan file Excel memiliki kolom: 'Nama Barang', '@ Harga', 'Disc-1 (%)', dll.")
    
    file_path = input("👉 Masukkan nama file Excel (contoh: data_so.xlsx): ").strip()
    
    if not os.path.exists(file_path):
        print(f"❌ File '{file_path}' tidak ditemukan!")
        time.sleep(2)
        return

    try:
        print("⏳ Membaca file Excel... (Tunggu sebentar)")
        df = pd.read_excel(file_path)
        
        # Bersihkan nama kolom dari spasi berlebih
        df.columns = df.columns.str.strip()
        
        if 'Nama Barang' not in df.columns or '@ Harga' not in df.columns:
            print("❌ Kolom 'Nama Barang' atau '@ Harga' tidak ditemukan di Excel!")
            time.sleep(2)
            return

        # Siapkan kolom diskon yang ada di Excel
        disc_cols = [col for col in df.columns if 'Disc-' in col]
        
        master_db = {}
        print("🧠 Memproses logika mayoritas (Mencari harga paling sering muncul)...")
        
        # Group berdasarkan Nama Barang
        grouped = df.groupby('Nama Barang')
        
        for item_name, group in grouped:
            if pd.isna(item_name) or str(item_name).strip() == "": 
                continue
                
            clean_name = str(item_name).strip().upper()
            
            # Isi nilai kosong (NaN) dengan 0
            group = group.fillna(0)
            
            # Kolom yang mau kita cari kombinasinya (Harga + Diskon)
            cols_to_check = ['@ Harga'] + disc_cols
            
            # LOGIKA MAYORITAS: Cari kombinasi Harga & Diskon yang paling banyak muncul
            majority_row = group[cols_to_check].value_counts().idxmax()
            
            # majority_row bentuknya tuple: (Harga, Disc1, Disc2, ...)
            # Jika cuma ada @ Harga, bentuknya bukan tuple, jadi kita handle:
            if isinstance(majority_row, tuple):
                price = float(majority_row[0])
                discs = [float(x) for x in majority_row[1:]]
            else:
                price = float(majority_row)
                discs = []
                
            # Pastikan diskon selalu 4 slot [0.0, 0.0, 0.0, 0.0]
            while len(discs) < 4:
                discs.append(0.0)
            discs = discs[:4] # Limit max 4
            
            is_service = any(x in clean_name for x in ["BIAYA", "ONGKOS", "PACKING", "SERVICE", "FAST ORDER"])
            is_netto = all(d == 0 for d in discs)
            
            master_db[clean_name] = {
                "base_price": price,
                "default_discs": discs,
                "price_validation": not is_service,
                "is_netto": is_netto
            }
            
        # SAFETY NET ALERT
        print(f"\n⚠️ Ditemukan {len(master_db)} item unik dari Excel.")
        confirm = input("Apakah Anda yakin ingin menimpa master_data.json? (y/n): ").lower()
        
        if confirm == 'y':
            if backup_master_data():
                save_to_json(master_db)
        else:
            print("❌ Operasi dibatalkan. Data lama aman.")
            
    except Exception as e:
        print(f"❌ Terjadi kesalahan saat memproses Excel: {e}")
    
    input("\nTekan Enter untuk kembali...")

def parse_discount(disc_str):
    """Legacy helper untuk raw text"""
    if not disc_str or disc_str.strip() == "": return [] 
    clean = disc_str.replace('+1%', '+10%').replace('%', '').strip()
    parts = clean.split('+')
    discs = []
    for p in parts:
        try: discs.append(float(p))
        except: discs.append(0.0)
    while len(discs) < 4: discs.append(0.0)
    return discs[:4]

def generate_from_raw():
    """Legacy Mode: Import dari RAW_DATA text"""
    print("\n📝 IMPORT DARI RAW TEXT (LEGACY)")
    print("-" * 30)
    
    confirm = input("⚠️ Yakin ingin menimpa master_data.json dengan RAW_DATA di script? (y/n): ").lower()
    if confirm != 'y':
        print("❌ Dibatalkan.")
        time.sleep(1)
        return
        
    if not backup_master_data():
        return

    master_db = {}
    lines = [l for l in RAW_DATA.strip().split('\n') if l.strip()]
    
    for line in lines:
        parts = re.split(r'\t|\s{2,}', line.strip())
        parts = [p.strip() for p in parts if p.strip()]
        if len(parts) < 2: continue 

        price_str = parts[-1]
        potential_disc = parts[-2]
        has_disc_chars = any(c in potential_disc for c in ['%', '+'])
        
        disc_str = potential_disc if has_disc_chars else ""
        name_parts = parts[:-2] if has_disc_chars else parts[:-1]

        name = " ".join(name_parts).strip().upper()
        if name.endswith("-"): name = name[:-1].strip()

        try: price = float(price_str.replace(',', '').replace('.', ''))
        except: price = 0.0

        discs = parse_discount(disc_str)
        is_service = any(x in name for x in ["BIAYA", "ONGKOS", "PACKING", "SERVICE"])
        is_netto = (disc_str == "")

        master_db[name] = {
            "base_price": price,
            "default_discs": discs if discs else [0.0, 0.0, 0.0, 0.0],
            "price_validation": not is_service,
            "is_netto": is_netto
        }

    save_to_json(master_db)
    input("\nTekan Enter untuk kembali...")

def generate():
    """Menu Utama Generator"""
    while True:
        clear_screen()
        print("==========================================")
        print("   🧠 MASTER DATA GENERATOR (V2)")
        print("==========================================")
        print("   [1] 📊 Generate dari File Excel (Smart Mode)")
        print("   [2] 📝 Generate dari Raw Text (Legacy Mode)")
        print("   [3] 🔙 Kembali ke Menu Utama")
        
        choice = input("\n👉 Pilih Menu [1-3]: ").strip()
        
        if choice == '1':
            generate_from_excel()
        elif choice == '2':
            generate_from_raw()
        elif choice == '3':
            break

if __name__ == "__main__":
    generate()