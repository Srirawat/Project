# components/profile.py
import base64
from pathlib import Path
import streamlit as st

def image_to_base64(path: str | Path) -> str | None:
    """
    แปลงไฟล์ภาพเป็น Base64 data URI
    รองรับ .jpg/.jpeg/.png/.gif/.svg (default เป็น image/jpeg)
    """
    path = Path(path)
    if not path.exists():
        return None

    mime = "image/jpeg"
    suf = path.suffix.lower()
    if suf in [".png"]:
        mime = "image/png"
    elif suf in [".gif"]:
        mime = "image/gif"
    elif suf in [".svg"]:
        mime = "image/svg+xml"

    with open(path, "rb") as f:
        data = base64.b64encode(f.read()).decode("utf-8")
        return f"data:{mime};base64,{data}"

def show_profile(name: str,
                 student_id: str,
                 major: str,
                 interest: str,
                 experience: str,
                 skills: list[str],
                 img_url: str | None = None):
    st.title("👤 Profile Page")

    avatar_html = ""
    if img_url:
        avatar_html = f'<img src="{img_url}" width="120" style="border-radius:50%; border:3px solid #4CAF50;">'
    else:
        # fallback วงกลมเทาๆ ถ้าไม่มีรูป
        avatar_html = (
            '<div style="width:120px;height:120px;border-radius:50%;'
            'background:#ddd;border:3px solid #4CAF50;"></div>'
        )

    st.markdown(
        f"""
        <div style="display:flex; align-items:center; gap:20px; padding:20px; 
                    border-radius:15px; background-color:#f9f9f9; box-shadow:2px 2px 10px #ddd;">
            {avatar_html}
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
