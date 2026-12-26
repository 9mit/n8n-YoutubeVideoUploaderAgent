# n8n-YoutubeVideoUploaderAgent

A hands-off, team-ready **YouTube Auto-Publisher** packaged as **one single importable n8n workflow** (114 nodes, `Asia/Kolkata` timezone). Creators submit videos through a Google Form — the workflow detects **YouTube Shorts vs. Normal videos**, validates metadata with an AI Agent, handles schedule conflicts via clickable **Telegram buttons**, uploads safely to YouTube with quota protection, archives files in Google Drive, and announces when videos go live.

---

## Architecture

```mermaid
flowchart LR
    GF["Google Form + Apps Script"] -->|POST + Header Auth| L1["Lane 1: Intake, Format Detection & AI Agent"]
    L1 -->|READY| L2["Lane 2: Shared YouTube Publisher"]
    L1 -->|DOUBT| TG["Telegram Alerts"]
    L1 -->|CONFLICT| TGB["Telegram Inline Buttons"]
    TGB -->|callback_query| L3["Lane 3: Conflict Resolver"]
    L3 -->|Unuploaded| L2
    L3 -->|Already Uploaded| DT["Update Slot Row Only"]
    L2 --> YT["YouTube Data API v3"]
    L2 --> GD["Google Drive 'Posted' Folder"]
    L4["Lane 4: 30m Live Tracker & 6h Cooldown"] --> YT
    L4 --> TG
    L5["Lane 5: Error Alarm"] --> TG
```

### The 6 Horizontal Lanes (All-in-One Canvas)

| Lane | Purpose |
| --- | --- |
| **Lane 0** | One-click setup (`Run Setup Once`) creating 3 built-in n8n Data Tables: `scheduled_videos` (17 columns), `pending_conflicts` (8 columns), `tg_seen_updates` (1 column). |
| **Lane 1 (`WF1`)** | Webhook intake (`POST /webhook/yt-submit`), deduplication, Drive `videoMediaMetadata` inspection, deterministic **Short vs. Normal** classifier (`<= 180s` vertical = Short, `178–185s` rounding warning, `#shorts` mismatch check), **AI Agent** (`Groq` + `Think Tool` + `Structured Output Parser`, `maxIterations: 4`), and `READY` / `DOUBT` / `CONFLICT` routing. |
| **Lane 2 (`WF2`)** | Shared publisher (`SplitInBatches` loop, 1 video at a time): resumable `videos.insert` with explicit `paidProductPlacementDetails: { hasPaidProductPlacement: false }`, format-aware thumbnail wait (`60s` normal / `180s` Short) with max 1 non-quota retry, Drive archive move, quota-safe `429`/`403` handling, and plain-English Telegram confirmation (`youtube.com/shorts/<id>` or `youtu.be/<id>`). |
| **Lane 3 (`WF3`)** | Single `Telegram Trigger` (`callback_query`), `tg_seen_updates` dedupe, admin ID check, atomic `waiting → resolved` lock, shifts runner-up to the next open day at the same time, and edits the original message to remove buttons. |
| **Lane 4 (`WF4a`)** | Runs every 30 minutes (`IST`): `Check Tracker Cooldown` pauses polling for **6 hours** after an error (`Set Cooldown & Alert Once` sends only 1 Telegram ping until a successful call resets the flag). Batches up to 50 IDs per `videos.list` (1 quota unit) to announce **LIVE** videos. Bottom branch sends `< 2 hr` conflict reminders (unaffected by YouTube cooldown). |
| **Lane 5 (`WF4b`)** | Global `Error Trigger` translating Drive, YouTube quota, auth, Groq rate-limit, and unknown errors into friendly plain-English Telegram messages. |

---

## Repository Structure

```text
.
├── README.md
└── yt-n8n-automation/
    ├── youtube_auto_publisher_all_in_one.json   # Single directly importable n8n workflow (114 nodes)
    ├── google_form_apps_script/
    │   └── Code.gs                              # Google Form onFormSubmit webhook sender
    ├── build_workflows.py                       # Generator script for the base workflow JSON
    ├── validate_workflows.py                    # Standalone workflow & safety validator
    ├── config.example.env                       # Reference list of non-secret IDs & credential names
    ├── IMPORT_CHECKLIST.md                      # Step-by-step post-import checklist & smoke tests
    └── NODE_GUIDE_ELI5.md                       # Beginner-friendly guide to every single node
```

---

## Quick Setup Guide

### 1. Import the Workflow
1. Create a blank workflow in **n8n** (Cloud or self-hosted, always-on recommended).
2. Open the canvas menu (`...`) → **Import from File** and select:
   ```text
   yt-n8n-automation/youtube_auto_publisher_all_in_one.json
   ```
3. Save the workflow (keep it inactive until setup is complete).

