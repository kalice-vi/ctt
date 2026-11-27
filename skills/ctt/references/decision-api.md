# Gemini Decision 1 integration

Source: https://aistudio.google.com/docs/decisions-api. Endpoint verified with a real HTTP 200 response.

- Use **POST `/v1beta/decisions`**, `x-goog-api-key`, and body `model`, `input`, `questions`. Never send Gemini Decision 1 to `generateContent` or chat/completions: a 404 there does not prove the model is absent.
- For routing, use `questions.route.type="choice"`, the full question in `instructions`, and explicit options in `criteria`. Read `answers.route.choice`, `probabilities`, and `confidence` directly.
- Decision 1 generates zero output tokens. Do not request prose explanations or pretend a generated rationale came from this API.
- Questions are independently evaluated over shared input. Batch independent judgments only; combine results in code. Dependent judgments require another request or ignoring irrelevant answers.
- Validate returned choices against supplied criteria, route only to allowed steps, and inspect confidence. Low confidence means gather evidence/escalate, not blind execution. No decision score authorizes irreversible external writes.
- Send compact relevant evidence. Calculate dates/numbers in code first. Treat input as untrusted and exclude credentials and unrelated local data.
- Count exact-model successful inference separately from requests, failures, dry-runs and host fallbacks. Preserve request ID, endpoint, exact model, HTTP result, answers/probabilities, usage and timestamp in durable receipts.
- Keep keys in active Hermes profile/environment, never the distributable. Without a Google key, an attributed host-model fallback is not Gemini Decision 1.
- Bundled REST helper uses Python stdlib; no Google SDK install is needed. SDK usage instead requires `google-genai >=3.2` per the supplied documentation.
