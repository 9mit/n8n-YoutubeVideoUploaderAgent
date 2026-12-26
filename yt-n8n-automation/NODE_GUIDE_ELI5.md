# Your YouTube Robot Toy Factory — Explained Like You're 5! 🎬🤖

Imagine you have a magical **video-posting robot** that helps your friends put videos on YouTube without forgetting anything.

This guide explains **every single one of the 114 boxes (nodes)** in [templates/youtube_auto_publisher_plain_tg.json](file:///n:/MYPROJECTS/YTAUTOMATION/yt-n8n-automation/templates/youtube_auto_publisher_plain_tg.json):
- **What it does** (like telling a 5-year-old a story!)
- **How to create it** (which box to click in n8n + the simple thing to type in)

There are **6 shelves (lanes)** stacked from top to bottom:
- **Lane 0:** Build the toy boxes (run only once!)
- **Lane 1:** Open new video letters + ask the smart robot brain
- **Lane 2:** Put the video on YouTube + stick on the cover picture
- **Lane 3:** Fix fights when two videos want the same bedtime
- **Lane 4:** Watch for videos waking up + send friendly reminders
- **Lane 5:** Ring the oopsie bell if anything breaks

---

## 📌 Sticky Notes (Signs on the Wall — 9 notes)
Sticky notes don't *do* anything — they are just colorful signs taped on the wall so you remember what each shelf does!

| # | Name | What it says (ELI5) | How to create it |
| --- | --- | --- | --- |
| 1 | `MASTER SETUP GUIDE` | The big welcome poster at the top telling you the 4 steps to turn the factory on. | Add **Sticky Note** → paste a short checklist → drag above Lane 0. |
| 2 | `Lane 0 - Data Table Setup` | Sign saying: *"Press the button here ONE time to build your 3 notebooks."* | Add **Sticky Note** → place above Lane 0. |
| 3 | `Lane 1 - WF1 Intake & AI` | Sign saying: *"New video forms arrive here and the smart robot checks them."* | Add **Sticky Note** → place above Lane 1. |
| 4 | `AI Model Notes` | Reminder telling you which brain (Groq or Gemini) you can plug into the robot. | Add **Sticky Note** → place above the AI Agent area. |
| 5 | `Lane 2 - WF2 Shared Publisher` | Sign saying: *"Both new videos and fixed fights come here to go to YouTube!"* | Add **Sticky Note** → place above Lane 2. |
| 6 | `Lane 2 - Late-2026 API Rules` | Reminder of YouTube's rules (say "no paid ads", wait before stickers/thumbnails, don't retry when YouTube says stop). | Add **Sticky Note** → place above Lane 2. |
| 7 | `Lane 3 - WF3 Conflict Resolver` | Sign saying: *"Only ONE Telegram button listener lives here!"* | Add **Sticky Note** → place above Lane 3. |
| 8 | `Lane 4 - WF4a Live Tracker` | Sign saying: *"Every 30 minutes, peek to see which videos went live or need a decision."* | Add **Sticky Note** → place above Lane 4. |
| 9 | `Lane 5 - WF4b Error Alarm` | Sign saying: *"If anything breaks, ring the Telegram bell here."* | Add **Sticky Note** → place above Lane 5. |

---

## Lane 0: Build the Toy Boxes (Run Once! — 5 nodes)

1. **`Run Setup Once`** *(Manual Trigger)*
   - **ELI5:** A big red "START!" button you press with your finger just one time.
   - **How to create it:** Add **Manual Trigger** (no settings needed!).

2. **`Create scheduled_videos`** *(Data Table — Table → Create)*
   - **ELI5:** Builds the big calendar notebook where we write down every video, its title, when it goes live, whether it's a Short or a big Video, and its YouTube link.
   - **How to create it:** Add **Data Table** → Resource: `Table` → Operation: `Create` → Name: `scheduled_videos` → add the 17 columns (`submission_id`, `target_date`, `target_time`, `publish_at_iso`, `title`, `description`, `tags_csv`, `video_file_id`, `thumb_file_id`, `uploader`, `status`, `youtube_video_id`, `created_at` [Date], `video_format`, `duration_sec`, `resolution`, `thumbnail_status`).

3. **`Create pending_conflicts`** *(Data Table — Table → Create)*
   - **ELI5:** Builds a little "two toys want the same spot" notebook so we remember which fights are waiting for a grown-up to pick a winner.
   - **How to create it:** Add **Data Table** → `Table` → `Create` → Name: `pending_conflicts` → add 8 columns (`conflict_id`, `target_date`, `target_time`, `candidate_ids_json`, `status`, `telegram_message_id`, `resolved_by`, `created_at` [Date]).

4. **`Create tg_seen_updates`** *(Data Table — Table → Create)*
   - **ELI5:** Builds a tiny checklist of button taps we already saw so pressing a button twice doesn't count twice!
   - **How to create it:** Add **Data Table** → `Table` → `Create` → Name: `tg_seen_updates` → add 1 column (`update_id`).

