# n8n-YoutubeVideoUploaderAgent

Upload YouTube videos **and** YouTube Shorts automatically by just filling out one simple **Google Form** — with a **Telegram bot** that keeps your team updated, lets you resolve schedule clashes with one tap, and writes messages in plain everyday English.

> **No coding degree needed!** If you know how to copy-paste, make a Google Form, and click buttons in a browser, you can set this whole system up in about **25–35 minutes**.

---

## What Does This Thing Actually Do?

Imagine you and your friends run a YouTube channel. Normally, someone has to:
- receive the video file on WhatsApp/Drive,
- figure out if it's a **Short** or a **normal video**,
- check if another video is already planned for that same date and time,
- type the title, description, tags, and schedule it on YouTube,
- wait and attach the thumbnail,
- move the finished video into a neat folder,
- message everyone when it actually goes live.

**This automation does ALL of that for you.**

```mermaid
flowchart LR
    A["1. Someone fills out\none Google Form"] --> B["2. n8n checks video size\n(Short vs Normal) + asks AI"]
    B -->|All good| C["3. Uploads to YouTube\n& attaches thumbnail"]
    B -->|Something missing| D["Telegram asks you\nto fix & resubmit"]
    B -->|Same date & time!| E["Telegram shows 2 buttons:\nKeep Existing / Use New"]
    E -->|Admin taps one| C
    C --> F["Moves files to 'Posted' folder\n& sends the live link!"]
```

### Cool Things Built In
- **Knows Shorts vs. Normal Videos automatically:** Vertical/square videos 3 minutes or shorter become Shorts (`youtube.com/shorts/...`). Widescreen videos become normal videos (`youtu.be/...`). It even warns you if someone picks "Short" for a widescreen video or puts `#shorts` on a normal video!
- **Smart AI helper (free tier friendly):** Cleans up messy titles/descriptions — *or* keeps your exact wording untouched if you choose `Keep my wording`.
- **No more double-booking:** If two videos want the exact same date & time, Telegram sends two buttons (**Keep Existing** / **Use New**). The winner keeps the slot, and the other automatically moves to the **next open day at the exact same time**.
- **Quota-safe:** If YouTube hits its daily upload limit or throws an error, it **stops safely** instead of retrying over and over, sends one friendly Telegram message, and pauses checking for **6 hours** so it doesn't spam your chat.
- **Plain-English Telegram alerts:** No scary error codes or JSON walls — every alert clearly says **What went wrong** and **What to do next**.

---

## Words You'll See (Explained in 5 Seconds)

| Word | Plain-English Meaning |
| --- | --- |
| **n8n** | A website/app where you snap little action boxes (**nodes**) together like LEGO bricks to automate tasks. |
| **Workflow** | One full board of connected LEGO bricks (this whole project fits inside **1 single workflow file**!). |
| **Node** | One single box that does one job (for example: *Download file*, *Ask AI*, or *Send Telegram message*). |
| **Data Table** | A tiny built-in spreadsheet inside n8n that remembers scheduled videos, conflicts, and button taps. |
| **Credential** | A locked password box inside n8n that stores your API keys and Google sign-ins safely. |
| **Webhook** | A private URL that Google Form sends a message to the exact second someone hits **Submit**. |
| **IST** | Indian Standard Time (`Asia/Kolkata`, `+05:30`). You can change this later if you live somewhere else. |

---

## Before You Start — Grab These 5 Free Accounts

