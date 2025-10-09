# mix.py
import streamlit as st
from bs4 import BeautifulSoup
from urllib.parse import unquote
from pathlib import Path
from PIL import Image
from io import BytesIO
import tempfile
import requests
import base64, zipfile, io, os, re, numpy as np

# ================== CONFIG ==================
st.set_page_config(page_title="Profile + Notion + Spam + Waste", layout="wide")

# ================== CSS (Sidebar มีกรอบ + Card) ==================
st.markdown(
    """
    <style>
    :root { --brand:#4CAF50; --radius:16px; --shadow:0 4px 14px rgba(0,0,0,0.08); }
    [data-testid="stSidebar"]{
      background:#f6f8f7; border-right:4px solid var(--brand);
      box-shadow:2px 0 10px rgba(0,0,0,0.06); padding:12px 14px;
    }
    .sidebar-frame{
      background:#fff; border:2px solid var(--brand); border-radius:var(--radius);
      box-shadow:var(--shadow); padding:14px; margin-bottom:12px;
    }
    .sidebar-label{font-weight:700;color:#2c3e50;margin-bottom:10px;font-size:18px;}
    .pill{border:1px solid #e0e0e0;border-radius:999px;padding:3px 10px;font-size:12px;color:#455a64;
          display:inline-block;margin-right:6px;background:#fff;}
    .card{background:#fff;border:1px solid #eaeaea;border-radius:var(--radius);
          box-shadow:var(--shadow);padding:22px;margin-bottom:18px;}
    .subtle{color:#607d8b;font-size:13px;margin-top:-4px;}
    </style>
    """,
    unsafe_allow_html=True
)

# ================== SESSION ==================
if "page" not in st.session_state:
    st.session_state.page = "profile"

def nav_click(target: str):
    st.session_state.page = target

# ================== Helpers ==================
def _img(img, caption=None):
    """รองรับ st.image ทั้ง use_container_width ใหม่ และ use_column_width เก่า"""
    try:
        st.image(img, caption=caption, use_container_width=True)
    except TypeError:
        st.image(img, caption=caption, use_column_width=True)

def image_to_base64(path: str):
    """แปลงไฟล์ภาพเป็น Base64 data URI แบบปลอดภัย: ถ้าไม่เจอไฟล์ คืน None"""
    try:
        with open(path, "rb") as f:
            data = base64.b64encode(f.read()).decode("utf-8")
            return f"data:image/jpeg;base64,{data}"
    except Exception:
        return None

def first_existing_path(paths):
    for p in paths:
        if p and Path(p).exists():
            return p
    return None

# ===== Notion helpers (inline asset) =====
def data_uri_from_file(path: Path):
    try:
        mime = "image/png"
        if path.suffix.lower() in [".jpg", ".jpeg"]: mime = "image/jpeg"
        elif path.suffix.lower() == ".gif": mime = "image/gif"
        elif path.suffix.lower() == ".svg": mime = "image/svg+xml"
        with open(path, "rb") as f:
            b64 = base64.b64encode(f.read()).decode("utf-8")
        return f"data:{mime};base64,{b64}"
    except Exception:
        return None

def _resolve_local_path(base_dir: Path, url: str):
    if not url or url.startswith(("http://", "https://", "data:")):
        return None
    url = url.split("?")[0].split("#")[0]
    url = unquote(url)
    candidate = (base_dir / url).resolve()
    if candidate.exists():
        return candidate
    try:
        candidate = (base_dir / Path(url)).resolve()
        if candidate.exists():
            return candidate
    except Exception:
        pass
    return None

def _inline_css_urls(css_text: str, base_dir: Path) -> str:
    def repl(m):
        raw = m.group(1).strip().strip('"').strip("'")
        p = _resolve_local_path(base_dir, raw)
        if p:
            uri = data_uri_from_file(p)
            if uri:
                return f"url('{uri}')"
        return f"url('{raw}')"
    return re.sub(r"url\((.*?)\)", repl, css_text, flags=re.IGNORECASE)