5. **`Setup Complete Summary`** *(Edit Fields / Set)*
   - **ELI5:** Holds up a happy sign saying: *"Yay! All 3 notebooks are built!"*
   - **How to create it:** Add **Edit Fields (Set)** → add `status = DONE`, `tables_created`, and a friendly `note`.

---

## Lane 1: Mailroom, Video Checker & Smart Robot Brain (31 nodes)

6. **`Google Form Webhook`** *(Webhook)*
   - **ELI5:** The magic mailbox! Whenever a friend submits the Google Form, a letter flies straight into here.
   - **How to create it:** Add **Webhook** → HTTP Method: `POST` → Path: `yt-submit` → Authentication: `Header Auth` (secret header `X-Agent-Token`).

7. **`WF1 Config`** *(Edit Fields / Set)*
   - **ELI5:** A little sticky note holding your secret-ish room numbers: which Telegram chat to text, which grown-up is the boss, and which Google Drive folder holds finished videos.
   - **How to create it:** Add **Edit Fields (Set)** → turn ON **Include Other Input Fields** → add `GROUP_CHAT_ID`, `ADMIN_USER_IDS`, `POSTED_FOLDER_ID`, `DEFAULT_TIMEZONE` (`Asia/Kolkata`), `DEFAULT_CATEGORY_ID` (`22`).

8. **`Extract Form Payload`** *(Code)*
   - **ELI5:** Opens the envelope neatly, takes out the title, date, time, caption, video sticker (Drive ID), and checks what time it is in India right now.
   - **How to create it:** Add **Code** → JavaScript that reads `$input.first().json.body` (fields + files), formats `YYYY-MM-DD` and `HH:MM`, checks `#shorts`, and passes Config fields forward.

9. **`Check Duplicate Submission`** *(Data Table — Row → Get)*
   - **ELI5:** Opens the big notebook and asks: *"Hey, did we already get this exact letter before?"*
   - **How to create it:** Add **Data Table** → `Row` → `Get` → Table: `scheduled_videos` → Filter: `submission_id` equals `{{ $json.submission_id }}` → Settings: turn ON **Always Output Data**.

10. **`Is Duplicate Submission?`** *(If)*
    - **ELI5:** A little traffic cop! If we saw this letter before, send it to the trash nap lane. If it's brand new, let it keep going!
    - **How to create it:** Add **If** → check if `{{ $json.submission_id || '' }}` **is not empty**.

11. **`Ignore Duplicate`** *(NoOp — Do Nothing)*
    - **ELI5:** A cozy chair where copycat letters sit down and do nothing.
    - **How to create it:** Add **No Operation** → wire from `Is Duplicate Submission?` → **True**.

12. **`Telegram: Received`** *(Telegram — Send Message)*
    - **ELI5:** Texts your phone: *"Got your video! We're checking everything now!"*
    - **How to create it:** Add **Telegram** → `Send Message` → Chat ID: `{{ $('WF1 Config').first().json.GROUP_CHAT_ID }}` → write the friendly received text.

13. **`Get Drive Video Metadata`** *(HTTP Request)*
    - **ELI5:** Peeks at the video in Google Drive (without downloading the whole heavy movie!) to ask: *"How tall, how wide, and how long are you?"*
    - **How to create it:** Add **HTTP Request** → `GET https://www.googleapis.com/drive/v3/files/{{ encodeURIComponent(...) }}?fields=id,name,mimeType,size,videoMediaMetadata` → Auth: **Predefined Credential Type** (`Google Drive OAuth2 API`) → On Error: **Continue**.

14. **`Has Thumbnail for Check?`** *(If)*
    - **ELI5:** Asks: *"Did our friend also send a cover picture?"*
    - **How to create it:** Add **If** → check if `{{ $('Extract Form Payload').first().json.thumb_file_id }}` **is not empty**.

15. **`Get Drive Thumb Metadata`** *(HTTP Request)*
    - **ELI5:** Peeks at the cover picture in Google Drive to see if it's tall or wide!
    - **How to create it:** Add **HTTP Request** → `GET https://www.googleapis.com/drive/v3/files/{{ encodeURIComponent(...) }}?fields=id,name,mimeType,imageMediaMetadata` → Predefined Auth: `Google Drive OAuth2 API` → On Error: **Continue**.

16. **`Classify Short vs Normal`** *(Code)*
    - **ELI5:** Measures the video like a ruler! If it's tall (or square) AND 3 minutes or shorter, it puts a **"Short"** sticker on it. If it's wide, it puts a **"Video"** sticker on it. If someone put `#shorts` on a wide video, it raises a gentle flag!
    - **How to create it:** Add **Code** → check `width <= height && durationSec <= 180` (`short`), `> 180` (`borderline_short`), `width > height` (`normal`), near-3-min warning (`178–185s`), `#shorts` check, and thumbnail shape note.

17. **`Get Existing Rows for Date`** *(Data Table — Row → Get)*
    - **ELI5:** Opens the big notebook to the exact day our friend picked and looks at every video already planned for that day.
    - **How to create it:** Add **Data Table** → `Row` → `Get` → Table: `scheduled_videos` → Filter: `target_date` equals `{{ $('Classify Short vs Normal').first().json.target_date }}` → **Return All: ON** → **Always Output Data: ON**.

