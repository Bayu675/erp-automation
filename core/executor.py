# erp-automation/core/executor.py
import json
import time
import sys
import pyautogui
from typing import Dict, Any, List, Optional
from config.steps_config import PHASE_1_STEPS, RESET_STEPS
from config.speed_settings import SPEED_LEVELS 
import config.state as bot_state

COORD_FILE = "coordinates.json"
pyautogui.FAILSAFE = True 
VFP_ROW_HEIGHT = 18

class Executor:
    def __init__(self, speed_profile=None):
        self.coords: Dict[str, Any] = {}
        self.spd = speed_profile if speed_profile else SPEED_LEVELS['1']
        self.load_config()

    def load_config(self):
        try:
            with open(COORD_FILE, 'r') as f:
                self.coords = json.load(f)
        except FileNotFoundError:
            print(f"❌ Error: File '{COORD_FILE}' gak ada! Kalibrasi dulu bro.")
            sys.exit(1)

    def execute_step(self, step_id: str, step_msg: str, default_val_from_code: Optional[str] = None, delay: Optional[float] = None, y_offset: int = 0):
        # [FIX] Cek Stop Request di awal setiap langkah
        if bot_state.STOP_REQUESTED:
            print("\n🛑 STOP REQUESTED (Executor).")
            raise KeyboardInterrupt("User requested stop") # [FIX] Raise Exception, jangan sys.exit

        if step_id not in self.coords:
            print(f"⚠️  SKIP: Data '{step_msg}' gak ada di JSON.")
            return

        step_data = self.coords[step_id]
        action = step_data.get('action')

        print(f"🔹 {step_msg}...", end=" ", flush=True)

        try:
            if action == 'click':
                x = step_data['x']
                y = step_data['y']
                
                # APPLY OFFSET (Khusus Logic Turun Baris / Retry)
                if y_offset > 0:
                    y += y_offset
                    print(f"[Offset +{y_offset}px]...", end=" ")
                
                pyautogui.moveTo(x, y, duration=self.spd['mouse_duration']) 
                pyautogui.click()
                print(f"✅ Click ({x}, {y})")

            elif action == 'type':
                val = step_data.get('value')
                if val is None:
                    val = default_val_from_code
                
                if val:
                    pyautogui.write(str(val), interval=0.1)
                    print(f"✅ Typed '{val}'")
                else:
                    print("⚠️ Skip ngetik (Value kosong).")

            final_delay = delay if delay is not None else self.spd['action_delay']
            time.sleep(final_delay)

        except Exception as e:
            print(f"\n❌ Error: {e}")
            raise e # Lempar error ke atas biar ditangkap main loop

    def run_reset_sequence(self):
        print("\n🧹 JALANIN RITUAL RESET (Cuci Piring)...")
        for step in RESET_STEPS:
            custom_delay = step.get('custom_delay', 0.8)
            self.execute_step(step['id'], step['msg'], delay=custom_delay)
        print("✅ Reset Selesai. Form bersih.")

    def run_phase_1(self, retry_idx: int = 0, skip_customer_selection: bool = False, initial_wait: bool = True):
        print(f"\n🤖 STARTING AUTOMATION (PHASE 1) - Attempt #{retry_idx + 1}")
        print("==================================")
        
        if retry_idx == 0 and initial_wait:
            wait_time = self.spd['start_buffer']
            print("⚠️  GESER MOUSE KE POJOK KIRI-ATAS UNTUK STOP!")
            print(f"   Mulai dalam {wait_time} detik...")
            time.sleep(wait_time)
        
        print("🚀 GO!")

        for step_schema in PHASE_1_STEPS:
            s_id = step_schema['id']
            s_msg = step_schema['msg']
            s_val_default = step_schema.get('value') 
            s_custom_delay = step_schema.get('custom_delay')

            if skip_customer_selection and s_id in ["1_cust_dropdown_open", "2_cust_input_val", "3_cust_dropdown_close"]:
                continue
            
            # [FIX] Apply offset ke CHECKBOX SO dan ITEM ROW (keduanya klik di tabel)
            # Tanpa ini, bot stuck klik checkbox yang sama terus pas reject
            current_offset = 0
            if s_id in ["5_checkbox_add_so", "11_item_row"] and retry_idx > 0:
                current_offset = retry_idx * VFP_ROW_HEIGHT  # 18px per row
            
            self.execute_step(s_id, s_msg, default_val_from_code=s_val_default, delay=s_custom_delay, y_offset=current_offset)
        
        print("\n✅ PHASE 1 SELESAI.")
        return True