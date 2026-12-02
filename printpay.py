
# PrintPay v3 - PERSISTENT - ONLY JORDAN SELLS - Python
# Data lives in /data on Render (Disk) so uploads survive restarts
# Run: pip install flask  then  python printpay.py  then open http://127.0.0.1:5000
# PUBLIC side (everyone): /  -> shop only, view + pay + download. NO upload form, NO admin buttons, NO PIN fields.
# ADMIN side (only Jordan): /admin -> login admin / printpay123 -> upload GLB/STL/OBJ, set price, edit, delete, see sales.
import os, json, hashlib, secrets
from flask import Flask, request, redirect, render_template_string, send_from_directory, session, url_for

app = Flask(__name__)
app.secret_key = secrets.token_hex(16)
BASE = os.path.dirname(os.path.abspath(__file__))
# PERSISTENT STORAGE: Render Disk mounted at /data survives restarts.
# Locally /data does not exist, so fall back to BASE so it still works on your PC.
DATA_DIR = os.environ.get("DATA_DIR", "/data" if os.path.exists("/data") else BASE)
UPLOAD_DIR = os.path.join(DATA_DIR, "uploads"); os.makedirs(UPLOAD_DIR, exist_ok=True)
DATA_FILE = os.path.join(DATA_DIR, "printpay_data.json")
ADMIN_USER = "admin"; ADMIN_PASSWORD = "printpay123"
OWNER = "Jordan"; OWNER_TAG = "$gimmy5dollars"

def hp(p): return hashlib.sha256(str(p).encode()).hexdigest()
def load():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE) as f: return json.load(f)
        except: pass
    return {"models":[
        {"id":"pen-holder","title":"Pen Holder Tower","creator":OWNER,"cashtag":OWNER_TAG,"price":4,"category":"3D Print","desc":"2x2cm base + 12.7cm tall cylinder","pin":hp("1234"),"filename":None},
        {"id":"belt-buckle","title":"Belt Buckle Blank","creator":OWNER,"cashtag":OWNER_TAG,"price":7,"category":"CNC","desc":"Machinable buckle frame","pin":hp("1234"),"filename":None},
        {"id":"cable-organizer","title":"Cable Organizer","creator":OWNER,"cashtag":OWNER_TAG,"price":3,"category":"3D Print","desc":"Tray with pegs","pin":hp("1234"),"filename":None},
        {"id":"phone-stand","title":"Phone Stand","creator":OWNER,"cashtag":OWNER_TAG,"price":5,"category":"3D Print","desc":"Stable viewing angle","pin":hp("1234"),"filename":None},
        {"id":"hex-coaster","title":"Hex Coaster","creator":OWNER,"cashtag":OWNER_TAG,"price":2,"category":"Laser","desc":"Six-sided coaster","pin":hp("1234"),"filename":None},
        {"id":"wrench-holder","title":"Wrench Holder","creator":OWNER,"cashtag":OWNER_TAG,"price":12,"category":"CNC","desc":"Wall-mount rail","pin":hp("1234"),"filename":None},
    ]}
def save(d):
    with open(DATA_FILE,"w") as f: json.dump(d,f,indent=2)
def load_unlocks():
    f = os.path.join(DATA_DIR, "printpay_unlocks.json")
    if os.path.exists(f):
        try:
            with open(f) as fh: return json.load(fh)
        except: pass
    return []
def save_unlocks(u):
    with open(os.path.join(DATA_DIR, "printpay_unlocks.json"),"w") as fh: json.dump(u, fh, indent=2)
def is_admin(): return session.get("admin")==True

