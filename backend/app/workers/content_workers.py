"""
Content Generation Pipeline Worker
Complete video generation workflow
"""

import os
import json
import subprocess
import uuid
from typing import Optional, Dict, Any
from pathlib import Path

import requests
from celery import Task
from pydub import AudioSegment

from app.core.celery import celery_app
from app.core.config import settings
from app.core.security import decrypt_api_key
from app.models.database import db_session, User, Content, Workflow, WorkflowExecution


class ContentGenerationService:
    """Service for generating content"""
    
    def __init__(self, user_id: uuid.UUID):
        self.user_id = user_id
        self.storage_path = Path(settings.STORAGE_PATH) / str(user_id)
        self.storage_path.mkdir(parents=True, exist_ok=True)
    
    def generate_script(self, prompt: str, api_integration) -> Dict[str, Any]:
        """Generate script using OpenAI"""
        # Get API key
        api_key = decrypt_api_key(api_integration.encrypted_api_key)
        
        # Call OpenAI
        response = requests.post(
            "https://api.openai.com/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json"
            },
            json={
                "model": "gpt-4",
                "messages": [
                    {"role": "system", "content": "You are a creative short-form video script writer."},
                    {"role": "user", "content": prompt}
                ],
                "max_tokens": settings.MAX_SCRIPT_TOKENS,
                "temperature": 0.7
            }
        )
        
        if response.status_code == 200:
            result = response.json()
            return {
                "success": True,
                "script": result["choices"][0]["message"]["content"]
            }
        else:
            return {
                "success": False,
                "error": response.text
            }
    
    def generate_tts(self, text: str, voice: str = "alloy") -> Dict[str, Any]:
        """Generate TTS using OpenAI"""
        # Get API key from user's integration
        integration = self._get_integration("openai")
        if not integration:
            return {"success": False, "error": "No OpenAI integration"}
        
        api_key = decrypt_api_key(integration.encrypted_api_key)
        
        response = requests.post(
            "https://api.openai.com/v1/audio/speech",
            headers={"Authorization": f"Bearer {api_key}"},
            json={
                "model": "tts-1",
                "input": text,
                "voice": voice
            },
            stream=True
        )
        
        if response.status_code == 200:
            audio_path = self.storage_path / f"audio_{uuid.uuid4()}.mp3"
            with open(audio_path, "wb") as f:
                for chunk in response.iter_content(chunk_size=1024):
                    f.write(chunk)
            
            return {
                "success": True,
                "audio_path": str(audio_path),
                "duration": self._get_audio_duration(audio_path)
            }
        
        return {"success": False, "error": response.text}
    
    def generate_image(self, prompt: str) -> Dict[str, Any]:
        """Generate image using DALL-E"""
        integration = self._get_integration("openai")
        if not integration:
            return {"success": False, "error": "No OpenAI integration"}
        
        api_key = decrypt_api_key(integration.encrypted_api_key)
        
        response = requests.post(
            "https://api.openai.com/v1/images/generations",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json"
            },
            json={
                "prompt": prompt,
                "n": 1,
                "size": "1024x1024"
            }
        )
        
        if response.status_code == 200:
            result = response.json()
            image_url = result["data"][0]["url"]
            
            # Download image
            image_response = requests.get(image_url)
            image_path = self.storage_path / f"image_{uuid.uuid4()}.png"
            with open(image_path, "wb") as f:
                f.write(image_response.content)
            
            return {
                "success": True,
                "image_path": str(image_path),
                "image_url": image_url
            }
        
        return {"success": False, "error": response.text}
    
    def build_video(
        self,
        audio_path: str,
        image_paths: list,
        output_format: str = "9:16"
    ) -> Dict[str, Any]:
        """Build video using FFmpeg"""
        output_path = self.storage_path / f"video_{uuid.uuid4()}.mp4"
        
        # Calculate dimensions
        if output_format == "9:16":
            width, height = 1080, 1920
        else:
            width, height = 1920, 1080
        
        # Build FFmpeg command
        cmd = [
            settings.FFMPEG_PATH,
            "-y",
            "-loop", "1",
            "-i", image_paths[0] if image_paths else self._get_placeholder_image(),
            "-i", audio_path,
            "-c:v", "libx264",
            "-tune", "stillimage",
            "-c:a", "aac",
            "-b:a", "192k",
            "-pix_fmt", "yuv420p",
            "-vf", f"scale={width}:{height}:force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2",
            "-shortest",
            str(output_path)
        ]
        
        result = subprocess.run(cmd, capture_output=True)
        
        if result.returncode == 0:
            file_size = os.path.getsize(output_path) / (1024 * 1024)  # MB
            
            # Get video duration
            probe_cmd = [
                settings.FFPROBE_PATH,
                "-v", "error",
                "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1",
                str(output_path)
            ]
            probe_result = subprocess.run(probe_cmd, capture_output=True, text=True)
            duration = float(probe_result.stdout.strip()) if probe_result.returncode == 0 else 0
            
            return {
                "success": True,
                "video_path": str(output_path),
                "file_size_mb": file_size,
                "duration": duration,
                "resolution": f"{width}x{height}"
            }
        
        return {
            "success": False,
            "error": result.stderr.decode() if result.stderr else "Unknown error"
        }
    
    def add_subtitles(
        self,
        video_path: str,
        subtitles: list,
        style: str = "default"
    ) -> Dict[str, Any]:
        """Add subtitles to video"""
        output_path = video_path.replace(".mp4", "_subtitled.mp4")
        
        # Build subtitles filter
        subtitles_filter = ""
        for i, sub in enumerate(subtitles):
            subtitles_filter += f"drawtext=text='{sub['text']}':fontcolor=white:fontsize=48:x=(w-text_w)/2:y=h-200:shadowcolor=black:shadowx=2:shadowy=2,"
        
        cmd = [
            settings.FFMPEG_PATH,
            "-y",
            "-i", video_path,
            "-vf", subtitles_filter.rstrip(","),
            "-c:a", "copy",
            str(output_path)
        ]
        
        result = subprocess.run(cmd, capture_output=True)
        
        if result.returncode == 0:
            return {
                "success": True,
                "output_path": str(output_path)
            }
        
        return {"success": False, "error": result.stderr.decode()}
    
    def _get_integration(self, provider: str):
        """Get user's API integration"""
        db = db_session()
        try:
            integration = db.query(User).filter(
                User.id == self.user_id
            ).first().api_integrations
            
            for int in integration:
                if int.provider == provider and int.is_active:
                    return int
        finally:
            db.close()
        
        return None
    
    def _get_audio_duration(self, audio_path: str) -> float:
        """Get audio duration in seconds"""
        try:
            audio = AudioSegment.from_file(audio_path)
            return len(audio) / 1000.0
        except:
            return 0
    
    def _get_placeholder_image(self) -> str:
        """Get or create placeholder image"""
        placeholder = self.storage_path / "placeholder.png"
        if not placeholder.exists():
            # Create simple placeholder
            cmd = [
                settings.FFMPEG_PATH,
                "-f", "lavfi",
                "-i", "color=c=black:s=1080x1920:d=1",
                "-frames:v", "1",
                str(placeholder)
            ]
            subprocess.run(cmd, capture_output=True)
        return str(placeholder)


