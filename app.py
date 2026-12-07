
import streamlit as st
import requests
import os
import json
import subprocess
import tempfile

from gradio_client import Client, handle_file


# =====================================
# CONFIGURATION
# =====================================

st.set_page_config(
    page_title="VoiceCraft",
    page_icon="🎙️",
    layout="centered"
)

API_URL = "https://openbmb-voxcpm-demo.hf.space"
WHISPER_SPACE = "abidlabs/whisper"


# =====================================
# HEADER
# =====================================

st.title("🎙️ VoiceCraft")
st.caption("AI Natural Horror Voice Generator")
st.divider()


# =====================================
# NARRATION TEXT
# =====================================

st.subheader("📝 Teks Narasi")

text = st.text_area(
    "Masukkan cerita kamu",
    height=200,
    placeholder="Malam itu, tidak ada seorang pun yang menyadari..."
)


# =====================================
# AUDIO UPLOAD
# =====================================

st.subheader("🎤 Referensi Suara")

reference = st.file_uploader(
    "Upload rekaman suaramu",
    type=["wav", "mp3", "m4a"]
)

trimmed_reference_bytes = None

if reference is not None:

    try:
        with tempfile.NamedTemporaryFile(
            delete=False,
            suffix=os.path.splitext(reference.name)[1]
        ) as source:

            source.write(reference.getvalue())
            source_path = source.name

        try:
            duration_result = subprocess.run(
                [
                    "ffprobe",
                    "-v", "error",
                    "-show_entries", "format=duration",
                    "-of", "default=noprint_wrappers=1:nokey=1",
                    source_path
                ],
                capture_output=True,
                text=True,
                check=True
            )

            duration = float(duration_result.stdout.strip())

            st.success(
                f"Audio berhasil dimuat: {duration:.1f} detik"
            )

            st.audio(reference.getvalue())

            st.subheader("✂️ Potong Audio")

            if duration > 0.1:

                start_time, end_time = st.slider(
                    "Pilih bagian audio yang ingin digunakan",
                    min_value=0.0,
                    max_value=float(round(duration, 1)),
                    value=(0.0, float(round(duration, 1))),
                    step=0.1,
                    format="%.1f detik"
                )

                if end_time > start_time:

                    with tempfile.NamedTemporaryFile(
                        delete=False,
                        suffix=".wav"
                    ) as output:

                        output_path = output.name

                    try:
                        subprocess.run(
                            [
                                "ffmpeg",
                                "-y",
                                "-ss", str(start_time),
                                "-i", source_path,
                                "-t", str(end_time - start_time),
                                "-vn",
                                "-acodec", "pcm_s16le",
                                "-ar", "44100",
                                "-ac", "1",
                                output_path
                            ],
                            capture_output=True,
                            check=True
                        )

                        with open(output_path, "rb") as audio:
                            trimmed_reference_bytes = audio.read()

                        st.caption(
                            f"Durasi potongan: "
                            f"{end_time - start_time:.1f} detik"
                        )

                        st.markdown("**Preview hasil potongan:**")

                        st.audio(
                            trimmed_reference_bytes,
                            format="audio/wav"
                        )

                    finally:
                        if os.path.exists(output_path):
                            os.remove(output_path)

                else:
                    st.warning("Pilih rentang audio yang valid.")

        finally:
            if os.path.exists(source_path):
                os.remove(source_path)

    except Exception as e:
        st.error(f"Gagal memproses audio: {e}")


# =====================================
# AUTOMATIC TRANSCRIPTION
# =====================================

st.subheader("📄 Transkrip Referensi")

if st.button(
    "✨ TRANSKRIP OTOMATIS",
    use_container_width=True
):

    if trimmed_reference_bytes is None:

        st.warning("Upload dan pilih potongan audio terlebih dahulu.")

    else:

        whisper_path = None

        try:
            with tempfile.NamedTemporaryFile(
                delete=False,
                suffix=".wav"
            ) as temp:

                temp.write(trimmed_reference_bytes)
                whisper_path = temp.name

            with st.spinner(
                "Whisper sedang mengenali ucapan Bahasa Indonesia..."
            ):

                whisper = Client(WHISPER_SPACE)

                result = whisper.predict(
                    handle_file(whisper_path),
                    api_name="/predict"
                )

            if isinstance(result, (tuple, list)):
                result = result[0]

            if isinstance(result, dict):
                result = (
                    result.get("text")
                    or result.get("transcription")
                    or str(result)
                )

            if not isinstance(result, str) or not result.strip():
                raise RuntimeError(
                    "Whisper tidak menghasilkan transkrip teks."
                )

            st.session_state["reference_transcript"] = result.strip()

            st.success("Transkrip berhasil dibuat!")

        except Exception as e:
            st.error(f"Gagal membuat transkrip: {e}")

        finally:
            if whisper_path and os.path.exists(whisper_path):
                os.remove(whisper_path)


