import streamlit as st
import sys
import os
import traceback
from pathlib import Path

# Add project root directory to Python module search path
root_dir = Path(__file__).resolve().parent.parent.parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

from backend.modules.video_engine import generate_3d_educational_video, StoryboardEngine
from backend.modules.translator import translate_text, validate_translation
from backend.core.llm import get_llm, check_ollama_connection
from langchain_core.messages import SystemMessage, HumanMessage

st.set_page_config(
    page_title="3D Multilingual Educational Cartoon Studio",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.title("🎬 3D Multilingual Educational Cartoon Studio")
st.markdown(
    "### Featuring **Professor RoboCat** — Friendly Blue Robotic Cat Teacher 🤖🐾\n"
    "Generate 3D animated educational explainer videos with speech narration in 30+ languages, interactive props, and subtitles."
)

# Text Ingestion Helpers
def extract_text_from_file(uploaded_file) -> str:
    """Extract text content from uploaded PDF, DOCX, PPTX, TXT, or CSV files."""
    file_name = uploaded_file.name.lower()
    text = ""
    try:
        if file_name.endswith(".pdf"):
            import fitz
            doc = fitz.open(stream=uploaded_file.read(), filetype="pdf")
            for page in doc:
                text += page.get_text() + "\n"
        elif file_name.endswith(".docx"):
            import docx
            doc = docx.Document(uploaded_file)
            for para in doc.paragraphs:
                text += para.text + "\n"
        elif file_name.endswith(".pptx"):
            import pptx
            prs = pptx.Presentation(uploaded_file)
            for slide in prs.slides:
                for shape in slide.shapes:
                    if hasattr(shape, "text"):
                        text += shape.text + "\n"
        else:
            text = uploaded_file.read().decode("utf-8", errors="ignore")
    except Exception as e:
        st.error(f"Error extracting text from {uploaded_file.name}: {e}")
    return text.strip()


# Sidebar Studio Controls
st.sidebar.header("🎨 Studio Customization & Settings")

input_mode = st.sidebar.radio("📥 Input Source:", ["Text / Script", "Upload Document (PDF/DOCX/PPTX/TXT)"])
video_script = ""

if input_mode == "Upload Document (PDF/DOCX/PPTX/TXT)":
    uploaded_doc = st.sidebar.file_uploader(
        "Drag and drop your lesson file:",
        type=["pdf", "docx", "pptx", "txt", "csv", "py"]
    )
    if uploaded_doc is not None:
        extracted = extract_text_from_file(uploaded_doc)
        st.sidebar.success(f"Extracted {len(extracted)} characters from `{uploaded_doc.name}`")
        if st.sidebar.button("🤖 Generate Lesson Script via Ollama (Llama 3.2)"):
            with st.spinner("Ollama Llama 3.2 is creating an educational script..."):
                try:
                    llm = get_llm()
                    prompt = f"Summarize and rewrite the following document into a 4-paragraph educational video script suitable for a cat teacher:\n\n{extracted[:3000]}"
                    res = llm.invoke([HumanMessage(content=prompt)])
                    video_script = res.content
                except Exception as e:
                    st.error(f"Ollama script generation error: {e}")
                    video_script = extracted[:1000]
        else:
            video_script = extracted[:1000]
else:
    sample_presets = {
        "AI & Neural Networks": (
            "Artificial Neural Networks are computing systems inspired by the biological neural networks in human brains!\n"
            "An artificial neuron receives input signals, processes them through weighted layers, and passes output to the next layer.\n"
            "Deep learning models use millions of these interconnected synaptic nodes to recognize faces, translate languages, and drive autonomous cars!\n"
            "Today, agentic AI systems use neural networks to reason, solve complex math, and create educational animations."
        ),
        "Photosynthesis (Science)": (
            "Photosynthesis is the magical process where green plants turn sunlight, carbon dioxide, and water into food and oxygen!\n"
            "Inside plant leaves, chlorophyll traps solar energy like tiny solar panels.\n"
            "Plants use this energy to split water molecules, releasing fresh oxygen into the air for us to breathe!\n"
            "Finally, glucose is created to nourish the plant and power all life on Earth."
        ),
        "Python Algorithms (Coding)": (
            "In Python programming, an algorithm is a step-by-step set of instructions to solve a specific problem!\n"
            "You can use conditional logic like if-else statements and loops to repeat repetitive tasks automatically.\n"
            "Data structures like lists and dictionaries help store and search information at lightning speed!\n"
            "Mastering algorithms allows programmers to build AI assistants, video games, and web search engines."
        )
    }

    selected_preset = st.sidebar.selectbox("Load Educational Sample Preset:", ["Custom Script"] + list(sample_presets.keys()))
    if selected_preset != "Custom Script":
        default_text = sample_presets[selected_preset]
    else:
        default_text = "Artificial Neural Networks are computing systems inspired by human brains, using layers of nodes to process data and learn patterns."

    video_script = st.text_area("Enter Educational Text or Script:", value=default_text, height=180)

# Settings Pickers
st.sidebar.markdown("---")

language = st.sidebar.selectbox(
    "🗣️ Narration Language:",
    [
        "Auto-Detect", "English", "Hindi", "Telugu", "Kannada", "Tamil", "Malayalam",
        "Marathi", "Gujarati", "Bengali", "Punjabi", "Urdu", "French", "German",
        "Spanish", "Portuguese", "Italian", "Japanese", "Chinese", "Korean",
        "Arabic", "Russian", "Turkish", "Dutch", "Thai", "Vietnamese", "Indonesian", "Malay"
    ]
)

persona = st.sidebar.selectbox(
    "🎭 Voice Persona:",
    ["Teacher Female", "Teacher Male", "Cartoon Child"]
)

theme = st.sidebar.selectbox(
    "🏞️ Environment Backdrop:",
    ["Science Lab", "Space Observatory", "AI Neural Laboratory", "Digital Classroom", "Nature Observatory"]
)

prop_type = st.sidebar.selectbox(
    "🌐 3D Interactive Topic Prop:",
    ["AI Neural Networks", "Coding & Flowcharts", "Science Atom & Physics"]
)

resolution = st.sidebar.selectbox(
    "📺 Quality Resolution:",
    ["1080p (Full HD)", "720p (HD)", "4K (Ultra HD)", "8K (Ultra HD)"]
).split()[0]

aspect_ratio = st.sidebar.selectbox(
    "📐 Aspect Ratio:",
    ["16:9 (Widescreen)", "9:16 (Vertical Reel/Short)", "1:1 (Square)"]
).split()[0]

# Translation & Storyboard Preview Expander
c1_p, c2_p = st.columns(2)
with c1_p:
    with st.expander("📋 View Auto-Generated Storyboard Breakdown", expanded=False):
        if video_script.strip():
            preview_scenes = StoryboardEngine.create_scenes(video_script)
            for sc in preview_scenes:
                st.markdown(
                    f"**Scene {sc['scene_num']}: {sc['title']}**\n"
                    f"- **RoboCat Pose:** `{sc['pose']}` | **Expression:** `{sc['expression']}`\n"
                    f"- **Script:** *\"{sc['script']}\"*"
                )

with c2_p:
    with st.expander(f"🌐 Live Translation Preview ({language})", expanded=False):
        if video_script.strip() and language not in ["English", "Auto-Detect"]:
            if st.button(f"Translate Script to {language} via Ollama"):
                with st.spinner(f"Ollama Llama 3.2 is translating script to {language}..."):
                    try:
                        translated_preview = translate_text(video_script, target_language=language)
                        st.success(f"Translation to {language} verified!")
                        st.text_area(f"Translated Script ({language}):", value=translated_preview, height=140)
                    except Exception as trans_err:
                        st.error(f"Translation Error: {trans_err}")
        else:
            st.info("Select a non-English language in the sidebar to preview translation.")

# Render Button
if st.button("🚀 Render Multilingual 3D Cartoon Video", type="primary", use_container_width=True):
    if not video_script.strip():
        st.error("Please enter or upload an educational script to generate the video.")
    else:
        temp_dir = root_dir / "temp"
        temp_dir.mkdir(parents=True, exist_ok=True)
        video_output = temp_dir / "professor_robocat_multilingual.mp4"

        progress_bar = st.progress(0)
        status_text = st.empty()

        status_text.text("Step 1/4: Analyzing Multi-Scene Storyboard & RoboCat Poses...")
        progress_bar.progress(20)

        status_text.text(f"Step 2/4: Synthesizing {language} Narration Voice ({persona}) via Edge-TTS...")
        progress_bar.progress(45)

        status_text.text("Step 3/4: Generating 3D Interactive Props & Lip-Sync Composites...")
        progress_bar.progress(70)

        status_text.text("Step 4/4: Exporting MP4 Video & SRT Subtitles via FFmpeg...")
        progress_bar.progress(90)

        try:
            final_video_path = generate_3d_educational_video(
                text=video_script,
                output_path=str(video_output),
                language=language,
                persona=persona,
                resolution=resolution,
                aspect_ratio=aspect_ratio,
                theme=theme,
                prop_type=prop_type
            )

            video_p = Path(final_video_path)

            if video_p.exists() and video_p.stat().st_size > 0:
                progress_bar.progress(100)
                status_text.text("Video Generation Complete!")
                st.success("🎉 3D Multilingual Educational Video successfully rendered!")

                # Video Player
                st.video(str(video_p))

                # Multi-Format Download Buttons
                c1, c2, c3 = st.columns(3)
                with c1:
                    with open(video_p, "rb") as vf:
                        st.download_button(
                            label="📥 Download MP4 Video",
                            data=vf,
                            file_name="professor_robocat_video.mp4",
                            mime="video/mp4"
                        )
                with c2:
                    audio_file_p = temp_dir / "narration_speech.mp3"
                    if audio_file_p.exists():
                        with open(audio_file_p, "rb") as af:
                            st.download_button(
                                label="🎵 Download Audio (MP3)",
                                data=af,
                                file_name="narration_audio.mp3",
                                mime="audio/mp3"
                            )
                with c3:
                    srt_file_p = temp_dir / "subtitles.srt"
                    if srt_file_p.exists():
                        with open(srt_file_p, "rb") as sf:
                            st.download_button(
                                label="💬 Download Subtitles (SRT)",
                                data=sf,
                                file_name="subtitles.srt",
                                mime="text/plain"
                            )
            else:
                st.error("Failed to generate video: Exported MP4 is missing or 0 bytes.")

        except Exception as e:
            st.error("Critical Error during 3D Video Generation:")
            st.code(traceback.format_exc(), language="text")