### 2. Create the 3 Built-In Data Tables
1. Click **Execute** on **`Run Setup Once`** in **Lane 0** to auto-create `scheduled_videos`, `pending_conflicts`, and `tg_seen_updates`.
2. *(If your n8n UI shows a different schema for table creation, create them manually using the column table inside [IMPORT_CHECKLIST.md](yt-n8n-automation/IMPORT_CHECKLIST.md).)*

### 3. Configure the 5 Credentials
Create these inside **n8n → Credentials**:

1. **Header Auth** — Header Name: `X-Agent-Token`, Value: strong random string *(match this in Apps Script)*.
2. **Groq API** — API key from Groq Console *(default model in workflow: `openai/gpt-oss-safeguard-20b`; alternatives: `openai/gpt-oss-120b`, `openai/gpt-oss-20b`, `qwen/qwen3.8-27b`, or swap to **Google Gemini Chat Model** `gemini-3.5-flash-lite` / `gemini-3.8-flash`)*.
3. **Google Drive OAuth2 API** — Enable Drive API in Google Cloud Console and sign in.
4. **YouTube OAuth2 API** — Enable YouTube Data API v3 and authorize your target channel.
5. **Telegram Bot API** — Token from `@BotFather`; add the bot to your group with message permissions.

### 4. Fill in Your Non-Secret IDs
Open these 4 `Config` Set nodes and replace the placeholders (reference in [config.example.env](yt-n8n-automation/config.example.env)):

| Node | Lane | Values to Set |
| --- | --- | --- |
| `WF1 Config` | Lane 1 | `GROUP_CHAT_ID`, `ADMIN_USER_IDS`, `POSTED_FOLDER_ID` |
| `WF3 Config` | Lane 3 | `GROUP_CHAT_ID`, `ADMIN_USER_IDS`, `POSTED_FOLDER_ID` |
| `WF4a Config` | Lane 4 | `GROUP_CHAT_ID` *(optional: `REMINDER_WINDOW_MINUTES=120`, `TRACKER_COOLDOWN_HOURS=6`)* |
| `WF4b Config` | Lane 5 | `GROUP_CHAT_ID` |

*(Lane 2 inherits `GROUP_CHAT_ID` and `POSTED_FOLDER_ID` automatically from each incoming item.)*

### 5. Re-Link Dropdowns & Activate
1. Open each **Data Table** node in Lanes 1–4 and select the matching table (`scheduled_videos`, `pending_conflicts`, or `tg_seen_updates`). Verify column mappings stay populated after selecting each table.
2. In **Workflow Settings → Error Workflow**, select this workflow *(or copy the 4 nodes in Lane 5 into a small separate workflow if your n8n version restricts self-selection)*.
3. Switch the workflow to **Active / Published** and copy Lane 1's **Production Webhook URL** (`https://<your-n8n-host>/webhook/yt-submit`).

### 6. Set Up Google Form + Apps Script
Create a Google Form with these 10 questions:

1. `Video Title` *(Short answer, optional)*
2. `Upload Date` *(Date, required)*
3. `Upload Time` *(Time, required)*
4. `Caption / Description` *(Paragraph, optional)*
5. `Hashtags / Tags` *(Short answer or Paragraph, optional)*
6. `Caption Handling Mode` *(Multiple choice: `Keep my wording` / `Clean up & generate missing`)*
7. `Video Type` *(Multiple choice, optional: `Auto-detect` / `YouTube Short` / `Normal Video`)*
8. `Video File` *(File upload, required, video only, max 1 file)*
9. `Thumbnail Image` *(File upload, optional, image only, max 1 file)*
10. `Submitted By` *(Short answer, required)*

Then:
1. Open Form → `⋮` → **Script editor**.
2. Paste [yt-n8n-automation/google_form_apps_script/Code.gs](yt-n8n-automation/google_form_apps_script/Code.gs) and Save.
3. Under **Project Settings → Script Properties**, add `N8N_WEBHOOK_URL` and `N8N_AGENT_TOKEN`.
4. Run `installTrigger()` once and approve permissions.
5. Run `testWebhook()` once — confirm Telegram receives a plain-English check message.

---

## Documentation & Validation

- **[IMPORT_CHECKLIST.md](yt-n8n-automation/IMPORT_CHECKLIST.md)** — Detailed setup checklist & 3 smoke tests (Normal video, Short + thumbnail, Short vs. Normal conflict).
- **[NODE_GUIDE_ELI5.md](yt-n8n-automation/NODE_GUIDE_ELI5.md)** — Every single one of the 114 nodes explained in plain everyday language.
- **Local Validator:**
  ```bash
  python yt-n8n-automation/validate_workflows.py
  ```
  Checks JSON validity, unique IDs/names, connection integrity (including `ai_*` wires), bounding-box overlaps, single `Telegram Trigger`, credential placeholders, `callback_data <= 64` bytes, AI Agent flags, and Shorts classification logic.

---

## Contributing
Issues and pull requests are welcome! If you modify node schemas or layout, run `validate_workflows.py` and keep all credential fields empty/placeholder before opening a PR.