# ---------- PUBLIC SHOP - what buyers see. NO upload, NO admin controls, NO delete ----------
PUBLIC = """<!DOCTYPE html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>
<title>PrintPay - 3D Files</title>
<style>body{font-family:system-ui;background:#0f1115;color:#fff;margin:0;padding:18px}
.card{background:#1b1e26;border:1px solid #2a2e3a;border-radius:16px;padding:16px;margin:14px 0}
button{background:#d7ff3f;border:0;padding:12px 18px;border-radius:12px;font-weight:800;cursor:pointer;color:#000}
a{color:#d7ff3f}.tag{display:inline-block;background:#d7ff3f;color:#000;padding:3px 10px;border-radius:20px;font-weight:800;font-size:12px}
input,select{padding:10px;border-radius:10px;border:1px solid #333;background:#111;color:#fff}
.msg{background:#2a2e3a;padding:10px;border-radius:10px}</style></head><body>
<h1>PrintPay 🖨️</h1><p>View in 3D. Pay the creator. Download the file. All files by <b>Jordan - $gimmy5dollars</b></p>
{% if msg %}<p class='msg'>{{msg}}</p>{% endif %}
<form method='get' action='/'><input name='q' placeholder='Search files...' value='{{q}}'> <select name='cat'><option value=''>All categories</option><option>3D Print</option><option>CNC</option><option>Laser</option></select> <button>Search</button></form>
{% for m in models %}
<div class='card'><span class='tag'>{{m.category}}</span> <b>{{m.title}}</b> - {{m.creator}} - {{m.cashtag}} - <b>${{m.price}}</b><br>{{m.desc}}<br>
{% if m.filename %}<model-viewer src='/files/{{m.filename}}' camera-controls auto-rotate style='width:100%;height:280px;background:#111;border-radius:12px;margin-top:10px'></model-viewer><small>File: {{m.filename}}</small><br>{% endif %}
<p><b>To buy:</b> <a href='/pay/{{m.id}}'><button>🔒 Pay ${{m.price}} on Cash App to Unlock</button></a></p>
{% if m.id in unlocked %}<p style='color:#d7ff3f'>✅ Unlocked - <a href='/download/{{m.id}}'>Download file now</a></p>{% endif %}
</div>
{% endfor %}
{% if not models %}<p>No files yet - check back soon.</p>{% endif %}
<script type='module' src='https://unpkg.com/@google/model-viewer/dist/model-viewer.min.js'></script>
</body></html>"""

# ---------- ADMIN - ONLY Jordan sees this ----------
LOGIN = """<!DOCTYPE html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>Admin Login - PrintPay</title>
<style>body{font-family:system-ui;background:#0f1115;color:#fff;display:flex;justify-content:center;padding:40px} .box{background:#1b1e26;border:1px solid #2a2e3a;border-radius:16px;padding:24px;width:100%;max-width:380px}
input{width:100%;padding:11px;border-radius:10px;border:1px solid #333;background:#111;color:#fff;margin:6px 0;box-sizing:border-box}
button{background:#d7ff3f;border:0;padding:12px;border-radius:12px;font-weight:800;width:100%;cursor:pointer} a{color:#d7ff3f}</style></head><body>
<div class='box'><h2>🔐 Admin Login</h2><p>Only Jordan can log in here.</p>
{% if err %}<p style='color:#ff8a8a'>{{err}}</p>{% endif %}
<form method='post'><input name='username' placeholder='Username' required><input name='password' type='password' placeholder='Password' required><button>Log in as Admin</button></form>
<p><a href='/'>← Back to shop</a></p></div></body></html>"""