prompt_text = st.text_area(
    "Hasil transkrip (boleh diedit)",
    key="reference_transcript",
    placeholder="Transkrip otomatis akan muncul di sini..."
)


# =====================================
# NARRATION STYLE
# =====================================

st.subheader("🎭 Gaya Narasi")

instruction = st.selectbox(
    "Pilih gaya suara",
    [
        "Natural storytelling, warm and conversational",
        "Mysterious horror storytelling, calm and suspenseful",
        "Intense horror narration, emotional and dramatic",
        "Soft, realistic and expressive narration",
        "Dark documentary narration, deep and serious"
    ]
)


# =====================================
# SETTINGS
# =====================================

st.subheader("⚙️ Pengaturan")

normalize = st.checkbox(
    "Normalisasi angka dan tanggal",
    value=False
)

denoise = st.checkbox(
    "Kurangi noise rekaman",
    value=False
)


# =====================================
# VOXCPM2 GENERATION
# =====================================

def generate_voice(
    text,
    instruction,
    reference_bytes,
    prompt_text,
    normalize,
    denoise
):

    upload_response = requests.post(
        f"{API_URL}/gradio_api/upload",
        files={
            "files": (
                "reference.wav",
                reference_bytes,
                "audio/wav"
            )
        },
        timeout=120
    )

    upload_response.raise_for_status()

    uploaded_files = upload_response.json()

    if not uploaded_files:
        raise RuntimeError("Upload referensi gagal.")

    reference_path = uploaded_files[0]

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

    response = requests.post(
        f"{API_URL}/gradio_api/call/generate",
        json=payload,
        timeout=120
    )

    response.raise_for_status()

    event_id = response.json().get("event_id")

    if not event_id:
        raise RuntimeError("ID proses tidak ditemukan.")

    result_response = requests.get(
        f"{API_URL}/gradio_api/call/generate/{event_id}",
        stream=True,
        timeout=(30, 300)
    )

    result_response.raise_for_status()

    event_type = None
    result_data = None

    try:
        for line in result_response.iter_lines(
            decode_unicode=True
        ):

            if not line:
                continue

            if line.startswith("event:"):
                event_type = line[6:].strip()

            elif line.startswith("data:"):

                data = line[5:].strip()

                if event_type == "complete":
                    result_data = json.loads(data)
                    break

                if event_type == "error":
                    raise RuntimeError(data)

    finally:
        result_response.close()

    if not result_data:
        raise RuntimeError("Hasil audio tidak diterima.")

    audio_info = result_data[0]

    if isinstance(audio_info, dict):

        audio_url = audio_info.get("url")

        if not audio_url and audio_info.get("path"):
            audio_url = (
                f"{API_URL}/gradio_api/file="
                f"{audio_info['path']}"
            )

    else:
        audio_url = None

    if not audio_url:
        raise RuntimeError("Alamat audio hasil tidak ditemukan.")

    if audio_url.startswith("/"):
        audio_url = API_URL + audio_url

    audio_response = requests.get(
        audio_url,
        timeout=180
    )

    audio_response.raise_for_status()

    content_type = audio_response.headers.get(
        "Content-Type",
        "audio/wav"
    )

    return audio_response.content, content_type


# =====================================
# GENERATE BUTTON
# =====================================

st.divider()

if st.button(
    "🎧 GENERATE VOICE",
    use_container_width=True
):

    if not text.strip():
        st.warning("Masukkan teks narasi.")

    elif trimmed_reference_bytes is None:
        st.warning("Upload dan potong audio referensi.")

    elif not prompt_text.strip():
        st.warning("Buat atau isi transkrip referensi.")

    else:

        try:
            with st.spinner(
                "VoiceCraft sedang membuat suara..."
            ):

                audio_bytes, content_type = generate_voice(
                    text,
                    instruction,
                    trimmed_reference_bytes,
                    prompt_text,
                    normalize,
                    denoise
                )

            st.success("Audio berhasil dibuat!")

            st.subheader("🎵 Hasil VoiceCraft")

            st.audio(
                audio_bytes,
                format=content_type
            )

            extension = (
                "mp3" if "mpeg" in content_type else "wav"
            )

            st.download_button(
                "⬇️ DOWNLOAD AUDIO",
                data=audio_bytes,
                file_name=f"VoiceCraft.{extension}",
                mime=content_type,
                use_container_width=True
            )

        except Exception as e:
            st.error(f"Gagal membuat suara: {e}")


# =====================================
# FOOTER
# =====================================

st.divider()

st.caption("🎙️ VoiceCraft | Powered by VoxCPM2")
st.caption("Automatic transcription powered by Whisper")
