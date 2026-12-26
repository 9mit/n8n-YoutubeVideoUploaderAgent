# n8n YouTube Auto-Publisher (All-in-One)

Hands-off team YouTube publishing automation built as a **single importable n8n workflow** (`Asia/Kolkata` / IST timezone) with **YouTube Shorts vs. Normal video detection**, **AI metadata & conflict checking**, **human-in-the-loop Telegram voting**, **quota-safe uploads**, and **plain-English notifications**.

> **Security Notice:** No real API keys, OAuth tokens, Telegram bot tokens, Google Drive folder IDs, or live n8n exports are committed in this repository. All secrets live inside **n8n Credentials** and **Google Apps Script Properties**.

---

## What It Does

1. **Lane 0 — One-Click Data Table Setup:** Creates 3 built-in n8n Data Tables (`scheduled_videos`, `pending_conflicts`, `tg_seen_updates`).
2. **Lane 1 — Intake, Format Detection & AI Brain (`WF1`):**
   - Receives submissions from Google Form via Apps Script (`POST /webhook/yt-submit`, `X-Agent-Token` Header Auth).
   - Deduplicates by `submission_id` and sends a friendly Telegram confirmation.
   - Reads Drive `videoMediaMetadata` (+ optional thumbnail dimensions) to classify **Short** (`width <= height && <= 180s`), **borderline_short**, **Normal**, or **unknown**, flagging `178–185s` rounding warnings and `#shorts` mismatches.
   - Aggregates context into 1 item → **AI Agent** (`Groq Chat Model` + `Think Tool` + `Structured Output Parser`, `maxIterations: 4`).
   - Routes `READY` directly to Lane 2, `DOUBT` to a plain-English Telegram alert, and `CONFLICT` to inline buttons (`Keep Existing` / `Use New`).
3. **Lane 2 — Shared YouTube Publisher (`WF2`):**
   - Processes 1 video at a time (`SplitInBatches` loop, `.last()` iteration-safe references).
   - Resumable `videos.insert` with explicit `paidProductPlacementDetails: { hasPaidProductPlacement: false }` (required since Nov 16, 2026).
   - Format-aware thumbnail wait (`60s` normal, `180s` Short/unknown) with max 1 non-quota retry — thumbnail failures never fail the video upload.
   - Quota-safe error handling (never blind-retries HTTP `429`/`403` quota errors).
   - Archives video & thumbnail to Google Drive `Posted` folder and sends plain-English Telegram updates (`youtube.com/shorts/<id>` vs. `youtu.be/<id>`).
4. **Lane 3 — Telegram Conflict Resolver (`WF3`):**
   - Single `Telegram Trigger` (`callback_query`), `tg_seen_updates` dedupe, admin ID verification, atomic `waiting → resolved` lock.
   - Auto-shifts runner-up to the **next open day at the same time** (updates slot row only if already uploaded to avoid wasting 1,600 YouTube quota units!).
5. **Lane 4 — Live Tracker & Reminders (`WF4a`):**
   - Every 30 minutes (`IST`): `Check Tracker Cooldown` gates YouTube polling for 6 hours after an error (workflow static data, persists on active runs), batches up to 50 IDs per `videos.list` (1 unit), resets cooldown on success, and `Set Cooldown & Alert Once` prevents repeat Telegram error pings.
   - Bottom path (unaffected by YouTube cooldown) sends `< 2 hr` unresolved conflict reminders.
6. **Lane 5 — Global Error Alarm (`WF4b`):**
   - Translates Drive, YouTube quota, auth, Groq rate-limit, and unknown errors into friendly plain-English Telegram alerts.

---

## Repository Structure

```text
.
├── .gitignore
├── README.md
└── yt-n8n-automation/
    ├── youtube_auto_publisher_all_in_one.json        # Clean zero-secret base template
    ├── templates/
    │   └── youtube_auto_publisher_plain_tg.json      # Sanitized plain-English Telegram template (recommended!)
    ├── google_form_apps_script/
    │   └── Code.gs                                   # Google Form onFormSubmit webhook sender
    ├── build_workflows.py                            # Regenerates base workflow JSON
    ├── validate_workflows.py                         # Validates structure, overlaps, secrets, byte limits & Shorts logic
    ├── config.example.env                            # Non-secret ID & credential name reference
    ├── IMPORT_CHECKLIST.md                           # Step-by-step post-import setup guide
    └── NODE_GUIDE_ELI5.md                            # Beginner-friendly guide to all 114 nodes
```

*(Live exported workflow JSONs, `.env` files, and local tutorial video files are intentionally excluded via `.gitignore`.)*

---

## Quick Setup

1. Follow **[yt-n8n-automation/IMPORT_CHECKLIST.md](yt-n8n-automation/IMPORT_CHECKLIST.md)**.
2. Import **`yt-n8n-automation/templates/youtube_auto_publisher_plain_tg.json`** (recommended for plain-English Telegram messages) or `youtube_auto_publisher_all_in_one.json` into a blank n8n workflow.
3. Run **Lane 0 (`Run Setup Once`)** once to create the 3 Data Tables.
4. Connect your **5 credentials** inside n8n Credentials Manager (never hardcode keys):
   - Header Auth (`X-Agent-Token`)
   - Groq API *(or swap to Google Gemini Chat Model)*
   - Google Drive OAuth2 API
   - YouTube OAuth2 API
   - Telegram Bot API
5. Fill in `GROUP_CHAT_ID`, `ADMIN_USER_IDS`, and `POSTED_FOLDER_ID` in each lane's `Config` node (`config.example.env` lists every placeholder).
6. Paste `yt-n8n-automation/google_form_apps_script/Code.gs` into your Google Form's Apps Script editor, add `N8N_WEBHOOK_URL` and `N8N_AGENT_TOKEN` to **Script Properties**, and run `installTrigger()`.

---

## Validate Locally

```bash
python yt-n8n-automation/validate_workflows.py
```

Checks JSON validity, unique IDs/names, connection integrity (including LangChain `ai_*` wires), zero `Execute Sub-workflow` calls, strict bounding-box overlap checks, single `Telegram Trigger`, zero hardcoded secrets, `callback_data <= 64` bytes, AI Agent flags, and deterministic Shorts classification paths.
