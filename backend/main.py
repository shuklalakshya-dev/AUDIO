from fastapi import FastAPI, UploadFile, File, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
import shutil
import os
import uuid
from pathlib import Path

app = FastAPI(title="Audio Language Detector")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Directories
UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

# In-memory storage for job status (replace with Database for production)
jobs = {}

@app.get("/")
def read_root():
    return {"message": "Audio Language Detector API is running"}

@app.post("/detect")
async def detect_language(background_tasks: BackgroundTasks, file: UploadFile = File(...)):
    job_id = str(uuid.uuid4())
    file_path = UPLOAD_DIR / f"{job_id}_{file.filename}"
    
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    jobs[job_id] = {"status": "processing", "file": str(file_path)}
    
    # Placeholder for actual processing
    background_tasks.add_task(process_audio, job_id, file_path)
    
    return {"job_id": job_id, "status": "processing"}

@app.get("/status/{job_id}")
def get_status(job_id: str):
    return jobs.get(job_id, {"status": "not_found"})

# Concurrency Control
# Limit the number of simultaneous processing tasks to avoid OOM
# User requested "process 1 file at a time but more accurate and fast"
import asyncio
MAX_CONCURRENT_JOBS = 1
processing_semaphore = asyncio.Semaphore(MAX_CONCURRENT_JOBS)

async def process_audio(job_id: str, file_path: Path):
    async with processing_semaphore:
        try:
            # Lazy import to prevent startup crash if dependencies are missing
            from lang_detector import get_detector
            from gemini_detector import detector as gemini_detector
            
            # 1. Start SpeechBrain Detection (Fast, Local)
            # We run this always as a reliable baseline
            sb_detector = get_detector()
            loop = asyncio.get_event_loop()
            sb_result = await loop.run_in_executor(None, sb_detector.detect, str(file_path))
            print(f"SpeechBrain Result: {sb_result}")
            
            final_result = sb_result
            
            # 2. Start Gemini Detection (Slower, Cloud, High Accuracy)
            if gemini_detector.is_configured():
                print("Gemini Configured. Attempting Hybrid Detection...")
                try:
                    # Run Gemini in thread/async
                    gem_result = await loop.run_in_executor(None, gemini_detector.detect, str(file_path))
                    print(f"Gemini Result: {gem_result}")
                    
                    if "error" not in gem_result:
                        # Hybrid Arbitration Logic
                        # Gemini is usually smarter about context, but let's compare confidence.
                        
                        sb_conf = sb_result.get("confidence", 0)
                        gem_conf = gem_result.get("confidence", 0)
                        
                        # If Gemini is confident (>70%), we prefer it because it understands context better
                        if gem_conf > 70:
                            final_result = gem_result
                            final_result["source"] = "Gemini AI (High Accuracy)"
                        else:
                            # Fallback to SB if Gemini is unsure
                            final_result["source"] = "SpeechBrain (Fallback)"
                            # But if Gemini is very confident about something else, maybe trust it?
                            # For safety, let's trust Gemini if > 70
                    else:
                        print("Gemini returned error, using SpeechBrain.")
                        final_result["source"] = "SpeechBrain (Gemini Failed)"

                except Exception as ge:
                    print(f"Gemini failed unexpectedly: {ge}")
                    final_result["source"] = "SpeechBrain (Gemini Error)"
            else:
                 final_result["source"] = "SpeechBrain (Local)"
            
            # Ensure secondary_languages is empty if user requested single result
            # (Gemini Prompt already requests this, but double check)
            if "secondary_languages" not in final_result:
                final_result["secondary_languages"] = {}

            jobs[job_id]["status"] = "completed"
            jobs[job_id]["result"] = final_result
        except Exception as e:
            jobs[job_id]["status"] = "failed"
            jobs[job_id]["error"] = f"Processing Error: {str(e)}"
            print(f"Error processing job {job_id}: {e}")
