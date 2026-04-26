"""
Video Processing Workers
FFmpeg-based video processing tasks
"""

import subprocess
import os
from pathlib import Path
from typing import Optional, List, Dict, Any

import celery
from pydub import AudioSegment

from app.core.celery import celery_app
from app.core.config import settings
from app.core.database import db_session, User


class VideoProcessor:
    """FFmpeg-based video processing"""
    
    def __init__(self, user_id: str):
        self.user_id = user_id
        self.storage_path = Path(settings.STORAGE_PATH) / user_id
        self.storage_path.mkdir(parents=True, exist_ok=True)
    
    def create_vertical_video(
        self,
        image_path: str,
        duration: float,
        output_path: str = None
    ) -> Dict[str, Any]:
        """Create vertical (9:16) video from image"""
        if not output_path:
            output_path = str(self.storage_path / f"vertical_{os.urandom(8).hex()}.mp4")
        
        cmd = [
            settings.FFMPEG_PATH,
            "-y",
            "-loop", "1",
            "-i", image_path,
            "-c:v", "libx264",
            "-tune", "stillimage",
            "-c:a", "aac",
            "-b:a", "192k",
            "-pix_fmt", "yuv420p",
            "-vf", "scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2",
            "-t", str(duration),
            output_path
        ]
        
        result = subprocess.run(cmd, capture_output=True)
        
        if result.returncode == 0:
            file_size = os.path.getsize(output_path) / (1024 * 1024)
            return {
                "success": True,
                "output_path": output_path,
                "file_size_mb": file_size
            }
        
        return {"success": False, "error": result.stderr.decode()}
    
    def add_background_music(
        self,
        video_path: str,
        music_path: str,
        output_path: str = None,
        music_volume: float = 0.3
    ) -> Dict[str, Any]:
        """Add background music to video"""
        if not output_path:
            output_path = video_path.replace(".mp4", "_music.mp4")
        
        cmd = [
            settings.FFMPEG_PATH,
            "-y",
            "-i", video_path,
            "-i", music_path,
            "-filter_complex",
            f"[0:a][1:a]amix=inputs=2:duration=first:dropout_transition=2[a];[a]volume={music_volume}",
            "-map", "0:v",
            "-map", "[a]",
            "-c:v", "copy",
            "-c:a", "aac",
            "-b:a", "192k",
            output_path
        ]
        
        result = subprocess.run(cmd, capture_output=True)
        
        if result.returncode == 0:
            return {"success": True, "output_path": output_path}
        
        return {"success": False, "error": result.stderr.decode()}
    
    def add_text_overlay(
        self,
        video_path: str,
        text: str,
        output_path: str = None,
        position: str = "bottom",
        font_size: int = 48,
        font_color: str = "white"
    ) -> Dict[str, Any]:
        """Add text overlay to video"""
        if not output_path:
            output_path = video_path.replace(".mp4", "_text.mp4")
        
        # Calculate position
        position_map = {
            "top": "20",
            "center": "(h-text_h)/2",
            "bottom": "h-text_h-40"
        }
        y_pos = position_map.get(position, "h-text_h-40")
        
        cmd = [
            settings.FFMPEG_PATH,
            "-y",
            "-i", video_path,
            "-vf", f"drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:text='{text}':fontcolor={font_color}:fontsize={font_size}:x=(w-text_w)/2:y={y_pos}:shadowcolor=black:shadowx=2:shadowy=2",
            "-c:a", "copy",
            output_path
        ]
        
        result = subprocess.run(cmd, capture_output=True)
        
        if result.returncode == 0:
            return {"success": True, "output_path": output_path}
        
        return {"success": False, "error": result.stderr.decode()}
    
    def add_zoom_effect(
        self,
        video_path: str,
        output_path: str = None,
        zoom_speed: float = 0.01
    ) -> Dict[str, Any]:
        """Add Ken Burns zoom effect"""
        if not output_path:
            output_path = video_path.replace(".mp4", "_zoom.mp4")
        
        cmd = [
            settings.FFMPEG_PATH,
            "-y",
            "-i", video_path,
            "-vf", f"zoompan=z='zoom+{zoom_speed}':d=1:s=1080x1920",
            "-c:a", "copy",
            output_path
        ]
        
        result = subprocess.run(cmd, capture_output=True)
        
        if result.returncode == 0:
            return {"success": True, "output_path": output_path}
        
        return {"success": False, "error": result.stderr.decode()}
    
    def concatenate_videos(
        self,
        video_paths: List[str],
        output_path: str = None
    ) -> Dict[str, Any]:
        """Concatenate multiple videos"""
        if not output_path:
            output_path = str(self.storage_path / f"concat_{os.urandom(8).hex()}.mp4")
        
        # Create concat file
        concat_file = self.storage_path / "concat.txt"
        with open(concat_file, "w") as f:
            for path in video_paths:
                f.write(f"file '{path}'\n")
        
        cmd = [
            settings.FFMPEG_PATH,
            "-y",
            "-f", "concat",
            "-safe", "0",
            "-i", str(concat_file),
            "-c", "copy",
            output_path
        ]
        
        result = subprocess.run(cmd, capture_output=True)
        
        # Cleanup
        concat_file.unlink(missing_ok=True)
        
        if result.returncode == 0:
            return {"success": True, "output_path": output_path}
        
        return {"success": False, "error": result.stderr.decode()}
    
    def get_video_info(self, video_path: str) -> Dict[str, Any]:
        """Get video information"""
        cmd = [
            settings.FFPROBE_PATH,
            "-v", "error",
            "-show_entries", "format=duration,size:format=size,format_name",
            "-show_entries", "stream=width,height,codec_name,duration",
            "-of", "json",
            video_path
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode == 0:
            import json
            return {"success": True, "info": json.loads(result.stdout)}
        
        return {"success": False, "error": result.stderr}


# ==================== Celery Tasks ====================

@celery_app.task(bind=True, max_retries=3)
def process_video_add_music(
    self,
    video_path: str,
    music_path: str,
    user_id: str,
    music_volume: float = 0.3
):
    """Add background music to video"""
    processor = VideoProcessor(user_id)
    return processor.add_background_music(video_path, music_path, music_volume=music_volume)


@celery_app.task(bind=True, max_retries=3)
def process_video_add_text(
    self,
    video_path: str,
    text: str,
    user_id: str,
    position: str = "bottom",
    font_size: int = 48
):
    """Add text overlay to video"""
    processor = VideoProcessor(user_id)
    return processor.add_text_overlay(video_path, text, position=position, font_size=font_size)


@celery_app.task(bind=True, max_retries=3)
def process_video_zoom(
    self,
    video_path: str,
    user_id: str,
    zoom_speed: float = 0.01
):
    """Add zoom effect to video"""
    processor = VideoProcessor(user_id)
    return processor.add_zoom_effect(video_path, zoom_speed=zoom_speed)


@celery_app.task
def create_vertical_from_images(image_paths: List[str], duration: float, user_id: str):
    """Create video from multiple images"""
    processor = VideoProcessor(user_id)
    
    # Process each image
    video_paths = []
    for img_path in image_paths:
        result = processor.create_vertical_video(img_path, duration)
        if result["success"]:
            video_paths.append(result["output_path"])
    
    if len(video_paths) > 1:
        return processor.concatenate_videos(video_paths)
    
    return {"success": False, "error": "No videos created"}