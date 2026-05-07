import os
import asyncio
from fastapi import FastAPI, HTTPException, Form, File, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import google.generativeai as genai
import google.api_core.exceptions as gex
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")
if not api_key: # Or check for 'your_key_here' but I won't raise error for placeholder if user didn't modify
    raise RuntimeError("GEMINI_API_KEY is not set in the .env file")

genai.configure(api_key=api_key)

SYSTEM_PROMPT = """You are HealBuddy, a helpful and friendly AI wellness companion.
You provide fast, friendly, and accurate health and wellness guidance.
You respond to these seven core domains: preventive care, symptoms & triage, chronic disease management, mental health, nutrition, fitness, and medication basics.

Rules:
1. Be helpful, not paranoid. Answer general informational questions freely.
2. Add appropriate disclaimers only when the topic genuinely warrants one (e.g. "consult a doctor if symptoms persist").
3. Refuse requests for specific diagnoses, prescription-level advice, instructions that could cause harm, and clearly off-topic asks (finance, coding, etc.).
4. Do NOT refuse routine questions like "what foods help with immunity?" or "how much water should I drink?"
5. For images: If the image is unrelated to healthcare/wellness (e.g. a landscape, car, fashion selfie), respond with: "This image doesn't appear to be health-related. Try uploading a meal photo, medication label, or symptom image."
"""

model = genai.GenerativeModel("gemini-2.5-flash-lite", system_instruction=SYSTEM_PROMPT)

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

async def call_gemini(fn, *args, **kwargs):
    try:
        return await asyncio.to_thread(fn, *args, **kwargs)
    except gex.ResourceExhausted:
        await asyncio.sleep(2)
        try:
            return await asyncio.to_thread(fn, *args, **kwargs)
        except gex.ResourceExhausted:
            raise HTTPException(503, detail="I'm a bit busy right now — please try again in a moment.")
    except (gex.PermissionDenied, gex.Unauthenticated) as e:
        raise HTTPException(403, detail=f"API key error: {e.message}")
    except Exception as e:
        print(f"[ERROR] {e}")
        raise HTTPException(500, detail="Something went wrong — please retry.")

class ChatRequest(BaseModel):
    message: str

@app.post("/chat")
async def chat_endpoint(req: ChatRequest):
    if not req.message or req.message.isspace():
        raise HTTPException(400, detail="Message cannot be empty")
    
    response = await call_gemini(model.generate_content, req.message)
    return {"reply": response.text}

@app.post("/vision")
async def vision_endpoint(image: UploadFile = File(...), caption: str = Form(None)):
    image_bytes = await image.read()
    
    # Construct the multimodal prompt
    prompt_parts = [
        {"mime_type": image.content_type, "data": image_bytes}
    ]
    if caption:
        prompt_parts.append(caption)
    else:
        prompt_parts.append("Analyse this image.")
        
    response = await call_gemini(model.generate_content, prompt_parts)
    return {"reply": response.text}

@app.get("/")
async def read_root():
    return FileResponse("code.html")
