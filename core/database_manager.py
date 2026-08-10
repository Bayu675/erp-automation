import json
import os
import time
import sys

DB_FILE = "master_data.json"

class DatabaseManager:
    def __init__(self):
        self.data = self.load_db()
        self.items = self.data.get('items', {})

    def load_db(self):
        if not os.path.exists(DB_FILE):
            print("❌ Database tidak ditemukan!")
            return {"items": {}, "rules": {}}
        try:
            with open(DB_FILE, 'r') as f:
                return json.load(f)
        except Exception as e:
            print(f"❌ Error loading DB: {e}")
            return {"items": {}, "rules": {}}

    def save_db(self):
        self.data['items'] = self.items
        try:
            with open(DB_FILE, 'w') as f:
                json.dump(self.data, f, indent=4)
            print("💾 Database berhasil disimpan!")
            time.sleep(0.5)
        except Exception as e:
            print(f"❌ Gagal menyimpan: {e}")

    def clear_screen(self):
        os.system('cls' if os.name == 'nt' else 'clear')

    def print_header(self):
        self.clear_screen()
        print("==========================================")
        print("🗄️  DATABASE MANAGER (CRUD SYSTEM)")
        print(f"📦 Total Items: {len(self.items)}")
        print("==========================================\n")

    def run(self):
        while True:
            self.print_header()
            print("MENU UTAMA:")
            print("   [1] 🔍 CARI & EDIT / HAPUS BARANG")
            print("   [2] ➕ TAMBAH BARANG BARU")
            print("   [3] 🔙 KEMBALI KE MENU UTAMA BOT")
            
            choice = input("\n👉 Pilih Menu [1-3]: ").strip()

            if choice == '1':
                self.search_ui()
            elif choice == '2':
                self.add_item_ui()
            elif choice == '3':
                break

    def search_ui(self):
        while True:
            self.print_header()
            print("Ketik kata kunci (Min 3 huruf) atau 'b' untuk batal.")
            keyword = input("🔍 Search: ").strip().upper()

            if keyword == 'B': break
            if len(keyword) < 3:
                print("⚠️ Kata kunci terlalu pendek!"); time.sleep(1); continue

            # Filter Logic
            results = [k for k in self.items.keys() if keyword in k]
            
            if not results:
                print("❌ Tidak ditemukan."); time.sleep(1); continue

            # Show Results
            print(f"\n🔎 Ditemukan {len(results)} barang:")
            for i, name in enumerate(results):
                price = self.items[name]['base_price']
                print(f"   [{i+1}] {name} (Rp {price:,.0f})")

            print("\n👉 Masukkan NOMOR untuk Edit/Hapus (atau 'b' batal)")
            try:
                sel = input("   Pilih: ").strip()
                if sel.lower() == 'b': continue
                
                idx = int(sel) - 1
                if 0 <= idx < len(results):
                    target_name = results[idx]
                    self.edit_item_ui(target_name)
                else:
                    print("❌ Nomor salah!")
            except ValueError:
                print("❌ Input harus angka!")
            time.sleep(0.5)

    def edit_item_ui(self, name):
        while True:
            item = self.items[name]
            self.clear_screen()
            print(f"✏️  EDIT MODE: {name}")
            print("-" * 50)
            print(f"   [1] Harga Dasar  : Rp {item['base_price']:,.0f}")
            
            disc_str = " + ".join([str(d) for d in item['default_discs'] if d > 0])
            if not disc_str: disc_str = "0 (Netto)"
            print(f"   [2] Diskon       : {disc_str}%")
            
            status = "✅ SERVICE/NETTO (No Footer Disc)" if item['is_netto'] else "❌ BARANG REGULER (Kena Footer Disc)"
            print(f"   [3] Status Netto : {status}")
            print("-" * 50)
            print("   [4] 🗑️  HAPUS BARANG INI")
            print("   [5] 💾 SELESAI & KEMBALI")

            choice = input("\n👉 Mau ubah apa? [1-5]: ").strip()

            if choice == '1':
                try:
                    val = float(input("   💰 Masukkan Harga Baru: ").replace(',', '').replace('.', ''))
                    item['base_price'] = val
                    self.save_db()
                except: print("❌ Error input!")

            elif choice == '2':
                raw = input("   🏷️  Masukkan Diskon (Cth: 45+10): ").strip()
                discs = [0.0]*4
                parts = raw.replace('%','').split('+')
                for i, p in enumerate(parts):
                    if i < 4:
                        try: discs[i] = float(p)
                        except: pass
                item['default_discs'] = discs
                # Auto update netto status logic
                if all(d == 0 for d in discs):
                    print("   ℹ️ Diskon 0, otomatis set ke Netto.")
                    item['is_netto'] = True
                else:
                    item['is_netto'] = False
                self.save_db()

            elif choice == '3':
                item['is_netto'] = not item['is_netto']
                self.save_db()

            elif choice == '4':
                confirm = input(f"⚠️ YAKIN HAPUS '{name}'? [y/N]: ").lower()
                if confirm == 'y':
                    del self.items[name]
                    self.save_db()
                    return # Keluar dari menu edit karena barangnya ilang
            
            elif choice == '5':
                break

    def add_item_ui(self):
        self.clear_screen()
        print("➕ TAMBAH BARANG BARU")
        print("-" * 30)
        
        name = input("1. Nama Barang (Copy Paste dari Excel): ").strip().upper()
        if not name: return
        if name in self.items:
            print("⚠️ Barang sudah ada! Masuk ke menu edit saja."); time.sleep(2); return

        try:
            price = float(input("2. Harga (Rp): ").replace(',', '').replace('.', ''))
        except:
            print("❌ Harga salah!"); time.sleep(1); return

        is_netto_in = input("3. Apakah ini Jasa/Netto? (y/N): ").lower()
        is_netto = (is_netto_in == 'y')

        discs = [0.0]*4
        if not is_netto:
            raw_disc = input("4. Diskon (Cth: 45+10): ").strip()
            parts = raw_disc.replace('%','').split('+')
            for i, p in enumerate(parts):
                if i < 4:
                    try: discs[i] = float(p)
                    except: pass

        self.items[name] = {
            "base_price": price,
            "default_discs": discs,
            "price_validation": not is_netto,
            "is_netto": is_netto
        }
        self.save_db()
        print(f"✅ {name} berhasil ditambahkan!")
        time.sleep(1.5)

if __name__ == "__main__":
    db = DatabaseManager()
    db.run()