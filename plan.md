# Implementation Plan — HealBuddy

## Stack
| Layer | Technology |
|---|---|
| Backend | FastAPI (Python 3.11+) |
| AI SDK | `google-generativeai` (Python) — model: `gemini-2.5-flash-lite` |
| Frontend | Vanilla JS — **use `code.html` as-is; do NOT redesign** |
| Markdown rendering | `marked.js` via CDN (injected into `code.html`) |
| Config | `python-dotenv` — `GEMINI_API_KEY` from `.env` |
| Server | Uvicorn |

---

## Architecture Overview

```
Browser (code.html)
  │
  ├─ POST /chat   { message: str }              → text reply
  └─ POST /vision { image: File, caption: str } → multimodal reply
          │
      FastAPI app (main.py)
          │
      google-generativeai SDK
          │
      gemini-2.5-flash-lite
```

---

## Components — Build Order

### 1. Project Scaffold
```
healbuddy/
├── main.py
├── .env               # GEMINI_API_KEY=your_key_here
├── requirements.txt
└── code.html          # Stitch export — served at /
```

**`requirements.txt`:**
```
fastapi
uvicorn[standard]
google-generativeai
python-dotenv
python-multipart      # for File uploads in FastAPI
```

---

### 2. Environment & SDK Initialisation (`main.py`)
- Load `.env` with `python-dotenv` at startup.
- Initialise `genai.configure(api_key=os.getenv("GEMINI_API_KEY"))`.
- Instantiate the model: `model = genai.GenerativeModel("gemini-2.5-flash-lite", system_instruction=SYSTEM_PROMPT)`.

---

### 3. System Prompt Constant
Define `SYSTEM_PROMPT` in `main.py`:
- Scope the bot to the seven healthcare/wellness domains.
- Instruct it to be **helpful by default**: answer general knowledge questions freely, add disclaimers only when clinically warranted.
- Refuse only: specific diagnoses, prescription-level medication advice, harmful instructions, or clearly off-topic requests.
- For images: first assess whether the image is health-related before answering.

---

### 4. `/chat` Endpoint
```
POST /chat
Body: { "message": "string" }
Returns: { "reply": "markdown string" }
```
- Validate that `message` is non-empty (secondary guard — primary guard is frontend).
- Call `model.generate_content(message)`.
- Handle `429`, `403`/`GoogleAPIError`, and generic exceptions distinctly (see Error Handling section).
- Return `reply` as raw Markdown — the frontend renders it.

---

### 5. `/vision` Endpoint
```
POST /vision
Form data: image (File), caption (str, optional)
Returns: { "reply": "markdown string" }
```
- Read image bytes, detect MIME type.
- Build a multimodal prompt: `[image_part, text_part]` where `text_part = caption or "Analyse this image."`.
- System prompt instructs Gemini to reject non-health images with a polite redirect.
- Same error handling as `/chat`.

---

### 6. Static File Serving
- Mount `code.html` at `GET /` using FastAPI's `FileResponse`.
- No template engine needed — the file is self-contained.

---

### 7. Frontend Wiring (edits to `code.html`)

#### 7a. Remove All Demo/Placeholder Content
- Delete the hardcoded bot greeting bubble, the "Today, 10:42 AM" divider, the static user message bubble, the duplicate bot bubble, and the placeholder salad image attachment.
- The chat area starts empty; the first real bot greeting is injected by JS on page load via a `/chat` call with `"Hello"`.

#### 7b. Empty-Send Guard
```js
// Runs on every input event
inputEl.addEventListener('input', () => {
  sendBtn.disabled = inputEl.value.trim() === '' && !pendingImage;
});
// Initialise disabled on load
sendBtn.disabled = true;
```
- Style the disabled state: reduce opacity of the send button (`opacity-40 cursor-not-allowed`).

#### 7c. marked.js Integration
```html
<script src="https://cdn.jsdelivr.net/npm/marked/marked.min.js"></script>
```
- When appending a bot message bubble: `bubble.innerHTML = marked.parse(replyText);`
- Apply Tailwind prose-style overrides so `<strong>`, `<em>`, `<ul>`, `<li>` render visibly inside the dark glass bubbles.

#### 7d. Image Upload Flow
- The `add_circle` button triggers a hidden `<input type="file" accept="image/*">`.
- On file select: show the preview thumbnail (existing attachment preview UI).
- On send: `POST /vision` as `multipart/form-data` with `image` + `caption`.
- Clear the preview after send.

#### 7e. `/chat` Text Flow
- On send (text only): `POST /chat` with `{ message }`.
- Append user bubble immediately, then show a typing indicator, then replace with the real reply.

---

### 8. Error Handling (Backend)

```python
import asyncio, google.api_core.exceptions as gex

async def call_gemini(fn, *args, **kwargs):
    try:
        return await asyncio.to_thread(fn, *args, **kwargs)
    except gex.ResourceExhausted:           # 429
        await asyncio.sleep(2)
        try:
            return await asyncio.to_thread(fn, *args, **kwargs)
        except gex.ResourceExhausted:
            raise HTTPException(503, "I'm a bit busy right now — please try again in a moment.")
    except (gex.PermissionDenied, gex.Unauthenticated) as e:   # 403
        raise HTTPException(403, f"API key error: {e.message}")
    except Exception as e:
        print(f"[ERROR] {e}")
        raise HTTPException(500, "Something went wrong — please retry.")
```

Frontend maps HTTP status to the `detail` field and injects it into a bot bubble.

---

### 9. CORS
- Add `CORSMiddleware` allowing `*` origins for local development.

---

### 10. Run
```bash
uvicorn main:app --reload --port 8000
```
Access at `http://localhost:8000`.

---

## Free-Tier Constraints (gemini-2.5-flash-lite)
| Limit | Value |
|---|---|
| Requests per minute | 15 RPM |
| Requests per day | 1 000 RPD |
| Context window | 1 M tokens |
| Multimodal | ✅ Supported |

The single 2-second retry on 429 is designed to absorb brief burst violations without hammering the quota.