18. **`Filter Active Slot Rows`** *(Code)*
    - **ELI5:** Crosses out cancelled or broken videos and keeps only the real ones, then checks if ANY video already wants the exact same clock time!
    - **How to create it:** Add **Code** → keep rows with status in `queued`, `conflict`, `scheduled`, `published` and count exact `target_date + target_time` matches.

19. **`Aggregate Context for AI`** *(Aggregate)*
    - **ELI5:** Puts all the papers into **one single backpack** because the smart robot only likes carrying one bag at a time!
    - **How to create it:** Add **Aggregate** → `All Item Data (Into a Single List)` → Output Field Name: `context_items`.

20. **`AI Metadata & Conflict Agent`** *(AI Agent)*
    - **ELI5:** The smart robot boss! It reads the backpack, thinks carefully, checks the rules, cleans up titles/captions if asked, and picks ONE stamp: **READY**, **DOUBT**, or **CONFLICT**.
    - **How to create it:** Add **AI Agent** → Define prompt below → turn ON **Require Specific Output Format** → Options: paste System Message + set **Max Iterations** to `4`.

21. **`Groq Chat Model`** *(Groq Chat Model — AI Sub-node)*
    - **ELI5:** The super-fast thinking brain plugged into the robot's head!
    - **How to create it:** Add **Groq Chat Model** → connect to AI Agent's **Model** slot → select your Groq API key and model (e.g. `openai/gpt-oss-120b` or `openai/gpt-oss-safeguard-20b`).

22. **`Think Tool`** *(Think Tool — AI Sub-node)*
    - **ELI5:** The robot's scratchpad notebook where it doodles its thoughts before answering so it doesn't make silly mistakes.
    - **How to create it:** Add **Think Tool** → connect to AI Agent's **Tool** slot.

23. **`Structured Output Parser`** *(Structured Output Parser — AI Sub-node)*
    - **ELI5:** A cookie cutter! It makes sure the robot always hands back neat, shaped answers (`action`, `title`, `description`, `doubt_reason`, etc.) instead of messy stories.
    - **How to create it:** Add **Structured Output Parser** → `Define using JSON Schema` → paste the required JSON Schema → connect to AI Agent's **Output Parser** slot.

24. **`Normalize AI Output`** *(Code)*
    - **ELI5:** A double-checker safety guard! It trims titles to YouTube's max length, removes weird `< >` symbols, enforces DOUBT if a video is missing or mismatched, builds a tiny fight code (`conflict_id`), and attaches your Config info for Lane 2.
    - **How to create it:** Add **Code** → sanitize YouTube limits, enforce deterministic `DOUBT`/`CONFLICT` rules, and output one clean item.

25. **`Route by Decision`** *(Switch)*
    - **ELI5:** A 3-way train track! Sends **READY** trains to Lane 2 (YouTube!), **DOUBT** trains to the "please check" text, and **CONFLICT** trains to the button-vote lane.
    - **How to create it:** Add **Switch** → 3 rules on `{{ $json.action }}`: equals `READY`, equals `DOUBT`, equals `CONFLICT`.

26. **`Insert Queued Row`** *(Data Table — Row → Upsert)*
    - **ELI5:** Writes the READY video down in the big notebook with a sticky note saying *"In line to upload!"*
    - **How to create it:** Add **Data Table** → `Row` → `Upsert` → Table: `scheduled_videos` → Match `submission_id` → map all 17 columns (`status = queued`).

27. **`Pass Ready Item to Publisher`** *(Edit Fields / Set)*
    - **ELI5:** Packs the clean video lunchbox and hands it right down to **Lane 2 (`Publisher Entry`)**!
    - **How to create it:** Add **Edit Fields (Set)** → copy all video fields + `GROUP_CHAT_ID`, `POSTED_FOLDER_ID`, `DEFAULT_TIMEZONE`, `DEFAULT_CATEGORY_ID` → wire straight into `Publisher Entry`.

28. **`Insert Doubt Row`** *(Data Table — Row → Upsert)*
    - **ELI5:** Writes the confusing video down in the notebook with a sticky note saying *"Waiting for friend to fix!"*
    - **How to create it:** Add **Data Table** → `Row` → `Upsert` → Table: `scheduled_videos` → Match `submission_id` → map all 17 columns (`status = doubt`).

29. **`Telegram: Doubt Alert`** *(Telegram — Send Message)*
    - **ELI5:** Sends a friendly text: *"Quick check needed! Here's what went wrong and what to fix."*
    - **How to create it:** Add **Telegram** → `Send Message` → show `format_badge`, `uploader`, `doubt_reason`, and "please resubmit".

30. **`Insert New Candidate Row`** *(Data Table — Row → Upsert)*
    - **ELI5:** Writes the new fighting video down in the big notebook with a sticky note saying *"Wants the same spot!"*
    - **How to create it:** Add **Data Table** → `Row` → `Upsert` → Table: `scheduled_videos` → Match `submission_id` → map all 17 columns (`status = conflict`).

