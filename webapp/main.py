"""
Shift Content Web App - Main Application
FastAPI backend for content generation and publication.
"""

import os
import sys
from pathlib import Path
from typing import List, Optional
from datetime import datetime

from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv

# Add parent directory to path to import agents
sys.path.insert(0, str(Path(__file__).parent.parent))

from agents.ghostwriter import Ghostwriter, ContentItem
from agents.connector import Connector, TypefullyAPIError
from config import CONTENT_TYPE_TAGS
import database

# Load environment variables
load_dotenv()

# Initialize FastAPI app
app = FastAPI(title="Shift Content Generator")

# Add CORS middleware for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:5175"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Setup templates
templates = Jinja2Templates(directory=Path(__file__).parent / "templates")

# Setup static files
static_path = Path(__file__).parent / "static"
static_path.mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory=static_path), name="static")

# Initialize agents
ghostwriter = Ghostwriter(
    api_key=os.getenv("GEMINI_API_KEY"),
    style_guide_path=Path(__file__).parent.parent / "style_guide.txt"
)

connector = Connector(
    api_key=os.getenv("TYPEFULLY_API_KEY"),
    social_set_id=os.getenv("TYPEFULLY_SOCIAL_SET_ID")
)


# ============ Pydantic Models ============

class GenerateRequest(BaseModel):
    input_text: str
    content_type: str  # 'Daily Log', 'Idea', 'Sales'


class PublishRequest(BaseModel):
    content_id: int
    tweets: List[str]
    content_type: str


# ============ Routes ============

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    """Serve the main web interface."""
    history = database.get_history(limit=10)
    return templates.TemplateResponse("index.html", {
        "request": request,
        "history": history
    })


@app.post("/api/generate")
async def generate_content(req: GenerateRequest):
    """Generate content preview using Gemini."""
    try:
        # Create content item for ghostwriter
        item = ContentItem(req.input_text, req.content_type)
        
        # Generate with Ghostwriter
        tweets, tag, is_thread = ghostwriter.transform(item)
        
        # Save to database
        content_id = database.add_content(req.input_text, req.content_type, tweets)
        
        return {
            "success": True,
            "content_id": content_id,
            "tweets": tweets,
            "tag": tag,
            "is_thread": is_thread,
            "total_chars": sum(len(t) for t in tweets)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


import asyncio

@app.on_event("startup")
async def startup_event():
    """Start background tasks on startup."""
    asyncio.create_task(process_queue())


async def process_queue():
    """Background task to process queued items one by one."""
    print("[Queue] Worker started. Checking every 300 seconds (5 mins)...")
    while True:
        try:
            # Get next item from queue
            item = database.get_next_queued_item()
            
            if item:
                print(f"[Queue] Processing item ID {item['id']}...")
                
                # 1. Publish to Typefully
                tweets = item['generated_tweets']
                if isinstance(tweets, str):
                    import json
                    tweets = json.loads(tweets)
                
                # Get the tag slug
                tag = CONTENT_TYPE_TAGS.get(item['content_type'], 'idea')
                
                try:
                    draft = connector.create_draft(tweets, tags=[tag])
                    draft_id = str(draft.get('id', ''))
                    
                    # 2. Delete from database (as requested by user to keep agent clean)
                    database.delete_content(item['id'])
                    print(f"[Queue] Item {item['id']} published successfully (Draft ID: {draft_id}) and deleted from DB.")
                    
                except TypefullyAPIError as e:
                    print(f"[Queue] API Error for item {item['id']}: {e}")
                    # If rate limited, we should probably leave it in queue or retry later
                    # For now, let's mark as error so we don't loop infinitely on a bad request
                    # But if it's strictly rate limit, we might want to just skip logic update
                    # Simple approach: stick to error for visibility
                    database.update_content_status(item['id'], 'error')
            
            else:
                # print("[Queue] No items pending.")
                pass
                
        except Exception as e:
            print(f"[Queue] Worker error: {e}")
            
        # Wait 5 minutes (300 seconds) before next check/action
        # This ensures we never break rate limits even if queue is full
        await asyncio.sleep(300)


@app.post("/api/generate-and-queue")
async def generate_and_queue(req: GenerateRequest):
    """Generate content AND add to queue for background publishing."""
    try:
        # 1. Create content item
        item = ContentItem(req.input_text, req.content_type)
        
        # 2. Generate with Ghostwriter
        tweets, tag_name, is_thread = ghostwriter.transform(item)
        
        # 3. Save to database with 'queued' status
        conn = database.sqlite3.connect(database.DATABASE_PATH)
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO content (input_text, content_type, generated_tweets, status)
            VALUES (?, ?, ?, 'queued')
        """, (req.input_text, req.content_type, database.json.dumps(tweets)))
        
        content_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        return {
            "success": True,
            "queue_id": content_id,
            "tweets": tweets,
            "tag": tag_name,
            "is_thread": is_thread,
            "message": "Added to queue. Will be published automatically."
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/history")
async def get_history(limit: int = 20):
    """Get content history."""
    history = database.get_history(limit=limit)
    return {"history": history}


@app.get("/api/queue-status")
async def get_queue_status():
    """Get detailed queue status with ETA."""
    items = database.get_queued_items()
    
    # Calculate ETA: item 1 = ~5m, item 2 = ~10m, etc.
    # We assume worker just ran or will run soon, so rough estimate
    status_list = []
    
    # Use current time as baseline for first item if we wanted precision, 
    # but simplest is just "Wait time: X mins"
    for idx, item in enumerate(items):
        minutes_wait = (idx + 1) * 5
        status_list.append({
            "id": item['id'],
            "type": item['content_type'],
            "text_preview": item['input_text'][:50] + "..." if len(item['input_text']) > 50 else item['input_text'],
            "eta_minutes": minutes_wait,
            "eta_label": f"~{minutes_wait} min"
        })
        
    return {
        "count": len(items),
        "items": status_list
    }


@app.get("/health")
async def health_check():
    """Health check endpoint for deployment."""
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}


# ============ Run locally ============

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8081)
