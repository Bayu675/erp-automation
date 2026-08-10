import json
import time
import os
import sys
from typing import Dict, Any
from pynput import mouse
from config.steps_config import PHASE_1_STEPS, RESET_STEPS

# File path for saving the coordinates
COORD_FILE = "coordinates.json"

class Calibrator:
    def __init__(self):
        self.captured_coords: Dict[str, Any] = {}
        self.current_x = 0
        self.current_y = 0
        self.old_data = {}

        # [PENTING] Load data lama biar gak ilang pas partial update
        try:
            with open(COORD_FILE, 'r') as f:
                self.old_data = json.load(f)
                # Mulai dengan data lama, nanti kita timpa yang diedit aja
                self.captured_coords = self.old_data.copy() 
        except:
            self.old_data = {}

    def _on_click(self, x, y, button, pressed):
        """Callback for mouse listener."""
        if pressed and button == mouse.Button.left:
            self.current_x = int(x)
            self.current_y = int(y)
            return False # Stop listener

    def get_user_click(self) -> dict:
        """Waits for a single click."""
        print("   ⏳ Menunggu klik... (Arahkan mouse & Klik Kiri)")
        with mouse.Listener(on_click=self._on_click) as listener:
            listener.join()
        return {"x": self.current_x, "y": self.current_y}

    def run_calibration_wizard(self):
        print("\n🖱️  KALIBRASI PHASE 1 (INPUT LOGIC)")
        print("====================================")

        ALL_STEPS = PHASE_1_STEPS + RESET_STEPS
        
        # --- MENU SELEKSI LANGKAH ---
        print("MODE KALIBRASI:")
        print("   [1] Full Wizard (Semua Langkah dari Awal)")
        print("   [2] Select Step (Pilih Langkah Tertentu)")
        mode = input("👉 Pilih Mode [1/2]: ").strip()

        steps_to_run = ALL_STEPS # Default: Semua (Pakai list gabungan)

        if mode == '2':
            print("\nDAFTAR LANGKAH:")
            for idx, step in enumerate(ALL_STEPS):
                # Tampilkan nilai saat ini dari JSON lama
                curr_val = "Belum ada"
                if step['id'] in self.old_data:
                    if step['action'] == 'type':
                        curr_val = self.old_data[step['id']].get('value', '-')
                    else:
                        curr_val = "OK (Koordinat Tersimpan)"
                
                print(f"   [{idx+1}] {step['msg']} [Current: {curr_val}]")
            
            try:
                pilih = int(input("\n👉 Masukkan NOMOR langkah yang mau diedit: ")) - 1
                if 0 <= pilih < len(ALL_STEPS):
                    steps_to_run = [ALL_STEPS[pilih]] # Filter jadi 1 langkah
                    print(f"🔧 Mode Edit: {steps_to_run[0]['msg']}")
                else:
                    print("❌ Nomor salah. Batal."); return
            except ValueError:
                print("❌ Input harus angka."); return
        # ----------------------------

        print("\nPastikan layar input ERP sudah siap.")
        print("Tekan Ctrl+C jika ingin batal.\n")

        try:
            for step in steps_to_run:
                print(f"\n🔹 STEP: {step['msg']}")
                
                step_data = {
                    "action": step['action'],
                    "id": step['id']
                }

                # --- LOGIC KLIK ---
                if step['action'] == 'click':
                    coords = self.get_user_click()
                    print(f"   ✅ Captured: X={coords['x']}, Y={coords['y']}")
                    
                    # Konfirmasi
                    confirm = input("   Simpan posisi ini? [Y/n/retry]: ").lower()
                    while confirm == 'retry':
                        coords = self.get_user_click()
                        print(f"   ✅ Captured (Retry): X={coords['x']}, Y={coords['y']}")
                        confirm = input("   Simpan posisi ini? [Y/n/retry]: ").lower()
                    
                    if confirm == 'n':
                        print("   ⚠️ Skipped (Data lama tetap dipakai jika ada).")
                        continue 

                    step_data.update(coords)

                # --- LOGIC KETIK ---
                elif step['action'] == 'type':
                    # Cek nilai default (Prioritas: JSON Lama -> Config Python)
                    default_val = step.get('value', '') # Default dari Config
                    if step['id'] in self.old_data:
                        default_val = self.old_data[step['id']].get('value', default_val)

                    print(f"   ⌨️  Input Keyboard (Default saat ini: '{default_val}')")
                    user_input = input(f"   Ketik nilai baru (atau TEKAN ENTER untuk pakai default): ").strip()
                    
                    if user_input:
                        final_val = user_input
                        print(f"   ✅ Diupdate jadi: '{final_val}'")
                    else:
                        final_val = default_val
                        print(f"   ✅ Tetap pakai: '{final_val}'")
                    
                    step_data['value'] = final_val

                # Update memory (Timpa data lama dengan yang baru)
                self.captured_coords[step['id']] = step_data
                time.sleep(0.5)

            # SAVE FINAL
            self.save_to_file()

        except KeyboardInterrupt:
            print("\n❌ Kalibrasi dibatalkan user.")

    def save_to_file(self):
        try:
            with open(COORD_FILE, 'w') as f:
                json.dump(self.captured_coords, f, indent=4)
            print(f"\n💾 SUKSES! Konfigurasi disimpan ke '{COORD_FILE}'")
        except Exception as e:
            print(f"\n⛔ Gagal menyimpan file: {e}")

if __name__ == "__main__":
    app = Calibrator()
    app.run_calibration_wizard()