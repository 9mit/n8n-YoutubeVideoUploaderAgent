# 1-File Import Checklist — YouTube Auto-Publisher (All-in-One)

Everything is consolidated into **one single workflow file**:
`./yt-n8n-automation/youtube_auto_publisher_all_in_one.json`

> **n8n 3.0+ note:** Use **Canvas menu (`...`) → Import from File / Import JSON** (not removed *Import from URL*).

---

## 1. Import Into a Blank Workflow
1. Create a new blank workflow inside your target n8n project.
2. Import **`youtube_auto_publisher_all_in_one.json`**.
3. Save the workflow (leave **Inactive / Unpublished** until Steps 2–5 are done).

---

## 2. Create the 3 Built-In Data Tables (Lane 0 — Run Once)
Execute **`Run Setup Once`** in **Lane 0** (top lane) once to create all 3 tables in this project.

If your n8n UI uses a different schema for **Create Table**, create them manually under **Data Tables** with these exact columns:

### `scheduled_videos` (17 columns)
| Column | Type |
| --- | --- |
| `submission_id` | String |
| `target_date` | String |
| `target_time` | String |
| `publish_at_iso` | String |
| `title` | String |
| `description` | String |
| `tags_csv` | String |
| `video_file_id` | String |
| `thumb_file_id` | String |
| `uploader` | String |
| `status` | String |
| `youtube_video_id` | String |
| `created_at` | Date |
| `video_format` | String |
| `duration_sec` | String |
| `resolution` | String |
| `thumbnail_status` | String |

### `pending_conflicts` (8 columns)
`conflict_id` (String), `target_date` (String), `target_time` (String), `candidate_ids_json` (String), `status` (String), `telegram_message_id` (String), `resolved_by` (String), `created_at` (Date)

### `tg_seen_updates` (1 column)
`update_id` (String)

---

## 3. Sign Into 5 Credentials
1. **Header Auth** (`Form Webhook Header Auth (REPLACE)`) — Header Name: `X-Agent-Token`, Value: strong random secret.
2. **Groq API** (`Groq API (REPLACE)`) — default model `openai/gpt-oss-120b` (alternatives: `openai/gpt-oss-20b`, `qwen/qwen3.8-27b`).
3. **Google Drive OAuth2 API** (`Google Drive OAuth2 API (REPLACE)`) — owns Form uploads & `Posted` folder.
4. **YouTube OAuth2 API** (`YouTube OAuth2 API (REPLACE)`) — target YouTube channel owner (also used as Predefined Credential on HTTP nodes in Lanes 2 & 4).
5. **Telegram Bot API** (`Telegram Bot API (REPLACE)`) — BotFather token (only **Lane 3** has a Telegram Trigger).

### Optional Swap: Groq → Google Gemini Chat Model
1. Delete `Groq Chat Model` under Lane 1's AI Agent.
2. Add **Google Gemini Chat Model** (`@n8n/n8n-nodes-langchain.lmChatGoogleGemini`), select your Gemini credential, choose `gemini-3.5-flash-lite` or `gemini-3.8-flash`, and connect it to **AI Metadata & Conflict Agent → Model**.

---

## 4. Paste the 3 Non-Secret IDs Into Each Lane's `Config` Node
Because disconnected trigger lanes cannot read each other's `Config` node, paste your identical values into these 4 tiny nodes *(or replace with n8n Variables if your plan supports them)*:

| Node Name | Lane | Fields to Fill |
| --- | --- | --- |
| `WF1 Config` | Lane 1 | `GROUP_CHAT_ID`, `ADMIN_USER_IDS`, `POSTED_FOLDER_ID` |
| `WF3 Config` | Lane 3 | `GROUP_CHAT_ID`, `ADMIN_USER_IDS`, `POSTED_FOLDER_ID` |
| `WF4a Config` | Lane 4 | `GROUP_CHAT_ID` |
| `WF4b Config` | Lane 5 | `GROUP_CHAT_ID` |

*(Lane 2 receives `GROUP_CHAT_ID` and `POSTED_FOLDER_ID` automatically inside every item passed from Lane 1 or Lane 3!)*

---

## 5. Re-Link Data Table Dropdowns & Error Workflow Note
1. Open every Data Table node in **Lanes 1, 2, 3, and 4** and select the matching table (`scheduled_videos`, `pending_conflicts`, or `tg_seen_updates`) from the dropdown.
2. **Error Trigger Self-Reference Note (Lane 5):** Open Workflow Settings → **Error Workflow**. Some n8n versions allow picking this workflow as its own Error Workflow; others block self-selection. If your UI blocks it, simply copy-paste those 4 nodes from Lane 5 into a tiny separate workflow named `Error Alarm` and select it there.
3. Click **Publish / Active**, then copy Lane 1's **Production Webhook URL** (`https://<your-n8n-host>/webhook/yt-submit`).

---

## 6. Google Form (10 Fields) + Apps Script
Create one Google Form with these exact question titles:
1. `Video Title` *(Short answer, optional)*
2. `Upload Date` *(Date, required)*
3. `Upload Time` *(Time, required)*
4. `Caption / Description` *(Paragraph, optional)*
5. `Hashtags / Tags` *(Short answer / Paragraph, optional)*
6. `Caption Handling Mode` *(Multiple choice: `Keep my wording` / `Clean up & generate missing`)*
7. `Video Type` *(Multiple choice, optional: `Auto-detect` / `YouTube Short` / `Normal Video`)*
8. `Video File` *(File upload, required, video only, max 1 file)*
9. `Thumbnail Image` *(File upload, optional, image only, max 1 file)*
10. `Submitted By` *(Short answer, required)*

Then open Form → `⋮` → **Script editor**, paste `google_form_apps_script/Code.gs`, add **Script Properties** `N8N_WEBHOOK_URL` and `N8N_AGENT_TOKEN`, run `installTrigger()` once, and run `testWebhook()` once (expect a Telegram **Doubt / Needs Info** alert).

---

## 7. Three Smoke Tests
1. **Normal landscape video (`16:9`):** Submit a short landscape `.mp4` for tomorrow `18:00` IST. Verify Telegram shows `[VIDEO • M:SS]`, thumbnail waits ~`60s`, link uses **`https://youtu.be/<id>`**, and file moves to `POSTED_FOLDER_ID`.
2. **Vertical Short (`9:16`, `<= 180s`) + thumbnail:** Submit a vertical `.mp4` with a custom thumbnail. Verify Telegram shows `[SHORT • M:SS]`, thumbnail waits ~`180s` (if YouTube delays Shorts thumbnails, upload still succeeds with `thumbnail_status = failed_needs_review`), and link uses **`https://youtube.com/shorts/<id>`**.
3. **Short vs. Normal conflict:** Submit a second video for the **exact same** `Upload Date` and `Upload Time`. Verify Telegram shows **`[SHORT • ...]` vs `[VIDEO • ...]`** with **Keep Existing** / **Use New** buttons, non-admin tap is rejected, admin tap locks `waiting → resolved`, removes buttons, shows who decided, and shifts the runner-up to the next open day at the same time via Lane 2.
