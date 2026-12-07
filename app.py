
import streamlit as st
import asyncio
import edge_tts

st.set_page_config(
    page_title="VoiceCraft",
    page_icon="🎙️"
)

st.title("🎙️ VoiceCraft")
st.subheader("Natural Voice Generator")
st.write("Buat narasi suara secara gratis.")

text = st.text_area(
    "Masukkan teks narasi:",
    height=180,
    placeholder="Tulis narasi kamu di sini..."
)

voice = st.selectbox(
    "Pilih karakter suara:",
    [
        "id-ID-ArdiNeural",
        "id-ID-GadisNeural"
    ],
    format_func=lambda x: (
        "Ardi — Pria Indonesia" if "Ardi" in x
        else "Gadis — Wanita Indonesia"
    )
)

rate = st.slider(
    "Kecepatan bicara",
    min_value=-20,
    max_value=20,
    value=-5
)

pitch = st.slider(
    "Tinggi rendah suara",
    min_value=-10,
    max_value=10,
    value=-2
)

async def generate_audio(text, voice, rate, pitch):
    communicate = edge_tts.Communicate(
        text,
        voice,
        rate=f"{rate:+d}%",
        pitch=f"{pitch:+d}Hz"
    )

    audio_data = b""

    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            audio_data += chunk["data"]

    return audio_data

if st.button("🎧 Generate Voice"):
    if not text.strip():
        st.warning("Masukkan teks narasi terlebih dahulu.")
    else:
        try:
            with st.spinner("Sedang membuat suara..."):
                audio = asyncio.run(
                    generate_audio(text, voice, rate, pitch)
                )

            if audio:
                st.success("Suara berhasil dibuat!")
                st.audio(audio, format="audio/mp3")

                st.download_button(
                    "⬇️ Download MP3",
                    data=audio,
                    file_name="voicecraft.mp3",
                    mime="audio/mpeg"
                )
            else:
                st.error("Audio tidak berhasil dibuat.")

        except Exception as e:
            st.error(f"Terjadi kesalahan: {e}")