31. **`Check Waiting Conflict Exists`** *(Data Table — Row → Get)*
    - **ELI5:** Checks the fight notebook: *"Did we already ask the group about this exact time spot?"*
    - **How to create it:** Add **Data Table** → `Row` → `Get` → Table: `pending_conflicts` → match `target_date`, `target_time`, AND `status = waiting` → **Always Output Data: ON**.

32. **`If Row Does Not Exist`** *(If)*
    - **ELI5:** Says: *"If nobody asked yet, send the buttons! If we already asked, stay quiet."*
    - **How to create it:** Add **If** → check if `{{ $json.conflict_id || '' }}` **is empty**.

33. **`Create Pending Conflict`** *(Data Table — Row → Insert)*
    - **ELI5:** Writes down a fresh fight card in the fight notebook and stamps it **`waiting`**.
    - **How to create it:** Add **Data Table** → `Row` → `Insert` → Table: `pending_conflicts` → map `conflict_id`, `target_date`, `target_time`, `candidate_ids_json`, `status = waiting`, `created_at`.

34. **`Telegram Conflict Buttons`** *(Telegram — Send Message)*
    - **ELI5:** Sends a message with **2 clickable toy buttons** (`Keep Existing` and `Use New`) so the admin can tap who goes first!
    - **How to create it:** Add **Telegram** → `Send Message` → Reply Markup: `Inline Keyboard` → 2 buttons with `callback_data`: `pick:old:<conflict_id>` and `pick:new:<conflict_id>`.

35. **`Save Conflict Message ID`** *(Data Table — Row → Update)*
    - **ELI5:** Writes down the secret message number of the button message so we can erase the buttons later after someone taps.
    - **How to create it:** Add **Data Table** → `Row` → `Update` → Table: `pending_conflicts` → match `conflict_id` → set `telegram_message_id`.

36. **`Skip Duplicate Conflict Alert`** *(NoOp)*
    - **ELI5:** A quiet chair where extra duplicate fight alerts take a nap so Telegram doesn't get spammed!
    - **How to create it:** Add **No Operation** → wire from `If Row Does Not Exist` → **False**.

---

## Lane 2: Shared YouTube Publisher Factory (31 nodes)

37. **`Publisher Entry`** *(NoOp)*
    - **ELI5:** The front door of the movie-upload factory! Both **Lane 1** (easy videos) and **Lane 3** (conflict winners) walk through this same door.
    - **How to create it:** Add **No Operation** → wire both Lane 1 `Pass Ready Item to Publisher` and Lane 3 `Needs YouTube Upload?` (True) here.

38. **`Process One Video at a Time`** *(Loop Over Items / SplitInBatches)*
    - **ELI5:** A polite doorway that only lets **one video** walk through at a time so videos never bump into each other or swap cover pictures!
    - **How to create it:** Add **Loop Over Items** → Batch Size: `1` → Loop output goes to `Prepare Upload Payload`, Done output goes to `Publisher Batch Done`.

39. **`Publisher Batch Done`** *(NoOp)*
    - **ELI5:** The happy finish mat when every video in line is done!
    - **How to create it:** Add **No Operation** → wire from `Process One Video at a Time` → **Done**.

40. **`Prepare Upload Payload`** *(Code)*
    - **ELI5:** Wraps the video's gift tag (title, description, tags, schedule time, and `"no paid ads"` checkbox) neatly for YouTube.
    - **How to create it:** Add **Code** → build `yt_metadata` with `privacyStatus` (`private` + `publishAt` or `public`), `selfDeclaredMadeForKids: false`, and `paidProductPlacementDetails: { hasPaidProductPlacement: false }`.

41. **`Download Video from Drive`** *(Google Drive — Download)*
    - **ELI5:** Grabs the actual heavy video box off the Google Drive shelf!
    - **How to create it:** Add **Google Drive** → `File` → `Download` → File ID: `{{ $json.video_file_id }}` → On Error: **Continue (using error output)**.

42. **`Init YouTube Resumable Upload`** *(HTTP Request)*
    - **ELI5:** Knocks on YouTube's door and says: *"Hi YouTube! I have a video for you! Here's its title and schedule — where should I drop the file?"*
    - **How to create it:** Add **HTTP Request** → `POST https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status,paidProductPlacementDetails` → JSON body: `yt_metadata` → Response: **Include Full Response** → Predefined Auth: `YouTube OAuth2 API` → On Error: **Error output**.

43. **`Restore Video Binary`** *(Code)*
    - **ELI5:** Picks the heavy video box back up after knocking on YouTube's door and pastes YouTube's drop-off address onto it.
    - **How to create it:** Add **Code** → copy `Location` header into `upload_url` and re-attach `binary` from `Download Video from Drive`.

44. **`Upload Video Binary to YouTube`** *(HTTP Request)*
    - **ELI5:** Slides the actual video file right through YouTube's drop-off window!
    - **How to create it:** Add **HTTP Request** → `PUT {{ $json.upload_url }}` → Body Content Type: **n8n Binary File** (`data`) → Predefined Auth: `YouTube OAuth2 API` → On Error: **Error output**.