def inline_assets(html_text: str, base_dir: Path):
    soup = BeautifulSoup(html_text, "html.parser")
    # inline images
    for img in soup.find_all("img"):
        if not img.get("src"):
            for k in ("data-src","data-original","data-lazy-src"):
                if img.get(k): img["src"] = img.get(k); break
        src = img.get("src")
        p = _resolve_local_path(base_dir, src)
        if p:
            uri = data_uri_from_file(p)
            if uri: img["src"] = uri
    # inline CSS files
    for link in soup.find_all("link", rel="stylesheet"):
        href = link.get("href")
        p = _resolve_local_path(base_dir, href)
        if p and p.exists():
            try:
                css_text = p.read_text(encoding="utf-8", errors="ignore")
                css_text = _inline_css_urls(css_text, p.parent)
                style_tag = soup.new_tag("style")
                style_tag.string = css_text
                link.replace_with(style_tag)
            except Exception:
                pass
    return str(soup)

def extract_first_html_from_zip(zf: zipfile.ZipFile):
    html_names = [n for n in zf.namelist() if n.lower().endswith(".html")]
    if not html_names: return None
    for n in html_names:
        if os.path.basename(n).lower() in ("index.html","notion.html"):
            return n
    return html_names[0]

# ================== Sidebar (มีกรอบ) ==================
with st.sidebar:
    st.markdown("<div class='sidebar-label'>📌 เลือกหน้า</div>", unsafe_allow_html=True)
    st.button("👤 Profile", key="profile_btn", use_container_width=True, on_click=nav_click, args=("profile",))
    st.button("🗒️ Notion Viewer", key="notion_btn", use_container_width=True, on_click=nav_click, args=("notion",))
    st.button("📧 Spam", key="spam_btn", use_container_width=True, on_click=nav_click, args=("spam",))
    st.button("🗑️ Waste", key="waste_btn", use_container_width=True, on_click=nav_click, args=("waste",))
    st.markdown('<hr style="border:none;border-top:1px solid #e8e8e8;margin:10px 0 8px;">', unsafe_allow_html=True)


page = st.session_state.page

