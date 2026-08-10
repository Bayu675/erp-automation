import json
import time
import sys
import os
import cv2
import numpy as np
import pyautogui
import pytesseract
from PIL import Image, ImageOps
import difflib 
from core.logger import BotLogger
from config.speed_settings import SPEED_LEVELS
import config.state as bot_state
from core.ui_helper import ui  # [NEW] Christmas UI

pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

COORD_FILE = "coordinates_phase2.json"
MASTER_FILE = "master_data.json"
MAX_TOLERANCE_RP = 100.0

class ERP_Auditor:
    def __init__(self, speed_profile=None, auto_skip_unknown=False):
        self.coords = self.load_json(COORD_FILE)
        self.master_data = self.load_json(MASTER_FILE)
        
        # Cache Normalized Keys
        self.master_keys_norm = {}
        self.reload_normalization_cache()
        
        self.rules = self.master_data.get('rules', {})
        self.spd = speed_profile if speed_profile else SPEED_LEVELS['1']
        self.auto_skip_unknown = auto_skip_unknown  # [NEW] For batch mode
        
        self.consecutive_empty_rows = 0
        self.last_line_no = -1 
        self.last_content_signature = "" 
        
        self.bucket_eligible_for_footer = 0.0 
        self.bucket_netto_items = 0.0         
        self.total_gross_items = 0.0          

        hk_config = self.coords.get('save_hotkey')
        self.save_key = hk_config['value'] if hk_config else 'f3'
        BotLogger.info(f"Save Hotkey loaded: '{self.save_key}'")

    def load_json(self, filepath):
        try:
            with open(filepath, 'r') as f: return json.load(f)
        except FileNotFoundError:
            BotLogger.error(f"Error: {filepath} gak ada!")
            sys.exit(1)

    def reload_normalization_cache(self):
        """Re-build cache pencarian biar item baru langsung dikenali"""
        self.master_keys_norm = {}
        if 'items' in self.master_data:
            for k in self.master_data['items']:
                norm = self.normalize_string(k)
                self.master_keys_norm[norm] = k

    def normalize_string(self, text):
        text = text.upper()
        text = text.replace('8', 'B').replace('0', 'O')
        text = text.replace('(', 'C').replace('[', 'I').replace('|', 'I')
        return "".join(e for e in text if e.isalnum())

    # --- FITUR BARU: INTERACTIVE ADD ---
    def handle_unknown_item(self, ocr_name, auto_skip=False, timeout=30):
        """
        Dipanggil saat item tidak ditemukan di database.
        Memberi user opsi untuk menambah data secara realtime.
        auto_skip: True untuk batch mode (skip otomatis)
        timeout: Waktu tunggu input (detik), default 30s
        """
        if auto_skip:
            print(f"\n⚠️ UNKNOWN ITEM '{ocr_name}' - AUTO SKIPPED (Batch Mode)")
            BotLogger.warn(f"Unknown item skipped: {ocr_name}")
            return False
        
        print("\a") # Bunyi Beep
        print("\n" + "!"*60)
        print("🛑 STOP! ITEM TIDAK DIKENAL TERDETEKSI")
        print("!"*60)
        print(f"👉 Nama di Layar (OCR): [{ocr_name}]")
        print("-" * 60)
        print("Opsi:")
        print("   [1] ➕ TAMBAH KE DATABASE (Input Harga & Tipe)")
        print("   [2] ⏩ SKIP / ABORT TRANSAKSI (Anggap Error)")
        print(f"   ⏰ Timeout: {timeout}s (Auto-skip jika tidak ada input)")
        print(f"   ⏰ Timeout: {timeout}s (Auto-skip jika tidak ada input)")
        
        # Timeout mechanism
        import select
        print("\n👉 Pilih [1/2]: ", end='', flush=True)
        
        # Linux/Mac: use select
        if hasattr(select, 'select'):
            ready, _, _ = select.select([sys.stdin], [], [], timeout)
            if not ready:
                print("\n⏰ TIMEOUT! Auto-skip setelah 30 detik.")
                return False
            choice = sys.stdin.readline().strip()
        else:
            # Windows fallback: no timeout (just prompt)
            choice = input().strip()
        
        while True:
            if not choice:
                choice = input("👉 Pilih [1/2]: ").strip()
        while choice not in ['1', '2', '3']:
            choice = input("👉 Pilih [1/2/3]: ").strip()
            
        if choice == '1':
            print("\n📝 FORM TAMBAH ITEM BARU")
            print("-" * 30)
            
            # 1. Konfirmasi Nama
            final_name = input(f"   Nama Barang (Enter untuk pakai '{ocr_name}'): ").strip()
            if not final_name: final_name = ocr_name
            
            # 2. Input Harga
            while True:
                try:
                    raw_price = input("   💰 Harga Satuan (Rp): ").replace('.', '').replace(',', '')
                    price = float(raw_price)
                    break
                except ValueError:
                    print("   ❌ Harga harus angka!")

            # 3. Input Tipe (Service/Netto)
            print("   ❓ Tipe Barang:")
            print("      [y] SERVICE / NETTO (Tidak kena diskon footer, Cth: Biaya Pasang/Ongkir)")
            print("      [n] BARANG REGULER (Kena diskon footer, Cth: Roller Blind)")
            is_netto_input = input("      👉 Is Service/Netto? [y/N]: ").lower().strip()
            is_netto = (is_netto_input == 'y')
            
            # 4. Input Diskon (Jika bukan netto)
            discs = [0.0, 0.0, 0.0, 0.0]
            if not is_netto:
                raw_disc = input("   🏷️  Diskon Default (Cth: 45+10, atau Enter jika 0): ").strip()
                if raw_disc:
                    parts = raw_disc.replace('%','').split('+')
                    for i, p in enumerate(parts):
                        if i < 4:
                            try: discs[i] = float(p)
                            except: pass

            # Simpan ke JSON
            new_entry = {
                "base_price": price,
                "default_discs": discs,
                "price_validation": not is_netto,
                "is_netto": is_netto
            }
            
            self.save_new_item_to_disk(final_name, new_entry)
            ui.print_success(f"Item '{final_name}' BERHASIL DISIMPAN!")
            print("🔄 Melanjutkan audit...")
            time.sleep(1)
            return 'continue'  # Continue audit

        elif choice == '2':
            print("⏩ Opsi 2: REJECT + RESET (Cuci Piring)")
            return 'skip_reset'  # Skip this SO, reset form
            
        elif choice == '3':
            print("🚪 Opsi 3: REJECT + EXIT (Balik ke Menu)")
            return 'exit_to_menu'  # Exit to main menu
            
    def save_new_item_to_disk(self, name, data):
        # 1. Update Memory
        self.master_data['items'][name] = data
        self.reload_normalization_cache()
        
        # 2. Write to File
        try:
            with open(MASTER_FILE, 'w') as f:
                json.dump(self.master_data, f, indent=4)
        except Exception as e:
            BotLogger.error(f"Gagal simpan JSON: {e}")

    # --- END FITUR BARU ---

    def preprocess_image(self, img_pil, mode='standard', padding=0):
        img_np = np.array(img_pil.convert('L'))
        h_raw, w_raw = img_np.shape
        b_clean = 1
        bg_color = int(np.median(img_np))

        if h_raw > 4 and w_raw > 4:
            img_np[0:b_clean, :] = bg_color
            img_np[h_raw-b_clean:h_raw, :] = bg_color

        if mode == 'repair_broken_font':
            img_np = cv2.resize(img_np, None, fx=5, fy=5, interpolation=cv2.INTER_CUBIC)
            _, thresh = cv2.threshold(img_np, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
            h_t, w_t = thresh.shape
            border_cut = int(h_t * 0.25)
            thresh[0:border_cut, :] = 0
            thresh[h_t-border_cut:h_t, :] = 0
            kernel = cv2.getStructuringElement(cv2.MORPH_CROSS, (3,3))
            thresh = cv2.dilate(thresh, kernel, iterations=1)
            coords = cv2.findNonZero(thresh)
            if coords is not None:
                x, y, w, h = cv2.boundingRect(coords)
                thresh = thresh[y:y+h, x:x+w]
            result = cv2.bitwise_not(thresh)
            img_final = cv2.copyMakeBorder(result, 20, 20, 20, 20, cv2.BORDER_CONSTANT, value=255)
            img_final = Image.fromarray(img_final)
        else:
            height, width = img_np.shape
            img_np = cv2.resize(img_np, (width * 3, height * 3), interpolation=cv2.INTER_CUBIC)
            _, thresh = cv2.threshold(img_np, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

            if mode == 'standard':
                if np.mean(thresh) < 127: thresh = cv2.bitwise_not(thresh)
                img_final = Image.fromarray(thresh)
            elif mode == 'remove_vertical':
                if np.mean(thresh) > 127: thresh = cv2.bitwise_not(thresh)
                cnts, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                for c in cnts:
                    x, y, w, h = cv2.boundingRect(c)
                    touches_top_bottom = (y <= 2) and (y + h >= height - 2)
                    touches_left_right = (x <= 2) and (x + w >= width - 2)
                    is_vertical_line = (h > w * 5) and (h > height * 0.4)
                    is_horizontal_line = (w > h * 5) and (w > width * 0.4)
                    if touches_top_bottom or touches_left_right or is_vertical_line or is_horizontal_line:
                        cv2.drawContours(thresh, [c], -1, 0, -1)
                result = cv2.bitwise_not(thresh)
                img_final = Image.fromarray(result)
            else:
                img_final = Image.fromarray(thresh)

        if padding > 0:
            img_final = ImageOps.expand(img_final, border=padding, fill=255)
        return img_final

    def clean_number(self, text):
        raw_dirty = text
        if text.strip().endswith('.00') or text.strip().endswith(',00'):
            text = text.strip()[:-3]
        text = text.replace('|', '1').replace('l', '1').replace('I', '1').replace('i', '1')
        text = text.replace('!', '1').replace(']', '1').replace('[', '1').replace('O', '0').replace('o', '0')
        text = text.replace('/', '').replace('\\', '').replace('_', '').replace('—', '')
        text = text.replace('Rp', '').replace(' ', '').replace(',', '')
        clean_txt = "".join([c for c in text if c.isdigit() or c == '.'])
        if clean_txt.count('.') > 1:
            parts = clean_txt.split('.')
            clean_txt = "".join(parts[:-1]) + '.' + parts[-1]
        try: val = float(clean_txt)
        except: val = 0.0
        return val

    def clean_percentage(self, val):
        if val > 100: val = val / 100
        if val > 100: return 0.0
        return val

    def clean_text(self, text):
        return " ".join(text.split()).upper()

    def get_master_item(self, ocr_name):
        clean_name = self.clean_text(ocr_name)
        if clean_name in self.master_data.get('items', {}): 
            return self.master_data['items'][clean_name]
        
        norm_ocr = self.normalize_string(ocr_name)
        if norm_ocr in self.master_keys_norm:
            real_key = self.master_keys_norm[norm_ocr]
            return self.master_data['items'][real_key]

        keys = list(self.master_data.get('items', {}).keys())
        match = difflib.get_close_matches(clean_name, keys, n=1, cutoff=0.8)
        if match: return self.master_data['items'][match[0]]
        
        return None

    def get_blue_row_relative(self, table_crop_cv):
        hsv = cv2.cvtColor(table_crop_cv, cv2.COLOR_BGR2HSV)
        mask = cv2.inRange(hsv, np.array([90, 20, 20]), np.array([130, 255, 255]))
        contours, _ = cv2.findContours(mask, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
        valid = []
        for c in contours:
            x, y, w, h = cv2.boundingRect(c)
            if 8 < h < 75 and w > 100:
                valid.append({'top': y, 'bottom': y + h, 'height': h, 'width': w})
        return max(valid, key=lambda r: r['width']) if valid else None

    def ocr_column(self, full_screenshot, col_config, yt, yb, debug_name="", custom_config='--psm 7', mode='remove_vertical'):
        x1, x2 = col_config['x_start'], col_config['x_end']
        crop = full_screenshot.crop((x1, yt, x2, yb))
        pad_val = col_config.get('ocr_padding', 0)
        proc = self.preprocess_image(crop, mode=mode, padding=pad_val)
        raw_result = pytesseract.image_to_string(proc, config=custom_config).strip()
        if debug_name:
            BotLogger.save_debug_image(proc, f"ocr_{debug_name}")
        return raw_result

    def ocr_static_box(self, full_screenshot, box_config, debug_name="", mode='standard'):
        l, t, w, h = box_config['left'], box_config['top'], box_config['width'], box_config['height']
        pad = 2
        crop = full_screenshot.crop((max(0,l-pad), max(0,t-pad), l+w+pad, t+h+pad))
        pad_val = box_config.get('ocr_padding', 0)
        proc = self.preprocess_image(crop, mode=mode, padding=pad_val)
        if debug_name: BotLogger.save_debug_image(proc, f"ocr_{debug_name}")
        return pytesseract.image_to_string(proc, config='--psm 7').strip()

    def print_row_card(self, idx, name, line_no, qty, m2, price, discs, total_row, master_data, type_str):
        print("\n" + "="*65)
        print(f"🔍 AUDIT ROW #{idx} | LINE: {line_no}")
        print("="*65)
        print(f"📦 ITEM   : {name[:50]}")
        
        master_status = "✅ TERDAFTAR" if master_data else "⚠️ TIDAK DIKENAL"
        master_price = f"{master_data['base_price']:,.0f}" if master_data else "-"
        
        print("-" * 65)
        print(f"| {'DATA LAYAR (OCR)':<28} | {'DATA MASTER (DB)':<28} |")
        print("-" * 65)
        print(f"| {'Qty':<10} : {qty:<15.2f} | {'Status':<12} : {master_status:<13} |")
        print(f"| {'M2':<10} : {m2:<15.2f} | {'Ref Harga':<12} : {master_price:<13} |")
        
        formatted_price_str = f"{price:,.0f}"
        print(f"| {'Harga':<10} : {formatted_price_str:<15} | {'Ref Disc':<12} : -{' '*12} |")
        
        disc_str = " + ".join([f"{d:.0f}%" for d in discs if d > 0])
        if not disc_str: disc_str = "0%"
        print(f"| {'Disc':<10} : {disc_str:<15} | {' ':28} |")
        print("-" * 65)
        
        print(f"🧮 KALKULASI:")
        gross = qty * m2 * price
        print(f"   Gross ({price:,.0f} x {qty} x {m2}) : Rp {gross:,.0f}")
        
        current_val = gross
        for i, d in enumerate(discs):
            if d > 0:
                cut = current_val * (d/100)
                current_val -= cut
                print(f"   - Disc {i+1} ({d}%)            : Rp {cut:,.0f}")
        
        print("-" * 40)
        print(f"   NETTO BARIS               : Rp {total_row:,.0f} ({type_str})")
        print("="*65)

    def print_receipt(self, total_gross, total_netto_items, footer_discs, ppn_pct, bot_final, screen_final):
        print("\n\n")
        print("="*50)
        print("🧾 FINAL SUMMARY (STRUK BELANJA)")
        print("="*50)
        print(f"1. Total Barang (Gross)      : Rp {total_gross:,.0f}")
        print(f"2. Total Netto Item          : Rp {total_netto_items:,.0f}")
        
        dpp = self.bucket_eligible_for_footer
        disc_info = []
        for fd in footer_discs:
            if fd > 0:
                cut = dpp * (fd/100)
                dpp -= cut
                disc_info.append(f"{fd}%")
        
        dpp += self.bucket_netto_items
        
        disc_str = " + ".join(disc_info) if disc_info else "0%"
        print(f"3. Diskon Footer ({disc_str:<8}) : (Applied)")
        print(f"   -> DPP (Dasar Pajak)      : Rp {dpp:,.0f}")
        
        ppn_nominal = dpp * (ppn_pct/100)
        print(f"4. PPN ({ppn_pct}%)                 : Rp {ppn_nominal:,.0f}")
        print("-" * 50)
        print(f"💰 GRAND TOTAL (BOT)         : Rp {bot_final:,.0f}")
        print(f"🖥️ GRAND TOTAL (LAYAR)       : Rp {screen_final:,.0f}")
        print("-" * 50)
        
        diff = abs(bot_final - screen_final)
        status = "✅ MATCH" if diff < MAX_TOLERANCE_RP else "❌ REJECT"
        print(f"⚖️  STATUS AKHIR             : {status} (Selisih: {diff:,.0f})")
        print("="*50 + "\n")

    def run_audit(self, skip_startup_wait: bool = False) -> bool:
        BotLogger.info("STARTING PHASE 2: AUDIT SESSION")
        
        # [OPTIMIZED] Minimal delay untuk batch mode
        wait_time = 0.2 if skip_startup_wait else self.spd['start_buffer']
        if wait_time > 0: time.sleep(wait_time)

        anchor = self.coords['anchor_item_name']
        pyautogui.click(anchor['x'], anchor['y'])
        time.sleep(0.2 if skip_startup_wait else 0.5)  # [OPTIMIZED]
        
        pyautogui.press('home')
        time.sleep(0.3 if skip_startup_wait else 1.0)  # [OPTIMIZED] 

        table = self.coords.get('table_area')
        if not table: BotLogger.error("Config Error: Table Area missing"); return False
        tl, tt, tw, th = table['left'], table['top'], table['width'], table['height']

        row_index = 1
        
        self.bucket_eligible_for_footer = 0.0 
        self.bucket_netto_items = 0.0
        self.total_gross_items = 0.0
        self.last_line_no = -1 
        self.last_content_signature = "" 
        
        list_service = self.rules.get('service_items', [])
        list_no_disc = self.rules.get('no_discount_items', [])
        
        while True:
            if bot_state.STOP_REQUESTED: return False

            try:
                full_ss = pyautogui.screenshot()
                table_pil = full_ss.crop((tl, tt, tl+tw, tt+th))
                crop_cv = cv2.cvtColor(np.array(table_pil), cv2.COLOR_RGB2BGR)
                rel = self.get_blue_row_relative(crop_cv)
                
                if not rel:
                    if self.consecutive_empty_rows > 1: break
                    else:
                        pyautogui.press('up'); time.sleep(0.2)
                        pyautogui.press('down'); time.sleep(1.0)
                        self.consecutive_empty_rows += 1; continue
                
                self.consecutive_empty_rows = 0
                gy_top, gy_bot = tt + rel['top'], tt + rel['bottom']

                raw_line = self.ocr_column(full_ss, self.coords['col_line_no'], gy_top, gy_bot, custom_config='--psm 10 -c tessedit_char_whitelist=0123456789lI|[]!', mode='repair_broken_font')
                val_line = self.clean_number(raw_line)

                raw_name = self.ocr_column(full_ss, self.coords['col_item_name'], gy_top, gy_bot, mode='standard')
                
                # --- LOGIC BARU: CEK & ADD ITEM ---
                item_config = self.get_master_item(raw_name)
                
                if not item_config:
                    # Jika tidak ketemu, panggil fungsi interaktif
                    action = self.handle_unknown_item(raw_name, auto_skip=self.auto_skip_unknown)
                    
                    if action == 'continue':
                        # User tambah item, ambil config baru
                        item_config = self.get_master_item(raw_name)
                    elif action == 'skip_reset':
                        # Reject + Reset (akan di-handle di batch_manager)
                        return False
                    elif action == 'exit_to_menu':
                        # Reject + Exit to menu
                        bot_state.STOP_REQUESTED = True
                        return False
                # ----------------------------------
                
                num_cfg = '--psm 7 -c tessedit_char_whitelist=0123456789.,'
                raw_qty = self.ocr_column(full_ss, self.coords['col_qty'], gy_top, gy_bot, custom_config=num_cfg, mode='remove_vertical')
                raw_price = self.ocr_column(full_ss, self.coords['col_price'], gy_top, gy_bot, custom_config=num_cfg, mode='remove_vertical')
                val_qty = self.clean_number(raw_qty)
                val_price_screen = self.clean_number(raw_price)
                
                # [NEW] VALIDASI HARGA: Database sebagai source of truth
                val_price_db = item_config.get('base_price', 0) if item_config else 0
                price_diff = abs(val_price_screen - val_price_db)
                price_tolerance_pct = 0.05  # 5% tolerance
                max_price_diff = val_price_db * price_tolerance_pct
                
                if price_diff > max_price_diff and val_price_db > 0:
                    # Use Rich UI for better visualization
                    ui.print_price_mismatch(
                        item_name=raw_name,
                        db_price=val_price_db,
                        screen_price=val_price_screen,
                        diff=price_diff,
                        tolerance=price_tolerance_pct
                    )
                    print("\n🛑 PRICE MISMATCH DETECTED!")
                    print("\n⚠️ Pilih Aksi:")
                    print("   [1] 💾 UPDATE DATABASE (Ubah harga database jadi Rp {:,.0f})".format(val_price_screen))
                    print("   [2] ⏩ REJECT + RESET (Cuci Piring & Lanjut Baris Bawah)")
                    print("   [3] 🚪 REJECT + EXIT (Balik ke Menu Utama)")
                    print("   ⏰ Timeout: 30s (Default: Opsi 2)")
                    print("\a")  # Beep
                    
                    # Timeout mechanism
                    import select
                    print("\n👉 Pilih [1/2/3]: ", end='', flush=True)
                    
                    choice = None
                    timeout = 30
                    if hasattr(select, 'select'):
                        ready, _, _ = select.select([sys.stdin], [], [], timeout)
                        if not ready:
                            print("\n⏰ TIMEOUT! Auto-pilih Opsi 2 (Reject + Reset).")
                            choice = '2'
                        else:
                            choice = sys.stdin.readline().strip()
                    else:
                        choice = input().strip()
                    
                    while choice not in ['1', '2', '3']:
                        choice = input("👉 Pilih [1/2/3]: ").strip()
                    
                    if choice == '1' and item_config:
                        # Update database with new price
                        print(f"\n💾 Updating database: {raw_name} → Rp {val_price_screen:,.0f}")
                        item_config['base_price'] = val_price_screen
                        self.master_data['items'][raw_name] = item_config
                        
                        try:
                            with open(MASTER_FILE, 'w') as f:
                                json.dump(self.master_data, f, indent=4)
                            ui.print_success("Database berhasil diupdate!")
                            val_price_db = val_price_screen  # Use new price
                            time.sleep(1)
                        except Exception as e:
                            ui.print_error(f"Gagal update database: {e}")
                            return False
                    
                    elif choice == '2':
                        print("⏩ Opsi 2: REJECT + RESET (Cuci Piring)")
                        return False  # Will trigger reset in batch_manager
                    
                    elif choice == '3':
                        print("🚪 Opsi 3: REJECT + EXIT (Balik ke Menu)")
                        bot_state.STOP_REQUESTED = True
                        return False
                
                # Gunakan harga database sebagai source of truth
                val_price = val_price_db
                
                raw_m2 = self.ocr_column(full_ss, self.coords['col_m2'], gy_top, gy_bot, custom_config=num_cfg, mode='remove_vertical')
                val_m2 = self.clean_number(raw_m2)
                if val_m2 == 0.0: val_m2 = 1.0

                current_signature = f"{raw_name}_{val_price}_{val_qty}"
                stop_flag = False

                if val_line > 0:
                    if val_line == self.last_line_no:
                        print(f"\n✅ Data Selesai (Line No {val_line:.0f} Terulang).")
                        stop_flag = True
                    self.last_line_no = val_line 
                
                elif val_line <= 0:
                    if current_signature == self.last_content_signature and self.last_content_signature != "__0.0_0.0":
                        print(f"\n✅ Data Selesai (Konten Kembar & Line No Stuck).")
                        stop_flag = True
                    else:
                        if val_qty > 0 or val_price > 0:
                            val_line = float(row_index)
                        else:
                            print(f"\n⏹️ End of List (Empty Row).")
                            stop_flag = True
                
                if stop_flag: break
                self.last_content_signature = current_signature

                is_service_item = False
                is_no_disc_item = False
                if any(k in raw_name for k in list_service) or any(k in raw_name for k in ["BIAYA", "ONGKOS", "PACKING", "SERVICE"]):
                    is_service_item = True

                if any(k in raw_name for k in list_no_disc):
                    is_no_disc_item = True

                pricing_rules = self.rules.get('conditional_pricing', [])
                for rule in pricing_rules:
                    if rule['contains'] in raw_name:
                        check_val = val_m2 if rule['check_field'] == 'm2' else 0
                        threshold = rule['threshold']
                        is_hit = False
                        if rule['operator'] == '<' and check_val < threshold:
                            is_hit = True
                        elif rule['operator'] == '<=' and check_val <= threshold:
                            is_hit = True
                        elif rule['operator'] == '>' and check_val > threshold:
                            is_hit = True
                        elif rule['operator'] == '>=' and check_val >= threshold:
                            is_hit = True

                        if is_hit and rule['action'] == 'multiply_price':
                            val_price = val_price * rule['factor']

                d_rows = []
                for i in range(1, 5):
                    k = f'col_disc_row_{i}'
                    v = 0.0
                    if not is_no_disc_item and k in self.coords:
                        v = self.clean_percentage(self.clean_number(
                            self.ocr_column(full_ss, self.coords[k], gy_top, gy_bot, custom_config=num_cfg, mode='remove_vertical')
                        ))
                    d_rows.append(v)
                
                gross_row = val_price * val_qty * val_m2
                self.total_gross_items += gross_row
                
                net_calc = gross_row
                if is_service_item:
                    if 'col_amount' in self.coords:
                        raw_amt = self.ocr_column(full_ss, self.coords['col_amount'], gy_top, gy_bot, custom_config=num_cfg, mode='remove_vertical')
                        net_calc = self.clean_number(raw_amt)
                    else:
                        net_calc = 0.0
                    self.bucket_netto_items += net_calc
                    type_str = "SERV (NET)"
                else:
                    for d in d_rows: 
                        if d > 0: net_calc *= (1 - (d/100))
                    
                    is_netto_item = False
                    if item_config and item_config.get('is_netto', False): is_netto_item = True

                    if is_netto_item: 
                        self.bucket_netto_items += net_calc; type_str = "NET"
                    else: 
                        self.bucket_eligible_for_footer += net_calc; type_str = "DISC"

                self.print_row_card(row_index, raw_name, val_line, val_qty, val_m2, val_price, d_rows, net_calc, item_config, type_str)
                
                pyautogui.press('down')
                time.sleep(self.spd['audit_scroll']) 
                row_index += 1

            except Exception as e:
                BotLogger.error(f"CRASH ROW: {e}")
                return False

        try:
            full_ss = pyautogui.screenshot()
            f_discs = []
            for i in range(1, 5):
                k = f'footer_disc_{i}'
                val = 0.0
                if k in self.coords:
                    raw_foot = self.ocr_static_box(full_ss, self.coords[k], mode='remove_vertical')
                    val = self.clean_percentage(self.clean_number(raw_foot)) 
                f_discs.append(val)
            
            val_ppn = self.clean_number(self.ocr_static_box(full_ss, self.coords['footer_ppn_pct'], mode='remove_vertical'))
            screen_total = self.clean_number(self.ocr_static_box(full_ss, self.coords['footer_grand_total'], mode='remove_vertical'))

            dpp_disc = self.bucket_eligible_for_footer
            for fd in f_discs:
                if fd > 0: dpp_disc *= (1 - (fd/100))
            
            dpp_total = dpp_disc + self.bucket_netto_items
            ppn_nominal = dpp_total * (val_ppn/100)
            final_calc = dpp_total + ppn_nominal
            
            total_netto_all = self.bucket_eligible_for_footer + self.bucket_netto_items
            self.print_receipt(self.total_gross_items, total_netto_all, f_discs, val_ppn, final_calc, screen_total)

            diff = abs(final_calc - screen_total)
            is_valid = diff < MAX_TOLERANCE_RP
            
            # [NEW] Use Rich UI for summary
            ui.print_transaction_summary(
                items_count=row_index - 1,
                gross_total=self.total_gross_items,
                netto_total=total_netto_all,
                bot_total=final_calc,
                screen_total=screen_total,
                diff=diff,
                is_valid=is_valid
            )
            
            if is_valid:
                BotLogger.info("🎉 INVOICE VALID! EXECUTING SAVE...")
                b1 = self.coords.get('btn_action_1')
                if b1: pyautogui.click(b1['x'], b1['y']); time.sleep(1.5)
                pyautogui.press(self.save_key); time.sleep(1.5)
                b2 = self.coords.get('btn_action_2')
                if b2: pyautogui.click(b2['x'], b2['y'])
                print("✅ TRANSACTION SAVED.")
                return True
            else:
                BotLogger.warn("⛔ INVOICE INVALID! REJECTED.")
                so_box = self.coords.get('error_so_box') 
                so_num = "UNKNOWN"
                if so_box: 
                    so_num = self.ocr_static_box(full_ss, so_box, mode='standard')
                
                BotLogger.log_reject_to_csv({
                    'so_number': so_num, 'bot_total': final_calc,
                    'screen_total': screen_total, 'diff': diff, 'reason': f'Diff > {MAX_TOLERANCE_RP}'
                })
                return False

        except Exception as e:
            BotLogger.error(f"CRASH FOOTER: {e}")
            return False

    def read_customer_header(self):
        box = self.coords.get('header_customer_name_box')
        if not box: return ""
        full_ss = pyautogui.screenshot()
        raw_text = self.ocr_static_box(full_ss, box, debug_name="header_cust", mode='standard')
        return raw_text.strip().upper()

if __name__ == "__main__":
    bot = ERP_Auditor()
    bot.run_audit()