45. **`Extract YouTube Video ID`** *(Edit Fields / Set)*
    - **ELI5:** Writes down the brand-new YouTube ID sticker YouTube just handed back (plus keeps all the video info together).
    - **How to create it:** Add **Edit Fields (Set)** → grab `youtube_video_id = {{ $json.id }}` and copy metadata from `$('Prepare Upload Payload').last().json`.

46. **`Has Custom Thumbnail?`** *(If)*
    - **ELI5:** Asks: *"Should we stick a pretty cover picture on this video?"*
    - **How to create it:** Add **If** → check if `{{ $json.thumb_file_id }}` **is not empty**.

47. **`Thumb Status: Skipped`** *(Edit Fields / Set)*
    - **ELI5:** Writes *"No cover picture uploaded"* on a little tag and skips straight to saving the notebook!
    - **How to create it:** Add **Edit Fields (Set)** → `thumbnail_status = skipped_none`.

48. **`Is Normal Video Format?`** *(If)*
    - **ELI5:** Asks: *"Is this a regular wide video or a Short?"* (Because YouTube takes longer to chew on Shorts!)
    - **How to create it:** Add **If** → check if `{{ $json.video_format }}` equals `normal`.

49. **`Wait 60s (Normal)`** *(Wait)*
    - **ELI5:** Counts to 60 slowly while YouTube finishes unpacking a regular video.
    - **How to create it:** Add **Wait** → `60` seconds.

50. **`Wait 180s (Short/Unknown)`** *(Wait)*
    - **ELI5:** Plays for 3 minutes while YouTube finishes unpacking a Short so the cover picture won't bounce off!
    - **How to create it:** Add **Wait** → `180` seconds.

51. **`Download Thumbnail from Drive`** *(Google Drive — Download)*
    - **ELI5:** Grabs the cover picture sticker off the Google Drive shelf.
    - **How to create it:** Add **Google Drive** → `File` → `Download` → File ID: `{{ $('Extract YouTube Video ID').last().json.thumb_file_id }}` → Binary Property: `thumb` → On Error: **Error output**.

52. **`Upload Thumbnail (Attempt 1)`** *(HTTP Request)*
    - **ELI5:** Tries to stick the cover picture onto the YouTube video!
    - **How to create it:** Add **HTTP Request** → `POST https://youtube.googleapis.com/upload/youtube/v3/thumbnails/set?videoId=...&uploadType=media` → Binary (`thumb`) → Predefined Auth: `YouTube OAuth2 API` → On Error: **Error output**.

53. **`Thumb Status: Attached`** *(Edit Fields / Set)*
    - **ELI5:** Sticks a gold star saying *"Cover picture is ON!"*
    - **How to create it:** Add **Edit Fields (Set)** → `thumbnail_status = attached`.

54. **`Restore Thumbnail Binary`** *(Code)*
    - **ELI5:** If the first sticker didn't stick, grabs a fresh copy of the picture to try one more time.
    - **How to create it:** Add **Code** → re-attach `binary` from `Download Thumbnail from Drive`.

55. **`Check Thumb Quota Error`** *(Code)*
    - **ELI5:** Checks: *"Did YouTube say 'you're out of tries today!' or was it just a tiny sneeze?"*
    - **How to create it:** Add **Code** → check error message for `429`, `RESOURCE_EXHAUSTED`, `rateLimitExceeded`, `quotaExceeded`.

56. **`Thumb Retry Allowed?`** *(If)*
    - **ELI5:** Only lets us try a second time if it wasn't a daily-limit error!
    - **How to create it:** Add **If** → check `{{ $json.is_quota_error }}` equals `false`.

57. **`Wait 60s Before Thumb Retry`** *(Wait)*
    - **ELI5:** Takes one more 60-second breather before trying the cover picture again.
    - **How to create it:** Add **Wait** → `60` seconds.

58. **`Upload Thumbnail (Retry 1)`** *(HTTP Request)*
    - **ELI5:** Gives sticking the cover picture one last polite try!
    - **How to create it:** Same as `Upload Thumbnail (Attempt 1)` → True goes to `Thumb Status: Attached`, Error goes to `Thumb Status: Failed Review`.

59. **`Thumb Status: Failed Review`** *(Edit Fields / Set)*
    - **ELI5:** Says *"It's okay, the video is still safe on YouTube! Let's just remind someone to add the picture later."*
    - **How to create it:** Add **Edit Fields (Set)** → `thumbnail_status = failed_needs_review`.

60. **`Upsert Scheduled Video Row`** *(Data Table — Row → Upsert)*
    - **ELI5:** Writes the happy final answer (YouTube link, `scheduled` or `published`, and thumbnail star) in the big notebook!
    - **How to create it:** Add **Data Table** → `Row` → `Upsert` → Table: `scheduled_videos` → Match `submission_id` → map all 17 columns.