# ================== PAGE 1: Profile ==================
def show_profile(name, student_id, major, interest, experience, skills, img_url=None):
    st.title("👤 Profile Page")

    # ถ้าไม่มีรูป ให้ผู้ใช้อัปโหลด/ใส่ URL
    if not img_url:
        c1, c2 = st.columns([1,1])
        with c1:
            up = st.file_uploader("อัปโหลดรูป (jpg/png)", type=["jpg","jpeg","png"])
            if up:
                data = up.read()
                b64 = base64.b64encode(data).decode("utf-8")
                img_url = f"data:image/jpeg;base64,{b64}"
        with c2:
            url = st.text_input("หรือใส่ URL ของรูป (http/https)")
            if url:
                img_url = url

    img_html = f'<img src="{img_url}" width="120" style="border-radius:50%; border:3px solid #4CAF50;">' if img_url else ""

    st.markdown(
        f"""
        <div style="display:flex; align-items:center; gap:20px; padding:20px; 
                    border-radius:15px; background-color:#f9f9f9; box-shadow:2px 2px 10px #ddd;">
            {img_html}
            <div>
                <h2 style="margin-bottom:5px;">{name}</h2>
                <p><b>รหัสนักศึกษา:</b> {student_id}<br>
                <b>สาขา:</b> {major}</p>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    with st.container():
        st.subheader("💡 ความสนใจด้าน Data Science / Data Mining")
        st.info(interest)

    with st.container():
        st.subheader("🚀 ประสบการณ์")
        st.write(experience)

    with st.container():
        st.subheader("🛠️ Skillset")
        cols = st.columns(2)
        for i, skill in enumerate(skills):
            with cols[i % 2]:
                st.success(skill)

    st.markdown("---")
    st.success("🎉 ขอบคุณที่เข้ามาชมโปรไฟล์ครับ")

# ================== PAGE 2: Notion ==================
def render_notion():
    st.markdown("<h2>🗒️ Notion Viewer</h2><div class='subtle'>แสดงเนื้อหา Notion ที่ export เป็น HTML/ZIP</div>", unsafe_allow_html=True)

    up = st.file_uploader("อัปโหลด Notion HTML หรือ ZIP", type=["html","htm","zip"])
    if not up:
        st.info("คำแนะนำ: ให้เลือกอัปโหลดไฟล์ **ZIP** ที่ได้จาก Notion Export (จะมีโฟลเดอร์ media ครบ) เพื่อให้รูปแสดงได้แน่นอน")
        st.markdown('</div>', unsafe_allow_html=True)
        return

    suffix = Path(up.name).suffix.lower()

    # กรณีอัปโหลด .html เดี่ยว: ไม่มีไฟล์รูปตามมา → รูปอาจไม่ขึ้น
    if suffix in [".html", ".htm"]:
        st.warning("คุณอัปโหลดไฟล์ HTML เดี่ยว — ถ้าในหน้าอ้างอิงรูปแบบ relative รูปอาจไม่แสดง แนะนำให้อัปโหลด **ZIP** จาก Notion Export")
        html = up.read().decode("utf-8", errors="ignore")
        st.components.v1.html(html, height=800, scrolling=True)
        st.markdown('</div>', unsafe_allow_html=True)
        return

    # กรณี ZIP: แตกไฟล์ → inline asset → แสดง
    if suffix == ".zip":
        try:
            # แตก zip ลง tempdir
            with tempfile.TemporaryDirectory() as td:
                tmpdir = Path(td)
                with zipfile.ZipFile(io.BytesIO(up.read())) as z:
                    z.extractall(tmpdir)

                # หาไฟล์ HTML หลัก (index.html ถ้าไม่มีเอาไฟล์แรก)
                candidate = None
                html_files = list(tmpdir.rglob("*.html"))
                if not html_files:
                    st.error("ไม่พบไฟล์ HTML ภายใน ZIP")
                    st.markdown('</div>', unsafe_allow_html=True)
                    return

                # ให้ priority กับ index.html
                for p in html_files:
                    if p.name.lower() == "index.html":
                        candidate = p
                        break
                if candidate is None:
                    candidate = html_files[0]

                # อ่าน html แล้ว inline รูป/CSS
                raw_html = candidate.read_text(encoding="utf-8", errors="ignore")
                inlined_html = inline_assets(raw_html, candidate.parent)

                # แสดงผล
                st.components.v1.html(inlined_html, height=800, scrolling=True)

                # เผื่อดีบัก: โชว์จำนวน asset ที่พบ
                num_imgs = len(list(candidate.parent.rglob("*.png"))) + len(list(candidate.parent.rglob("*.jpg"))) + len(list(candidate.parent.rglob("*.jpeg"))) + len(list(candidate.parent.rglob("*.gif"))) + len(list(candidate.parent.rglob("*.svg")))
                st.caption(f"✅ แสดงผลจาก ZIP (inline assets). พบไฟล์รูปทั้งหมด ~{num_imgs} ไฟล์ภายใน ZIP")
        except Exception as e:
            st.error(f"อ่าน ZIP ไม่สำเร็จ: {e}")

    st.markdown('</div>', unsafe_allow_html=True)

# ================== PAGE 3: Spam ==================
def render_spam():
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown("<h2>📧 SMS/Email Spam</h2><div class='subtle'>ทดสอบข้อความว่าเป็น Ham หรือ Spam</div>", unsafe_allow_html=True)

    txt = st.text_area("ใส่ข้อความที่ต้องการทำนาย", height=120, placeholder="เช่น: Win a FREE iPhone now! Click link…")
    model_path = st.text_input("Path โมเดล (เช่น spam_model.pkl)", value="spam_model.pkl")
    vec_path   = st.text_input("Path เวกเตอร์ (เช่น vectorizer.pkl)", value="vectorizer.pkl")
    run = st.button("ทำนาย")

    if run:
        try:
            import joblib
            model = joblib.load(model_path)
            vectorizer = joblib.load(vec_path)
            X = vectorizer.transform([txt])
            proba = getattr(model, "predict_proba", None)
            if proba:
                p = model.predict_proba(X)[0]
                ham_p, spam_p = float(p[0]), float(p[1])
                pred = "Ham" if ham_p >= spam_p else "Spam"
                st.success(f"ผลทำนาย: **{pred}** | Ham={ham_p:.4f}  Spam={spam_p:.4f}")
            else:
                y = model.predict(X)[0]
                st.success(f"ผลทำนาย: **{y}**")
        except Exception as e:
            st.error(f"เกิดข้อผิดพลาด: {e}")

    st.markdown('</div>', unsafe_allow_html=True)

# ================== PAGE 4: Waste ==================
def render_waste():
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown("<h2>🗑️ Waste Classification</h2><div class='subtle'>อัปโหลดภาพเพื่อทดสอบโมเดลแยกประเภทขยะ</div>", unsafe_allow_html=True)

    up_img = st.file_uploader("อัปโหลดรูปภาพ", type=["jpg","jpeg","png"])
    model_opt = st.selectbox("เฟรมเวิร์ก", ["TensorFlow/Keras","PyTorch"])
    model_path = st.text_input("Path โมเดล", value="waste_model.h5")
    infer = st.button("Predict")

    if infer and up_img:
        try:
            img = Image.open(up_img).convert("RGB").resize((224,224))
            arr = np.array(img)/255.0
            arr = np.expand_dims(arr, axis=0)

            if model_opt == "TensorFlow/Keras":
                import tensorflow as tf
                model = tf.keras.models.load_model(model_path)
                pred = model.predict(arr)[0]
            else:
                import torch
                model = torch.load(model_path, map_location="cpu")
                model.eval()
                with torch.no_grad():
                    t = torch.tensor(arr.transpose(0,3,1,2)).float()
                    pred = model(t).softmax(dim=1)[0].numpy()

            class_names = ["cardboard","glass","metal","paper","plastic","trash"]
            if len(pred) == len(class_names):
                idx = int(np.argmax(pred))
                st.success(f"ผลทำนาย: **{class_names[idx]}** | ความมั่นใจ {float(pred[idx]):.4f}")
            else:
                st.info(f"ผลลัพธ์ดิบ: {pred}")

            _img(img, caption="ภาพที่ใช้ทำนาย")
        except Exception as e:
            st.error(f"เกิดข้อผิดพลาด: {e}")
    elif infer and not up_img:
        st.warning("กรุณาอัปโหลดรูปก่อน")

    st.markdown('</div>', unsafe_allow_html=True)

# ================== ROUTING ==================
if page == "profile":
    # พยายามหารูปตามพาธยอดนิยม (รองรับ OneDrive)
    candidate = first_existing_path([
        r"C:\Users\usEr\Downloads\chai.jpg",
        r"C:\Users\usEr\OneDrive\Downloads\chai.jpg",
        r"C:\Users\usEr\Pictures\chai.jpg",
        r"C:\Users\usEr\OneDrive\Pictures\chai.jpg",
    ])
    my_img = image_to_base64(candidate) if candidate else None

    show_profile(
        name="นาย ศิรวัช ปัญญาสวรรค์",
        student_id="2313110526",
        major="Information Technology",
        interest="ผมสนใจด้าน Data Science เพราะมองว่า “ข้อมูล” สามารถบอกเล่าเรื่องราวและช่วยให้ตัดสินใจได้อย่างมีเหตุผล โดยเฉพาะการหาความสัมพันธ์หรือรูปแบบที่ซ่อนอยู่ในข้อมูล ซึ่งเป็นส่วนที่ท้าทายและสนุกมาก",
        experience="- 📌Mini Project วิชา ITE-436: Big Data & Data Mining — ทำโปรเจ็กต์ Spam Email Classification ด้วย SMSSpamCollection Dataset\n"
                   "- ☁️ โปรเจ็กต์วิเคราะห์ข้อมูล YouTube ศึกษาความสัมพันธ์ระหว่างความยาววิดีโอและยอดวิวโดยใช้ Pandas และ Seaborn\n"
                    " - 🧑‍💼Staff Event Maruya,Cosnatsu,TIGS,TGS\n"
                    " - 📸 ตากล้อง ถ่ายภาพในมหาวิทยาลัย,งานReshTech&ตั้งตัว",
        skills=["🐍 Python", "⚙️ SQL", "☁️ Streamlit", "🗄️ BigQuery", "✅ Excel", "📊 Matplotlib"],
        img_url=my_img  # อาจเป็น None ได้
    )

elif page == "notion":
    render_notion()

elif page == "spam":
    render_spam()

elif page == "waste":
    render_waste()
