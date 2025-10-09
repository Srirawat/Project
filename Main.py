import streamlit as st
from bs4 import BeautifulSoup
import base64, os, zipfile, re
from urllib.parse import unquote
from pathlib import Path
from streamlit.components.v1 import html as st_html

# =============== Page Config ===============
st.set_page_config(page_title="Profile + Notion Viewer", layout="wide")

# =============== CSS Sidebar & Card Style ===============
st.markdown(
    """
    <style>
    [data-testid="stSidebar"] {
        background-color: #f9f9f9;
        border-right: 4px solid #4CAF50;
        padding: 18px;
        box-shadow: 2px 0px 8px rgba(0,0,0,0.08);
    }
    .sidebar-label { font-weight: 700; color:#2c3e50; margin-bottom:10px; font-size:18px; }
    </style>
    """,
    unsafe_allow_html=True
)

# =============== Helper: Convert image file to Base64 ===============
def image_to_base64(path):
    """แปลงไฟล์ภาพเป็น Base64 data URI"""
    with open(path, "rb") as f:
        data = base64.b64encode(f.read()).decode("utf-8")
        return f"data:image/jpeg;base64,{data}"

# =============== Session State: Page Selection ===============
if "page" not in st.session_state:
    st.session_state.page = "profile"

def nav_click(target):
    st.session_state.page = target

# =============== Sidebar Menu ===============
st.sidebar.markdown("<div class='sidebar-label'>📌 เลือกหน้า</div>", unsafe_allow_html=True)
st.sidebar.button("👤 Profile Page", key="profile_btn", use_container_width=True, on_click=nav_click, args=("profile",))
st.sidebar.button("📊 Notion → Streamlit Viewer", key="notion_btn", use_container_width=True, on_click=nav_click, args=("notion",))

page = st.session_state.page

# ===================== Profile Page =====================
def show_profile(name, student_id, major, interest, experience, skills, img_url=None):
    st.title("👤 Profile Page")

    st.markdown(
        f"""
        <div style="display:flex; align-items:center; gap:20px; padding:20px; 
                    border-radius:15px; background-color:#f9f9f9; box-shadow:2px 2px 10px #ddd;">
            <img src="{img_url}" width="120" style="border-radius:50%; border:3px solid #4CAF50;">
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

# ===================== Helper สำหรับ Notion Viewer =====================
def data_uri_from_file(path: Path):
    try:
        mime = "image/png"
        if path.suffix.lower() in [".jpg", ".jpeg"]:
            mime = "image/jpeg"
        elif path.suffix.lower() == ".gif":
            mime = "image/gif"
        elif path.suffix.lower() == ".svg":
            mime = "image/svg+xml"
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

    # Inline <img>
    for img in soup.find_all("img"):
        if not img.get("src"):
            for k in ("data-src", "data-original", "data-lazy-src"):
                if img.get(k):
                    img["src"] = img.get(k)
                    break
        src = img.get("src")
        p = _resolve_local_path(base_dir, src)
        if p:
            uri = data_uri_from_file(p)
            if uri:
                img["src"] = uri

    # Inline CSS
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
    if not html_names:
        return None
    for n in html_names:
        if os.path.basename(n).lower() in ("index.html", "notion.html"):
            return n
    return html_names[0]

# ===================== Routing =====================
if page == "profile":
    # ✅ ใช้ raw string เพื่อป้องกัน \U error
    my_img = image_to_base64(r"C:\Users\usEr\Downloads\chai.jpg")

    show_profile(
        name="นาย ศิรวัช ปัญญาสวรรค์",
        student_id="2313110526",
        major="Information Technology",
        interest="ผมสนใจด้าน Data Science เพราะมองว่า “ข้อมูล” สามารถบอกเล่าเรื่องราวและช่วยให้ตัดสินใจได้อย่างมีเหตุผล โดยเฉพาะการหาความสัมพันธ์หรือรูปแบบที่ซ่อนอยู่ในข้อมูล ซึ่งเป็นส่วนที่ท้าทายและสนุกมาก",
        experience="- 📌Mini Project วิชา ITE-436: Big Data & Data Mining — ทำโปรเจ็กต์ Spam Email Classification ด้วย SMSSpamCollection Dataset\n"
                   "- ☁️ โปรเจ็กต์วิเคราะห์ข้อมูล YouTube ศึกษาความสัมพันธ์ระหว่างความยาววิดีโอและยอดวิวโดยใช้ Pandas และ Seaborn",
        skills=["🐍 Python", "⚙️ SQL", "☁️ Streamlit", "🗄️ BigQuery", "✅ Excel", "📊 Matplotlib"],
        img_url=my_img
    )

elif page == "notion":
    st.title("🗒️ Notion → Streamlit")
    st.caption("แสดงผลไฟล์ HTML ที่ส่งออกจาก Notion (ฝังรูป, CSS, JS อัตโนมัติ)")

    st.sidebar.header("อัปโหลดไฟล์")
    mode = st.sidebar.radio("โหมดไฟล์", ["ZIP Export (.zip)", "HTML เดี่ยว (.html)"])

    uploaded_html = None
    base_dir = Path(".")

    if mode == "ZIP Export (.zip)":
        zip_file = st.sidebar.file_uploader("อัปโหลด ZIP จาก Notion Export", type=["zip"])
        if zip_file is not None:
            with zipfile.ZipFile(zip_file) as zf:
                target = extract_first_html_from_zip(zf)
                if not target:
                    st.error("❌ ไม่พบไฟล์ .html ใน ZIP")
                else:
                    st.success(f"พบไฟล์ HTML: {os.path.basename(target)}")
                    temp_dir = Path("notion_tmp")
                    temp_dir.mkdir(parents=True, exist_ok=True)
                    zf.extractall(temp_dir)
                    base_dir = (temp_dir / os.path.dirname(target)).resolve()
                    uploaded_html = (temp_dir / target).read_text(encoding="utf-8", errors="ignore")
    else:
        html_file = st.sidebar.file_uploader("อัปโหลดไฟล์ HTML", type=["html", "htm"])
        assets_dir = st.sidebar.text_input("โฟลเดอร์ assets (ถ้ามี)", value="")
        if html_file is not None:
            uploaded_html = html_file.read().decode("utf-8", errors="ignore")
            if assets_dir.strip():
                base_dir = Path(assets_dir).expanduser().resolve()

    if uploaded_html:
        st.subheader("พรีวิว (HTML + inline assets)")
        inlined = inline_assets(uploaded_html, base_dir)
        st_html(inlined, height=900, scrolling=True)
        st.toast("✅ โหลดเสร็จแล้ว", icon="🎉")
    else:
        st.info("📥 กรุณาอัปโหลดไฟล์ ZIP หรือ HTML เพื่อเริ่มต้น")