61. **`Move Video to Posted Folder`** *(Google Drive — Move)*
    - **ELI5:** Puts the video toy neatly away in the **"Posted"** toy bin so Google Drive stays tidy!
    - **How to create it:** Add **Google Drive** → `File` → `Move` → File ID: `video_file_id` → Folder: `POSTED_FOLDER_ID` → On Error: **Continue**.

62. **`Has Thumbnail to Move?`** *(If)*
    - **ELI5:** Asks: *"Is there also a cover picture sitting out that we should tidy up?"*
    - **How to create it:** Add **If** → check if `thumb_file_id` **is not empty**.

63. **`Move Thumbnail to Posted Folder`** *(Google Drive — Move)*
    - **ELI5:** Puts the cover picture neatly into the **"Posted"** toy bin too!
    - **How to create it:** Add **Google Drive** → `File` → `Move` → File ID: `thumb_file_id` → Folder: `POSTED_FOLDER_ID` → On Error: **Continue**.

64. **`Telegram: Scheduled`** *(Telegram — Send Message)*
    - **ELI5:** Celebrates! Texts your phone: *"All set! Watch your video here!"* (and loops back to `Process One Video at a Time` for the next video!).
    - **How to create it:** Add **Telegram** → `Send Message` → show title, Short/Video type, time, friendly thumbnail status, and YouTube link.

65. **`Classify Upload Error`** *(Code)*
    - **ELI5:** Translates scary robot error gibberish into simple English (*"YouTube's daily limit is full"* or *"Could not open Drive file"*).
    - **How to create it:** Add **Code** → map HTTP 429/quota, 401/auth, 403/404/Drive, and fallback into plain `error_reason` + `next_step`.

66. **`Record Error Status`** *(Data Table — Row → Upsert)*
    - **ELI5:** Writes a sad face (`error`) next to this video in the notebook so we know it didn't go up.
    - **How to create it:** Add **Data Table** → `Row` → `Upsert` → Table: `scheduled_videos` → Match `submission_id` → map all 17 columns (`status = error`).

67. **`Telegram Upload Error Alert`** *(Telegram — Send Message)*
    - **ELI5:** Sends a gentle text saying what went wrong and what to do next (then loops back for any other videos waiting).
    - **How to create it:** Add **Telegram** → `Send Message` → display `error_reason` and `next_step`.

---

## Lane 3: Button-Tap Referee (Fixes Time Conflicts — 20 nodes)

68. **`Telegram Callback Trigger`** *(Telegram Trigger)*
    - **ELI5:** The robot's ear! Whenever someone taps **Keep Existing** or **Use New** on Telegram, this ear hears it right away.
    - **How to create it:** Add **Telegram Trigger** → Trigger On: `callback_query` (remember: only **one** per bot!).

69. **`WF3 Config`** *(Edit Fields / Set)*
    - **ELI5:** Holds the chat ID, the boss's user ID (`ADMIN_USER_IDS`), and the `Posted` folder ID for Lane 3.
    - **How to create it:** Add **Edit Fields (Set)** → turn ON **Include Other Input Fields** → same values as `WF1 Config`.

70. **`Parse Callback & Admin Check`** *(Code)*
    - **ELI5:** Reads which button was tapped (`old` or `new`), checks who tapped it, and asks: *"Are you on the boss list?"*
    - **How to create it:** Add **Code** → read `$('Telegram Callback Trigger').first().json.callback_query`, parse `pick:(old|new):<id>`, and set `is_admin`.

71. **`Check Seen Update ID`** *(Data Table — Row → Get)*
    - **ELI5:** Looks at our tiny tap checklist: *"Did we already handle this exact tap?"*
    - **How to create it:** Add **Data Table** → `Row` → `Get` → Table: `tg_seen_updates` → Match `update_id` → **Always Output Data: ON**.

72. **`Is New Update?`** *(If)*
    - **ELI5:** If this tap is brand new, keep going! If Telegram accidentally sent it twice, ignore the echo!
    - **How to create it:** Add **If** → check if `{{ $json.update_id || '' }}` **is empty**.

73. **`Ignore Duplicate Update`** *(NoOp)*
    - **ELI5:** Quiet chair for echo button taps.
    - **How to create it:** Add **No Operation** → wire from `Is New Update?` → **False**.

74. **`Record Seen Update ID`** *(Data Table — Row → Insert)*
    - **ELI5:** Writes the tap number on our checklist so we never count it twice!
    - **How to create it:** Add **Data Table** → `Row` → `Insert` → Table: `tg_seen_updates` → `update_id`.

75. **`Is Authorized Admin?`** *(If)*
    - **ELI5:** A bouncer checking: *"Is this person allowed to pick which video goes first?"*
    - **How to create it:** Add **If** → check `is_admin` equals `true`.

76. **`Answer Unauthorized Tap`** *(Telegram — Answer Callback Query)*
    - **ELI5:** Pops up a polite little bubble: *"Only admins can decide which video goes first."*
    - **How to create it:** Add **Telegram** → `Callback` → `Answer Query` → Show Alert: **ON** → friendly text.