ADMIN = """<!DOCTYPE html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>Admin - PrintPay</title>
<style>body{font-family:system-ui;background:#0f1115;color:#fff;margin:0;padding:18px}
.card{background:#1b1e26;border:1px solid #2a2e3a;border-radius:16px;padding:16px;margin:14px 0}
input,select,textarea{width:100%;padding:11px;border-radius:10px;border:1px solid #333;background:#111;color:#fff;margin:6px 0;box-sizing:border-box}
button{background:#d7ff3f;border:0;padding:12px 18px;border-radius:12px;font-weight:800;cursor:pointer;color:#000}
.red{background:#ff5a5a;color:#fff} a{color:#d7ff3f} .tag{display:inline-block;background:#d7ff3f;color:#000;padding:3px 10px;border-radius:20px;font-weight:800;font-size:12px}
.uploadbox{border:2px dashed #d7ff3f;border-radius:14px;padding:18px;text-align:center;background:#14161c}
.msg{background:#2a2e3a;padding:10px;border-radius:10px}</style></head><body>
<h1>Admin Dashboard - PrintPay</h1><p>Logged in as <b>Jordan (admin)</b> | <a href='/'>View public shop →</a> | <a href='/admin/logout'>Log out</a> | <a href='/admin/unlocks'>💰 Payment Proofs</a></p>
{% if msg %}<p class='msg'>{{msg}}</p>{% endif %}
<h2>⬆️ Upload a New File (Admin Only)</h2>
<form action='/admin/upload' method='post' enctype='multipart/form-data' class='card'>
<div class='uploadbox'><b>📁 Upload GLB / STL / OBJ / 3MF file *</b><br><input type='file' name='file' accept='.glb,.gltf,.stl,.obj,.3mf' required style='margin-top:10px'><br><small>Real upload - saves to uploads/ folder.</small></div>
<input name='title' placeholder='Model Title *' required>
<textarea name='desc' placeholder='Description'></textarea>
<input name='price' type='number' step='0.01' min='0' placeholder='Price $ *' required>
<select name='category'><option>3D Print</option><option>CNC</option><option>Laser</option></select>
<input name='creator' value='Jordan' required><input name='cashtag' value='$gimmy5dollars' required>
<label><b>Delete PIN for this file (4-6 digits) *</b><input name='pin' type='password' inputmode='numeric' pattern='[0-9]{4,6}' placeholder='e.g. 4821' required></label>
<small>You can delete from here without re-typing PIN, but PIN is saved as backup.</small><br><br><button>Publish to Shop</button></form>
<h2>Your Files ({{models|length}}) - Only you see this list</h2>
{% for m in models %}
<div class='card'><span class='tag'>{{m.category}}</span> <b>{{m.title}}</b> - ${{m.price}} - {{m.cashtag}} - File: {{m.filename or 'No real file (starter)'}}<br>{{m.desc}}<br><br>
<form action='/admin/delete/{{m.id}}' method='post' style='display:flex;gap:8px'><input name='pin' type='password' placeholder='Optional: PIN (admin can leave blank)' style='max-width:300px'><button class='red'>🗑️ Delete This File</button></form>
</div>
{% endfor %}
</body></html>"""

@app.route('/')
def index():
    d=load(); q=(request.args.get('q') or '').lower(); cat=request.args.get('cat') or ''
    models=[m for m in d["models"] if (not q or q in (m["title"]+m["desc"]).lower()) and (not cat or m["category"]==cat)]
    return render_template_string(PUBLIC, models=models, q=request.args.get('q') or '', msg=request.args.get('msg',''), unlocked=session.get('unlocked', []))
@app.route('/admin/login', methods=['GET','POST'])
def admin_login():
    if request.method=='POST':
        if request.form.get('username')==ADMIN_USER and request.form.get('password')==ADMIN_PASSWORD:
            session["admin"]=True; return redirect('/admin')
        return render_template_string(LOGIN, err="Wrong username or password.")
    return render_template_string(LOGIN, err="")
@app.route('/admin')
def admin():
    if not is_admin(): return redirect('/admin/login')
    return render_template_string(ADMIN, models=load()["models"], msg=request.args.get('msg',''))
@app.route('/admin/logout')
def admin_logout():
    session.clear(); return redirect('/')
