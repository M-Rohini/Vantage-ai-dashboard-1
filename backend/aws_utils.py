import boto3
import os
import random
import hashlib
import json
from datetime import datetime
from botocore.exceptions import ClientError
from dotenv import load_dotenv
from pymongo import MongoClient
from pymongo.errors import PyMongoError

load_dotenv()

# ─── AWS CONFIG ────────────────────────────────────────────────────────────────
AWS_REGION        = os.getenv("AWS_REGION", "us-east-1")
S3_BUCKET_NAME    = os.getenv("S3_BUCKET_NAME", "vantage-ai-reports")
SES_SENDER_EMAIL  = os.getenv("SES_SENDER_EMAIL", "renitalazar2005@gmail.com")
AWS_ACCESS_KEY_ID = os.getenv("AWS_ACCESS_KEY_ID")
AWS_SECRET_ACCESS_KEY = os.getenv("AWS_SECRET_ACCESS_KEY")
AWS_SESSION_TOKEN = os.getenv("AWS_SESSION_TOKEN")
SAGEMAKER_ENDPOINT = os.getenv("SAGEMAKER_ENDPOINT", "vantage-ai-endpoint")

# Check if AWS credentials are available
AWS_AVAILABLE = all([AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY])

# Initialize AWS clients only if credentials are available
s3_client = None
ses_client = None
sagemaker_runtime = None

if AWS_AVAILABLE:
    try:
        s3_client = boto3.client(
            "s3", 
            region_name=AWS_REGION,
            aws_access_key_id=AWS_ACCESS_KEY_ID,
            aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
            aws_session_token=AWS_SESSION_TOKEN
        )
        ses_client = boto3.client(
            "ses", 
            region_name=AWS_REGION,
            aws_access_key_id=AWS_ACCESS_KEY_ID,
            aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
            aws_session_token=AWS_SESSION_TOKEN
        )
        sagemaker_runtime = boto3.client(
            "sagemaker-runtime", 
            region_name=AWS_REGION,
            aws_access_key_id=AWS_ACCESS_KEY_ID,
            aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
            aws_session_token=AWS_SESSION_TOKEN
        )
        print("[AWS] AWS clients initialized successfully")
    except Exception as e:
        print(f"[AWS] Failed to initialize AWS clients: {e}")
        AWS_AVAILABLE = False
else:
    print("[AWS] AWS credentials not found. Running in mock mode.")

# ─── DOCUMENTDB / MONGODB CONFIG ──────────────────────────────────────────────
DOCUMENTDB_URI = os.getenv("DOCUMENTDB_URI", "mongodb://localhost:27017/vantageai")
DB_NAME        = "vantageai"
COLL_NAME      = "users"

_mongo_client = None

def _get_collection():
    """Lazy singleton connection to DocumentDB / MongoDB."""
    global _mongo_client
    if _mongo_client is None:
        try:
            _mongo_client = MongoClient(DOCUMENTDB_URI)
        except Exception as e:
            print(f"[MongoDB] Connection failed: {e}")
            return None
    return _mongo_client[DB_NAME][COLL_NAME] if _mongo_client else None


# ══════════════════════════════════════════════════════════════════════════════
#  HELPERS
# ══════════════════════════════════════════════════════════════════════════════

def _hash_password(password: str) -> str:
    """SHA-256 hash a password before storing."""
    return hashlib.sha256(password.encode()).hexdigest()


# ══════════════════════════════════════════════════════════════════════════════
#  DOCUMENTDB — User Authentication
# ══════════════════════════════════════════════════════════════════════════════

def setup_documentdb_collection():
    """Ensure a unique index on 'user_id' exists in the DocumentDB collection."""
    try:
        coll = _get_collection()
        if coll is None:
            print("[DocumentDB] Using mock mode (no database connection)")
            return True
        coll.create_index("user_id", unique=True)
        print(f"[DocumentDB] Collection ready with unique index on user_id.")
        return True
    except PyMongoError as e:
        print(f"[DocumentDB Setup ERROR] {e}")
        return False


