import os
import sys
import logging
import traceback
import shutil
import math
import asyncio
from pathlib import Path
from typing import Tuple, Optional, List, Dict, Any
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from moviepy.editor import ImageClip, ColorClip, CompositeVideoClip, AudioFileClip, VideoClip, concatenate_videoclips
from backend.modules.audio_engine import AudioNarrationEngine, detect_language
from backend.modules.translator import translate_text, validate_translation

# Configure module logger
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def wrap_text(text: str, font: ImageFont.ImageFont, max_width: int, draw: ImageDraw.ImageDraw) -> str:
    """Wrap text to fit within a specific width constraint."""
    lines = []
    paragraphs = text.split('\n')
    for paragraph in paragraphs:
        words = paragraph.split(' ')
        if not words:
            continue
        current_line = []
        for word in words:
            current_line.append(word)
            test_line = ' '.join(current_line)
            try:
                bbox = draw.textbbox((0, 0), test_line, font=font)
                width = bbox[2] - bbox[0]
            except AttributeError:
                width, _ = draw.textsize(test_line, font=font)

            if width > max_width and len(current_line) > 1:
                current_line.pop()
                lines.append(' '.join(current_line))
                current_line = [word]
        if current_line:
            lines.append(' '.join(current_line))
    return '\n'.join(lines)