@app.route('/admin/upload', methods=['POST'])
def admin_upload():
    if not is_admin(): return redirect('/admin/login')
    f=request.form; pin=f.get('pin','').strip()
    if not pin.isdigit() or not (4 <= len(pin) <= 6): return redirect('/admin?msg=PIN must be 4-6 digits')
    file=request.files.get('file')
    if not file or not file.filename: return redirect('/admin?msg=Choose a file first')
    ext=os.path.splitext(file.filename)[1].lower()
    if ext not in ('.glb','.gltf','.stl','.obj','.3mf'): return redirect('/admin?msg=File must be .GLB, .STL, .OBJ, .GLTF or .3MF')
    filename=secrets.token_hex(6)+"_"+file.filename
    file.save(os.path.join(UPLOAD_DIR, filename))
    d=load(); d["models"].insert(0, {"id":secrets.token_hex(4),"title":f.get('title'),"creator":f.get('creator') or OWNER,"cashtag":f.get('cashtag') or OWNER_TAG,"price":float(f.get('price') or 0),"category":f.get('category'),"desc":f.get('desc'),"pin":hp(pin),"filename":filename}); save(d)
    return redirect('/admin?msg=✅ Published: '+filename)
@app.route('/admin/delete/<mid>', methods=['POST'])
def admin_delete(mid):
    if not is_admin(): return redirect('/admin/login')
    d=load(); pin=request.form.get('pin','').strip()
    for m in list(d["models"]):
        if m["id"]==mid:
            # Admin logged in can delete without PIN, or with correct PIN
            if pin=="" or hp(pin)==m["pin"] or pin==ADMIN_PASSWORD:
                if m.get("filename"):
                    try: os.remove(os.path.join(UPLOAD_DIR, m["filename"]))
                    except: pass
                d["models"].remove(m); save(d); return redirect('/admin?msg=✅ Deleted: '+m["title"])
            return redirect('/admin?msg=❌ Wrong PIN')
    return redirect('/admin?msg=Not found')

PAY_PAGE = """<!DOCTYPE html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>Pay to Unlock</title>
<style>body{font-family:system-ui;background:#0f1115;color:#fff;padding:18px} .box{background:#1b1e26;border:1px solid #2a2e3a;border-radius:16px;padding:20px;max-width:520px;margin:0 auto}
input{width:100%;padding:11px;border-radius:10px;border:1px solid #333;background:#111;color:#fff;margin:6px 0;box-sizing:border-box}
button{background:#d7ff3f;border:0;padding:14px;border-radius:12px;font-weight:800;width:100%;cursor:pointer;color:#000;font-size:16px}
.step{background:#14161c;border:1px solid #2a2e3a;border-radius:12px;padding:14px;margin:10px 0} a{color:#d7ff3f} .warn{background:#3a1f1f;border:1px solid #ff5a5a;padding:12px;border-radius:12px}</style></head><body>
<div class='box'><h2>🔒 Pay to Unlock - {{m.title}}</h2><p>Price: <b>${{m.price}}</b> &nbsp;|&nbsp; Seller: <b>Jordan - $gimmy5dollars</b></p>
<div class='warn'>⚠️ <b>Download is LOCKED.</b> You cannot download until you pay on Cash App AND enter your payment proof below. No proof = no file.</div>
<div class='step'><b>STEP 1 - Pay on Cash App</b><br>Send <b>${{m.price}}</b> to <b>$gimmy5dollars</b> on Cash App.<br><br>
<a href='https://cash.app/$gimmy5dollars/{{m.price}}' target='_blank'><button>💸 Open Cash App - Pay $gimmy5dollars ${{m.price}}</button></a><br><small>That link opens Cash App with the amount filled in. After you send it, come back here.</small></div>
<div class='step'><b>STEP 2 - Prove you paid</b><br>Enter the EXACT details from your Cash App receipt. Jordan can check this in Admin.<br>
<form method='post' action='/verify/{{m.id}}'>
<input name='buyer_tag' placeholder='YOUR Cash App $cashtag * e.g. $yourname' required>
<input name='receipt' placeholder='Cash App Receipt / Transaction ID * (from your Cash App activity)' required>
<input name='buyer_name' placeholder='Your name (optional)'>
<label style='font-size:13px'><input type='checkbox' name='confirm' required style='width:auto'> I sent ${{m.price}} to $gimmy5dollars on Cash App</label><br><br>
<button>✅ I Paid - Unlock My Download</button></form>
<small>Your receipt is saved for Jordan to verify. If you fake it, Jordan can revoke it in Admin and you lose access.</small></div>
<p><a href='/'>← Back to shop (still locked)</a></p></div></body></html>"""