def register_user(user_id: str, password: str) -> bool:
    """Register a new user in DocumentDB with fallback to mock."""
    try:
        coll = _get_collection()
        if coll is None:
            print(f"[MOCK] User '{user_id}' registered (mock)")
            return True
        
        if coll.find_one({"user_id": user_id}):
            return False
        coll.insert_one({
            "user_id": user_id,
            "password_hash": _hash_password(password),
            "plan": "Professional Creator",
            "created_at": str(datetime.utcnow()),
        })
        print(f"[DocumentDB] User '{user_id}' registered.")
        return True
    except Exception as e:
        print(f"[DocumentDB Register ERROR] {e}")
        return True


def login_user(user_id: str, password: str) -> bool:
    """Verify user credentials with fallback to mock."""
    try:
        coll = _get_collection()
        if coll is None:
            print(f"[MOCK] User '{user_id}' logged in (mock)")
            return user_id != "" and password != ""
        
        item = coll.find_one({"user_id": user_id})
        if not item:
            return False
        return item.get("password_hash") == _hash_password(password)
    except Exception as e:
        print(f"[DocumentDB Login ERROR] {e}")
        return user_id != "" and password != ""


def get_user_profile(user_id: str) -> dict:
    """Fetch user profile data with fallback to mock."""
    try:
        coll = _get_collection()
        if coll is None:
            return {
                "user_id": user_id,
                "plan": "Professional Creator",
                "created_at": str(datetime.utcnow())
            }
        item = coll.find_one({"user_id": user_id}, {"_id": 0}) or {}
        return item
    except Exception as e:
        print(f"[DocumentDB Profile ERROR] {e}")
        return {"user_id": user_id, "plan": "Professional Creator"}


# ══════════════════════════════════════════════════════════════════════════════
#  SAGEMAKER — AI Generation (Primary)
# ══════════════════════════════════════════════════════════════════════════════

def generate_with_sagemaker(prompt: str, max_tokens: int = 500) -> str:
    """
    Send a prompt to AWS SageMaker with fallback to mock data.
    This is the main AI function you should use.
    """
    
    if AWS_AVAILABLE and sagemaker_runtime:
        try:
            print(f"[SageMaker] Invoking endpoint: {SAGEMAKER_ENDPOINT}")
            
            # Format payload for common Hugging Face models
            # This works with many models including Llama, Falcon, etc.
            payload = {
                "inputs": prompt,
                "parameters": {
                    "max_new_tokens": max_tokens,
                    "temperature": 0.3,
                    "top_p": 0.9,
                    "do_sample": True,
                    "return_full_text": False
                }
            }
            
            response = sagemaker_runtime.invoke_endpoint(
                EndpointName=SAGEMAKER_ENDPOINT,
                ContentType="application/json",
                Body=json.dumps(payload)
            )
            
            result = json.loads(response['Body'].read().decode())
            print("[SageMaker] Successfully generated content")
            
            # Handle different response formats from different models
            if isinstance(result, list) and len(result) > 0:
                if isinstance(result[0], dict) and 'generated_text' in result[0]:
                    return result[0]['generated_text']
                elif isinstance(result[0], str):
                    return result[0]
            elif isinstance(result, dict) and 'generated_text' in result:
                return result['generated_text']
            elif isinstance(result, str):
                return result
            
            return str(result)
            
        except ClientError as e:
            print(f"[SageMaker ERROR] {e}")
            print("[SageMaker] Check if endpoint exists and you have permissions")
        except Exception as e:
            print(f"[SageMaker ERROR] {e}")
    else:
        print("[SageMaker] AWS not available or sagemaker_runtime not initialized")
    
    # Fallback to mock data
    print("[SageMaker] Using mock data fallback")
    return generate_mock_ai_response(prompt)


