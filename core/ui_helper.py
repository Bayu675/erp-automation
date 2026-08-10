# erp-automation/core/ui_helper.py
"""
UI Helper dengan ASCII Art (No Rich Dependency)
Created By Bayu A.K.A Ryu
"""

import random
from datetime import datetime

# Christmas decorations
SNOW_CHARS = ["❄", "❅", "❆", "✻", "✼", "❊"]

class ChristmasUI:
    """UI Helper dengan ASCII Art"""
    
    def __init__(self):
        self.is_christmas_season = self._check_christmas_season()
    
    def _check_christmas_season(self):
        """Check kalau sekarang sekitar Natal (Dec 1 - Jan 7)"""
        now = datetime.now()
        return (now.month == 12 and now.day >= 1) or (now.month == 1 and now.day <= 7)
    
    def _make_snow_line(self, length=20):
        """Generate snow decoration line"""
        return " ".join([random.choice(SNOW_CHARS) for _ in range(length)])
    
    def print_banner(self, title, subtitle="", speed_mode=""):
        """Print banner dengan ASCII box"""
        snow = self._make_snow_line(20)
        
        # Calculate width
        max_width = max(len(title), len(subtitle) if subtitle else 0, 50)
        box_width = max_width + 20
        
        # Top border with snow
        print("╔" + "═" * 13 + " " + snow + " " + "═" * 13 + "╗")
        
        # Title line
        title_line = f"║ 🎅  {title}  🎄"
        padding = box_width - len(title_line) - 1
        print(title_line + " " * padding + "║")
        
        # Subtitle if exists
        if subtitle:
            subtitle_line = f"║ {subtitle}"
            padding = box_width - len(subtitle_line) - 1
            print(subtitle_line + " " * padding + "║")
        
        # Speed mode if exists
        if speed_mode:
            speed_line = f"║ ⚡ Speed Mode: {speed_mode}"
            padding = box_width - len(speed_line) - 1
            print(speed_line + " " * padding + "║")
        
        # Bottom border with snow
        print("╚" + "═" * 13 + " " + snow + " " + "═" * 13 + "╝")
    
    def print_menu(self, options):
        """Print menu dengan ASCII box"""
        # Calculate max width
        max_width = max(len(opt) for opt in options) + 4
        box_width = max(max_width, 60)
        
        # Top border
        title_section = " 🎁 MENU UTAMA "
        side_width = (box_width - len(title_section) - 2) // 2
        print("╭" + "─" * side_width + title_section + "─" * (box_width - side_width - len(title_section) - 2) + "╮")
        
        # Options
        for opt in options:
            line = f"│    {opt}"
            padding = box_width - len(line) - 1
            print(line + " " * padding + "│")
        
        # Bottom border
        print("╰" + "─" * (box_width - 2) + "╯")
    
    def print_success(self, message):
        """Print success message"""
        print(f"✅ {message}")
    
    def print_error(self, message):
        """Print error message"""
        print(f"❌ ERROR: {message}")
    
    def print_warning(self, message):
        """Print warning message"""
        print(f"⚠️  WARNING: {message}")
    
    def print_info(self, message):
        """Print info message"""
        print(f"ℹ️  {message}")
    
    def print_section_header(self, title):
        """Print section header"""
        print(f"\n{'='*50}")
        print(f"  {title}")
        print("="*50)
    
    def create_batch_table(self, stores):
        """Create batch table (ASCII)"""
        print("\n" + "="*60)
        print(f"  📋 ANTRIAN BATCH: {len(stores)} Toko")
        print("="*60)
        for idx, store in enumerate(stores, 1):
            print(f"  {idx}. {store}")
        print("="*60)
    
    def print_audit_summary(self, results):
        """Print audit summary table"""
        print("\n" + "="*70)
        print("  📊 AUDIT SUMMARY")
        print("="*70)
        
        # Header
        print(f"  {'No':<4} {'Store':<25} {'Status':<12} {'Amount':<15}")
        print("-"*70)
        
        # Rows
        for idx, result in enumerate(results, 1):
            store = result.get('store', 'Unknown')[:24]
            status = result.get('status', 'N/A')
            amount = result.get('amount', 0)
            
            status_icon = "✅" if status == "SUCCESS" else "❌"
            print(f"  {idx:<4} {store:<25} {status_icon} {status:<10} Rp {amount:>12,.0f}")
        
        print("="*70)
        
        # Summary stats
        total = len(results)
        success = sum(1 for r in results if r.get('status') == 'SUCCESS')
        failed = total - success
        
        print(f"\n  📈 Total: {total} | ✅ Success: {success} | ❌ Failed: {failed}")
        print("="*70)

    def print_price_mismatch(self, item_name, db_price, screen_price, diff, tolerance):
        """Print peringatan harga tidak sesuai (Single Audit)"""
        self.print_warning("PRICE MISMATCH DETECTED!")
        print(f"  📦 Item       : {item_name}")
        print(f"  📊 DB Price   : Rp {db_price:,.0f}")
        print(f"  🖥️  Screen Price: Rp {screen_price:,.0f}")
        print(f"  ⚖️  Difference : Rp {diff:,.0f} (Max Tolerance: {tolerance*100:.0f}%)")

    def print_transaction_summary(self, items_count, gross_total, netto_total, bot_total, screen_total, diff, is_valid):
        """Print hasil summary audit per satu transaksi"""
        print("\n" + "="*50)
        print("🧾 TRANSACTION SUMMARY")
        print("="*50)
        print(f"1. Total Items Audited       : {items_count}")
        print(f"2. Total Barang (Gross)      : Rp {gross_total:,.0f}")
        print(f"3. Total Netto Item          : Rp {netto_total:,.0f}")
        print("-" * 50)
        print(f"💰 GRAND TOTAL (BOT)         : Rp {bot_total:,.0f}")
        print(f"🖥️ GRAND TOTAL (LAYAR)       : Rp {screen_total:,.0f}")
        print("-" * 50)
    
    def print_strike_warning(self, store_name, strikes, max_strikes=3):
        """Print strike warning"""
        strike_bar = "█" * strikes + "░" * (max_strikes - strikes)
        print(f"\n⚠️  STRIKE WARNING: {store_name}")
        print(f"   Progress: [{strike_bar}] {strikes}/{max_strikes}")
        if strikes >= max_strikes:
            print("   🚫 MAKSIMUM STRIKES REACHED! Skipping store...")
    
    def print_progress(self, current, total, prefix="Progress"):
        """Print simple progress"""
        percentage = (current / total) * 100 if total > 0 else 0
        bar_length = 40
        filled = int(bar_length * current / total) if total > 0 else 0
        bar = "█" * filled + "░" * (bar_length - filled)
        print(f"\r{prefix}: [{bar}] {current}/{total} ({percentage:.1f}%)", end="", flush=True)
        if current >= total:
            print()  # New line when complete

# Create singleton instance
ui = ChristmasUI()
