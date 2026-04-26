"""
Publish Workers - Multi-platform publishing
YouTube, TikTok, Instagram Publishers
"""

import os
import json
from typing import Optional, Dict, Any, List
from datetime import datetime

import requests
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

import celery
from app.core.celery import celery_app
from app.core.database import db_session


class PublisherBase:
    """Base publisher class"""
    
    def __init__(self, user_id: str):
        self.user_id = user_id
        self.storage_path = f"./storage/{user_id}"
    
    def get_integration(self, provider: str) -> Optional[dict]:
        """Get user's API integration"""
        from app.models.database import User, APIIntegration
        import uuid
        
        db = db_session()
        try:
            user = db.query(User).filter(User.id == uuid.UUID(user_id)).first()
            if not user:
                return None
            
            for integration in user.api_integrations:
                if integration.provider == provider and integration.is_active:
                    from app.core.security import decrypt_api_key
                    return {
                        "api_key": decrypt_api_key(integration.encrypted_api_key),
                        "api_secret": decrypt_api_key(integration.encrypted_api_secret) if integration.encrypted_api_secret else None,
                        "additional_config": integration.additional_config
                    }
        finally:
            db.close()
        
        return None


class YouTubePublisher(PublisherBase):
    """YouTube Shorts Publisher"""
    
    def upload_video(
        self,
        video_path: str,
        title: str,
        description: str = "",
        tags: List[str] = None,
        category_id: str = "22"  # People & Blogs
    ) -> Dict[str, Any]:
        """Upload video to YouTube"""
        integration = self.get_integration("youtube")
        
        if not integration:
            return {"success": False, "error": "No YouTube integration"}
        
        try:
            # Use OAuth credentials
            credentials = Credentials(
                token=integration["api_key"],
                refresh_token=integration.get("additional_config", {}).get("refresh_token")
            )
            
            youtube = build("youtube", "v3", credentials=credentials)
            
            # Prepare request body
            body = {
                "snippet": {
                    "title": title[:100],  # YouTube title limit
                    "description": description[:5000],
                    "tags": tags[:15] if tags else [],
                    "categoryId": category_id
                },
                "status": {
                    "privacyStatus": "public",
                    "selfDeclaredMadeForKids": False
                }
            }
            
            # Media file
            media = MediaFileUpload(video_path, chunksize=-1, resumable=True)
            
            # Insert request
            request = youtube.videos().insert(
                part="snippet,status",
                body=body,
                media_body=media
            )
            
            response = request.execute()
            
            return {
                "success": True,
                "video_id": response["id"],
                "video_url": f"https://youtube.com/watch?v={response['id']}",
                "shorts_url": f"https://youtube.com/shorts/{response['id']}"
            }
        
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def get_upload_status(self, video_id: str) -> Dict[str, Any]:
        """Get video upload status"""
        integration = self.get_integration("youtube")
        
        if not integration:
            return {"success": False, "error": "No YouTube integration"}
        
        try:
            credentials = Credentials(token=integration["api_key"])
            youtube = build("youtube", "v3", credentials=credentials)
            
            request = youtube.videos().list(part="status,statistics", id=video_id)
            response = request.execute()
            
            if response["items"]:
                return {
                    "success": True,
                    "status": response["items"][0]["status"],
                    "statistics": response["items"][0].get("statistics", {})
                }
            
            return {"success": False, "error": "Video not found"}
        
        except Exception as e:
            return {"success": False, "error": str(e)}


class TikTokPublisher(PublisherBase):
    """TikTok Publisher (placeholder - requires Meta API)"""
    
    def upload_video(
        self,
        video_path: str,
        caption: str = "",
        tags: List[str] = None
    ) -> Dict[str, Any]:
        """Upload video to TikTok"""
        # Note: TikTok API requires Meta Business API
        # This is a placeholder implementation
        integration = self.get_integration("instagram")
        
        if not integration:
            return {"success": False, "error": "No Instagram/Meta integration. TikTok requires Meta Business API."}
        
        # Placeholder - real implementation would use Meta Graph API
        return {
            "success": True,
            "message": "TikTok upload queued. Requires Meta API setup.",
            "video_path": video_path,
            "caption": caption
        }


class InstagramPublisher(PublisherBase):
    """Instagram Reels Publisher"""
    
    def upload_reel(
        self,
        video_path: str,
        caption: str = "",
        hashtags: List[str] = None
    ) -> Dict[str, Any]:
        """Upload reel to Instagram"""
        integration = self.get_integration("instagram")
        
        if not integration:
            return {"success": False, "error": "No Instagram integration"}
        
        try:
            # Get access token
            access_token = integration["api_key"]
            
            # Post to Instagram Graph API
            # For now, this is a placeholder
            endpoint = f"https://graph.facebook.com/v18.0/me/media"
            
            # This would be the actual implementation:
            # response = requests.post(endpoint, params={
            #     "video_url": video_url,
            #     "caption": caption + " " + " ".join(hashtags),
            #     "access_token": access_token
            # })
            
            return {
                "success": True,
                "message": "Instagram reel upload requires additional Meta API setup",
                "video_path": video_path,
                "caption": caption
            }
        
        except Exception as e:
            return {"success": False, "error": str(e)}


class MultiPlatformPublisher:
    """Multi-platform publisher"""
    
    def __init__(self, user_id: str):
        self.user_id = user_id
        self.youtube = YouTubePublisher(user_id)
        self.tiktok = TikTokPublisher(user_id)
        self.instagram = InstagramPublisher(user_id)
    
    def publish_to_all(
        self,
        video_path: str,
        title: str,
        description: str = "",
        platforms: List[str] = None,
        hashtags: List[str] = None
    ) -> Dict[str, Any]:
        """Publish to multiple platforms"""
        platforms = platforms or []
        results = {}
        
        for platform in platforms:
            if platform == "youtube":
                results["youtube"] = self.youtube.upload_video(
                    video_path, title, description, hashtags
                )
            elif platform == "tiktok":
                results["tiktok"] = self.tiktok.upload_video(
                    video_path, title, hashtags
                )
            elif platform == "instagram":
                results["instagram"] = self.instagram.upload_reel(
                    video_path, description, hashtags
                )
        
        return {
            "success": any(r.get("success") for r in results.values()),
            "results": results
        }


# ==================== Celery Tasks ====================

@celery_app.task(bind=True, max_retries=3)
def publish_to_youtube(self, video_path: str, title: str, user_id: str, **kwargs):
    """Publish video to YouTube"""
    publisher = YouTubePublisher(user_id)
    return publisher.upload_video(video_path, title, **kwargs)


@celery_app.task(bind=True, max_retries=3)
def publish_to_tiktok(self, video_path: str, caption: str, user_id: str, **kwargs):
    """Publish video to TikTok"""
    publisher = TikTokPublisher(user_id)
    return publisher.upload_video(video_path, caption, **kwargs)


@celery_app.task(bind=True, max_retries=3)
def publish_to_instagram(self, video_path: str, caption: str, user_id: str, **kwargs):
    """Publish reel to Instagram"""
    publisher = InstagramPublisher(user_id)
    return publisher.upload_reel(video_path, caption, **kwargs)


@celery_app.task
def publish_multi_platform(video_path: str, title: str, platforms: List[str], user_id: str, **kwargs):
    """Publish to multiple platforms"""
    publisher = MultiPlatformPublisher(user_id)
    return publisher.publish_to_all(video_path, title, platforms=platforms, **kwargs)