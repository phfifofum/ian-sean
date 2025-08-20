"""
Video to Text Transcription Service
Handles YouTube transcript extraction and Google Speech-to-Text for other videos
"""

import logging
import os
import re
import tempfile
from typing import Optional, Dict, Any, List
import asyncio
import aiohttp
from urllib.parse import urlparse, parse_qs

logger = logging.getLogger(__name__)

class VideoTranscriptionService:
    """Service for extracting text/transcripts from videos"""
    
    def __init__(self):
        self.google_api_key = os.getenv('GOOGLE_API_KEY')
        self.session = None
        
    async def get_session(self) -> aiohttp.ClientSession:
        """Get or create aiohttp session"""
        if not self.session:
            self.session = aiohttp.ClientSession()
        return self.session
        
    async def close(self):
        """Close aiohttp session"""
        if self.session:
            await self.session.close()
    
    async def extract_video_transcript(self, video_url: str, article_context: Dict) -> Optional[Dict[str, Any]]:
        """
        Main method to extract transcript from any video URL
        Returns transcript as text that can be added to article content
        """
        try:
            platform = self._detect_video_platform(video_url)
            logger.info(f"🎬 Extracting transcript from {platform}: {video_url}")
            
            if platform == 'YouTube':
                return await self._extract_youtube_transcript(video_url, article_context)
            elif platform in ['Vimeo', 'Bloomberg', 'Reuters', 'CNBC']:
                # For these platforms, try YouTube-DL + Whisper approach
                return await self._extract_with_whisper(video_url, article_context, platform)
            else:
                logger.info(f"Transcript extraction not implemented for platform: {platform}")
                return None
                
        except Exception as e:
            logger.error(f"Video transcript extraction failed for {video_url}: {e}")
            return None
    
    async def _extract_youtube_transcript(self, youtube_url: str, context: Dict) -> Optional[Dict[str, Any]]:
        """Extract transcript from YouTube video using YouTube Transcript API"""
        try:
            # Import here to avoid dependency issues if not installed
            from youtube_transcript_api import YouTubeTranscriptApi
            
            video_id = self._extract_youtube_video_id(youtube_url)
            if not video_id:
                logger.warning(f"Could not extract video ID from: {youtube_url}")
                return None
            
            logger.info(f"📺 Fetching YouTube transcript for video ID: {video_id}")
            
            # Try to get transcript in English first, then any available language
            languages = ['en', 'en-US', 'en-GB']
            transcript_text = None
            source_language = None
            
            for lang in languages:
                try:
                    transcript_list = YouTubeTranscriptApi.get_transcript(video_id, languages=[lang])
                    transcript_text = ' '.join([item['text'] for item in transcript_list])
                    source_language = lang
                    break
                except Exception as e:
                    logger.debug(f"No transcript in {lang} for video {video_id}: {e}")
                    continue
            
            # If no English transcript, try auto-generated or any available
            if not transcript_text:
                try:
                    transcript_list = YouTubeTranscriptApi.get_transcript(video_id)
                    transcript_text = ' '.join([item['text'] for item in transcript_list])
                    source_language = 'auto-detected'
                except Exception as e:
                    logger.warning(f"No transcript available for YouTube video {video_id}: {e}")
                    return None
            
            if transcript_text and len(transcript_text.strip()) > 50:
                logger.info(f"✅ YouTube transcript extracted: {len(transcript_text)} characters")
                return {
                    'transcript': transcript_text.strip(),
                    'source': 'youtube_api',
                    'language': source_language,
                    'video_id': video_id,
                    'video_url': youtube_url,
                    'word_count': len(transcript_text.split()),
                    'char_count': len(transcript_text),
                    'extraction_method': 'youtube_transcript_api'
                }
            else:
                logger.warning(f"YouTube transcript too short or empty for video {video_id}")
                return None
                
        except ImportError:
            logger.error("youtube_transcript_api not installed. Install with: pip install youtube-transcript-api")
            return None
        except Exception as e:
            logger.error(f"YouTube transcript extraction failed: {e}")
            return None
    
    async def _extract_with_whisper(self, video_url: str, context: Dict, platform: str) -> Optional[Dict[str, Any]]:
        """Extract transcript using yt-dlp + OpenAI Whisper for non-YouTube videos"""
        try:
            # This would require yt-dlp and whisper installation
            # For now, return a placeholder that indicates transcript extraction was attempted
            logger.info(f"🎤 Whisper transcription attempted for {platform} video: {video_url}")
            
            # TODO: Implement actual Whisper transcription
            # This would involve:
            # 1. Use yt-dlp to download audio from video
            # 2. Use OpenAI Whisper to transcribe audio
            # 3. Return transcript text
            
            return {
                'transcript': f"[Video transcript extraction attempted for {platform} video but not yet implemented. URL: {video_url}]",
                'source': 'whisper_placeholder',
                'language': 'unknown',
                'video_url': video_url,
                'extraction_method': 'whisper_todo',
                'platform': platform,
                'note': 'Whisper transcription not yet implemented - placeholder only'
            }
            
        except Exception as e:
            logger.error(f"Whisper transcript extraction failed: {e}")
            return None
    
    async def _extract_with_google_speech(self, video_url: str, context: Dict) -> Optional[Dict[str, Any]]:
        """Extract transcript using Google Speech-to-Text API"""
        if not self.google_api_key:
            logger.warning("GOOGLE_API_KEY not configured for speech-to-text")
            return None
            
        try:
            # TODO: Implement Google Speech-to-Text
            # This would involve:
            # 1. Download video/audio
            # 2. Convert to appropriate format
            # 3. Send to Google Speech-to-Text API
            # 4. Return transcript
            
            logger.info(f"🗣️ Google Speech-to-Text attempted for: {video_url}")
            return None
            
        except Exception as e:
            logger.error(f"Google Speech-to-Text failed: {e}")
            return None
    
    def _detect_video_platform(self, video_url: str) -> str:
        """Detect video platform from URL"""
        url_lower = video_url.lower()
        
        if 'youtube' in url_lower or 'youtu.be' in url_lower:
            return 'YouTube'
        elif 'vimeo' in url_lower:
            return 'Vimeo'
        elif 'bloomberg' in url_lower:
            return 'Bloomberg'
        elif 'reuters' in url_lower:
            return 'Reuters'
        elif 'cnbc' in url_lower:
            return 'CNBC'
        elif 'dailymotion' in url_lower:
            return 'Dailymotion'
        elif 'twitch' in url_lower:
            return 'Twitch'
        else:
            return 'Unknown'
    
    def _extract_youtube_video_id(self, youtube_url: str) -> Optional[str]:
        """Extract YouTube video ID from various YouTube URL formats"""
        try:
            # Handle different YouTube URL formats
            patterns = [
                r'youtube\.com/watch\?v=([^&]+)',
                r'youtube\.com/embed/([^?]+)',
                r'youtube\.com/v/([^?]+)',
                r'youtu\.be/([^?]+)',
                r'youtube\.com/watch\?.*v=([^&]+)'
            ]
            
            for pattern in patterns:
                match = re.search(pattern, youtube_url)
                if match:
                    video_id = match.group(1)
                    # Clean up any additional parameters
                    if '&' in video_id:
                        video_id = video_id.split('&')[0]
                    return video_id
            
            logger.warning(f"Could not extract video ID from YouTube URL: {youtube_url}")
            return None
            
        except Exception as e:
            logger.error(f"Error extracting YouTube video ID: {e}")
            return None

# Global service instance
video_transcription_service = VideoTranscriptionService()