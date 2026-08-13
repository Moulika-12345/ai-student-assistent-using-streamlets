import streamlit as st
import sys
import traceback
from pathlib import Path

# Add project root directory to Python module search path
root_dir = Path(__file__).resolve().parent.parent.parent
if str(root_dir) not in sys.path:
    sys.path.append(str(root_dir))

from backend.modules.audio_engine import generate_audio

st.set_page_config(page_title="Audio Learning", page_icon="🎧", layout="wide")

st.title("🎧 Audio Learning System")
st.markdown("Convert any text, summary, or note into speech.")

text_to_convert = st.text_area("Enter text to convert to audio:", height=200)

if st.button("Generate Audio"):
    if not text_to_convert.strip():
        st.error("Please enter some text.")
    else:
        with st.spinner("Generating audio..."):
            try:
                temp_dir = root_dir / "temp"
                temp_dir.mkdir(parents=True, exist_ok=True)

                output_file = temp_dir / "output_audio.mp3"

                final_path = generate_audio(text_to_convert, str(output_file))
                final_p = Path(final_path)

                if not final_p.exists() or final_p.stat().st_size == 0:
                    st.error("Audio generation completed, but output file is missing or 0 bytes.")
                    st.stop()

                st.success("Audio generated successfully!")

                st.audio(str(final_p), format="audio/mp3")

                with open(final_p, "rb") as file_stream:
                    st.download_button(
                        label="Download Audio",
                        data=file_stream,
                        file_name="student_assistant_audio.mp3",
                        mime="audio/mp3"
                    )
            except Exception as e:
                st.error("Critical Exception during Audio Generation:")
                st.code(traceback.format_exc(), language="text")