# ==================== Celery Tasks ====================

@celery_app.task(bind=True, max_retries=3)
def generate_script_task(self, user_id: str, prompt: str):
    """Generate script task"""
    try:
        service = ContentGenerationService(uuid.UUID(user_id))
        integration = service._get_integration("openai")
        
        if not integration:
            raise Exception("No OpenAI integration found")
        
        result = service.generate_script(prompt, integration)
        return result
    
    except Exception as e:
        self.retry(exc=e, countdown=60)


@celery_app.task(bind=True, max_retries=3)
def generate_video_task(
    self,
    user_id: str,
    script: str,
    voice: str = "alloy",
    image_prompt: str = None
):
    """Generate complete video task"""
    service = ContentGenerationService(uuid.UUID(user_id))
    
    # Step 1: Generate TTS
    tts_result = service.generate_tts(script, voice)
    if not tts_result["success"]:
        return tts_result
    
    # Step 2: Generate or use image
    if image_prompt:
        image_result = service.generate_image(image_prompt)
        image_paths = [image_result["image_path"]] if image_result["success"] else []
    else:
        image_paths = []
    
    # Step 3: Build video
    video_result = service.build_video(
        tts_result["audio_path"],
        image_paths or []
    )
    
    return video_result


@celery_app.task(bind=True, max_retries=3)
def run_workflow_task(self, execution_id: str, workflow_id: str, user_id: str):
    """Execute a complete workflow"""
    db = db_session()
    try:
        execution = db.query(WorkflowExecution).filter(
            WorkflowExecution.id == execution_id
        ).first()
        
        if not execution:
            return {"success": False, "error": "Execution not found"}
        
        execution.status = "running"
        execution.started_at = datetime.utcnow()
        db.commit()
        
        # Get workflow
        workflow = db.query(Workflow).filter(Workflow.id == workflow_id).first()
        
        # Execute nodes
        context = execution.input_data or {}
        
        for node in workflow.nodes:
            node_type = node.get("type")
            node_config = node.get("config", {})
            
            if node_type == "script_generator":
                result = generate_script_task.apply_async(
                    args=[user_id, node_config.get("prompt", "")]
                )
                context["script"] = result.get()
            
            elif node_type == "video_builder":
                result = generate_video_task.apply_async(
                    args=[user_id, context.get("script", "")]
                )
                context["video"] = result.get()
        
        # Mark as complete
        execution.status = "success"
        execution.completed_at = datetime.utcnow()
        execution.output_data = context
        execution.duration_seconds = (
            execution.completed_at - execution.started_at
        ).total_seconds()
        
        workflow.total_runs += 1
        workflow.success_runs += 1
        workflow.last_run_at = execution.completed_at
        
        db.commit()
        
        return {"success": True, "context": context}
    
    except Exception as e:
        execution.status = "failed"
        execution.error_message = str(e)
        db.commit()
        
        workflow = db.query(Workflow).filter(Workflow.id == workflow_id).first()
        if workflow:
            workflow.failed_runs += 1
            db.commit()
        
        return {"success": False, "error": str(e)}
    
    finally:
        db.close()


from datetime import datetime