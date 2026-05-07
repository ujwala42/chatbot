# Build Tasks — HealBuddy

## Numbered Task List

**1. Scaffold the project folder**
Create the `healbuddy/` directory containing `main.py`, `code.html` (copied from the Stitch export), `.env`, and `requirements.txt` with the dependencies: `fastapi`, `uvicorn[standard]`, `google-generativeai`, `python-dotenv`, `python-multipart`.

**2. Load `GEMINI_API_KEY` from a `.env` file**
At the top of `main.py`, use `python-dotenv`'s `load_dotenv()` to read `.env`, then pass `os.getenv("GEMINI_API_KEY")` to `genai.configure()`. The app must refuse to start (raise a clear `RuntimeError`) if the key is missing or empty.

**3. Define the system prompt and initialise the Gemini model**
Write the `SYSTEM_PROMPT` constant that scopes HealBuddy to the seven wellness domains, instructs it to answer general questions helpfully (with disclaimers only when warranted), and restricts refusals to specific diagnoses, prescription-level advice, harmful instructions, and off-topic asks. Instantiate `genai.GenerativeModel("gemini-2.5-flash-lite", system_instruction=SYSTEM_PROMPT)`.

**4. Implement the `/chat` POST endpoint**
Accept `{ "message": str }` as JSON, validate it is non-empty, call `model.generate_content(message)`, and return `{ "reply": response.text }` as JSON. Use the shared `call_gemini` error-handling wrapper from Task 6.

**5. Implement the `/vision` POST endpoint**
Accept `multipart/form-data` with an `image` file field and an optional `caption` string field. Read the image bytes, detect the MIME type, build a multimodal Gemini prompt `[image_part, text_part]`, call the model, and return `{ "reply": response.text }`.

**6. Implement distinct error handling for 429, 403, and generic exceptions**
Write a `call_gemini` async helper: catch `ResourceExhausted` (429) → sleep 2 s → retry once → if still failing return HTTP 503 with *"I'm a bit busy right now — please try again in a moment"*. Catch `PermissionDenied` / `Unauthenticated` (403) → return HTTP 403 with the **actual** error message (e.g. *"API key invalid or has no permissions"*) — do NOT swallow this as a generic busy message. Catch all other exceptions → log them and return HTTP 500 with *"Something went wrong — please retry."*

**7. Serve `code.html` at `GET /` and add CORS middleware**
Use `FileResponse("code.html")` for the root route and mount `CORSMiddleware` allowing all origins so the frontend can call the API during local development.

**8. Strip all demo/placeholder content from `code.html`**
Delete the hardcoded bot greeting bubble, the "Today, 10:42 AM" date divider, the static user message bubble, the duplicate bot response bubble, and the salad image attachment preview. The chat `<div>` must be empty on load; the first greeting will come from a real API call.

**9. Add the empty-send guard to `code.html`**
Attach an `input` event listener to the text field that sets `sendBtn.disabled = true` whenever the field is blank/whitespace and no image is pending; initialise the button as disabled on page load. Apply `opacity-40` and `cursor-not-allowed` Tailwind classes to the button when disabled so the state is visually obvious.

**10. Integrate `marked.js` for Markdown rendering**
Add `<script src="https://cdn.jsdelivr.net/npm/marked/marked.min.js"></script>` to the `<head>` of `code.html`. When injecting any bot message bubble, set `bubble.innerHTML = marked.parse(replyText)` instead of `innerText`. Add CSS overrides inside the existing `<style>` block so `<strong>`, `<em>`, `<ul>`, and `<li>` are visible and well-spaced inside the dark glass bubbles.

**11. Wire the text chat flow in `code.html`**
On Send (text-only path): immediately append a right-aligned user bubble with the typed text, clear the input, show a pulsing "typing…" indicator inside a bot bubble, then `POST /chat` and replace the indicator bubble with the `marked.parse`'d reply. Disable the Send button during the in-flight request.

**12. Wire the image upload flow in `code.html`**
Make the `add_circle` button trigger a hidden `<input type="file" accept="image/*,application/pdf">`. On file select, display the thumbnail in the existing attachment preview area and enable Send. On Send (image path): build a `FormData` object with the `image` file and the `caption` text, `POST /vision`, then render the reply with `marked.parse` in a bot bubble. Clear the preview and reset the file input after send.

**13. Handle API errors in the frontend**
After every fetch call, check `response.ok`; if false, read `response.json().detail` and render it as a bot bubble with a red/error tint (use Tailwind's `text-error` and `border-error/30`). Never silently swallow fetch errors — the student must be able to see bad-key messages in the UI.

**14. Smoke-test and final cleanup**
Run `uvicorn main:app --reload --port 8000`, open `http://localhost:8000`, and verify: (a) Send button starts disabled, (b) a real Gemini greeting appears on load, (c) a typed message renders a formatted reply with no raw `**` symbols, (d) an uploaded food photo gets an analysis, (e) a landscape photo gets the off-topic redirect, and (f) a deliberately bad API key shows the PermissionDenied error in the chat bubble.
