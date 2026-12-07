
import streamlit as st
import edge_tts
import asyncio

st.set_page_config(
    page_title="VoiceCraft",
    page_icon="🎙️",
    layout="centered"
)

st.title("🎙️ VoiceCraft")
st.caption("AI Natural Horror Voice Generator")

st.markdown("---")

st.subheader("📝 Teks Narasi")

text = st.text_area(
    "Masukkan cerita kamu",
    height=220,
    placeholder="Malam itu, tidak ada seorang pun yang menyadari..."
)

st.subheader("🎭 Karakter Suara")

voice = st.selectbox(
    "Pilih suara",
    [
        "id-ID-ArdiNeural",
        "id-ID-GadisNeural"
    ],
    format_func=lambda x: (
        "Ardi - Pria Indonesia" if "Ardi" in x
        else "Gadis - Wanita Indonesia"
    )
)

style = st.selectbox(
    "Gaya pembawaan",
    [
        "Horor Misterius",
        "Horor Intens",
        "Storytelling Sinematik",
        "Natural"
    ]
)

presets = {
    "Horor Misterius": (-12, -3),
    "Horor Intens": (-8, -2),
    "Storytelling Sinematik": (-7, -1),
    "Natural": (0, 0)
}

default_rate, default_pitch = presets[style]

st.subheader("🎚️ Pengaturan Suara")

rate = st.slider(
    "Kecepatan bicara",
    -25, 10, default_rate
)

pitch = st.slider(
    "Tinggi rendah suara",
    -10, 10, default_pitch
)

volume = st.slider(
    "Volume",
    -20, 20, 0
)

async def generate_voice():
    communicate = edge_tts.Communicate(
        text=text,
        voice=voice,
        rate=f"{rate:+d}%",
        pitch=f"{pitch:+d}Hz",
        volume=f"{volume:+d}%"
    )

    audio = bytearray()

    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            audio.extend(chunk["data"])

    return bytes(audio)

st.markdown("---")

if st.button("🎧 GENERATE VOICE", use_container_width=True):

    if not text.strip():
        st.warning("Masukkan teks narasi terlebih dahulu.")

    else:
        try:
            with st.spinner("Sedang membuat narasi..."):
                audio = asyncio.run(generate_voice())

            if audio:
                st.success("Narasi berhasil dibuat!")

                st.audio(audio, format="audio/mp3")

                st.download_button(
                    "⬇️ DOWNLOAD MP3",
                    data=audio,
                    file_name="VoiceCraft_Horror.mp3",
                    mime="audio/mpeg",
                    use_container_width=True
                )

        except Exception as e:
            st.error(f"Gagal membuat suara: {e}")

st.markdown("---")
st.caption("VoiceCraft | Natural Voice Generator")
