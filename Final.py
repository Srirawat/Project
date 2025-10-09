# app_waste_streamlit.py
import os, json
from pathlib import Path
import numpy as np
from PIL import Image
import streamlit as st
import tensorflow as tf

# ============ Config ============ #
MODEL_PATH = "waste_model.keras"
CLASS_JSON = "class_names.json"
IMG_SIZE = (224, 224)

# ============ Load Model & Classes ============ #
@st.cache_resource
def load_model():
    return tf.keras.models.load_model(MODEL_PATH)

@st.cache_data
def load_classes():
    with open(CLASS_JSON, "r", encoding="utf-8") as f:
        return json.load(f)

def preprocess(img_pil: Image.Image) -> np.ndarray:
    img = img_pil.convert("RGB").resize(IMG_SIZE)
    arr = np.array(img).astype("float32") / 255.0
    return np.expand_dims(arr, axis=0)

def predict_image(model, img_pil, classes):
    x = preprocess(img_pil)
    prob = float(model.predict(x, verbose=0)[0][0])   # sigmoid -> scalar
    pred_idx = int(prob >= 0.5)
    pred_label = classes[pred_idx]
    confidence = prob if pred_idx == 1 else (1 - prob)
    return pred_label, float(confidence)

# ============ Streamlit UI ============ #
st.set_page_config(page_title="♻️ Waste Classification (Organic vs Reuse)", layout="centered")
st.title("♻️ Waste Classification — Organic vs Reuse")
st.caption("Final Project: Image Classification + Streamlit Demo")

# Sidebar
with st.sidebar:
    st.subheader("เกี่ยวกับโปรเจกต์")
    st.markdown(
        """
- **Task:** แบ่งขยะเป็น 2 ประเภท → **Organic** / **Reuse**  
- **Model:** CNN (TensorFlow/Keras)  
- **Demo:** Upload → Predict → แสดงผล  
        """
    )
    st.markdown("---")
    st.markdown("**Model:** waste_model.keras")
    st.markdown("**Classes:** class_names.json")

# Load model & class names
try:
    model = load_model()
    classes = load_classes()
except Exception as e:
    st.error(f"❌ โหลดโมเดลหรือไฟล์คลาสไม่สำเร็จ: {e}")
    st.stop()

# ----------- Single Image Predict Section ----------- #
st.subheader("🔍 อัปโหลดภาพเพื่อทำนายประเภทขยะ")
file = st.file_uploader("เลือกรูปภาพ (.jpg / .png)", type=["jpg", "jpeg", "png"])

if file is not None:
    img = Image.open(file)
    st.image(img, caption="ภาพที่อัปโหลด", use_column_width=True)
    if st.button("Predict"):
        label, conf = predict_image(model, img, classes)
        st.success(f"ผลลัพธ์: **{label}**  (ความมั่นใจ ≈ {conf*100:.1f}%)")
