# erp-automation/core/web_server.py
import json
import os
import threading
from flask import Flask, render_template_string, request, redirect, url_for, flash
from werkzeug.serving import make_server

app = Flask(__name__)
app.secret_key = "super_secret_key_erp_bot"

# --- DATABASE HELPERS ---
def load_json(filename, default_data):
    if not os.path.exists(filename): return default_data
    try:
        with open(filename, 'r') as f: return json.load(f)
    except: return default_data

def save_json(filename, data):
    with open(filename, 'w') as f: json.dump(data, f, indent=4)

# --- HTML TEMPLATES ---
BASE_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>ERP Bot Dashboard</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <style>
        body { background-color: #f8f9fa; }
        .navbar { margin-bottom: 20px; }
        .table-wrapper { max-height: 600px; overflow-y: auto; }
        thead th { position: sticky; top: 0; background-color: #212529; color: white; z-index: 1; }
    </style>
</head>
<body>
    <nav class="navbar navbar-expand-lg navbar-dark bg-dark">
        <div class="container-fluid px-4">
            <a class="navbar-brand" href="/">🤖 ERP Bot Dashboard</a>
            <div class="collapse navbar-collapse">
                <ul class="navbar-nav me-auto">
                    <li class="nav-item"><a class="nav-link" href="/stores">🏪 Kelola Toko</a></li>
                    <li class="nav-item"><a class="nav-link" href="/master">🗄️ Master Data</a></li>
                </ul>
                <span class="navbar-text text-warning">
                    Tutup tab ini dan tekan ENTER di Terminal untuk mematikan Web.
                </span>
            </div>
        </div>
    </nav>
    <div class="container-fluid px-4">
        {% with messages = get_flashed_messages(with_categories=true) %}
            {% if messages %}
                {% for category, message in messages %}
                    <div class="alert alert-{{ 'success' if category == 'message' else category }} alert-dismissible fade show">
                        {{ message }}
                        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
                    </div>
                {% endfor %}
            {% endif %}
        {% endwith %}
        {% block content %}{% endblock %}
    </div>
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js"></script>
</body>
</html>
"""

HOME_HTML = BASE_HTML.replace("{% block content %}{% endblock %}", """
<div class="text-center mt-5">
    <h1>Selamat Datang di Web Dashboard! 🎅</h1>
    <p class="lead">Gunakan menu di atas untuk mengatur Database Toko dan Master Data Barang.</p>
</div>
""")

STORES_HTML = BASE_HTML.replace("{% block content %}{% endblock %}", """
<h2>🏪 Kelola Toko (Batch Mode)</h2>
<div class="card shadow-sm mt-3">
    <div class="card-body">
        <form action="/stores/add" method="POST" class="mb-4 d-flex gap-2">
            <input type="text" name="store_name" class="form-control" placeholder="Nama Toko Baru..." required>
            <button type="submit" class="btn btn-primary">Tambah</button>
        </form>
        <form action="/stores/update" method="POST">
            <table class="table table-hover align-middle">
                <thead class="table-dark">
                    <tr>
                        <th width="10%">Aktif</th>
                        <th>Nama Toko</th>
                        <th width="15%">Aksi</th>
                    </tr>
                </thead>
                <tbody>
                    {% for store in stores %}
                    <tr>
                        <td><input class="form-check-input fs-4" type="checkbox" name="selected_stores" value="{{ store.name }}" {% if store.selected %}checked{% endif %}></td>
                        <td class="fw-bold">{{ store.name }}</td>
                        <td><a href="/stores/delete/{{ store.name }}" class="btn btn-sm btn-danger" onclick="return confirm('Yakin hapus?')">Hapus</a></td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
            <button type="submit" class="btn btn-success w-100">💾 Simpan Perubahan Checkbox</button>
        </form>
    </div>
</div>
""")

MASTER_HTML = BASE_HTML.replace("{% block content %}{% endblock %}", """
<h2>🗄️ Master Data Manager</h2>

<ul class="nav nav-tabs mt-3" id="myTab" role="tablist">
  <li class="nav-item" role="presentation">
    <button class="nav-link active" id="items-tab" data-bs-toggle="tab" data-bs-target="#items" type="button" role="tab">📦 Database Barang</button>
  </li>
  <li class="nav-item" role="presentation">
    <button class="nav-link" id="rules-tab" data-bs-toggle="tab" data-bs-target="#rules" type="button" role="tab">⚙️ Rules & Logic</button>
  </li>
</ul>

<div class="tab-content" id="myTabContent">
  <!-- TAB 1: ITEMS -->
  <div class="tab-pane fade show active p-3 border border-top-0 bg-white" id="items" role="tabpanel">
      
      <form action="/master/batch_update" method="POST" id="batchForm">
          <div class="d-flex justify-content-between mb-3">
              <input type="text" id="searchInput" class="form-control w-50" placeholder="🔍 Cari nama barang (Ketik untuk filter)..." onkeyup="filterTable()">
              <button type="button" class="btn btn-warning" data-bs-toggle="modal" data-bs-target="#batchModal">
                  ✏️ Batch Update (Edit Terpilih)
              </button>
          </div>

          <div class="table-wrapper border">
              <table class="table table-hover align-middle mb-0" id="itemsTable">
                  <thead class="table-dark">
                      <tr>
                          <th width="5%"><input type="checkbox" class="form-check-input" id="checkAll" onclick="toggleAll(this)"></th>
                          <th width="40%">Nama Barang</th>
                          <th width="15%">Harga Dasar</th>
                          <th width="20%">Diskon Default</th>
                          <th width="10%">Tipe</th>
                          <th width="10%">Aksi</th>
                      </tr>
                  </thead>
                  <tbody>
                      {% for name, item in items.items() %}
                      <tr>
                          <td><input type="checkbox" class="form-check-input item-check" name="selected_items" value="{{ name }}"></td>
                          <td class="fw-bold item-name">{{ name }}</td>
                          <td>Rp {{ "{:,.0f}".format(item.base_price) }}</td>
                          <td>{{ item.default_discs | join(' + ') }}%</td>
                          <td>
                              {% if item.is_netto %}<span class="badge bg-info">Netto/Jasa</span>
                              {% else %}<span class="badge bg-secondary">Reguler</span>{% endif %}
                          </td>
                          <td><a href="/master/delete_item/{{ name }}" class="btn btn-sm btn-danger" onclick="return confirm('Hapus {{ name }}?')">🗑️</a></td>
                      </tr>
                      {% endfor %}
                  </tbody>
              </table>
          </div>

          <!-- MODAL BATCH UPDATE -->
          <div class="modal fade" id="batchModal" tabindex="-1">
            <div class="modal-dialog">
              <div class="modal-content">
                <div class="modal-header bg-warning">
                  <h5 class="modal-title">✏️ Batch Update Barang</h5>
                  <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                </div>
                <div class="modal-body">
                  <p class="text-muted small">Kosongkan kolom jika tidak ingin mengubah nilainya.</p>
                  <div class="mb-3">
                      <label>Harga Baru (Rp)</label>
                      <input type="number" name="new_price" class="form-control" placeholder="Contoh: 150000">
                  </div>
                  <div class="mb-3">
                      <label>Diskon Baru (Pisahkan dengan '+')</label>
                      <input type="text" name="new_disc" class="form-control" placeholder="Contoh: 45+10+5">
                  </div>
                  <div class="mb-3">
                      <label>Ubah Tipe Barang</label>
                      <select name="new_netto" class="form-select">
                          <option value="">-- Jangan Ubah --</option>
                          <option value="true">Jadikan Netto / Jasa (Tanpa Diskon Footer)</option>
                          <option value="false">Jadikan Reguler (Kena Diskon Footer)</option>
                      </select>
                  </div>
                </div>
                <div class="modal-footer">
                  <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Batal</button>
                  <button type="submit" class="btn btn-primary">Simpan Perubahan</button>
                </div>
              </div>
            </div>
          </div>
      </form>
  </div>

  <!-- TAB 2: RULES -->
  <div class="tab-pane fade p-3 border border-top-0 bg-white" id="rules" role="tabpanel">
      <form action="/master/update_rules" method="POST">
          <div class="row">
              <div class="col-md-6 mb-3">
                  <label class="fw-bold">🛠️ Kata Kunci Service/Jasa (Pisahkan dengan koma)</label>
                  <textarea name="service_items" class="form-control" rows="3">{{ rules.service_items | join(', ') }}</textarea>
                  <small class="text-muted">Contoh: BIAYA, ONGKOS, PACKING</small>
              </div>
              <div class="col-md-6 mb-3">
                  <label class="fw-bold">🚫 Kata Kunci Tanpa Diskon (Pisahkan dengan koma)</label>
                  <textarea name="no_discount_items" class="form-control" rows="3">{{ rules.no_discount_items | join(', ') }}</textarea>
              </div>
          </div>
          
          <hr>
          <h5 class="fw-bold">🧮 Conditional Pricing (Syarat Harga Khusus)</h5>
          <p class="text-muted small">Contoh: Jika nama barang mengandung "ALUMUNIUM" dan M2 <= 2, maka kalikan harga dengan 0.5 (Diskon 50%).</p>
          
          <div id="conditionalRules">
              {% for rule in rules.conditional_pricing %}
              <div class="row g-2 mb-2 rule-row align-items-center">
                  <div class="col-md-3"><input type="text" name="cond_contains[]" class="form-control" value="{{ rule.contains }}" placeholder="Kata Kunci (Misal: ALUMUNIUM)" required></div>
                  <div class="col-md-2">
                      <select name="cond_field[]" class="form-select">
                          <option value="m2" {% if rule.check_field == 'm2' %}selected{% endif %}>Cek M2</option>
                      </select>
                  </div>
                  <div class="col-md-2">
                      <select name="cond_operator[]" class="form-select">
                          <option value="<" {% if rule.operator == '<' %}selected{% endif %}>&lt; (Kurang Dari)</option>
                          <option value="<=" {% if rule.operator == '<=' %}selected{% endif %}>&lt;= (Kurang Sama Dengan)</option>
                          <option value=">" {% if rule.operator == '>' %}selected{% endif %}>&gt; (Lebih Dari)</option>
                          <option value=">=" {% if rule.operator == '>=' %}selected{% endif %}>&gt;= (Lebih Sama Dengan)</option>
                      </select>
                  </div>
                  <div class="col-md-2"><input type="number" step="0.01" name="cond_threshold[]" class="form-control" value="{{ rule.threshold }}" placeholder="Angka (Misal: 2)" required></div>
                  <div class="col-md-2"><input type="number" step="0.01" name="cond_factor[]" class="form-control" value="{{ rule.factor }}" placeholder="Faktor Kali (Misal: 0.5)" required></div>
                  <div class="col-md-1"><button type="button" class="btn btn-danger w-100" onclick="this.parentElement.parentElement.remove()">X</button></div>
              </div>
              {% endfor %}
          </div>
          <button type="button" class="btn btn-sm btn-outline-primary mt-2" onclick="addRuleRow()">+ Tambah Syarat Baru</button>
          
          <div class="mt-4">
              <button type="submit" class="btn btn-success w-100">💾 Simpan Semua Rules</button>
          </div>
      </form>
  </div>
</div>

<script>
// JS Untuk Filter Table
function filterTable() {
    let input = document.getElementById("searchInput").value.toUpperCase();
    let rows = document.getElementById("itemsTable").getElementsByTagName("tr");
    for (let i = 1; i < rows.length; i++) {
        let td = rows[i].getElementsByClassName("item-name")[0];
        if (td) {
            let txtValue = td.textContent || td.innerText;
            rows[i].style.display = txtValue.toUpperCase().indexOf(input) > -1 ? "" : "none";
        }
    }
}
// JS Untuk Check All
function toggleAll(source) {
    let checkboxes = document.querySelectorAll('.item-check');
    for(let i=0; i<checkboxes.length; i++) {
        // Hanya centang yang sedang tampil (tidak terfilter)
        if(checkboxes[i].closest('tr').style.display !== 'none') {
            checkboxes[i].checked = source.checked;
        }
    }
}
// JS Untuk Tambah Baris Rule
function addRuleRow() {
    let html = `
    <div class="row g-2 mb-2 rule-row align-items-center">
        <div class="col-md-3"><input type="text" name="cond_contains[]" class="form-control" placeholder="Kata Kunci (Misal: ALUMUNIUM)" required></div>
        <div class="col-md-2"><select name="cond_field[]" class="form-select"><option value="m2">Cek M2</option></select></div>
        <div class="col-md-2">
            <select name="cond_operator[]" class="form-select">
                <option value="<">&lt; (Kurang Dari)</option>
                <option value="<=">&lt;= (Kurang Sama Dengan)</option>
                <option value=">">&gt; (Lebih Dari)</option>
                <option value=">=">&gt;= (Lebih Sama Dengan)</option>
            </select>
        </div>
        <div class="col-md-2"><input type="number" step="0.01" name="cond_threshold[]" class="form-control" placeholder="Angka (Misal: 2)" required></div>
        <div class="col-md-2"><input type="number" step="0.01" name="cond_factor[]" class="form-control" placeholder="Faktor Kali (Misal: 0.5)" required></div>
        <div class="col-md-1"><button type="button" class="btn btn-danger w-100" onclick="this.parentElement.parentElement.remove()">X</button></div>
    </div>`;
    document.getElementById('conditionalRules').insertAdjacentHTML('beforeend', html);
}
</script>
""")

# --- ROUTES ---
@app.route('/')
def index(): return render_template_string(HOME_HTML)

@app.route('/stores')
def stores():
    data = load_json('stores.json', [])
    return render_template_string(STORES_HTML, stores=data)

@app.route('/stores/add', methods=['POST'])
def add_store():
    name = request.form.get('store_name').strip().upper()
    data = load_json('stores.json', [])
    if not any(s['name'] == name for s in data):
        data.append({"name": name, "selected": True})
        save_json('stores.json', data)
        flash(f"Toko {name} berhasil ditambahkan!")
    return redirect(url_for('stores'))

@app.route('/stores/update', methods=['POST'])
def update_stores():
    selected = request.form.getlist('selected_stores')
    data = load_json('stores.json', [])
    for store in data: store['selected'] = (store['name'] in selected)
    save_json('stores.json', data)
    flash("Status toko berhasil diupdate!")
    return redirect(url_for('stores'))

@app.route('/stores/delete/<name>')
def delete_store(name):
    data = load_json('stores.json', [])
    data = [s for s in data if s['name'] != name]
    save_json('stores.json', data)
    flash(f"Toko {name} berhasil dihapus!")
    return redirect(url_for('stores'))

# --- MASTER DATA ROUTES ---
@app.route('/master')
def master():
    data = load_json('master_data.json', {"items": {}, "rules": {}})
    return render_template_string(MASTER_HTML, items=data.get('items', {}), rules=data.get('rules', {}))

@app.route('/master/batch_update', methods=['POST'])
def master_batch_update():
    selected_items = request.form.getlist('selected_items')
    if not selected_items:
        flash("Tidak ada barang yang dipilih!", "warning")
        return redirect(url_for('master'))

    new_price = request.form.get('new_price').strip()
    new_disc = request.form.get('new_disc').strip()
    new_netto = request.form.get('new_netto').strip()

    data = load_json('master_data.json', {"items": {}, "rules": {}})
    items = data.get('items', {})

    # Parse Diskon
    parsed_discs = None
    if new_disc:
        parts = new_disc.replace('%', '').split('+')
        parsed_discs = []
        for p in parts:
            try: parsed_discs.append(float(p))
            except: parsed_discs.append(0.0)
        while len(parsed_discs) < 4: parsed_discs.append(0.0)
        parsed_discs = parsed_discs[:4]

    count = 0
    for name in selected_items:
        if name in items:
            if new_price: items[name]['base_price'] = float(new_price)
            if parsed_discs is not None: items[name]['default_discs'] = parsed_discs
            if new_netto == 'true': items[name]['is_netto'] = True
            elif new_netto == 'false': items[name]['is_netto'] = False
            count += 1

    save_json('master_data.json', data)
    flash(f"Berhasil mengupdate {count} barang sekaligus!")
    return redirect(url_for('master'))

@app.route('/master/delete_item/<name>')
def master_delete_item(name):
    data = load_json('master_data.json', {"items": {}, "rules": {}})
    if name in data.get('items', {}):
        del data['items'][name]
        save_json('master_data.json', data)
        flash(f"Barang '{name}' dihapus!")
    return redirect(url_for('master'))

@app.route('/master/update_rules', methods=['POST'])
def master_update_rules():
    data = load_json('master_data.json', {"items": {}, "rules": {}})
    
    # Parse comma separated strings
    svc_str = request.form.get('service_items', '')
    nd_str = request.form.get('no_discount_items', '')
    
    service_items = [x.strip().upper() for x in svc_str.split(',') if x.strip()]
    no_disc_items = [x.strip().upper() for x in nd_str.split(',') if x.strip()]
    
    # Parse Conditional Pricing Arrays
    contains = request.form.getlist('cond_contains[]')
    fields = request.form.getlist('cond_field[]')
    operators = request.form.getlist('cond_operator[]')
    thresholds = request.form.getlist('cond_threshold[]')
    factors = request.form.getlist('cond_factor[]')
    
    cond_rules = []
    for i in range(len(contains)):
        if contains[i].strip():
            try:
                cond_rules.append({
                    "contains": contains[i].strip().upper(),
                    "check_field": fields[i],
                    "operator": operators[i],
                    "threshold": float(thresholds[i]),
                    "action": "multiply_price",
                    "factor": float(factors[i])
                })
            except: pass # Skip if invalid number

    data['rules'] = {
        "service_items": service_items,
        "no_discount_items": no_disc_items,
        "conditional_pricing": cond_rules
    }
    
    save_json('master_data.json', data)
    flash("Rules & Logic berhasil disimpan!")
    return redirect(url_for('master'))

# --- SERVER CONTROL ---
class ServerThread(threading.Thread):
    def __init__(self, app):
        threading.Thread.__init__(self)
        self.server = make_server('127.0.0.1', 5000, app)
        self.ctx = app.app_context()
        self.ctx.push()
    def run(self): self.server.serve_forever()
    def shutdown(self): self.server.shutdown()

server_thread = None
def start_web_server():
    global server_thread
    if server_thread is None:
        server_thread = ServerThread(app)
        server_thread.start()
def stop_web_server():
    global server_thread
    if server_thread:
        server_thread.shutdown()
        server_thread.join()
        server_thread = None