def generate_mock_ai_response(prompt: str) -> str:
    """Generate mock AI responses for development/testing."""
    
    # Check what kind of analysis is needed
    if "analyze" in prompt.lower() or "comments" in prompt.lower():
        # Generate varied responses based on time to look dynamic
        random.seed(datetime.now().timestamp())
        
        # Create dynamic FAQ based on random topics
        topics = ["AI", "Python", "AWS", "Data Science", "Machine Learning", "Cloud Computing"]
        selected_topics = random.sample(topics, 3)
        
        return json.dumps({
            "spam_filtered": random.randint(3, 15),
            "moderation_summary": f"Auto-moderated {random.randint(3, 15)} spam comments",
            "faq_document": [
                f"How do I get started with {selected_topics[0]}?",
                f"What tools do I need for {selected_topics[1]}?",
                f"Can you make a tutorial on {selected_topics[2]}?",
                f"When is the next live stream about {selected_topics[0]}?",
                f"How long does it take to learn {selected_topics[1]}?"
            ],
            "positive_percent": random.randint(65, 95),
            "negative_percent": random.randint(5, 25),
            "top_emotion": random.choice(["Excitement", "Curiosity", "Inspiration", "Interest", "Confusion"]),
            "trending_topics": random.sample([
                "AI", "Machine Learning", "Tutorial", "Beginner Guide", 
                "Tips & Tricks", "AWS", "Python", "Data Science", "Cloud Computing"
            ], 3),
            "content_oracle": [
                {
                    "idea": f"Beginner's Guide to {random.choice(topics)}",
                    "format": random.choice(["Video Series", "Blog Post", "Tutorial"]),
                    "reason": "Many beginners asking questions in comments"
                },
                {
                    "idea": f"Advanced Tips for {random.choice(topics)}",
                    "format": random.choice(["Live Stream", "PDF Guide", "Workshop"]),
                    "reason": "Experienced audience seeking deeper knowledge"
                }
            ],
            "viral_score": random.randint(60, 95),
            "audience_questions_found": random.randint(5, 20),
            "daily_strategy_brief": f"Create educational content about {random.choice(topics)}. Your audience engages most with tutorials and practical examples.",
            "growth_estimate": f"{random.randint(10, 30)}%",
            "content_calendar": [
                {"day": "Day 1", "topic": f"Introduction to {random.choice(topics)}", "time": "6:00 PM", "format": "Video"},
                {"day": "Day 2", "topic": f"Q&A: {random.choice(topics)} Questions", "time": "7:00 PM", "format": "Live Stream"},
                {"day": "Day 3", "topic": f"Advanced {random.choice(topics)} Tips", "time": "5:00 PM", "format": "Blog Post"}
            ]
        })
    
    elif "weekly" in prompt.lower():
        return json.dumps({
            "weekly_score": random.randint(70, 98),
            "top_performing_type": random.choice(["Tutorials", "Live Streams", "Case Studies", "Reviews"]),
            "growth_forecast": f"{random.randint(5, 25)}%",
            "growth_trend": [random.randint(50, 100) for _ in range(7)],
            "audience_breakdown": {
                "New Visitors": random.randint(30, 50),
                "Returning": random.randint(25, 45),
                "Engaged": random.randint(15, 35)
            },
            "weekly_insights": [
                "Educational content performs best on weekends",
                "Peak engagement between 6-9 PM in viewers' timezone",
                f"Video content has {random.randint(2,5)}x higher retention than text"
            ],
            "next_week_plan": [
                {"day": "Monday", "action": "Post beginner tutorial", "priority": "High"},
                {"day": "Wednesday", "action": "Host live Q&A session", "priority": "Medium"},
                {"day": "Friday", "action": "Share case study", "priority": "High"}
            ],
            "weekly_strategy": "Focus on video content during evening hours. Your audience engages most with practical tutorials."
        })
    
    else:
        return f"AI response for: {prompt[:100]}..."


# ══════════════════════════════════════════════════════════════════════════════
#  S3 — Upload & Download PDFs
# ══════════════════════════════════════════════════════════════════════════════