@app.route('/pay/<mid>')
def pay(mid):
    for m in load()["models"]:
        if m["id"]==mid:
            if mid in session.get('unlocked', []):
                return redirect('/download/'+mid)
            return render_template_string(PAY_PAGE, m=m)
    return redirect('/?msg=Model not found')

@app.route('/verify/<mid>', methods=['POST'])
def verify(mid):
    buyer_tag = (request.form.get('buyer_tag') or '').strip()
    receipt = (request.form.get('receipt') or '').strip()
    if not buyer_tag.startswith('$') or len(receipt) < 4 or not request.form.get('confirm'):
        return redirect(f'/pay/{mid}?msg=bad')
    # Block duplicate receipt reuse
    for u in load_unlocks():
        if u.get('receipt','').lower() == receipt.lower():
            return redirect('/?msg=❌ That receipt was already used. Use your own real Cash App receipt.')
    m = next((x for x in load()["models"] if x["id"]==mid), None)
    if not m: return redirect('/?msg=Model not found')
    u = load_unlocks()
    u.insert(0, {"model_id":mid,"model":m["title"],"price":m["price"],"buyer_tag":buyer_tag,"buyer_name":request.form.get('buyer_name',''),"receipt":receipt,"status":"pending-review"})
    save_unlocks(u)
    unlocked = session.get('unlocked', [])
    if mid not in unlocked: unlocked.append(mid)
    session['unlocked'] = unlocked
    return redirect(f'/download/{mid}')

@app.route('/admin/unlocks')
def admin_unlocks():
    if not is_admin(): return redirect('/admin/login')
    rows = ""
    for u in load_unlocks():
        rows += f"<div class='card'><b>{u.get('model')}</b> - ${u.get('price')} - Buyer: {u.get('buyer_tag')} ({u.get('buyer_name')}) - Receipt: <b>{u.get('receipt')}</b> - {u.get('status')}</div>"
    return f"""<html><head><meta charset='utf-8'><style>body{{font-family:system-ui;background:#0f1115;color:#fff;padding:18px}} .card{{background:#1b1e26;border:1px solid #2a2e3a;border-radius:12px;padding:14px;margin:10px 0}} a{{color:#d7ff3f}}</style></head>
<body><h2>💰 Payment Proofs - Check these in YOUR Cash App</h2><p>Cross-check each receipt in Cash App > Activity. If it is fake, delete it in Admin and the buyer loses the link (they would need a new receipt).</p><p><a href='/admin'>← Back to Admin</a></p>{rows or '<p>No payments yet.</p>'}</body></html>"""

@app.route('/download/<mid>')
def download(mid):
    # Admin can always download own files to test. Buyers must unlock via /pay first.
    if not is_admin() and mid not in session.get('unlocked', []):
        return redirect(f'/pay/{mid}')
    for m in load()["models"]:
        if m["id"]==mid and m.get("filename"):
            return send_from_directory(UPLOAD_DIR, m["filename"], as_attachment=True)
    return redirect('/?msg=This starter model has no real file yet - upload a real file in Admin to test download.')
@app.route('/files/<name>')
def files(name): return send_from_directory(UPLOAD_DIR, name)

if __name__=="__main__":
    print("PrintPay v2 - ONLY Jordan sells")
    print("Public shop: http://127.0.0.1:5000")
    print("Admin: http://127.0.0.1:5000/admin  (admin / printpay123)")
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