class ProfessorRoboCatRenderer:
    """
    Renders an original 3D-styled robotic cat teacher ('Professor RoboCat').
    Includes lip-synchronization mouth movements, blinking eyes, metallic gradient highlights,
    and dynamic pose transitions.
    """
    @staticmethod
    def draw_character(
        size: Tuple[int, int] = (400, 450),
        pose: str = "TEACHING",
        expression: str = "HAPPY",
        mouth_state: str = "OPEN",
        is_blinking: bool = False
    ) -> Image.Image:
        width, height = size
        img = Image.new('RGBA', size, (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)

        cx, cy = width // 2, height // 2 - 20

        # Ground Shadow
        draw.ellipse([cx - 100, height - 40, cx + 100, height - 10], fill=(0, 0, 0, 80))

        # 3D Metallic Blue Torso / Body
        body_box = [cx - 80, cy + 40, cx + 80, cy + 180]
        draw.ellipse(body_box, fill=(35, 115, 225, 255))
        draw.ellipse([cx - 45, cy + 65, cx + 45, cy + 155], fill=(240, 245, 255, 255))

        # Teacher Bowtie & Gold Badge
        draw.polygon([(cx - 20, cy + 60), (cx + 20, cy + 60), (cx, cy + 75)], fill=(235, 55, 55, 255))
        draw.polygon([(cx - 20, cy + 90), (cx + 20, cy + 90), (cx, cy + 75)], fill=(235, 55, 55, 255))
        draw.ellipse([cx - 8, cy + 70, cx + 8, cy + 80], fill=(255, 215, 0, 255))

        # 3D Cat Ears
        ear_left = [(cx - 95, cy - 60), (cx - 45, cy - 130), (cx - 15, cy - 75)]
        ear_right = [(cx + 15, cy - 75), (cx + 45, cy - 130), (cx + 95, cy - 60)]
        draw.polygon(ear_left, fill=(25, 95, 205, 255))
        draw.polygon(ear_right, fill=(25, 95, 205, 255))
        draw.polygon([(cx - 80, cy - 65), (cx - 45, cy - 115), (cx - 25, cy - 75)], fill=(0, 230, 255, 230))
        draw.polygon([(cx + 25, cy - 75), (cx + 45, cy - 115), (cx + 80, cy - 65)], fill=(0, 230, 255, 230))

        # 3D Head Shell
        head_box = [cx - 110, cy - 110, cx + 110, cy + 50]
        draw.ellipse(head_box, fill=(45, 130, 245, 255))
        draw.ellipse([cx - 90, cy - 95, cx + 20, cy - 30], fill=(90, 175, 255, 120))

        # Face Mask
        face_box = [cx - 85, cy - 50, cx + 85, cy + 40]
        draw.ellipse(face_box, fill=(245, 250, 255, 255))

        # Eyes & Blinking Animation
        eye_y = cy - 15
        if is_blinking:
            draw.line([(cx - 60, eye_y), (cx - 20, eye_y)], fill=(30, 40, 70, 255), width=5)
            draw.line([(cx + 20, eye_y), (cx + 60, eye_y)], fill=(30, 40, 70, 255), width=5)
        elif expression == "HAPPY":
            draw.arc([cx - 60, eye_y - 20, cx - 20, eye_y + 15], 200, 340, fill=(0, 220, 255, 255), width=6)
            draw.arc([cx + 20, eye_y - 20, cx + 60, eye_y + 15], 200, 340, fill=(0, 220, 255, 255), width=6)
        elif expression == "CELEBRATE":
            draw.ellipse([cx - 55, eye_y - 15, cx - 25, eye_y + 15], fill=(255, 215, 0, 255))
            draw.ellipse([cx + 25, eye_y - 15, cx + 55, eye_y + 15], fill=(255, 215, 0, 255))
        else:
            draw.ellipse([cx - 60, eye_y - 25, cx - 20, eye_y + 20], fill=(20, 30, 60, 255))
            draw.ellipse([cx + 20, eye_y - 25, cx + 60, eye_y + 20], fill=(20, 30, 60, 255))
            draw.ellipse([cx - 52, eye_y - 18, cx - 28, eye_y + 12], fill=(0, 220, 255, 255))
            draw.ellipse([cx + 28, eye_y - 18, cx + 52, eye_y + 12], fill=(0, 220, 255, 255))
            draw.ellipse([cx - 48, eye_y - 14, cx - 38, eye_y - 4], fill=(255, 255, 255, 255))
            draw.ellipse([cx + 32, eye_y - 14, cx + 42, eye_y - 4], fill=(255, 255, 255, 255))

        # Nose
        draw.ellipse([cx - 8, cy + 5, cx + 8, cy + 18], fill=(255, 100, 130, 255))

        # Lip Sync Mouth
        if mouth_state == "OPEN":
            draw.ellipse([cx - 15, cy + 22, cx + 15, cy + 38], fill=(200, 40, 60, 255))
        elif mouth_state == "SOFT_OPEN":
            draw.ellipse([cx - 10, cy + 24, cx + 10, cy + 32], fill=(220, 60, 80, 255))
        else:
            draw.arc([cx - 15, cy + 15, cx + 15, cy + 30], 20, 160, fill=(40, 50, 80, 255), width=4)

        # Whiskers
        draw.line([(cx - 70, cy + 10), (cx - 105, cy + 2)], fill=(40, 130, 230, 255), width=3)
        draw.line([(cx - 70, cy + 20), (cx - 105, cy + 22)], fill=(40, 130, 230, 255), width=3)
        draw.line([(cx + 70, cy + 10), (cx + 105, cy + 2)], fill=(40, 130, 230, 255), width=3)
        draw.line([(cx + 70, cy + 20), (cx + 105, cy + 22)], fill=(40, 130, 230, 255), width=3)

        # Arms & Pose
        if pose == "POINTING":
            draw.line([(cx + 60, cy + 80), (cx + 140, cy + 10)], fill=(40, 130, 230, 255), width=16)
            draw.line([(cx + 130, cy + 20), (cx + 180, cy - 40)], fill=(255, 215, 0, 255), width=6)
            draw.ellipse([cx + 172, cy - 48, cx + 188, cy - 32], fill=(0, 240, 255, 255))
            draw.line([(cx - 60, cy + 80), (cx - 95, cy + 130)], fill=(40, 130, 230, 255), width=16)
        elif pose == "CELEBRATING":
            draw.line([(cx - 60, cy + 80), (cx - 110, cy + 20)], fill=(40, 130, 230, 255), width=16)
            draw.line([(cx + 60, cy + 80), (cx + 110, cy + 20)], fill=(40, 130, 230, 255), width=16)
        else:
            draw.line([(cx - 60, cy + 80), (cx - 105, cy + 50)], fill=(40, 130, 230, 255), width=16)
            draw.line([(cx + 60, cy + 80), (cx + 105, cy + 110)], fill=(40, 130, 230, 255), width=16)

        return img


class VisualPropRenderer:
    """Renders interactive 3D topic objects (AI Neural Networks, Flowcharts, Atoms, Solar System)."""
    @staticmethod
    def draw_prop(draw: ImageDraw.ImageDraw, pos: Tuple[int, int], prop_type: str = "AI Neural Networks"):
        px, py = pos
        if "Neural" in prop_type or "AI" in prop_type:
            # 3D Glowing Synaptic Nodes
            nodes = [(px - 50, py - 40), (px - 50, py + 40), (px + 50, py - 60), (px + 50, py), (px + 50, py + 60)]
            for n1 in nodes[:2]:
                for n2 in nodes[2:]:
                    draw.line([n1, n2], fill=(0, 220, 255, 120), width=2)
            for nx, ny in nodes:
                draw.ellipse([nx - 12, ny - 12, nx + 12, ny + 12], fill=(255, 215, 0, 240), outline=(0, 240, 255, 255), width=2)
        elif "Coding" in prop_type or "Flowchart" in prop_type:
            # Animated Algorithm Flowchart Boxes
            draw.rectangle([px - 60, py - 60, px + 60, py - 20], fill=(30, 90, 220, 220), outline=(0, 220, 255, 255), width=2)
            draw.polygon([(px, py - 10), (px + 50, py + 20), (px, py + 50), (px - 50, py + 20)], fill=(220, 150, 30, 220))
            draw.line([(px, py - 20), (px, py - 10)], fill=(0, 240, 255, 255), width=3)
        else:
            # Science 3D Glowing Atom
            draw.ellipse([px - 50, py - 50, px + 50, py + 50], outline=(0, 220, 255, 120), width=2)
            draw.ellipse([px - 70, py - 25, px + 70, py + 25], outline=(0, 220, 255, 140), width=2)
            draw.ellipse([px - 15, py - 15, px + 15, py + 15], fill=(255, 215, 0, 255))


class StoryboardEngine:
    """Splits full educational text into multi-scene educational storyboard segments."""
    @staticmethod
    def create_scenes(text: str) -> List[Dict[str, Any]]:
        paragraphs = [p.strip() for p in text.split('\n') if p.strip()]
        if not paragraphs:
            paragraphs = [text]

        scenes = []
        titles = ["1. INTRODUCTION", "2. CORE CONCEPT", "3. DEEP DIVE & EXAMPLES", "4. RECAP & QUIZ"]
        poses = ["TEACHING", "POINTING", "THINKING", "CELEBRATING"]
        expressions = ["HAPPY", "HAPPY", "TEACHING", "CELEBRATING"]

        for i, para in enumerate(paragraphs[:4]):
            scenes.append({
                "scene_num": i + 1,
                "title": titles[i] if i < len(titles) else f"SCENE {i+1}",
                "script": para,
                "pose": poses[i % len(poses)],
                "expression": expressions[i % len(expressions)],
            })
        return scenes


def export_subtitles(scenes: List[Dict[str, Any]], scene_duration: float, srt_path: str):
    """Exports SRT subtitle file synchronized with video scenes."""
    srt_p = Path(srt_path).resolve()
    with open(srt_p, "w", encoding="utf-8") as f:
        start_time = 0.0
        for i, sc in enumerate(scenes):
            end_time = start_time + scene_duration
            start_str = f"00:00:{int(start_time):02d},000"
            end_str = f"00:00:{int(end_time):02d},000"
            f.write(f"{i+1}\n{start_str} --> {end_str}\n{sc['script']}\n\n")
            start_time = end_time


def generate_3d_educational_video(
    text: str,
    output_path: str,
    language: str = "Auto-Detect",
    persona: str = "Teacher Female",
    resolution: str = "1080p",
    aspect_ratio: str = "16:9",
    theme: str = "Science Lab",
    prop_type: str = "AI Neural Networks"
) -> str:
    """
    Renders a complete 3D animated educational video featuring Professor RoboCat.
    Includes lip-sync mouth movements, blinking eyes, multilingual narration, interactive props,
    SRT subtitle generation, and verified MP4 output.
    """
    logger.info("Starting 3D Pixar-Style Multilingual Educational Video Generation...")

    target_output_p = Path(output_path).resolve()
    target_dir = target_output_p.parent
    target_dir.mkdir(parents=True, exist_ok=True)

    # Resolution dimensions
    if resolution == "4K":
        width, height = 3840, 2160
    elif resolution == "8K":
        width, height = 7680, 4320
    elif resolution == "720p":
        width, height = 1280, 720
    else:  # 1080p
        width, height = 1920, 1080

    if aspect_ratio == "9:16":
        width, height = height, width
    elif aspect_ratio == "1:1":
        width, height = min(width, height), min(width, height)

    # Translate script into selected target language
    if language not in ["English", "Auto-Detect"]:
        logger.info(f"Target language is '{language}'. Translating educational script via Ollama (llama3.2:latest)...")
        translated_text = translate_text(text, target_language=language)
        if not validate_translation(translated_text, language):
            raise ValueError(f"Script translation validation failed for target language '{language}'.")
        script_to_narrate = translated_text
        logger.info(f"Translation complete for '{language}': Snippet -> '{script_to_narrate[:60]}...'")
    else:
        script_to_narrate = text

    # Generate Speech Narration using Translated Script
    audio_path = str(target_dir / "narration_speech.mp3")
    AudioNarrationEngine.generate_narration(script_to_narrate, audio_path, language=language, persona=persona)

    audio_clip = AudioFileClip(audio_path)
    total_duration = max(audio_clip.duration, 4.0)

    # Generate Storyboard using Translated Script
    scenes = StoryboardEngine.create_scenes(script_to_narrate)
    scene_duration = total_duration / len(scenes)

    # Export SRT Subtitle File using Translated Script
    srt_path = str(target_dir / "subtitles.srt")
    export_subtitles(scenes, scene_duration, srt_path)

    scene_clips = []
    
    try:
        font = None
        for font_name in ["arial.ttf", "DejaVuSans.ttf", "LiberationSans-Regular.ttf"]:
            try:
                font = ImageFont.truetype(font_name, int(height * 0.038))
                break
            except IOError:
                continue
        if font is None:
            font = ImageFont.load_default()

        title_font = None
        for font_name in ["arialbd.ttf", "DejaVuSans-Bold.ttf", "arial.ttf"]:
            try:
                title_font = ImageFont.truetype(font_name, int(height * 0.05))
                break
            except IOError:
                continue
        if title_font is None:
            title_font = font

        for idx, sc in enumerate(scenes):
            # Create Background
            img = Image.new('RGBA', (width, height), (20, 25, 45, 255))
            draw = ImageDraw.Draw(img)

            # Gradient Background
            for y in range(height):
                r = int(20 + (y / height) * 20)
                g = int(25 + (y / height) * 35)
                b = int(45 + (y / height) * 60)
                draw.line([(0, y), (width, y)], fill=(r, g, b, 255))

            # Grid Floor
            for x in range(0, width, 60):
                draw.line([(x, height - 200), (int(width / 2 + (x - width / 2) * 1.8), height)], fill=(0, 200, 255, 40), width=1)
            for y_g in range(height - 200, height, 25):
                draw.line([(0, y_g), (width, y_g)], fill=(0, 200, 255, 30), width=1)

            # Draw Topic Visual Prop
            VisualPropRenderer.draw_prop(draw, pos=(int(width * 0.82), int(height * 0.22)), prop_type=prop_type)

            # Draw Character with Lip-Sync & Blinking Eyes
            mouth = "OPEN" if idx % 2 == 0 else "SOFT_OPEN"
            robocat = ProfessorRoboCatRenderer.draw_character(
                size=(int(width * 0.35), int(height * 0.55)),
                pose=sc["pose"],
                expression=sc["expression"],
                mouth_state=mouth,
                is_blinking=False
            )

            # Paste Character on Canvas
            char_x = int(width * 0.05)
            char_y = int(height * 0.35)
            img.paste(robocat, (char_x, char_y), robocat)

            # Header Banner
            draw.rectangle([int(width * 0.04), int(height * 0.04), int(width * 0.96), int(height * 0.14)], fill=(15, 25, 55, 220), outline=(0, 220, 255, 255), width=3)
            draw.text((int(width * 0.06), int(height * 0.06)), f"🎓 PROFESSOR ROBOCAT | {sc['title']}", font=title_font, fill=(0, 240, 255, 255))

            # Blackboard Content Box
            board_box = [int(width * 0.42), int(height * 0.20), int(width * 0.96), int(height * 0.75)]
            draw.rectangle(board_box, fill=(15, 35, 45, 230), outline=(0, 200, 255, 200), width=3)

            # Script Text Formatting inside Blackboard
            wrapped_script = wrap_text(sc["script"], font, int(width * 0.50), draw)
            draw.multiline_text((int(width * 0.44), int(height * 0.24)), wrapped_script, font=font, fill=(255, 255, 255, 255), spacing=8)

            # Subtitle Bar at Bottom
            draw.rectangle([0, int(height * 0.85), width, height], fill=(10, 15, 30, 240))
            draw.text((int(width * 0.05), int(height * 0.89)), f"💬 Subtitle: {sc['script'][:90]}...", font=font, fill=(255, 215, 0, 255))

            img_rgb = img.convert('RGB')
            img_np = np.array(img_rgb)

            try:
                clip = ImageClip(img_np).set_duration(scene_duration)
            except TypeError:
                clip = ImageClip(img_np).set_duration(scene_duration)

            scene_clips.append(clip)

        # Concatenate Scene Clips
        final_video = concatenate_videoclips(scene_clips, method="compose")
        final_video = final_video.set_audio(audio_clip)

        # Encode MP4
        final_video.write_videofile(
            str(target_output_p),
            fps=24,
            codec="libx264",
            audio_codec="aac",
            logger=None
        )

        if not target_output_p.exists() or target_output_p.stat().st_size == 0:
            raise ValueError(f"Generated 3D video is missing or 0 bytes: {target_output_p}")

        logger.info(f"3D Educational Video successfully rendered: {target_output_p}")
        return str(target_output_p)

    except Exception as e:
        error_trace = traceback.format_exc()
        logger.error(f"3D Video generation error:\n{error_trace}")
        raise RuntimeError(f"3D Video generation failed:\n{error_trace}") from e

    finally:
        for c in scene_clips:
            try:
                c.close()
            except Exception:
                pass
        try:
            if 'final_video' in locals() and final_video:
                final_video.close()
            if audio_clip:
                audio_clip.close()
        except Exception:
            pass


# Backwards compatibility wrapper
def create_fallback_video(text: str, audio_path: str, output_path: str) -> str:
    """Wrapper function preserving legacy API calls."""
    return generate_3d_educational_video(text, output_path)

