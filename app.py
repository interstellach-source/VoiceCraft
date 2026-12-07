
import streamlit as st
import asyncio
import edge_tts
import re

st.set_page_config(
    page_title="VoiceCraft",
    page_icon="🎙️"
)

st.title("🎙️ VoiceCraft")
st.subheader("Natural Horror Voice Generator")

text = st.text_area(
    "Masukkan teks narasi:",
    height=200,
    placeholder="Masukkan cerita horor kamu..."
)

voice = st.selectbox(
    "Karakter suara",
    ["id-ID-ArdiNeural", "id-ID-GadisNeural"],
    index=0
)

style = st.selectbox(
    "Gaya narasi",
    ["Horor Misterius", "Narasi Normal"]
)

def prepare_text(text):
    if style == "Horor Misterius":
        text = re.sub(r"\.\.\.", "... <break/>", text)
        text = text.replace(".", ". <break/>")
        text = text.replace("?", "? <break/>")
        text = text.replace("!", "! <break/>")

    return text

async def generate_audio(text, voice):
    communicate = edge_tts.Communicate(
        text,
        voice,
        rate="-10%",
        pitch="-4Hz"
    )

    audio_data = b""

    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            audio_data += chunk["data"]

    return audio_data

if st.button("🎧 Generate Voice"):
    if not text.strip():
        st.warning("Masukkan teks terlebih dahulu.")
    else:
        try:
            processed_text = prepare_text(text)

            with st.spinner("Membangun suasana horor..."):
                audio = asyncio.run(
                    generate_audio(processed_text, voice)
                )

            st.success("Narasi berhasil dibuat!")
            st.audio(audio, format="audio/mp3")

            st.download_button(
                "⬇️ Download MP3",
                audio,
                file_name="voicecraft_horror.mp3",
                mime="audio/mpeg"
            )

        except Exception as e:
            st.error(f"Terjadi kesalahan: {e}")
