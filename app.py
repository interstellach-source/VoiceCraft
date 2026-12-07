
import json
import os
import requests
import streamlit as st

# =====================================
# VOICECRAFT - VOXCPM2
# =====================================

st.set_page_config(
    page_title="VoiceCraft",
    page_icon="🎙️",
    layout="centered"
)

API_URL = "https://openbmb-voxcpm-demo.hf.space"

st.title("🎙️ VoiceCraft")
st.caption("AI Natural Horror Voice Generator")

st.divider()

st.subheader("📝 Teks Narasi")

text = st.text_area(
    "Masukkan cerita yang ingin dibacakan",
    height=200,
    placeholder="Malam itu, tidak ada seorang pun yang menyadari..."
)

st.subheader("🎤 Referensi Suara")

reference = st.file_uploader(
    "Upload rekaman suaramu sendiri",
    type=["wav", "mp3", "m4a"]
)

prompt_text = st.text_area(
    "Transkrip rekaman referensi",
    placeholder="Tuliskan kata-kata yang benar-benar diucapkan dalam rekaman."
)

st.caption(
    "Gunakan rekaman suara yang jelas. Transkrip harus sesuai dengan audio."
)

st.subheader("🎭 Gaya Narasi")

instruction = st.selectbox(
    "Pilih karakter pembawaan suara",
    [
        "Natural storytelling, warm and conversational",
        "Mysterious horror storytelling, calm and suspenseful",
        "Intense horror narration, emotional and dramatic",
        "Soft, realistic and expressive narration",
        "Dark documentary narration, deep and serious"
    ]
)

st.divider()

normalize = st.checkbox(
    "Normalisasi angka dan tanggal",
    value=False
)

denoise = st.checkbox(
    "Kurangi noise pada rekaman referensi",
    value=False
)


def generate_voice(text, instruction, reference, prompt_text,
                   normalize, denoise):

    # 1. Upload audio referensi
    upload_response = requests.post(
        f"{API_URL}/gradio_api/upload",
        files={
            "files": (
                reference.name,
                reference.getvalue(),
                reference.type or "application/octet-stream"
            )
        },
        timeout=120
    )

    upload_response.raise_for_status()

    uploaded_files = upload_response.json()

    if not uploaded_files:
        raise RuntimeError("Audio referensi gagal diunggah.")

    reference_path = uploaded_files[0]

    # 2. Kirim permintaan generate
    payload = {
        "data": [
            text,
            instruction,
            {
                "path": reference_path,
                "meta": {"_type": "gradio.FileData"}
            },
            True,
            prompt_text,
            2.0,
            normalize,
            denoise
        ]
    }

    generate_response = requests.post(
        f"{API_URL}/gradio_api/call/generate",
        json=payload,
        timeout=120
    )

    generate_response.raise_for_status()

    event_id = generate_response.json().get("event_id")

    if not event_id:
        raise RuntimeError("Server tidak memberikan ID proses.")

    # 3. Tunggu hasil generasi
    result_response = requests.get(
        f"{API_URL}/gradio_api/call/generate/{event_id}",
        stream=True,
        timeout=(30, 300)
    )

    result_response.raise_for_status()

    event_type = None
    result_data = None

    for line in result_response.iter_lines(decode_unicode=True):

        if not line:
            continue

        if line.startswith("event:"):
            event_type = line[6:].strip()

        elif line.startswith("data:"):
            data_text = line[5:].strip()

            if event_type == "complete":
                result_data = json.loads(data_text)
                break

            elif event_type == "error":
                raise RuntimeError(
                    f"Server VoxCPM2: {data_text}"
                )

    result_response.close()

    if not result_data:
        raise RuntimeError("Server tidak mengirim hasil audio.")

    # 4. Ambil URL hasil audio
    audio_info = result_data[0]

    if isinstance(audio_info, dict):
        audio_url = audio_info.get("url")
    else:
        audio_url = None

    if not audio_url:
        raise RuntimeError("URL hasil audio tidak ditemukan.")

    # 5. Download audio
    audio_response = requests.get(
        audio_url,
        timeout=180
    )

    audio_response.raise_for_status()

    return audio_response.content


if st.button("🎧 GENERATE VOICE", use_container_width=True):

    if not text.strip():
        st.warning("Masukkan teks narasi terlebih dahulu.")

    elif reference is None:
        st.warning("Upload rekaman suaramu terlebih dahulu.")

    elif not prompt_text.strip():
        st.warning("Masukkan transkrip rekaman referensi.")

    else:
        try:
            with st.spinner(
                "VoiceCraft sedang membuat suara... "
                "Mohon tunggu."
            ):

                audio_bytes = generate_voice(
                    text,
                    instruction,
                    reference,
                    prompt_text,
                    normalize,
                    denoise
                )

            st.success("Audio berhasil dibuat!")

            st.audio(
                audio_bytes,
                format="audio/mpeg"
            )

            st.download_button(
                label="⬇️ DOWNLOAD AUDIO",
                data=audio_bytes,
                file_name="VoiceCraft.mp3",
                mime="audio/mpeg",
                use_container_width=True
            )

        except Exception as error:
            st.error(f"Gagal membuat suara: {error}")

st.divider()

st.caption("VoiceCraft | Powered by VoxCPM2")
st.caption(
    "Menggunakan layanan demo VoxCPM2 publik. "
    "Ketersediaan dan kecepatan server dapat berubah."
)