77. **`Answer Callback Spinner`** *(Telegram — Answer Callback Query)*
    - **ELI5:** Stops the spinny wheel on the button right away and says: *"Got it! Updating the schedule..."*
    - **How to create it:** Add **Telegram** → `Callback` → `Answer Query` → Show Alert: **OFF** → friendly text.

78. **`Get Pending Conflict`** *(Data Table — Row → Get)*
    - **ELI5:** Looks up the fight card in our fight notebook.
    - **How to create it:** Add **Data Table** → `Row` → `Get` → Table: `pending_conflicts` → Match `conflict_id` → **Always Output Data: ON**.

79. **`Is Status Still Waiting?`** *(If)*
    - **ELI5:** Checks: *"Is this fight still open, or did someone already settle it a second ago?"*
    - **How to create it:** Add **If** → check `{{ $json.status || '' }}` equals `waiting`.

80. **`Edit Already Resolved`** *(Telegram — Edit Message Text)*
    - **ELI5:** Removes the buttons and changes the message to: *"Already handled!"*
    - **How to create it:** Add **Telegram** → `Message` → `Edit Message Text` → Reply Markup: `None`.

81. **`Lock Conflict as Resolved`** *(Data Table — Row → Update)*
    - **ELI5:** Stamps **`resolved`** and writes the admin's name on the fight card **before** uploading anything so two people can't both upload!
    - **How to create it:** Add **Data Table** → `Row` → `Update` → Table: `pending_conflicts` → Match `conflict_id` AND `status = waiting` → set `status = resolved` & `resolved_by`.

82. **`Get Scheduled Videos`** *(Data Table — Row → Get)*
    - **ELI5:** Opens the big calendar notebook so we can see all free days ahead.
    - **How to create it:** Add **Data Table** → `Row` → `Get` → Table: `scheduled_videos` → **Return All: ON** (no filters!).

83. **`Pick Winner & Shift Runner-Up`** *(Code)*
    - **ELI5:** Gives the winner the requested day, slides the other video forward to the **very next open day at the exact same time**, and checks whether each one still needs uploading to YouTube!
    - **How to create it:** Add **Code** → output 2 items (`winner` + `runner_up`) with `needs_upload = !row.youtube_video_id` and a plain-English `resolved_summary`.

84. **`Aggregate Once for Edit`** *(Aggregate)*
    - **ELI5:** Bundles the 2 videos back into 1 packet just so we only edit the Telegram message **once** (not twice!).
    - **How to create it:** Add **Aggregate** → `All Item Data` → Output field: `decisions`.

85. **`Edit Original Telegram Message`** *(Telegram — Edit Message Text)*
    - **ELI5:** Erases the old buttons and writes: *"Schedule updated! Here's who goes first and who moved to the next day!"*
    - **How to create it:** Add **Telegram** → `Message` → `Edit Message Text` → Reply Markup: `None` → display `resolved_summary`.

86. **`Needs YouTube Upload?`** *(If)*
    - **ELI5:** Asks for each video: *"Are you already on YouTube, or do you need a ride to Lane 2?"*
    - **How to create it:** Add **If** → check `needs_upload` equals `true` → True wires straight to **Lane 2 `Publisher Entry`**!

87. **`Update Already Uploaded Slot`** *(Data Table — Row → Update)*
    - **ELI5:** If a video was **already** uploaded, we don't upload it twice — we just update its new date in the notebook!
    - **How to create it:** Add **Data Table** → `Row` → `Update` → Table: `scheduled_videos` → Match `submission_id` → update `target_date`, `target_time`, `publish_at_iso`.

---

## Lane 4: The Watchman & Friendly Reminders (14 nodes)

88. **`Every 30 Minutes (IST)`** *(Schedule Trigger)*
    - **ELI5:** An alarm clock that rings every half hour to check on the videos.
    - **How to create it:** Add **Schedule Trigger** → Interval: every `30` minutes.

89. **`WF4a Config`** *(Edit Fields / Set)*
    - **ELI5:** Holds the chat ID, the reminder timer (`120` minutes = 2 hours), and the nap timer (`6` hours after a YouTube error).
    - **How to create it:** Add **Edit Fields (Set)** → `GROUP_CHAT_ID`, `REMINDER_WINDOW_MINUTES` (`120`), `TRACKER_COOLDOWN_HOURS` (`6`), `DEFAULT_TIMEZONE` (`Asia/Kolkata`).

90. **`Check Tracker Cooldown`** *(Code — JavaScript)*
    - **ELI5:** A sleepy gatekeeper! If YouTube sneezed recently, it tells the top path *"Shh, nap for 6 hours!"* while still letting the bottom conflict reminders run right on time.
    - **How to create it:** Add **Code** → checks `$getWorkflowStaticData('global').yt_tracker_cooldown_until`; returns `[]` during cooldown or `$input.all()` when awake.

91. **`Get Scheduled Videos (Tracker)`** *(Data Table — Row → Get)*
    - **ELI5:** Looks in the big notebook for videos still sleeping as `scheduled`.
    - **How to create it:** Add **Data Table** → `Row` → `Get` → Table: `scheduled_videos` → Filter: `status = scheduled` → **Return All: ON**.