1. **n8n** — Sign up on [n8n Cloud](https://n8n.io/) (easiest!) or host it on Railway/PikaPods. *(It needs to stay turned on 24/7, not just on your laptop.)*
2. **Google Account** — The account that owns your **Google Form**, **Google Drive**, and **YouTube Channel**.
3. **Groq Account (free)** — Sign up at [console.groq.com](https://console.groq.com/) to get a free AI key. *(You can also swap to Google Gemini later — instructions are at the bottom!)*
4. **Telegram Account** — On your phone or desktop, search for **`@BotFather`** to make your own bot in 1 minute.
5. **10 minutes of patience** — Take it one step at a time and check off each box as you go!

---

## Step-by-Step Setup (From Zero to Working!)

### Step 1: Download This Project
Click the green **`<> Code`** button at the top of this GitHub page → **Download ZIP** → unzip it on your computer.

The only files you will actually touch are:
- `yt-n8n-automation/youtube_auto_publisher_all_in_one.json` *(the LEGO board you import into n8n)*
- `yt-n8n-automation/google_form_apps_script/Code.gs` *(the tiny script you paste into Google Forms)*

---

### Step 2: Import the Workflow into n8n
1. Log into **n8n**.
2. Click **Create Workflow** (blank canvas).
3. Click the **`...` menu** (top-right corner) → **Import from File**.
4. Pick **`yt-n8n-automation/youtube_auto_publisher_all_in_one.json`**.
5. You'll see **6 neat horizontal rows (Lanes 0 to 5)** with colorful signs above each row!
6. Click **Save** (top-right). Leave it **Inactive** for now.

---

### Step 3: Create the 3 Built-In Data Tables (One Click!)
Look at the very top row called **Lane 0 — One-Click Data Table Setup**:
1. Click on the **`Run Setup Once`** box on the far left.
2. Click **Execute step** (or **Test workflow**).
3. That creates 3 built-in tables automatically:
   - `scheduled_videos` *(stores every video, date, time, Short/Video type, status & YouTube link)*
   - `pending_conflicts` *(stores schedule clashes waiting for someone to tap a button)*
   - `tg_seen_updates` *(stops accidental double button taps)*
4. Open **Data Tables** in the n8n left menu to double-check all 3 tables are there!

*(If your version of n8n shows a different screen for creating tables, see the manual column list in [IMPORT_CHECKLIST.md](yt-n8n-automation/IMPORT_CHECKLIST.md).)*

---

### Step 4: Set Up Your Telegram Bot & Find Your 2 Numbers
1. Open Telegram and search for **`@BotFather`** (blue checkmark).
2. Send `/newbot`, give it a friendly name (like `My YouTube Helper`), and a username ending in `bot` (like `my_yt_helper_bot`).
3. BotFather replies with a **Bot Token** (looks like `123456789:ABCdef...`). **Copy it safely — don't share it publicly.**
4. Create a **Telegram Group** for your team (or just use your own DM with the bot) and **add your new bot** to it. Send one message like `hello` inside the group.
5. **Find your personal Telegram User ID** (so only you/admins can tap conflict buttons):
   - Search **`@userinfobot`** in Telegram → tap **Start** → copy your numeric `Id` (for example `123456789`).
6. **Find your Group Chat ID:**
   - If you're using a group, add **`@raw_data_bot`** temporarily (or open `https://api.telegram.org/bot<YOUR_BOT_TOKEN>/getUpdates` in your browser after sending `hello` in the group) and copy the `chat.id` number (groups usually start with `-100...`).
   - If you're just messaging the bot directly (solo mode), your `GROUP_CHAT_ID` is the exact same number as your personal User ID!

---

### Step 5: Create Your Google Drive "Posted" Folder & Copy Its ID
1. Open [Google Drive](https://drive.google.com/).
2. Click **+ New → New folder** and name it **`Posted`**.
3. Open that `Posted` folder and look at the browser address bar:
   ```text
   https://drive.google.com/drive/folders/THIS_PART_IS_THE_FOLDER_ID
   ```
4. Copy **just the part after `/folders/`**.

---

### Step 6: Connect the 5 Credentials Inside n8n
In n8n's left sidebar, click **Credentials → Create Credential** and add these **5**:

#### 1️⃣ Header Auth (the secret password between Google Form and n8n)
- Search for **Header Auth**.
- **Name:** `X-Agent-Token`
- **Value:** Make up a long random password (e.g., mash your keyboard for 30 letters & numbers, or use a password generator). **Save it somewhere temporary for Step 9!**

#### 2️⃣ Groq API (the free AI brain)
- Go to [console.groq.com](https://console.groq.com/) → **API Keys → Create API Key** → copy it.
- In n8n, search **Groq API**, paste the key, and click **Save**.

#### 3️⃣ Google Drive OAuth2 API
- Open [Google Cloud Console](https://console.cloud.google.com/) → create a new project (e.g., `My YT Automation`).
- Go to **APIs & Services → Library** → search and **Enable**:
  1. **Google Drive API**
  2. **YouTube Data API v3**
- Go to **APIs & Services → OAuth consent screen**: choose **External**, fill in app name & your email, and under **Test users** add your own Gmail address.
- Go to **APIs & Services → Credentials → Create Credentials → OAuth client ID → Web application**.
- In n8n, create a **Google Drive OAuth2 API** credential first and copy the **OAuth Redirect URL** it shows you.
- Paste that URL under **Authorized redirect URIs** in Google Cloud Console → click **Create**.
- Copy your **Client ID** and **Client Secret** into n8n → click **Sign in with Google** → approve!

#### 4️⃣ YouTube OAuth2 API
- In n8n, create a **YouTube OAuth2 API** credential.
- Paste the **exact same Client ID and Client Secret** (make sure its Redirect URL is also listed in Google Cloud Console if different — usually it's identical!).
- Click **Sign in with Google** → pick your YouTube channel → approve!

#### 5️⃣ Telegram Bot API
- In n8n, search **Telegram API**.
- Paste the **Bot Token** from `@BotFather` in Step 4 → click **Save**.

> **Important tip:** Make sure you open the workflow and confirm every node shows your newly created credential (no red warning triangles!).

---

### Step 7: Paste Your 3 IDs into the 4 `Config` Boxes
Remember the 3 non-secret numbers you copied?
- `GROUP_CHAT_ID` (Step 4)
- `ADMIN_USER_IDS` (Step 4 — comma-separated if multiple admins, e.g. `123456789,987654321`)
- `POSTED_FOLDER_ID` (Step 5)

Open these 4 blue **Config** boxes inside the workflow and replace the `REPLACE_WITH_...` text:

| Box Name | Where It Is | Fields to Fill In |
| --- | --- | --- |
| **`WF1 Config`** | Lane 1 | `GROUP_CHAT_ID`, `ADMIN_USER_IDS`, `POSTED_FOLDER_ID` |
| **`WF3 Config`** | Lane 3 | `GROUP_CHAT_ID`, `ADMIN_USER_IDS`, `POSTED_FOLDER_ID` |
| **`WF4a Config`** | Lane 4 | `GROUP_CHAT_ID` *(leave `120` min reminder & `6` hr cooldown as-is!)* |
| **`WF4b Config`** | Lane 5 | `GROUP_CHAT_ID` |

*(You don't need to fill anything inside Lane 2 — it automatically receives those IDs from Lanes 1 and 3!)*

---

### Step 8: Pick Your Data Tables & Turn It On!
1. Click through every teal **Data Table** box in **Lanes 1, 2, 3, and 4** and pick the matching table from the dropdown (`scheduled_videos`, `pending_conflicts`, or `tg_seen_updates`).
   - **Super important n8n quirk:** Sometimes picking a table from the dropdown clears out the column boxes on *Upsert / Update / Insert* nodes! Quickly glance at each write node to confirm its columns are still filled in (`submission_id`, `target_date`, etc.) before saving.
2. *(Optional Error Alarm)* Open **`...` → Settings → Error Workflow** and select this workflow. *(If your n8n version doesn't let a workflow pick itself, just copy the 4 boxes in Lane 5 into a tiny separate workflow named `Error Alarm` and pick that one!)*
3. Click **Save**, then flip the **Active / Published** toggle **ON**!
4. Click **`Google Form Webhook`** (far left of Lane 1) → copy the **Production URL** (looks like `https://your-n8n-site/webhook/yt-submit`).

---

### Step 9: Build Your Google Form (10 Questions)
Go to [forms.google.com](https://forms.google.com/) → **Blank Form** and add these **exact 10 questions** (copy the titles word-for-word!):

| # | Question Title | Question Type | Required? | Options / Settings |
| --- | --- | --- | --- | --- |
| 1 | `Video Title` | Short answer | Optional | Leave blank if you want AI to write one |
| 2 | `Upload Date` | Date | **Required** | — |
| 3 | `Upload Time` | Time | **Required** | — |
| 4 | `Caption / Description` | Paragraph | Optional | — |
| 5 | `Hashtags / Tags` | Short answer | Optional | Comma-separated or `#hashtags` |
| 6 | `Caption Handling Mode` | Multiple choice | **Required** | `Keep my wording` and `Clean up & generate missing` |
| 7 | `Video Type` | Multiple choice | Optional | `Auto-detect`, `YouTube Short`, `Normal Video` |
| 8 | `Video File` | File upload | **Required** | Allow only **Video**, Max files: **1** |
| 9 | `Thumbnail Image` | File upload | Optional | Allow only **Image**, Max files: **1** |
| 10 | `Submitted By` | Short answer | **Required** | Creator's name |

Now connect the Form to n8n:
1. Inside your Google Form, click the **`⋮` (three dots)** top-right → **Script editor** (opens Apps Script).
2. Delete the placeholder text inside `Code.gs` and paste the **entire contents** of `yt-n8n-automation/google_form_apps_script/Code.gs`. Click the **Save** icon.
3. Click the **⚙️ Project Settings** gear on the left → scroll down to **Script Properties** → click **Add script property** twice:
   - Property: `N8N_WEBHOOK_URL` → Value: your **Production URL** from Step 8
   - Property: `N8N_AGENT_TOKEN` → Value: your **exact `X-Agent-Token` secret** from Step 6
   - Click **Save script properties**.
4. Go back to **Editor (`< >`)** → choose **`installTrigger`** from the top dropdown → click **Run** → click **Review permissions** → pick your Google account → click **Allow**.
5. Choose **`testWebhook`** from the top dropdown → click **Run**.
   - **Check Telegram!** You should immediately get a friendly message saying a check is needed (because the test message intentionally has no video attached). That proves Google Form → n8n → AI → Telegram all work! 🎉

---

## Test Your Setup (3 Quick Tests)

1. **Normal video test:** Submit a short **widescreen (`16:9`) `.mp4`** for tomorrow at `18:00`.
   - Telegram says *"Got your video!"* → then *"All set — scheduled on YouTube!"* with a **`https://youtu.be/...`** link.
   - File moves automatically to your **`Posted`** folder in Google Drive!
2. **YouTube Short test:** Submit a short **vertical (`9:16`, under 3 min) `.mp4`** with a custom thumbnail.
   - Telegram recognizes it as **`Short`**, waits 3 minutes before attaching the thumbnail, and sends a **`https://youtube.com/shorts/...`** link!
   - *(Even if YouTube delays Shorts thumbnails, the video upload still succeeds and Telegram politely lets you know.)*
3. **Conflict test:** Submit a second short video for the **exact same date and time**.
   - Telegram asks **"Two videos want the same time slot"** with **Keep Existing** / **Use New** buttons.
   - Tap one button as an admin → the spinner clears, buttons disappear, it shows who decided, and the unselected video automatically moves to the **next open day at the same time**!

---

## Common Gotchas & Quick Fixes

| What happened | How to fix it in 10 seconds |
| --- | --- |
| *"Data columns must not be empty"* error | Open that Data Table node in n8n, make sure its columns didn't wipe when you picked the table dropdown, and re-fill them (compare against [IMPORT_CHECKLIST.md](yt-n8n-automation/IMPORT_CHECKLIST.md)). |
| Conflict buttons don't do anything | Check **two** things: (1) Only **Lane 3** has a Telegram Trigger on this bot (Telegram allows only 1 per bot), and (2) your numeric User ID is inside `ADMIN_USER_IDS` in `WF3 Config`. |
| Telegram never sends alerts on `testWebhook()` | Confirm your workflow is switched **Active / Published**, and that `N8N_WEBHOOK_URL` uses the **Production URL** (`/webhook/yt-submit`, NOT `/webhook-test/`). |
| YouTube upload says daily limit reached | YouTube has a daily upload quota. The workflow safely stops retrying and alerts you once — try again tomorrow! |
| Want to use **Google Gemini** instead of Groq? | Delete the `Groq Chat Model` box under Lane 1's AI Agent → add **Google Gemini Chat Model** (`gemini-3.5-flash-lite` or `gemini-3.8-flash`) → plug it into the AI Agent's **Model** slot! |
| Want to change the timezone from IST? | Update the workflow's **Settings → Timezone** plus `DEFAULT_TIMEZONE` in the Config nodes and `TIMEZONE` at the top of `Code.gs`. |

---

## Want to Understand How Every Single Box Works?

- **[NODE_GUIDE_ELI5.md](yt-n8n-automation/NODE_GUIDE_ELI5.md)** — Every single one of the **114 nodes** explained like you're 5 (plus how to recreate each one!).
- **[IMPORT_CHECKLIST.md](yt-n8n-automation/IMPORT_CHECKLIST.md)** — Printable checklist & manual Data Table column reference.
- **Check your workflow JSON locally:**
  ```bash
  python yt-n8n-automation/validate_workflows.py
  ```

---

## Contributing
Found a bug or made a cool improvement? Open an issue or pull request! Just run `python yt-n8n-automation/validate_workflows.py` and keep credential fields blank before submitting.
