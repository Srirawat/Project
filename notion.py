import streamlit as st
from bs4 import BeautifulSoup
import base64, os, zipfile, re
from urllib.parse import unquote
from pathlib import Path
from streamlit.components.v1 import html as st_html

# ===================== Helper Functions =====================
def data_uri_from_file(path: Path):
    """แปลงไฟล์ภาพเป็น data URI"""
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
    """หาพาธจริงของไฟล์ภายใน ZIP"""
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
    """แปลง url(...) ใน CSS ให้เป็น data URI"""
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
    """ฝัง (inline) รูปภาพ, CSS, JS"""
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

        # inline srcset
        srcset = img.get("srcset")
        if srcset:
            parts = [x.strip() for x in srcset.split(",") if x.strip()]
            new_parts = []
            for part in parts:
                pieces = part.split()
                url = pieces[0] if pieces else ""
                p2 = _resolve_local_path(base_dir, url)
                if p2:
                    uri2 = data_uri_from_file(p2)
                    if uri2:
                        suffix = f" {pieces[1]}" if len(pieces) > 1 else ""
                        new_parts.append(uri2 + suffix)
                        continue
                new_parts.append(part)
            img["srcset"] = ", ".join(new_parts)

        # inline background-image
        style = img.get("style")
        if style and "url(" in style:
            img["style"] = _inline_css_urls(style, base_dir)

    # Inline <source srcset=...>
    for source in soup.find_all("source"):
        srcset = source.get("srcset")
        if srcset:
            parts = [x.strip() for x in srcset.split(",") if x.strip()]
            new_parts = []
            for part in parts:
                pieces = part.split()
                url = pieces[0] if pieces else ""
                p2 = _resolve_local_path(base_dir, url)
                if p2:
                    uri2 = data_uri_from_file(p2)
                    if uri2:
                        suffix = f" {pieces[1]}" if len(pieces) > 1 else ""
                        new_parts.append(uri2 + suffix)
                        continue
                new_parts.append(part)
            source["srcset"] = ", ".join(new_parts)

    # Inline CSS (link rel="stylesheet")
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

    # Inline CSS ใน <style>
    for style in soup.find_all("style"):
        try:
            style.string = _inline_css_urls(style.text, base_dir)
        except Exception:
            pass

    # Inline JS
    for script in soup.find_all("script"):
        src = script.get("src")
        p = _resolve_local_path(base_dir, src)
        if p and p.exists():
            try:
                js_text = p.read_text(encoding="utf-8", errors="ignore")
                script.clear()
                script.string = js_text
                if "src" in script.attrs:
                    del script["src"]
            except Exception:
                pass

    return str(soup)

def extract_first_html_from_zip(zf: zipfile.ZipFile):
    """หาไฟล์ HTML จาก ZIP"""
    html_names = [n for n in zf.namelist() if n.lower().endswith(".html")]
    if not html_names:
        return None
    for n in html_names:
        if os.path.basename(n).lower() in ("index.html", "notion.html"):
            return n
    return html_names[0]


# ===================== Main App (Notion Viewer) =====================
st.set_page_config(page_title="Notion → Streamlit Viewer", layout="wide")
st.title("🗒️ Notion → Streamlit")
st.caption("แสดงผลไฟล์ HTML ที่ส่งออกจาก Notion โดยฝังรูปและ CSS/JS ภายใน Streamlit")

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

# ===================== แสดงผล =====================
if uploaded_html:
    st.subheader("พรีวิว (HTML + inline assets)")
    inlined = inline_assets(uploaded_html, base_dir)
    st_html(inlined, height=900, scrolling=True)
    st.toast("✅ โหลดเสร็จแล้ว", icon="🎉")
else:
    st.info("📥 กรุณาอัปโหลดไฟล์ ZIP หรือ HTML เพื่อเริ่มต้น")
