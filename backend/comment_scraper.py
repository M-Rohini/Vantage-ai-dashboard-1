"""
comment_scraper.py
Real comment fetcher for YouTube and Instagram URLs.
Uses youtube-comment-downloader for YouTube (no API key needed).
"""
import re
import json
import random
from datetime import datetime


def extract_youtube_video_id(url: str) -> str | None:
    """Extract YouTube video ID from various URL formats."""
    patterns = [
        r'(?:youtube\.com/watch\?v=|youtu\.be/|youtube\.com/embed/|youtube\.com/shorts/)([a-zA-Z0-9_-]{11})',
        r'v=([a-zA-Z0-9_-]{11})'
    ]
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    return None


def fetch_youtube_comments(url: str, max_comments: int = 50) -> list[str]:
    """
    Fetch real comments from a YouTube video URL.
    Uses youtube-comment-downloader (no API key needed).
    Falls back to sample comments if package not installed.
    """
    video_id = extract_youtube_video_id(url)
    if not video_id:
        print(f"[Scraper] Could not extract YouTube video ID from: {url}")
        return []

    try:
        from youtube_comment_downloader import YoutubeCommentDownloader, SORT_BY_POPULAR
        downloader = YoutubeCommentDownloader()
        comments_gen = downloader.get_comments_from_url(url, sort_by=SORT_BY_POPULAR)
        
        comments = []
        for i, comment in enumerate(comments_gen):
            if i >= max_comments:
                break
            text = comment.get('text', '').strip()
            if text and len(text) > 5:  # Skip very short/empty comments
                comments.append(text)
        
        print(f"[Scraper] Fetched {len(comments)} real comments from YouTube video {video_id}")
        return comments
    
    except ImportError:
        print("[Scraper] youtube-comment-downloader not found. Please run 'pip install youtube-comment-downloader'")
        return []
    
    except Exception as e:
        print(f"[Scraper] Error fetching YouTube comments: {e}")
        return []


def fetch_comments(url: str, platform: str, max_comments: int = 50) -> list[str]:
    """
    Main entry point: fetch comments based on platform.
    Returns a list of comment strings.
    """
    url = url.strip()
    
    if platform == "YouTube" or "youtube.com" in url or "youtu.be" in url:
        return fetch_youtube_comments(url, max_comments)
    
    elif platform in ["Instagram", "Twitter/X", "LinkedIn"]:
        # These platforms block scraping. 
        # Return empty list — caller will handle fallback.
        print(f"[Scraper] {platform} scraping not supported. AI will analyze based on URL context.")
        return []
    
    return []


def get_sample_comments_for_demo(platform: str) -> list[str]:
    """
    Returns realistic sample comments for platforms where scraping is blocked.
    Used when real comments can't be fetched.
    """
    samples = {
        "Instagram": [
            "This is so inspiring! Can you share more about your process?",
            "Love this content! When's the next post coming?",
            "How long did this take you to make?",
            "Please make a tutorial on this!",
            "This is amazing! 🔥 Keep it up!",
            "I've been following for months, your content keeps getting better",
            "Not really what I expected tbh",
            "Can you collab with other creators?",
            "What camera do you use for this?",
            "This went viral on my feed! Congrats!",
            "Spammy comment buy followers cheap!!!",
            "Follow me back please",
            "This genuinely helped me today, thank you",
            "Drop the tutorial link in bio!",
            "Your editing skills are insane",
        ],
        "Twitter/X": [
            "This thread is gold. Bookmarked!",
            "Hot take but I disagree with point 3",
            "Sharing this with everyone I know",
            "Can you expand on this idea?",
            "This is why I follow you",
            "Great insights as always",
            "Click here for free followers!!",
            "Would love to see more content like this",
            "Replied to wrong person lol",
            "This is extremely helpful for beginners",
        ],
        "LinkedIn": [
            "Insightful post! This resonates with our team's experience.",
            "Could you share more resources on this topic?",
            "Great perspective on the industry shifts",
            "Would love to connect and discuss further",
            "This is exactly what I needed to hear today",
            "Sharing with my network — valuable content",
            "Do you offer consulting services?",
            "The data you cited is fascinating",
            "Minor point: I'd push back on the second paragraph",
            "This should be required reading for new managers",
        ]
    }
    return samples.get(platform, samples["Instagram"])
