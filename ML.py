import pandas as pd, numpy as np, streamlit as st
from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB

# ---------- ตั้งค่าหน้าเว็บ ----------
st.set_page_config(page_title="Spam Classifier (Path Fixed)", layout="wide")
st.title("📧 Spam SMS/Email Classification (เวอร์ชันสั้นสุด)")
st.caption("โหลดข้อมูลจาก path โดยตรง เทรนโมเดล และทำนายข้อความได้ทันที")

# ---------- Path ของข้อมูล ----------
DATA_PATH = r"C:\Users\usEr\Desktop\Project\ML\data\SMSSpamCollection"  # 👈 เปลี่ยน path ให้ตรงของคุณ

# ---------- โหลดข้อมูล ----------
try:
    df = pd.read_csv(DATA_PATH, sep="\t", header=None, names=["label", "message"], encoding="utf-8")
    st.success(f"✅ โหลดข้อมูลจาก {DATA_PATH} สำเร็จ ({len(df)} แถว)")
except Exception as e:
    st.error(f"❌ โหลดข้อมูลไม่สำเร็จ: {e}")
    st.stop()

# ---------- เตรียมข้อมูล ----------
df["label"] = df["label"].astype(str).str.strip().str.lower().map({"ham": 0, "spam": 1})
df.dropna(subset=["message"], inplace=True)

# ---------- แบ่งข้อมูลและเทรนโมเดล ----------
X_train, X_test, y_train, y_test = train_test_split(
    df["message"], df["label"], test_size=0.2, random_state=42, stratify=df["label"]
)

vec = TfidfVectorizer(max_features=10000, stop_words="english")
Xtr, Xte = vec.fit_transform(X_train), vec.transform(X_test)
clf = MultinomialNB().fit(Xtr, y_train)

st.success("🎯 โมเดลเทรนสำเร็จ พร้อมใช้งานแล้ว!")

# ---------- ส่วนพยากรณ์ ----------
st.subheader("💬 ทดลองพยากรณ์ข้อความใหม่")
txt = st.text_area("พิมพ์ข้อความภาษาอังกฤษเพื่อทดสอบ", "Congratulations! You won a free ticket. Call now!!")

if st.button("Predict"):
    X = vec.transform([txt])
    probs = clf.predict_proba(X)[0]
    p_ham, p_spam = float(probs[0]), float(probs[1])
    pred = int(np.argmax(probs))

    if pred == 1:
        st.error(f"🚫 เป็น SPAM | P(spam) = {p_spam:.3f} | P(ham) = {p_ham:.3f}")
    else:
        st.success(f"✅ เป็น HAM | P(ham) = {p_ham:.3f} | P(spam) = {p_spam:.3f}")
