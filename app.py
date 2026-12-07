import streamlit as st

st.set_page_config(
    page_title="VoiceCraft",
    page_icon="🎙️"
)

st.title("🎙️ VoiceCraft")
st.subheader("Natural Voice Generator")

st.write("Selamat datang di VoiceCraft!")

text = st.text_area("Masukkan teks narasi")

if st.button("Generate Voice"):
    if text.strip():
        st.success("Aplikasi berhasil dijalankan!")
    else:
        st.warning("Masukkan teks terlebih dahulu.")
