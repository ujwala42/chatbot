# PRD — HealBuddy

## Vision
HealBuddy is a mobile-first AI wellness companion that gives users fast, friendly, and accurate health and wellness guidance through natural conversation and image analysis. It lowers the barrier to everyday health literacy without replacing professional medical care.

## Target User
Health-conscious individuals (18–55) who want quick answers about symptoms, nutrition, fitness, and general wellbeing — and who may not have immediate access to a doctor or dietitian.

## Must-Have Features

### 1. Topic-Specialised Chat
- Powered by `gemini-2.5-flash-lite` via the Google Generative AI Python SDK.
- Responds to the seven core domains: preventive care, symptoms & triage, chronic disease management, mental health, nutrition, fitness, and medication basics.
- **Bot disposition — helpful, not paranoid:**
  - Answer general informational questions (home remedies, common wellness knowledge, well-established practices) freely.
  - Add appropriate disclaimers only when the topic genuinely warrants one (e.g. "consult a doctor if symptoms persist").
  - **Refuse only:** requests for specific diagnoses, prescription-level advice, instructions that could cause harm, and clearly off-topic asks (finance, coding, etc.).
  - Do NOT refuse routine questions like "what foods help with immunity?" or "how much water should I drink?"

### 2. Image Upload with Topic Verification
- Users can attach an image (meal photo, medication label, skin condition, vital reading, exercise posture, medical report) before or alongside their message.
- The backend sends the image to the `/vision` endpoint, which forwards it to Gemini as a multimodal prompt.
- If the image is unrelated to healthcare/wellness (e.g. a landscape, car, fashion selfie), the bot responds: *"This image doesn't appear to be health-related. Try uploading a meal photo, medication label, or symptom image."*
- Supported formats: JPEG, PNG, WEBP.

### 3. Markdown Rendering
- All bot responses are rendered as formatted HTML (bold, italics, bullet lists) using `marked.js`.
- Raw `**` and `*` symbols must never appear in the chat UI.

### 4. Empty-Send Guard
- The Send button is visually disabled and non-interactive when the text input is empty or contains only whitespace.
- Applies to both text-only and image+caption flows.

### 5. Rate-Limit & Error Handling
- **HTTP 429:** Retry once after a 2-second back-off; if still failing, display a friendly "I'm a bit busy right now — please try again in a moment" message.
- **HTTP 403 / PermissionDenied / GoogleAPIError:** Show the actual error text in the chat (e.g. *"API key invalid or has no permissions for this project"*) so developers can debug immediately.
- **All other exceptions:** Log server-side and show *"Something went wrong — please retry."*

## Non-Goals
- No user accounts or persistent chat history (v1).
- No real-time doctor consultation or appointment booking.
- No integration with wearables or EHR systems.
- No multilingual support (English only, v1).
- No moderation beyond domain-scoping and the refusal rules above.

## Success Criteria
| Metric | Target |
|---|---|
| Domain-relevant response rate | ≥ 95 % of test queries answered (not refused) |
| Image topic-guard accuracy | Correctly blocks ≥ 90 % of off-topic images |
| Markdown rendered correctly | 100 % of responses — zero raw `**` symbols visible |
| Empty-send blocked | 100 % — button never fires on blank input |
| 429 retry success | Single retry resolves ≥ 80 % of transient limit hits |
| Page load (mobile 4G) | < 3 s |