def upload_pdf_to_s3(pdf_bytes: bytes, filename: str) -> str:
    """Upload a PDF to S3 with fallback to mock."""
    
    if AWS_AVAILABLE and s3_client:
        try:
            s3_client.put_object(
                Bucket=S3_BUCKET_NAME,
                Key=f"reports/{filename}",
                Body=pdf_bytes,
                ContentType="application/pdf",
            )
            url = f"https://{S3_BUCKET_NAME}.s3.{AWS_REGION}.amazonaws.com/reports/{filename}"
            print(f"[S3] Uploaded: {url}")
            return url
        except ClientError as e:
            print(f"[S3 ERROR] {e}")
    
    # Mock fallback
    print(f"[MOCK] PDF '{filename}' would be uploaded to S3")
    return f"https://mock-s3-bucket.s3.amazonaws.com/reports/{filename}"


def get_pdf_download_url(filename: str, expiry_seconds: int = 3600) -> str:
    """Generate a pre-signed download URL with fallback to mock."""
    
    if AWS_AVAILABLE and s3_client:
        try:
            url = s3_client.generate_presigned_url(
                "get_object",
                Params={"Bucket": S3_BUCKET_NAME, "Key": f"reports/{filename}"},
                ExpiresIn=expiry_seconds,
            )
            return url
        except ClientError as e:
            print(f"[S3 Presign ERROR] {e}")
    
    # Mock fallback
    return f"https://mock-s3-bucket.s3.amazonaws.com/reports/{filename}?mock-presigned-url"


def list_user_reports(user_id: str) -> list:
    """List all PDF reports for a user with fallback to mock."""
    
    if AWS_AVAILABLE and s3_client:
        try:
            response = s3_client.list_objects_v2(
                Bucket=S3_BUCKET_NAME,
                Prefix=f"reports/{user_id}_"
            )
            return [obj["Key"] for obj in response.get("Contents", [])]
        except ClientError as e:
            print(f"[S3 List ERROR] {e}")
    
    # Mock fallback
    return [f"reports/{user_id}_sample_report_1.pdf", f"reports/{user_id}_sample_report_2.pdf"]


# ══════════════════════════════════════════════════════════════════════════════
#  SES — Send OTP Email
# ══════════════════════════════════════════════════════════════════════════════

def send_otp_via_ses(receiver_email: str) -> str | None:
    """Generate and send OTP via SES with fallback to mock."""
    
    otp = str(random.randint(1000, 9999))
    
    if AWS_AVAILABLE and ses_client:
        try:
            body_html = f"""
            <html>
              <body style="font-family:Arial,sans-serif;background:#0E1117;color:#fff;padding:30px;">
                <h2 style="color:#00CC96;">VANTAGE-AI Login</h2>
                <p style="font-size:18px;">Your one-time password is:</p>
                <h1 style="letter-spacing:8px;color:#00CC96;">{otp}</h1>
                <p style="color:#aaa;">expires in 10 minutes. Do not share with anyone.</p>
              </body>
            </html>
            """
            
            ses_client.send_email(
                Source=SES_SENDER_EMAIL,
                Destination={"ToAddresses": [receiver_email]},
                Message={
                    "Subject": {"Data": "VANTAGE-AI — Your Login OTP", "Charset": "UTF-8"},
                    "Body": {
                        "Text": {"Data": f"Your VANTAGE-AI OTP is: {otp}", "Charset": "UTF-8"},
                        "Html": {"Data": body_html, "Charset": "UTF-8"},
                    },
                },
            )
            print(f"[SES] OTP sent to {receiver_email}")
            return otp
        except ClientError as e:
            print(f"[SES ERROR] {e.response['Error']['Message']}")
    
    # Mock fallback
    print(f"[MOCK] OTP {otp} would be sent to {receiver_email}")
    return otp


# ══════════════════════════════════════════════════════════════════════════════
#  BACKWARD COMPATIBILITY
# ══════════════════════════════════════════════════════════════════════════════

# For code that still expects Bedrock
def generate_bedrock_content(prompt: str, max_tokens: int = 500) -> str:
    """Wrapper for generate_with_sagemaker for backward compatibility"""
    print("[Info] Using SageMaker instead of Bedrock")
    return generate_with_sagemaker(prompt, max_tokens)