92. **`Batch Video IDs (50 max)`** *(Code)*
    - **ELI5:** Ties up to 50 video IDs in one tiny rubber-band bundle so YouTube only charges us **1 tiny coin (quota unit)** to check all of them!
    - **How to create it:** Add **Code** → chunk `youtube_video_id` list into groups of 50.

93. **`YouTube videos.list (1 unit)`** *(HTTP Request)*
    - **ELI5:** Asks YouTube: *"Psst! Did any of these videos wake up and turn public yet?"*
    - **How to create it:** Add **HTTP Request** → `GET https://www.googleapis.com/youtube/v3/videos?part=status,snippet&id={{ encodeURIComponent($json.ids_csv) }}` → Predefined Auth: `YouTube OAuth2 API` → On Error: **Error output**.

94. **`Find Newly Public Videos`** *(Code)*
    - **ELI5:** Clears any old cooldown nap flag (since YouTube answered nicely!), picks out only videos that just woke up (`public`), and picks the right watch link (`youtube.com/shorts/` or `youtu.be/`).
    - **How to create it:** Add **Code** → resets `yt_tracker_cooldown_until = 0` & `yt_tracker_alerted = false`, filters `privacyStatus === 'public'`, matches notebook rows, and builds `live_url`.

95. **`Mark Video Published`** *(Data Table — Row → Update)*
    - **ELI5:** Puts a shiny **`published`** sticker on each newly awake video in the notebook so we don't announce it twice!
    - **How to create it:** Add **Data Table** → `Row` → `Update` → Table: `scheduled_videos` → Match `youtube_video_id` → set `status = published`.

96. **`Telegram: Went LIVE`** *(Telegram — Send Message)*
    - **ELI5:** Throws confetti in Telegram: *"Your video is now LIVE! Go watch it!"*
    - **How to create it:** Add **Telegram** → `Send Message` → show title, `Short`/`Video`, creator, and `live_url`.

97. **`Set Cooldown & Alert Once`** *(Code — JavaScript)*
    - **ELI5:** If YouTube had a hiccup, sets a **6-hour nap** and passes **only the very first error** to Telegram so your phone never gets spammed with repeat error pings!
    - **How to create it:** Add **Code** → sets `yt_tracker_cooldown_until` (`+6h`), checks `yt_tracker_alerted`, returns `[]` if already alerted, else outputs plain-English `error_reason` + `next_step`.

98. **`Telegram Tracker Error`** *(Telegram — Send Message)*
    - **ELI5:** Sends one calm note saying why YouTube checking paused for 6 hours and when it will try again.
    - **How to create it:** Add **Telegram** → `Send Message` → wire from `Set Cooldown & Alert Once` (confirm bot credential is set!).

99. **`Get Waiting Conflicts`** *(Data Table — Row → Get)*
    - **ELI5:** Peeks in the fight notebook for any fights still marked `waiting` (unaffected by YouTube cooldown!).
    - **How to create it:** Add **Data Table** → `Row` → `Get` → Table: `pending_conflicts` → Filter: `status = waiting` → **Return All: ON**.

100. **`Find Urgent Conflicts (<2h)`** *(Code)*
     - **ELI5:** Checks the clock! If a waiting fight is going live in **less than 2 hours**, raises its hand!
     - **How to create it:** Add **Code** → compute minutes until `target_date + target_time (+05:30)` and emit rows with `0 < minsLeft <= 120`.

101. **`Telegram Unresolved Reminder`** *(Telegram — Send Message)*
     - **ELI5:** Sends a friendly tap on the shoulder: *"Hey! Decision needed soon — scroll up and tap a button!"*
     - **How to create it:** Add **Telegram** → `Send Message` → show time slot and minutes left.

---

## Lane 5: The Oopsie Bell (Error Alarm — 4 nodes)

102. **`Error Trigger`** *(Error Trigger)*
     - **ELI5:** A big smoke detector! If anything inside the factory trips and falls, this bell rings automatically.
     - **How to create it:** Add **Error Trigger** (no settings needed!).

103. **`WF4b Config`** *(Edit Fields / Set)*
     - **ELI5:** Tells the oopsie bell which Telegram chat to text.
     - **How to create it:** Add **Edit Fields (Set)** → turn ON **Include Other Input Fields** → `GROUP_CHAT_ID` + `DEFAULT_TIMEZONE`.

104. **`Format Error Message`** *(Code)*
     - **ELI5:** Translates scary computer error messages into calm, helpful everyday sentences (Drive problem, YouTube full, expired login, AI busy, or unexpected oopsie) with a tiny `Ref: #123` at the bottom.
     - **How to create it:** Add **Code** → match quota / auth / Groq / Drive / fallback and output `text`.

105. **`Telegram: Error Alert`** *(Telegram — Send Message)*
     - **ELI5:** Sends the calm, helpful *"Oops — something needs attention"* text to Telegram!
     - **How to create it:** Add **Telegram** → `Send Message` → Text: `{{ $json.text }}`.
