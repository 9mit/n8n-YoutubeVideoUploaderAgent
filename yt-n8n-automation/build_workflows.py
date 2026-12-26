#!/usr/bin/env python3
"""
Builds the single consolidated, directly importable n8n workflow:
  ./yt-n8n-automation/youtube_auto_publisher_all_in_one.json

6 strict non-overlapping horizontal swimlanes:
  Lane 0 (Y ~ 40)   : One-Click Data Table Setup (Run Once)
  Lane 1 (Y ~ 800)  : WF1 - Form Intake, Format Detection & AI Brain
  Lane 2 (Y ~ 1980) : WF2 - Shared YouTube Publisher Lane (No sub-workflow call!)
  Lane 3 (Y ~ 2980) : WF3 - Telegram Conflict Resolver (single Telegram Trigger)
  Lane 4 (Y ~ 3790) : WF4a - Live Tracker & Unresolved Conflict Reminders
  Lane 5 (Y ~ 4750) : WF4b - Error Alarm Lane
"""

import json
import os
import uuid

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_FILE = os.path.join(OUT_DIR, "youtube_auto_publisher_all_in_one.json")


def uid(seed: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"yt-n8n-aio.{seed}"))


def sticky(name: str, content: str, x: int, y: int, w: int, h: int, color: int = 4) -> dict:
    return {
        "parameters": {"content": content, "height": h, "width": w, "color": color},
        "id": uid(f"sticky.{name}"),
        "name": name,
        "type": "n8n-nodes-base.stickyNote",
        "typeVersion": 1,
        "position": [x, y],
    }


def set_node(name: str, fields: list, x: int, y: int, keep_other: bool = True) -> dict:
    assignments = [
        {"id": uid(f"{name}.{k}.{i}"), "name": k, "value": v, "type": t}
        for i, (k, v, t) in enumerate(fields)
    ]
    return {
        "parameters": {
            "assignments": {"assignments": assignments},
            "includeOtherFields": keep_other,
            "options": {},
        },
        "id": uid(name),
        "name": name,
        "type": "n8n-nodes-base.set",
        "typeVersion": 3.4,
        "position": [x, y],
    }


def code_node(name: str, js_code: str, x: int, y: int) -> dict:
    return {
        "parameters": {"jsCode": js_code},
        "id": uid(name),
        "name": name,
        "type": "n8n-nodes-base.code",
        "typeVersion": 2,
        "position": [x, y],
    }


def noop(name: str, x: int, y: int) -> dict:
    return {
        "parameters": {},
        "id": uid(name),
        "name": name,
        "type": "n8n-nodes-base.noOp",
        "typeVersion": 1,
        "position": [x, y],
    }


def if_node(name: str, left: str, right: str, operator: dict, x: int, y: int, cid: str = "c1") -> dict:
    return {
        "parameters": {
            "conditions": {
                "options": {
                    "caseSensitive": True,
                    "leftValue": "",
                    "typeValidation": "strict",
                    "version": 2,
                },
                "conditions": [
                    {
                        "id": uid(f"{name}.{cid}"),
                        "leftValue": left,
                        "rightValue": right,
                        "operator": operator,
                    }
                ],
                "combinator": "and",
            },
            "options": {},
        },
        "id": uid(name),
        "name": name,
        "type": "n8n-nodes-base.if",
        "typeVersion": 2.2,
        "position": [x, y],
    }


def telegram_send(name: str, chat_expr: str, text_expr: str, x: int, y: int,
                  reply_markup: str = "none", inline_rows: list = None, parse_mode: str = "HTML") -> dict:
    params = {
        "resource": "message",
        "operation": "sendMessage",
        "chatId": chat_expr,
        "text": text_expr,
        "additionalFields": {
            "appendAttribution": False,
            "parse_mode": parse_mode,
        },
    }
    if reply_markup == "inlineKeyboard" and inline_rows is not None:
        params["replyMarkup"] = "inlineKeyboard"
        params["inlineKeyboard"] = {"rows": inline_rows}
    return {
        "parameters": params,
        "id": uid(name),
        "name": name,
        "type": "n8n-nodes-base.telegram",
        "typeVersion": 1.2,
        "position": [x, y],
        "credentials": {
            "telegramApi": {"id": "", "name": "Telegram Bot API (REPLACE)"}
        },
    }


def _col_type(col_name: str) -> str:
    return "date" if col_name == "created_at" else "string"


def dt_get(name: str, table_name: str, conditions: list, x: int, y: int,
           return_all: bool = True, always_output: bool = True) -> dict:
    params = {
        "resource": "row",
        "operation": "get",
        "dataTableId": {
            "__rl": True,
            "value": "",
            "mode": "list",
            "cachedResultName": table_name,
        },
        "returnAll": return_all,
    }
    if conditions:
        params["matchType"] = "allConditions"
        params["filters"] = {
            "conditions": [
                {"keyName": k, "condition": cond, "keyValue": val}
                for (k, cond, val) in conditions
            ]
        }
    return {
        "parameters": params,
        "id": uid(name),
        "name": name,
        "type": "n8n-nodes-base.dataTable",
        "typeVersion": 1.1,
        "position": [x, y],
        "alwaysOutputData": always_output,
    }


def dt_upsert(name: str, table_name: str, match_conditions: list, values: dict, x: int, y: int) -> dict:
    schema = [
        {
            "id": k,
            "displayName": k,
            "required": False,
            "defaultMatch": False,
            "display": True,
            "type": _col_type(k),
            "canBeUsedToMatch": True,
        }
        for k in values.keys()
    ]
    return {
        "parameters": {
            "resource": "row",
            "operation": "upsert",
            "dataTableId": {
                "__rl": True,
                "value": "",
                "mode": "list",
                "cachedResultName": table_name,
            },
            "matchType": "allConditions",
            "filters": {
                "conditions": [
                    {"keyName": k, "condition": cond, "keyValue": val}
                    for (k, cond, val) in match_conditions
                ]
            },
            "columns": {
                "mappingMode": "defineBelow",
                "value": values,
                "matchingColumns": [],
                "schema": schema,
            },
            "options": {},
        },
        "id": uid(name),
        "name": name,
        "type": "n8n-nodes-base.dataTable",
        "typeVersion": 1.1,
        "position": [x, y],
    }


def dt_insert(name: str, table_name: str, values: dict, x: int, y: int) -> dict:
    schema = [
        {
            "id": k,
            "displayName": k,
            "required": False,
            "defaultMatch": False,
            "display": True,
            "type": _col_type(k),
            "canBeUsedToMatch": True,
        }
        for k in values.keys()
    ]
    return {
        "parameters": {
            "resource": "row",
            "operation": "insert",
            "dataTableId": {
                "__rl": True,
                "value": "",
                "mode": "list",
                "cachedResultName": table_name,
            },
            "columns": {
                "mappingMode": "defineBelow",
                "value": values,
                "matchingColumns": [],
                "schema": schema,
            },
            "options": {},
        },
        "id": uid(name),
        "name": name,
        "type": "n8n-nodes-base.dataTable",
        "typeVersion": 1.1,
        "position": [x, y],
    }


def dt_update(name: str, table_name: str, match_conditions: list, values: dict, x: int, y: int) -> dict:
    schema = [
        {
            "id": k,
            "displayName": k,
            "required": False,
            "defaultMatch": False,
            "display": True,
            "type": _col_type(k),
            "canBeUsedToMatch": True,
        }
        for k in values.keys()
    ]
    return {
        "parameters": {
            "resource": "row",
            "operation": "update",
            "dataTableId": {
                "__rl": True,
                "value": "",
                "mode": "list",
                "cachedResultName": table_name,
            },
            "matchType": "allConditions",
            "filters": {
                "conditions": [
                    {"keyName": k, "condition": cond, "keyValue": val}
                    for (k, cond, val) in match_conditions
                ]
            },
            "columns": {
                "mappingMode": "defineBelow",
                "value": values,
                "matchingColumns": [],
                "schema": schema,
            },
            "options": {},
        },
        "id": uid(name),
        "name": name,
        "type": "n8n-nodes-base.dataTable",
        "typeVersion": 1.1,
        "position": [x, y],
    }


def connect(conns: dict, src: str, dst: str, src_type: str = "main", src_idx: int = 0, dst_idx: int = 0):
    conns.setdefault(src, {})
    conns[src].setdefault(src_type, [])
    while len(conns[src][src_type]) <= src_idx:
        conns[src][src_type].append([])
    conns[src][src_type][src_idx].append({"node": dst, "type": src_type, "index": dst_idx})


def build_all_in_one():
    nodes = []
    conns = {}

    # =========================================================================
    # MASTER SETUP NOTE (Above Lane 0)
    # =========================================================================
    nodes.append(
        sticky(
            "MASTER SETUP GUIDE",
            "# YouTube Auto-Publisher — All-in-One Workflow (IST / Asia/Kolkata)\n"
            "1. Run **Lane 0** (`Run Setup Once`) once to create the 3 built-in Data Tables (`scheduled_videos`, `pending_conflicts`, `tg_seen_updates`).\n"
            "2. Sign into 5 credentials: **Header Auth** (`X-Agent-Token`), **Groq API**, **Google Drive OAuth2 API**, **YouTube OAuth2 API**, **Telegram Bot API**.\n"
            "3. Update placeholders in each lane's `Config` Set node: `GROUP_CHAT_ID`, `ADMIN_USER_IDS`, `POSTED_FOLDER_ID` (see `IMPORT_CHECKLIST.md` for exact table).\n"
            "4. Re-link Data Table dropdowns in Lanes 1–4. Keep **only ONE** Telegram Trigger (Lane 3). Optional: test setting this workflow as its own **Error Workflow** (Lane 5).",
            0, -410, 1280, 190, 5,
        )
    )

    # =========================================================================
    # LANE 0 — ONE-CLICK DATA TABLE SETUP (Run Once)
    # Sticky: y = -150.. -30 | Nodes: y = 40..180
    # =========================================================================
    nodes.append(
        sticky(
            "Lane 0 - Data Table Setup",
            "## LANE 0: One-Click Data Table Setup (Run Once)\n"
            "Disconnected from live triggers. Click **Test workflow** / execute `Run Setup Once` once to create `scheduled_videos` (17 cols incl. Shorts fields), `pending_conflicts` (8 cols), and `tg_seen_updates` (1 col).",
            0, -150, 1080, 120, 4,
        )
    )
    nodes.extend([
        {
            "parameters": {},
            "id": uid("L0.manual"),
            "name": "Run Setup Once",
            "type": "n8n-nodes-base.manualTrigger",
            "typeVersion": 1,
            "position": [0, 40],
        },
        {
            "parameters": {
                "resource": "table",
                "operation": "create",
                "tableName": "scheduled_videos",
                "columns": {
                    "column": [
                        {"name": "submission_id", "type": "string"},
                        {"name": "target_date", "type": "string"},
                        {"name": "target_time", "type": "string"},
                        {"name": "publish_at_iso", "type": "string"},
                        {"name": "title", "type": "string"},
                        {"name": "description", "type": "string"},
                        {"name": "tags_csv", "type": "string"},
                        {"name": "video_file_id", "type": "string"},
                        {"name": "thumb_file_id", "type": "string"},
                        {"name": "uploader", "type": "string"},
                        {"name": "status", "type": "string"},
                        {"name": "youtube_video_id", "type": "string"},
                        {"name": "created_at", "type": "date"},
                        {"name": "video_format", "type": "string"},
                        {"name": "duration_sec", "type": "string"},
                        {"name": "resolution", "type": "string"},
                        {"name": "thumbnail_status", "type": "string"},
                    ]
                },
                "options": {"reuseExistingTables": True},
            },
            "id": uid("L0.dt1"),
            "name": "Create scheduled_videos",
            "type": "n8n-nodes-base.dataTable",
            "typeVersion": 1.1,
            "position": [280, 40],
        },
        {
            "parameters": {
                "resource": "table",
                "operation": "create",
                "tableName": "pending_conflicts",
                "columns": {
                    "column": [
                        {"name": "conflict_id", "type": "string"},
                        {"name": "target_date", "type": "string"},
                        {"name": "target_time", "type": "string"},
                        {"name": "candidate_ids_json", "type": "string"},
                        {"name": "status", "type": "string"},
                        {"name": "telegram_message_id", "type": "string"},
                        {"name": "resolved_by", "type": "string"},
                        {"name": "created_at", "type": "date"},
                    ]
                },
                "options": {"reuseExistingTables": True},
            },
            "id": uid("L0.dt2"),
            "name": "Create pending_conflicts",
            "type": "n8n-nodes-base.dataTable",
            "typeVersion": 1.1,
            "position": [560, 40],
        },
        {
            "parameters": {
                "resource": "table",
                "operation": "create",
                "tableName": "tg_seen_updates",
                "columns": {"column": [{"name": "update_id", "type": "string"}]},
                "options": {"reuseExistingTables": True},
            },
            "id": uid("L0.dt3"),
            "name": "Create tg_seen_updates",
            "type": "n8n-nodes-base.dataTable",
            "typeVersion": 1.1,
            "position": [840, 40],
        },
        set_node(
            "Setup Complete Summary",
            [
                ("status", "DONE", "string"),
                ("tables_created", "scheduled_videos, pending_conflicts, tg_seen_updates", "string"),
                ("note", "Re-link Data Table dropdowns in Lanes 1-4, fill Config nodes, then publish.", "string"),
            ],
            1120, 40, keep_other=False,
        ),
    ])
    connect(conns, "Run Setup Once", "Create scheduled_videos")
    connect(conns, "Create scheduled_videos", "Create pending_conflicts")
    connect(conns, "Create pending_conflicts", "Create tg_seen_updates")
    connect(conns, "Create tg_seen_updates", "Setup Complete Summary")

    # =========================================================================
    # LANE 1 — WF1: FORM INTAKE, FORMAT DETECTION & AI BRAIN
    # Sticky: y = 450..600 | Upper row: y = 650 | Main row: y = 850
    # Lower/Sub-nodes: y = 1120 | Extra lower: y = 1320 (bottom 1460)
    # =========================================================================
    nodes.append(
        sticky(
            "Lane 1 - WF1 Intake & AI",
            "## LANE 1: WF1 — Form Intake, Format Detection & AI Brain\n"
            "`POST /webhook/yt-submit` (Header Auth `X-Agent-Token`) → dedupe → Drive `videoMediaMetadata` → deterministic **Short vs Normal** classifier → Aggregate (1 item) → AI Agent (`maxIterations: 4`) → `READY` (wires straight to **Lane 2 `Publisher Entry`**), `DOUBT`, or `CONFLICT`.",
            0, 450, 1280, 150, 4,
        )
    )
    nodes.append(
        sticky(
            "AI Model Notes",
            "## AI Model & Quota Notes\n"
            "- Default: **Groq** (`openai/gpt-oss-120b`, `temp: 0.1`, `maxIterations: 4`).\n"
            "- Alternatives: `openai/gpt-oss-20b`, `qwen/qwen3.8-27b`.\n"
            "- Swap to **Google Gemini** (`gemini-3.5-flash-lite` or `gemini-3.8-flash`): see `IMPORT_CHECKLIST.md`.",
            1340, 450, 720, 150, 6,
        )
    )

    extract_form_js = r"""const raw = $input.first().json || {};
const body = raw.body && typeof raw.body === 'object' ? raw.body : raw;
const fields = body.fields && typeof body.fields === 'object' ? body.fields : {};
const files = body.files && typeof body.files === 'object' ? body.files : {};
const cfg = $('WF1 Config').first().json;

const submissionId = String(body.submission_id || ('sub_' + Date.now())).trim();
const submittedAt = String(body.submitted_at || new Date().toISOString());
const respondentEmail = String(body.respondent_email || '').trim();

const videoTitle = String(fields.video_title || '').trim();
const uploadDate = String(fields.upload_date || '').trim();
let uploadTime = String(fields.upload_time || '').trim();
if (/^\d{1}:\d{2}$/.test(uploadTime)) uploadTime = '0' + uploadTime;
if (/^\d{2}:\d{2}:\d{2}$/.test(uploadTime)) uploadTime = uploadTime.slice(0, 5);

const caption = String(fields.caption_description || '').trim();
const hashtagsTags = String(fields.hashtags_tags || '').trim();
const captionMode = String(fields.caption_handling_mode || 'Keep my wording').trim();
const videoType = String(fields.video_type || 'Auto-detect').trim();
const submittedBy = String(fields.submitted_by || respondentEmail || 'Unknown').trim();

const videos = Array.isArray(files.video_files) ? files.video_files : (files.video_file ? [files.video_file] : []);
const thumbs = Array.isArray(files.thumbnail_files) ? files.thumbnail_files : (files.thumbnail_file ? [files.thumbnail_file] : []);

function isValidVideo(v) {
  if (!v || !v.id) return false;
  const mime = String(v.mime_type || v.mimeType || '').toLowerCase();
  const name = String(v.name || '').toLowerCase();
  return mime.startsWith('video/') || /\.(mp4|mov|mkv)$/i.test(name);
}

const validVideos = videos.filter(isValidVideo);
const primaryVideo = validVideos[0] || {};
const primaryThumb = thumbs[0] || {};

const nowUtcMs = Date.now();
const istOffsetMs = 5.5 * 60 * 60 * 1000;
const nowIst = new Date(nowUtcMs + istOffsetMs);
const pad = n => String(n).padStart(2, '0');
const currentIstIso = `${nowIst.getUTCFullYear()}-${pad(nowIst.getUTCMonth() + 1)}-${pad(nowIst.getUTCDate())}T${pad(nowIst.getUTCHours())}:${pad(nowIst.getUTCMinutes())}:00+05:30`;

let slotIsoIst = '';
let slotPassed = false;
if (/^\d{4}-\d{2}-\d{2}$/.test(uploadDate) && /^\d{2}:\d{2}$/.test(uploadTime)) {
  slotIsoIst = `${uploadDate}T${uploadTime}:00+05:30`;
  const slotMs = Date.parse(slotIsoIst);
  if (!isNaN(slotMs) && slotMs <= nowUtcMs) slotPassed = true;
}

const allTextBlank = !videoTitle && !caption && !hashtagsTags;
const combinedText = `${videoTitle}\n${caption}\n${hashtagsTags}`;
const hasShortsTag = /#shorts?\b/i.test(combinedText);

return [{
  json: {
    submission_id: submissionId,
    submitted_at: submittedAt,
    respondent_email: respondentEmail,
    video_title: videoTitle,
    target_date: uploadDate,
    target_time: uploadTime,
    caption_description: caption,
    hashtags_tags: hashtagsTags,
    caption_handling_mode: captionMode,
    video_type: videoType,
    submitted_by: submittedBy,
    video_count: validVideos.length,
    video_file_id: String(primaryVideo.id || ''),
    video_file_name: String(primaryVideo.name || ''),
    video_mime_type: String(primaryVideo.mime_type || primaryVideo.mimeType || ''),
    thumb_file_id: String(primaryThumb.id || ''),
    all_text_blank: allTextBlank,
    has_shorts_tag: hasShortsTag,
    current_ist_iso: currentIstIso,
    slot_iso_ist: slotIsoIst,
    slot_passed: slotPassed,
    GROUP_CHAT_ID: cfg.GROUP_CHAT_ID,
    ADMIN_USER_IDS: cfg.ADMIN_USER_IDS,
    POSTED_FOLDER_ID: cfg.POSTED_FOLDER_ID,
    DEFAULT_TIMEZONE: cfg.DEFAULT_TIMEZONE,
    DEFAULT_CATEGORY_ID: cfg.DEFAULT_CATEGORY_ID,
  }
}];"""

    classify_js = r"""const sub = $('Extract Form Payload').first().json;
let driveVid = {};
try { driveVid = $('Get Drive Video Metadata').first().json || {}; } catch (e) {}
let driveThumb = {};
try {
  if (sub.thumb_file_id) driveThumb = $('Get Drive Thumb Metadata').first().json || {};
} catch (e) {}

const vmm = driveVid.videoMediaMetadata || null;
const width = vmm && vmm.width ? Number(vmm.width) : 0;
const height = vmm && vmm.height ? Number(vmm.height) : 0;
const durationMillis = vmm && vmm.durationMillis ? Number(vmm.durationMillis) : 0;
const durationSec = durationMillis > 0 ? Math.round((durationMillis / 1000) * 10) / 10 : null;
const resolution = width > 0 && height > 0 ? `${width}x${height}` : '';

const warnings = [];
let videoFormat = 'unknown';
let nearLimitWarning = false;
let formatMismatch = false;
let shortsTagConflict = false;
let thumbOrientationNote = '';

const explicitType = String(sub.video_type || 'Auto-detect').toLowerCase();
const isExplicitShort = explicitType.includes('short');
const isExplicitNormal = explicitType.includes('normal');

if (width > 0 && height > 0 && durationSec !== null) {
  const isVerticalOrSquare = width <= height;
  if (isVerticalOrSquare && durationSec <= 180) {
    videoFormat = 'short';
  } else if (isVerticalOrSquare && durationSec > 180) {
    videoFormat = 'borderline_short';
    warnings.push(`Vertical video is ${durationSec}s (>180s), so YouTube will likely publish it as a normal video instead of a Short.`);
  } else {
    videoFormat = 'normal';
  }

  if (isVerticalOrSquare && durationSec >= 178 && durationSec <= 185) {
    nearLimitWarning = true;
    warnings.push(`Duration (${durationSec}s) is near the 180s Shorts limit — encoding rounding may affect classification.`);
  }

  if (isExplicitShort && (width > height || durationSec > 180)) {
    formatMismatch = true;
    warnings.push(`Creator chose "YouTube Short", but file metadata is ${resolution} (${durationSec}s).`);
  }
} else {
  if (isExplicitShort) {
    videoFormat = 'short';
    warnings.push('Drive videoMediaMetadata not populated yet; using explicit "YouTube Short" choice.');
  } else if (isExplicitNormal) {
    videoFormat = 'normal';
    warnings.push('Drive videoMediaMetadata not populated yet; using explicit "Normal Video" choice.');
  } else {
    videoFormat = 'unknown';
    warnings.push('Drive videoMediaMetadata unavailable; format set to unknown (will use safe 180s wait).');
  }
}

const keepMode = String(sub.caption_handling_mode || '').toLowerCase().includes('keep');
if (sub.has_shorts_tag && (videoFormat === 'normal' || videoFormat === 'borderline_short')) {
  if (keepMode) {
    shortsTagConflict = true;
    warnings.push('#shorts tag found on a non-Short video while "Keep my wording" is active — needs confirmation before publishing.');
  } else {
    warnings.push('Removed #shorts tag automatically because video is not a YouTube Short.');
  }
}

const imm = driveThumb.imageMediaMetadata || null;
if (imm && imm.width && imm.height) {
  const tw = Number(imm.width);
  const th = Number(imm.height);
  if (videoFormat === 'short' && tw > th) {
    thumbOrientationNote = `Landscape thumbnail (${tw}x${th}) attached to a vertical Short — upload continues normally.`;
    warnings.push(thumbOrientationNote);
  } else if (videoFormat === 'normal' && tw < th) {
    thumbOrientationNote = `Vertical thumbnail (${tw}x${th}) attached to a landscape video — upload continues normally.`;
    warnings.push(thumbOrientationNote);
  }
}

function fmtDur(sec) {
  if (sec === null || isNaN(sec)) return '';
  const total = Math.round(sec);
  const m = Math.floor(total / 60);
  const s = String(total % 60).padStart(2, '0');
  return `${m}:${s}`;
}

const durLabel = fmtDur(durationSec);
const formatBadge =
  videoFormat === 'short' ? `[SHORT${durLabel ? ' • ' + durLabel : ''}]` :
  videoFormat === 'normal' ? `[VIDEO${durLabel ? ' • ' + durLabel : ''}]` :
  `[FORMAT CHECK${durLabel ? ' • ' + durLabel : ''}]`;

const recommendedUrlPrefix = videoFormat === 'short'
  ? 'https://youtube.com/shorts/'
  : 'https://youtu.be/';

return [{
  json: {
    ...sub,
    video_format: videoFormat,
    duration_sec: durationSec === null ? '' : String(durationSec),
    duration_label: durLabel,
    resolution,
    near_limit_warning: nearLimitWarning,
    format_mismatch: formatMismatch,
    shorts_tag_conflict: shortsTagConflict,
    thumbnail_orientation_note: thumbOrientationNote,
    format_warnings: warnings.join(' | '),
    format_badge: formatBadge,
    recommended_url_prefix: recommendedUrlPrefix,
  }
}];"""

    filter_rows_js = r"""const sub = $('Classify Short vs Normal').first().json;
const activeStatuses = new Set(['queued', 'conflict', 'scheduled', 'published']);
const allRows = $input.all()
  .map(i => i.json)
  .filter(r => r && r.submission_id && activeStatuses.has(String(r.status || '').toLowerCase()));
const exactMatches = allRows.filter(
  r => r.target_date === sub.target_date && r.target_time === sub.target_time && r.submission_id !== sub.submission_id
);

return [{
  json: {
    submission: sub,
    existing_rows_for_date: allRows.map(r => ({
      submission_id: r.submission_id,
      target_date: r.target_date,
      target_time: r.target_time,
      title: r.title,
      status: r.status,
      uploader: r.uploader,
      video_format: r.video_format || 'unknown',
      duration_sec: r.duration_sec || '',
      resolution: r.resolution || '',
      youtube_video_id: r.youtube_video_id || '',
    })),
    exact_slot_match_count: exactMatches.length,
    conflicting_existing_row: exactMatches[0] || null,
  }
}];"""

    ai_schema = json.dumps({
        "type": "object",
        "properties": {
            "action": {"type": "string", "enum": ["READY", "DOUBT", "CONFLICT"]},
            "doubt_reason": {"type": "string"},
            "title": {"type": "string"},
            "description": {"type": "string"},
            "tags_csv": {"type": "string"},
            "publish_mode": {"type": "string", "enum": ["scheduled", "public_now"]},
            "publish_at_iso": {"type": "string"},
            "conflicting_submission_id": {"type": "string"},
            "video_format": {"type": "string", "enum": ["short", "normal", "borderline_short", "unknown"]},
            "reasoning_summary": {"type": "string"},
        },
        "required": [
            "action",
            "doubt_reason",
            "title",
            "description",
            "tags_csv",
            "publish_mode",
            "publish_at_iso",
            "conflicting_submission_id",
            "video_format",
            "reasoning_summary",
        ],
    }, indent=2)

    system_msg = (
        "You are a precise YouTube Publishing Assistant operating in Asia/Kolkata (IST, +05:30). "
        "ALWAYS call the Think Tool first to verify file validity, Shorts vs Normal format flags, wording mode, IST timestamp math, and slot conflicts before outputting structured JSON.\n\n"
        "RULES:\n"
        "1. File & completeness check: Verify exactly 1 valid video file (video/* or .mp4/.mov/.mkv). If missing/invalid or >1 video OR all text fields (title, caption, hashtags) are blank -> action=\"DOUBT\" with a short doubt_reason.\n"
        "2. Shorts vs Normal checks (already computed deterministically in submission):\n"
        "   - Respect submission.video_format (short | normal | borderline_short | unknown).\n"
        "   - If submission.format_mismatch is true -> action=\"DOUBT\" explaining the mismatch.\n"
        "   - If submission.shorts_tag_conflict is true (\"#shorts\" on normal/borderline_short in \"Keep my wording\" mode) -> action=\"DOUBT\" asking creator to confirm removing #shorts.\n"
        "3. Wording mode:\n"
        "   - \"Keep my wording\": preserve title & caption verbatim, only sanitize YouTube limits (title <= 100 code points, description <= 5,000 UTF-8 bytes, tags_csv <= 500 chars, strip bare < and > and control chars, deduplicate hashtags).\n"
        "   - Blank or \"Clean up & generate missing\": draft clean metadata. If video_format is normal or borderline_short, strip #shorts.\n"
        "4. Schedule math: publish_at_iso = YYYY-MM-DDTHH:MM:00+05:30. If already passed relative to current_ist_iso -> publish_mode=\"public_now\" and publish_at_iso=\"\"; else publish_mode=\"scheduled\".\n"
        "5. Conflict rule: If ANY row in existing_rows_for_date shares the exact same target_date AND target_time -> action=\"CONFLICT\" with conflicting_submission_id; else action=\"READY\".\n"
        "6. Output MUST match the Structured Output Parser schema exactly."
    )

    user_prompt = (
        "=Evaluate this YouTube submission and return the structured decision.\n\n"
        "Submission JSON (includes deterministic Shorts/Normal analysis):\n{{ JSON.stringify($json.context_items[0].submission, null, 2) }}\n\n"
        "Existing active rows on the same target_date:\n{{ JSON.stringify($json.context_items[0].existing_rows_for_date, null, 2) }}\n\n"
        "Exact slot match count: {{ $json.context_items[0].exact_slot_match_count }}\n"
        "Current IST ISO: {{ $json.context_items[0].submission.current_ist_iso }}"
    )

    normalize_ai_js = r"""const aiRaw = $input.first().json || {};
const ai = aiRaw.output && typeof aiRaw.output === 'object' ? aiRaw.output : aiRaw;
const sub = $('Classify Short vs Normal').first().json;
const ctx = $('Filter Active Slot Rows').first().json;

function stripUnsafe(s) {
  return String(s || '')
    .replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F]/g, '')
    .replace(/[<>]/g, '')
    .trim();
}
function stripShortsTag(s) {
  return String(s || '').replace(/(^|\s)#shorts?\b/gi, ' ').replace(/\s{2,}/g, ' ').trim();
}
function truncateCodePoints(s, maxCp) {
  const arr = Array.from(s);
  return arr.length > maxCp ? arr.slice(0, maxCp).join('') : s;
}
function truncateUtf8Bytes(s, maxBytes) {
  if (Buffer.byteLength(s, 'utf8') <= maxBytes) return s;
  let out = '';
  for (const ch of s) {
    if (Buffer.byteLength(out + ch, 'utf8') > maxBytes) break;
    out += ch;
  }
  return out;
}

const keepMode = String(sub.caption_handling_mode || '').toLowerCase().includes('keep');
const isNonShort = sub.video_format === 'normal' || sub.video_format === 'borderline_short';

let title = stripUnsafe(keepMode && sub.video_title ? sub.video_title : (ai.title || sub.video_title || ''));
let description = stripUnsafe(keepMode && sub.caption_description ? sub.caption_description : (ai.description || sub.caption_description || ''));
let rawTagsStr = stripUnsafe(ai.tags_csv || sub.hashtags_tags || '');

if (!keepMode && isNonShort) {
  title = stripShortsTag(title);
  description = stripShortsTag(description);
  rawTagsStr = stripShortsTag(rawTagsStr);
}

title = truncateCodePoints(title, 100);
description = truncateUtf8Bytes(description, 5000);

const rawTags = rawTagsStr
  .split(/[,\s]+/)
  .map(t => t.replace(/^#+/, '').trim())
  .filter(t => t && (!isNonShort || keepMode || !/^shorts?$/i.test(t)));

const dedupTags = [];
let tagsLen = 0;
for (const tag of rawTags) {
  if (dedupTags.some(x => x.toLowerCase() === tag.toLowerCase())) continue;
  const add = dedupTags.length ? tag.length + 1 : tag.length;
  if (tagsLen + add > 500) break;
  dedupTags.push(tag);
  tagsLen += add;
}

let action = String(ai.action || 'DOUBT').toUpperCase();
let doubtReason = stripUnsafe(ai.doubt_reason || '');

if (sub.video_count !== 1) {
  action = 'DOUBT';
  doubtReason = doubtReason || `Expected exactly 1 valid video file (.mp4/.mov/.mkv), received ${sub.video_count}.`;
} else if (!sub.target_date || !sub.target_time) {
  action = 'DOUBT';
  doubtReason = doubtReason || 'Missing required Upload Date or Upload Time.';
} else if (sub.all_text_blank) {
  action = 'DOUBT';
  doubtReason = doubtReason || 'All text fields (Title, Caption, Hashtags) are blank.';
} else if (sub.format_mismatch) {
  action = 'DOUBT';
  doubtReason = doubtReason || `Format mismatch: ${sub.format_warnings}`;
} else if (sub.shorts_tag_conflict) {
  action = 'DOUBT';
  doubtReason = doubtReason || 'Found #shorts on a non-Short video with "Keep my wording" selected. Please confirm.';
} else if (ctx.exact_slot_match_count > 0) {
  action = 'CONFLICT';
}

const publishMode = sub.slot_passed ? 'public_now' : 'scheduled';
const publishAtIso = publishMode === 'scheduled' ? sub.slot_iso_ist : '';

// Compact conflict_id so callback_data ("pick:old:<id>" / "pick:new:<id>") stays strictly < 64 UTF-8 bytes
const conflictBase = `${sub.target_date.replace(/-/g, '')}${sub.target_time.replace(/:/g, '')}`;
const shortHash = sub.submission_id.replace(/[^a-zA-Z0-9]/g, '').slice(-6) || '000001';
const conflictId = `c${conflictBase}_${shortHash}`.slice(0, 32);

const oldRow = ctx.conflicting_existing_row;
const oldId = oldRow ? oldRow.submission_id : String(ai.conflicting_submission_id || '');
const oldTitle = oldRow ? String(oldRow.title || 'Existing video') : 'Existing video';
const oldFmt = oldRow ? String(oldRow.video_format || 'unknown') : 'unknown';
const oldDur = oldRow && oldRow.duration_sec ? Number(oldRow.duration_sec) : null;
const oldDurLbl = oldDur !== null && !isNaN(oldDur)
  ? `${Math.floor(Math.round(oldDur) / 60)}:${String(Math.round(oldDur) % 60).padStart(2, '0')}`
  : '';
const oldBadge = oldFmt === 'short'
  ? `[SHORT${oldDurLbl ? ' • ' + oldDurLbl : ''}]`
  : oldFmt === 'normal'
    ? `[VIDEO${oldDurLbl ? ' • ' + oldDurLbl : ''}]`
    : `[FORMAT CHECK${oldDurLbl ? ' • ' + oldDurLbl : ''}]`;

return [{
  json: {
    action,
    doubt_reason: doubtReason,
    submission_id: sub.submission_id,
    target_date: sub.target_date,
    target_time: sub.target_time,
    publish_mode: publishMode,
    publish_at_iso: publishAtIso,
    title,
    description,
    tags_csv: dedupTags.join(','),
    video_file_id: sub.video_file_id,
    thumb_file_id: sub.thumb_file_id,
    uploader: sub.submitted_by,
    created_at: new Date().toISOString(),
    video_format: sub.video_format,
    duration_sec: sub.duration_sec,
    resolution: sub.resolution,
    format_warnings: sub.format_warnings,
    format_badge: sub.format_badge,
    recommended_url_prefix: sub.recommended_url_prefix,
    thumbnail_orientation_note: sub.thumbnail_orientation_note,
    thumbnail_status: sub.thumb_file_id ? 'pending' : 'skipped_none',
    conflict_id: conflictId,
    old_submission_id: oldId,
    old_title: oldTitle,
    old_badge: oldBadge,
    candidate_ids_json: JSON.stringify({ old_id: oldId, new_id: sub.submission_id }),
    reasoning_summary: stripUnsafe(ai.reasoning_summary || ''),
    // Carry config forward so Lane 2 is 100% self-contained
    GROUP_CHAT_ID: sub.GROUP_CHAT_ID,
    POSTED_FOLDER_ID: sub.POSTED_FOLDER_ID,
    DEFAULT_TIMEZONE: sub.DEFAULT_TIMEZONE,
    DEFAULT_CATEGORY_ID: sub.DEFAULT_CATEGORY_ID,
  }
}];"""

    nodes.extend([
        {
            "parameters": {
                "httpMethod": "POST",
                "path": "yt-submit",
                "authentication": "headerAuth",
                "responseMode": "onReceived",
                "options": {},
            },
            "id": uid("L1.webhook"),
            "name": "Google Form Webhook",
            "type": "n8n-nodes-base.webhook",
            "typeVersion": 2,
            "position": [0, 850],
            "webhookId": uid("L1.webhook.id"),
            "credentials": {
                "httpHeaderAuth": {"id": "", "name": "Form Webhook Header Auth (REPLACE)"}
            },
        },
        set_node(
            "WF1 Config",
            [
                ("GROUP_CHAT_ID", "REPLACE_WITH_GROUP_CHAT_ID", "string"),
                ("ADMIN_USER_IDS", "REPLACE_WITH_ADMIN_IDS_CSV", "string"),
                ("POSTED_FOLDER_ID", "REPLACE_WITH_POSTED_FOLDER_ID", "string"),
                ("DEFAULT_TIMEZONE", "Asia/Kolkata", "string"),
                ("DEFAULT_CATEGORY_ID", "22", "string"),
            ],
            260, 850, keep_other=True,
        ),
        code_node("Extract Form Payload", extract_form_js, 520, 850),
        dt_get(
            "Check Duplicate Submission",
            "scheduled_videos",
            [("submission_id", "eq", "={{ $json.submission_id }}")],
            780, 850, return_all=False, always_output=True,
        ),
        if_node(
            "Is Duplicate Submission?",
            "={{ $json.submission_id || '' }}",
            "",
            {"type": "string", "operation": "notEmpty", "singleValue": True},
            1040, 850,
        ),
        noop("Ignore Duplicate", 1300, 650),
        telegram_send(
            "Telegram: Received",
            "={{ $('WF1 Config').first().json.GROUP_CHAT_ID }}",
            "={{ '<b>Received Submission</b>\\nID: ' + $('Extract Form Payload').first().json.submission_id + '\\nTitle: ' + ($('Extract Form Payload').first().json.video_title || '(blank — AI will inspect)') + '\\nSlot: ' + $('Extract Form Payload').first().json.target_date + ' ' + $('Extract Form Payload').first().json.target_time + ' IST\\nBy: ' + $('Extract Form Payload').first().json.submitted_by }}",
            1300, 850,
        ),
        {
            "parameters": {
                "method": "GET",
                "url": "=https://www.googleapis.com/drive/v3/files/{{ encodeURIComponent($('Extract Form Payload').first().json.video_file_id) }}?fields=id,name,mimeType,size,videoMediaMetadata",
                "authentication": "predefinedCredentialType",
                "nodeCredentialType": "googleDriveOAuth2Api",
                "options": {},
            },
            "id": uid("L1.drive_vmeta"),
            "name": "Get Drive Video Metadata",
            "type": "n8n-nodes-base.httpRequest",
            "typeVersion": 4.2,
            "position": [1560, 850],
            "onError": "continueRegularOutput",
            "credentials": {
                "googleDriveOAuth2Api": {"id": "", "name": "Google Drive OAuth2 API (REPLACE)"}
            },
        },
        if_node(
            "Has Thumbnail for Check?",
            "={{ $('Extract Form Payload').first().json.thumb_file_id }}",
            "",
            {"type": "string", "operation": "notEmpty", "singleValue": True},
            1820, 850,
        ),
        {
            "parameters": {
                "method": "GET",
                "url": "=https://www.googleapis.com/drive/v3/files/{{ encodeURIComponent($('Extract Form Payload').first().json.thumb_file_id) }}?fields=id,name,mimeType,imageMediaMetadata",
                "authentication": "predefinedCredentialType",
                "nodeCredentialType": "googleDriveOAuth2Api",
                "options": {},
            },
            "id": uid("L1.drive_tmeta"),
            "name": "Get Drive Thumb Metadata",
            "type": "n8n-nodes-base.httpRequest",
            "typeVersion": 4.2,
            "position": [2080, 650],
            "onError": "continueRegularOutput",
            "credentials": {
                "googleDriveOAuth2Api": {"id": "", "name": "Google Drive OAuth2 API (REPLACE)"}
            },
        },
        code_node("Classify Short vs Normal", classify_js, 2340, 850),
        dt_get(
            "Get Existing Rows for Date",
            "scheduled_videos",
            [("target_date", "eq", "={{ $('Classify Short vs Normal').first().json.target_date }}")],
            2600, 850, return_all=True, always_output=True,
        ),
        code_node("Filter Active Slot Rows", filter_rows_js, 2860, 850),
        {
            "parameters": {
                "aggregate": "aggregateAllItemData",
                "destinationFieldName": "context_items",
                "options": {},
            },
            "id": uid("L1.aggregate"),
            "name": "Aggregate Context for AI",
            "type": "n8n-nodes-base.aggregate",
            "typeVersion": 1,
            "position": [3120, 850],
        },
        {
            "parameters": {
                "promptType": "define",
                "text": user_prompt,
                "hasOutputParser": True,
                "options": {
                    "systemMessage": system_msg,
                    "maxIterations": 4,
                },
            },
            "id": uid("L1.ai_agent"),
            "name": "AI Metadata & Conflict Agent",
            "type": "@n8n/n8n-nodes-langchain.agent",
            "typeVersion": 1.7,
            "position": [3400, 850],
        },
        {
            "parameters": {
                "model": "openai/gpt-oss-120b",
                "options": {"temperature": 0.1},
            },
            "id": uid("L1.groq"),
            "name": "Groq Chat Model",
            "type": "@n8n/n8n-nodes-langchain.lmChatGroq",
            "typeVersion": 1,
            "position": [3140, 1120],
            "credentials": {
                "groqApi": {"id": "", "name": "Groq API (REPLACE)"}
            },
        },
        {
            "parameters": {},
            "id": uid("L1.think"),
            "name": "Think Tool",
            "type": "@n8n/n8n-nodes-langchain.toolThink",
            "typeVersion": 1,
            "position": [3400, 1120],
        },
        {
            "parameters": {
                "schemaType": "manual",
                "inputSchema": ai_schema,
            },
            "id": uid("L1.parser"),
            "name": "Structured Output Parser",
            "type": "@n8n/n8n-nodes-langchain.outputParserStructured",
            "typeVersion": 1.2,
            "position": [3660, 1120],
        },
        code_node("Normalize AI Output", normalize_ai_js, 3760, 850),
        {
            "parameters": {
                "rules": {
                    "values": [
                        {
                            "conditions": {
                                "options": {"caseSensitive": True, "leftValue": "", "typeValidation": "strict", "version": 2},
                                "conditions": [{
                                    "id": uid("L1.sw.ready"),
                                    "leftValue": "={{ $json.action }}",
                                    "rightValue": "READY",
                                    "operator": {"type": "string", "operation": "equals"},
                                }],
                                "combinator": "and",
                            },
                            "renameOutput": True,
                            "outputKey": "READY",
                        },
                        {
                            "conditions": {
                                "options": {"caseSensitive": True, "leftValue": "", "typeValidation": "strict", "version": 2},
                                "conditions": [{
                                    "id": uid("L1.sw.doubt"),
                                    "leftValue": "={{ $json.action }}",
                                    "rightValue": "DOUBT",
                                    "operator": {"type": "string", "operation": "equals"},
                                }],
                                "combinator": "and",
                            },
                            "renameOutput": True,
                            "outputKey": "DOUBT",
                        },
                        {
                            "conditions": {
                                "options": {"caseSensitive": True, "leftValue": "", "typeValidation": "strict", "version": 2},
                                "conditions": [{
                                    "id": uid("L1.sw.conflict"),
                                    "leftValue": "={{ $json.action }}",
                                    "rightValue": "CONFLICT",
                                    "operator": {"type": "string", "operation": "equals"},
                                }],
                                "combinator": "and",
                            },
                            "renameOutput": True,
                            "outputKey": "CONFLICT",
                        },
                    ]
                },
                "options": {},
            },
            "id": uid("L1.switch"),
            "name": "Route by Decision",
            "type": "n8n-nodes-base.switch",
            "typeVersion": 3.2,
            "position": [4020, 850],
        },
        # READY -> insert queued row -> carry item directly to Lane 2 Publisher Entry
        dt_upsert(
            "Insert Queued Row",
            "scheduled_videos",
            [("submission_id", "eq", "={{ $json.submission_id }}")],
            {
                "submission_id": "={{ $json.submission_id }}",
                "target_date": "={{ $json.target_date }}",
                "target_time": "={{ $json.target_time }}",
                "publish_at_iso": "={{ $json.publish_at_iso }}",
                "title": "={{ $json.title }}",
                "description": "={{ $json.description }}",
                "tags_csv": "={{ $json.tags_csv }}",
                "video_file_id": "={{ $json.video_file_id }}",
                "thumb_file_id": "={{ $json.thumb_file_id }}",
                "uploader": "={{ $json.uploader }}",
                "status": "queued",
                "youtube_video_id": "",
                "created_at": "={{ $json.created_at }}",
                "video_format": "={{ $json.video_format }}",
                "duration_sec": "={{ $json.duration_sec }}",
                "resolution": "={{ $json.resolution }}",
                "thumbnail_status": "={{ $json.thumbnail_status }}",
            },
            4300, 650,
        ),
        set_node(
            "Pass Ready Item to Publisher",
            [
                ("submission_id", "={{ $('Normalize AI Output').first().json.submission_id }}", "string"),
                ("target_date", "={{ $('Normalize AI Output').first().json.target_date }}", "string"),
                ("target_time", "={{ $('Normalize AI Output').first().json.target_time }}", "string"),
                ("publish_at_iso", "={{ $('Normalize AI Output').first().json.publish_at_iso }}", "string"),
                ("publish_mode", "={{ $('Normalize AI Output').first().json.publish_mode }}", "string"),
                ("title", "={{ $('Normalize AI Output').first().json.title }}", "string"),
                ("description", "={{ $('Normalize AI Output').first().json.description }}", "string"),
                ("tags_csv", "={{ $('Normalize AI Output').first().json.tags_csv }}", "string"),
                ("video_file_id", "={{ $('Normalize AI Output').first().json.video_file_id }}", "string"),
                ("thumb_file_id", "={{ $('Normalize AI Output').first().json.thumb_file_id }}", "string"),
                ("uploader", "={{ $('Normalize AI Output').first().json.uploader }}", "string"),
                ("created_at", "={{ $('Normalize AI Output').first().json.created_at }}", "string"),
                ("video_format", "={{ $('Normalize AI Output').first().json.video_format }}", "string"),
                ("duration_sec", "={{ $('Normalize AI Output').first().json.duration_sec }}", "string"),
                ("resolution", "={{ $('Normalize AI Output').first().json.resolution }}", "string"),
                ("format_warnings", "={{ $('Normalize AI Output').first().json.format_warnings }}", "string"),
                ("format_badge", "={{ $('Normalize AI Output').first().json.format_badge }}", "string"),
                ("recommended_url_prefix", "={{ $('Normalize AI Output').first().json.recommended_url_prefix }}", "string"),
                ("thumbnail_orientation_note", "={{ $('Normalize AI Output').first().json.thumbnail_orientation_note }}", "string"),
                ("GROUP_CHAT_ID", "={{ $('Normalize AI Output').first().json.GROUP_CHAT_ID }}", "string"),
                ("POSTED_FOLDER_ID", "={{ $('Normalize AI Output').first().json.POSTED_FOLDER_ID }}", "string"),
                ("DEFAULT_TIMEZONE", "={{ $('Normalize AI Output').first().json.DEFAULT_TIMEZONE }}", "string"),
                ("DEFAULT_CATEGORY_ID", "={{ $('Normalize AI Output').first().json.DEFAULT_CATEGORY_ID }}", "string"),
            ],
            4560, 650, keep_other=False,
        ),
        # DOUBT branch
        dt_upsert(
            "Insert Doubt Row",
            "scheduled_videos",
            [("submission_id", "eq", "={{ $json.submission_id }}")],
            {
                "submission_id": "={{ $json.submission_id }}",
                "target_date": "={{ $json.target_date }}",
                "target_time": "={{ $json.target_time }}",
                "publish_at_iso": "={{ $json.publish_at_iso }}",
                "title": "={{ $json.title }}",
                "description": "={{ $json.description }}",
                "tags_csv": "={{ $json.tags_csv }}",
                "video_file_id": "={{ $json.video_file_id }}",
                "thumb_file_id": "={{ $json.thumb_file_id }}",
                "uploader": "={{ $json.uploader }}",
                "status": "doubt",
                "youtube_video_id": "",
                "created_at": "={{ $json.created_at }}",
                "video_format": "={{ $json.video_format }}",
                "duration_sec": "={{ $json.duration_sec }}",
                "resolution": "={{ $json.resolution }}",
                "thumbnail_status": "={{ $json.thumbnail_status }}",
            },
            4300, 850,
        ),
        telegram_send(
            "Telegram: Doubt Alert",
            "={{ $('WF1 Config').first().json.GROUP_CHAT_ID }}",
            "={{ '<b>Doubt / Needs Info</b> ' + $('Normalize AI Output').first().json.format_badge + '\\nID: ' + $('Normalize AI Output').first().json.submission_id + '\\nBy: ' + $('Normalize AI Output').first().json.uploader + '\\nResolution: ' + ($('Normalize AI Output').first().json.resolution || 'unknown') + '\\nReason: ' + $('Normalize AI Output').first().json.doubt_reason + '\\nPlease fix and resubmit via the Google Form.' }}",
            4560, 850,
        ),
        # CONFLICT branch
        dt_upsert(
            "Insert New Candidate Row",
            "scheduled_videos",
            [("submission_id", "eq", "={{ $json.submission_id }}")],
            {
                "submission_id": "={{ $json.submission_id }}",
                "target_date": "={{ $json.target_date }}",
                "target_time": "={{ $json.target_time }}",
                "publish_at_iso": "={{ $json.publish_at_iso }}",
                "title": "={{ $json.title }}",
                "description": "={{ $json.description }}",
                "tags_csv": "={{ $json.tags_csv }}",
                "video_file_id": "={{ $json.video_file_id }}",
                "thumb_file_id": "={{ $json.thumb_file_id }}",
                "uploader": "={{ $json.uploader }}",
                "status": "conflict",
                "youtube_video_id": "",
                "created_at": "={{ $json.created_at }}",
                "video_format": "={{ $json.video_format }}",
                "duration_sec": "={{ $json.duration_sec }}",
                "resolution": "={{ $json.resolution }}",
                "thumbnail_status": "={{ $json.thumbnail_status }}",
            },
            4300, 1080,
        ),
        dt_get(
            "Check Waiting Conflict Exists",
            "pending_conflicts",
            [
                ("target_date", "eq", "={{ $('Normalize AI Output').first().json.target_date }}"),
                ("target_time", "eq", "={{ $('Normalize AI Output').first().json.target_time }}"),
                ("status", "eq", "waiting"),
            ],
            4560, 1080, return_all=False, always_output=True,
        ),
        if_node(
            "If Row Does Not Exist",
            "={{ $json.conflict_id || '' }}",
            "",
            {"type": "string", "operation": "empty", "singleValue": True},
            4820, 1080,
        ),
        dt_insert(
            "Create Pending Conflict",
            "pending_conflicts",
            {
                "conflict_id": "={{ $('Normalize AI Output').first().json.conflict_id }}",
                "target_date": "={{ $('Normalize AI Output').first().json.target_date }}",
                "target_time": "={{ $('Normalize AI Output').first().json.target_time }}",
                "candidate_ids_json": "={{ $('Normalize AI Output').first().json.candidate_ids_json }}",
                "status": "waiting",
                "telegram_message_id": "",
                "resolved_by": "",
                "created_at": "={{ $('Normalize AI Output').first().json.created_at }}",
            },
            5080, 1080,
        ),
        telegram_send(
            "Telegram Conflict Buttons",
            "={{ $('WF1 Config').first().json.GROUP_CHAT_ID }}",
            "={{ '<b>Schedule Conflict Detected</b>\\nSlot: ' + $('Normalize AI Output').first().json.target_date + ' ' + $('Normalize AI Output').first().json.target_time + ' IST\\nConflict ID: <code>' + $('Normalize AI Output').first().json.conflict_id + '</code>\\n\\n<b>Existing:</b> ' + $('Normalize AI Output').first().json.old_badge + ' ' + $('Normalize AI Output').first().json.old_title + '\\n<b>New:</b> ' + $('Normalize AI Output').first().json.format_badge + ' ' + ($('Normalize AI Output').first().json.title || 'Untitled') + ' (by ' + $('Normalize AI Output').first().json.uploader + ')\\n\\nWinner keeps this slot; the other auto-shifts to the next open day at the same time.' }}",
            5340, 1080,
            reply_markup="inlineKeyboard",
            inline_rows=[
                {
                    "row": {
                        "buttons": [
                            {
                                "text": "Keep Existing",
                                "additionalFields": {
                                    "callback_data": "={{ 'pick:old:' + $('Normalize AI Output').first().json.conflict_id }}"
                                },
                            },
                            {
                                "text": "Use New",
                                "additionalFields": {
                                    "callback_data": "={{ 'pick:new:' + $('Normalize AI Output').first().json.conflict_id }}"
                                },
                            },
                        ]
                    }
                }
            ],
        ),
        dt_update(
            "Save Conflict Message ID",
            "pending_conflicts",
            [("conflict_id", "eq", "={{ $('Normalize AI Output').first().json.conflict_id }}")],
            {
                "telegram_message_id": "={{ String($json.result ? $json.result.message_id : ($json.message_id || '')) }}",
            },
            5600, 1080,
        ),
        noop("Skip Duplicate Conflict Alert", 5080, 1300),
    ])

    connect(conns, "Google Form Webhook", "WF1 Config")
    connect(conns, "WF1 Config", "Extract Form Payload")
    connect(conns, "Extract Form Payload", "Check Duplicate Submission")
    connect(conns, "Check Duplicate Submission", "Is Duplicate Submission?")
    connect(conns, "Is Duplicate Submission?", "Ignore Duplicate", src_idx=0)
    connect(conns, "Is Duplicate Submission?", "Telegram: Received", src_idx=1)
    connect(conns, "Telegram: Received", "Get Drive Video Metadata")
    connect(conns, "Get Drive Video Metadata", "Has Thumbnail for Check?")
    connect(conns, "Has Thumbnail for Check?", "Get Drive Thumb Metadata", src_idx=0)
    connect(conns, "Has Thumbnail for Check?", "Classify Short vs Normal", src_idx=1)
    connect(conns, "Get Drive Thumb Metadata", "Classify Short vs Normal")
    connect(conns, "Classify Short vs Normal", "Get Existing Rows for Date")
    connect(conns, "Get Existing Rows for Date", "Filter Active Slot Rows")
    connect(conns, "Filter Active Slot Rows", "Aggregate Context for AI")
    connect(conns, "Aggregate Context for AI", "AI Metadata & Conflict Agent")
    connect(conns, "Groq Chat Model", "AI Metadata & Conflict Agent", src_type="ai_languageModel")
    connect(conns, "Think Tool", "AI Metadata & Conflict Agent", src_type="ai_tool")
    connect(conns, "Structured Output Parser", "AI Metadata & Conflict Agent", src_type="ai_outputParser")
    connect(conns, "AI Metadata & Conflict Agent", "Normalize AI Output")
    connect(conns, "Normalize AI Output", "Route by Decision")
    connect(conns, "Route by Decision", "Insert Queued Row", src_idx=0)
    connect(conns, "Insert Queued Row", "Pass Ready Item to Publisher")
    # Wire Lane 1 READY directly into Lane 2 Publisher Entry!
    connect(conns, "Pass Ready Item to Publisher", "Publisher Entry")
    connect(conns, "Route by Decision", "Insert Doubt Row", src_idx=1)
    connect(conns, "Insert Doubt Row", "Telegram: Doubt Alert")
    connect(conns, "Route by Decision", "Insert New Candidate Row", src_idx=2)
    connect(conns, "Insert New Candidate Row", "Check Waiting Conflict Exists")
    connect(conns, "Check Waiting Conflict Exists", "If Row Does Not Exist")
    connect(conns, "If Row Does Not Exist", "Create Pending Conflict", src_idx=0)
    connect(conns, "If Row Does Not Exist", "Skip Duplicate Conflict Alert", src_idx=1)
    connect(conns, "Create Pending Conflict", "Telegram Conflict Buttons")
    connect(conns, "Telegram Conflict Buttons", "Save Conflict Message ID")

    # =========================================================================
    # LANE 2 — WF2: SHARED YOUTUBE PUBLISHER LANE (No sub-workflow call!)
    # Sticky: y = 1710..1850 | Upper thumb: y = 1920 | Main: y = 2120
    # Lower error branch: y = 2340 (bottom 2480)
    # =========================================================================
    nodes.append(
        sticky(
            "Lane 2 - WF2 Shared Publisher",
            "## LANE 2: WF2 — Shared YouTube Publisher Lane (No Sub-Workflow!)\n"
            "Receives items directly from **Lane 1 (`READY`)** AND **Lane 3 (`Winner / Runner-Up`)** via `Publisher Entry`.\n"
            "Uses `SplitInBatches (1)` so multiple items from a conflict upload safely one at a time.",
            0, 1710, 1140, 140, 4,
        )
    )
    nodes.append(
        sticky(
            "Lane 2 - Late-2026 API Rules",
            "## YouTube API & Thumbnail Rules\n"
            "- Explicit `paidProductPlacementDetails: { hasPaidProductPlacement: false }` (required since Nov 16, 2026).\n"
            "- Format-aware wait: `60s` (`normal`) vs `180s` (`short`/`unknown`). Thumbnail fail -> `failed_needs_review` (upload still succeeds!).\n"
            "- HTTP `429 RESOURCE_EXHAUSTED` / `403 quotaExceeded` alert immediately with **NO blind retry**.",
            1200, 1710, 920, 140, 3,
        )
    )

    prep_pub_js = r"""const item = $input.first().json || {};

function stripUnsafe(s) {
  return String(s || '')
    .replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F]/g, '')
    .replace(/[<>]/g, '')
    .trim();
}
function truncateCodePoints(s, maxCp) {
  const arr = Array.from(s);
  return arr.length > maxCp ? arr.slice(0, maxCp).join('') : s;
}
function truncateUtf8Bytes(s, maxBytes) {
  if (Buffer.byteLength(s, 'utf8') <= maxBytes) return s;
  let out = '';
  for (const ch of s) {
    if (Buffer.byteLength(out + ch, 'utf8') > maxBytes) break;
    out += ch;
  }
  return out;
}

const title = truncateCodePoints(stripUnsafe(item.title || 'Untitled Upload'), 100);
const description = truncateUtf8Bytes(stripUnsafe(item.description || ''), 5000);
const rawTags = stripUnsafe(item.tags_csv || '')
  .split(',')
  .map(t => t.replace(/^#+/, '').trim())
  .filter(Boolean);

const dedupTags = [];
let totalLen = 0;
for (const tag of rawTags) {
  if (dedupTags.some(x => x.toLowerCase() === tag.toLowerCase())) continue;
  const addLen = dedupTags.length ? tag.length + 1 : tag.length;
  if (totalLen + addLen > 500) break;
  dedupTags.push(tag);
  totalLen += addLen;
}

const publishMode = item.publish_mode === 'public_now' || !item.publish_at_iso ? 'public_now' : 'scheduled';
const statusObj = {
  privacyStatus: publishMode === 'public_now' ? 'public' : 'private',
  selfDeclaredMadeForKids: false,
};
if (publishMode === 'scheduled' && item.publish_at_iso) {
  statusObj.publishAt = String(item.publish_at_iso);
}

const videoFormat = String(item.video_format || 'unknown');
const recommendedUrlPrefix = videoFormat === 'short' ? 'https://youtube.com/shorts/' : 'https://youtu.be/';

return [{
  json: {
    submission_id: String(item.submission_id || ''),
    target_date: String(item.target_date || ''),
    target_time: String(item.target_time || ''),
    publish_at_iso: publishMode === 'scheduled' ? String(item.publish_at_iso || '') : '',
    publish_mode: publishMode,
    final_status: publishMode === 'public_now' ? 'published' : 'scheduled',
    title,
    description,
    tags_csv: dedupTags.join(','),
    video_file_id: String(item.video_file_id || ''),
    thumb_file_id: String(item.thumb_file_id || ''),
    uploader: String(item.uploader || 'Unknown'),
    created_at: item.created_at || new Date().toISOString(),
    video_format: videoFormat,
    duration_sec: String(item.duration_sec || ''),
    resolution: String(item.resolution || ''),
    format_warnings: String(item.format_warnings || ''),
    format_badge: String(item.format_badge || (videoFormat === 'short' ? '[SHORT]' : videoFormat === 'normal' ? '[VIDEO]' : '[FORMAT CHECK]')),
    recommended_url_prefix: recommendedUrlPrefix,
    thumbnail_orientation_note: String(item.thumbnail_orientation_note || ''),
    GROUP_CHAT_ID: String(item.GROUP_CHAT_ID || 'REPLACE_WITH_GROUP_CHAT_ID'),
    POSTED_FOLDER_ID: String(item.POSTED_FOLDER_ID || 'REPLACE_WITH_POSTED_FOLDER_ID'),
    DEFAULT_TIMEZONE: String(item.DEFAULT_TIMEZONE || 'Asia/Kolkata'),
    DEFAULT_CATEGORY_ID: String(item.DEFAULT_CATEGORY_ID || '22'),
    yt_metadata: {
      snippet: {
        title,
        description,
        tags: dedupTags,
        categoryId: String(item.DEFAULT_CATEGORY_ID || '22'),
      },
      status: statusObj,
      paidProductPlacementDetails: { hasPaidProductPlacement: false },
    },
  }
}];"""

    restore_vid_js = r"""const headers = $input.first().json.headers || {};
const uploadUrl = headers.location || headers.Location || '';
if (!uploadUrl) {
  throw new Error('YouTube resumable upload session did not return a Location header.');
}
const payload = $('Prepare Upload Payload').last().json;
const bin = $('Download Video from Drive').last().binary || {};
return [{ json: { ...payload, upload_url: uploadUrl }, binary: bin }];"""

    restore_thumb_js = r"""const meta = $('Extract YouTube Video ID').last().json;
const bin = $('Download Thumbnail from Drive').last().binary || {};
return [{ json: { ...meta, _thumb_err: $input.first().json }, binary: bin }];"""

    check_thumb_quota_js = r"""const raw = $input.first().json || {};
const msg = JSON.stringify(raw._thumb_err || raw.error || raw);
const isQuota = /429|RESOURCE_EXHAUSTED|rateLimitExceeded|quotaExceeded/i.test(msg);
return [{ json: { ...raw, is_quota_error: isQuota }, binary: $input.first().binary || {} }];"""

    classify_err_js = r"""const raw = $input.first().json || {};
const errObj = raw.error || raw;
const msg = JSON.stringify(errObj);
const status = String(errObj.httpCode || errObj.status || errObj.statusCode || raw.statusCode || '');
const isQuota =
  status === '429' ||
  /RESOURCE_EXHAUSTED|rateLimitExceeded|quotaExceeded/i.test(msg);

let payload = {};
try { payload = $('Prepare Upload Payload').last().json; } catch (e) {}

const reason = isQuota
  ? 'YouTube API quota / rate limit reached (HTTP 429 RESOURCE_EXHAUSTED or 403 quotaExceeded). Automatic retry skipped.'
  : String(errObj.message || errObj.description || msg).slice(0, 600);

return [{
  json: {
    submission_id: payload.submission_id || '',
    target_date: payload.target_date || '',
    target_time: payload.target_time || '',
    publish_at_iso: payload.publish_at_iso || '',
    title: payload.title || 'Unknown video',
    description: payload.description || '',
    tags_csv: payload.tags_csv || '',
    video_file_id: payload.video_file_id || '',
    thumb_file_id: payload.thumb_file_id || '',
    uploader: payload.uploader || 'Unknown',
    created_at: payload.created_at || new Date().toISOString(),
    video_format: payload.video_format || 'unknown',
    duration_sec: payload.duration_sec || '',
    resolution: payload.resolution || '',
    format_badge: payload.format_badge || '[FORMAT CHECK]',
    thumbnail_status: 'failed_needs_review',
    GROUP_CHAT_ID: payload.GROUP_CHAT_ID || 'REPLACE_WITH_GROUP_CHAT_ID',
    is_quota_error: isQuota,
    error_reason: reason,
  }
}];"""

    nodes.extend([
        noop("Publisher Entry", 0, 2120),
        {
            "parameters": {"batchSize": 1, "options": {}},
            "id": uid("L2.batch"),
            "name": "Process One Video at a Time",
            "type": "n8n-nodes-base.splitInBatches",
            "typeVersion": 3,
            "position": [260, 2120],
        },
        noop("Publisher Batch Done", 520, 2340),
        code_node("Prepare Upload Payload", prep_pub_js, 520, 2120),
        {
            "parameters": {
                "operation": "download",
                "fileId": {"__rl": True, "mode": "id", "value": "={{ $json.video_file_id }}"},
                "options": {"binaryPropertyName": "data"},
            },
            "id": uid("L2.dl_video"),
            "name": "Download Video from Drive",
            "type": "n8n-nodes-base.googleDrive",
            "typeVersion": 3,
            "position": [780, 2120],
            "onError": "continueErrorOutput",
            "credentials": {
                "googleDriveOAuth2Api": {"id": "", "name": "Google Drive OAuth2 API (REPLACE)"}
            },
        },
        {
            "parameters": {
                "method": "POST",
                "url": "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status,paidProductPlacementDetails",
                "authentication": "predefinedCredentialType",
                "nodeCredentialType": "youTubeOAuth2Api",
                "sendHeaders": True,
                "headerParameters": {
                    "parameters": [
                        {"name": "Content-Type", "value": "application/json; charset=UTF-8"},
                        {
                            "name": "X-Upload-Content-Type",
                            "value": "={{ $('Download Video from Drive').last().binary.data.mimeType || 'video/mp4' }}",
                        },
                    ]
                },
                "sendBody": True,
                "specifyBody": "json",
                "jsonBody": "={{ JSON.stringify($('Prepare Upload Payload').last().json.yt_metadata) }}",
                "options": {"response": {"response": {"fullResponse": True, "neverError": False}}},
            },
            "id": uid("L2.init_yt"),
            "name": "Init YouTube Resumable Upload",
            "type": "n8n-nodes-base.httpRequest",
            "typeVersion": 4.2,
            "position": [1040, 2120],
            "onError": "continueErrorOutput",
            "credentials": {
                "youTubeOAuth2Api": {"id": "", "name": "YouTube OAuth2 API (REPLACE)"}
            },
        },
        code_node("Restore Video Binary", restore_vid_js, 1300, 2120),
        {
            "parameters": {
                "method": "PUT",
                "url": "={{ $json.upload_url }}",
                "authentication": "predefinedCredentialType",
                "nodeCredentialType": "youTubeOAuth2Api",
                "sendBody": True,
                "contentType": "binaryData",
                "inputDataFieldName": "data",
                "options": {},
            },
            "id": uid("L2.put_yt"),
            "name": "Upload Video Binary to YouTube",
            "type": "n8n-nodes-base.httpRequest",
            "typeVersion": 4.2,
            "position": [1560, 2120],
            "onError": "continueErrorOutput",
            "credentials": {
                "youTubeOAuth2Api": {"id": "", "name": "YouTube OAuth2 API (REPLACE)"}
            },
        },
        set_node(
            "Extract YouTube Video ID",
            [
                ("youtube_video_id", "={{ $json.id }}", "string"),
                ("submission_id", "={{ $('Prepare Upload Payload').last().json.submission_id }}", "string"),
                ("target_date", "={{ $('Prepare Upload Payload').last().json.target_date }}", "string"),
                ("target_time", "={{ $('Prepare Upload Payload').last().json.target_time }}", "string"),
                ("publish_at_iso", "={{ $('Prepare Upload Payload').last().json.publish_at_iso }}", "string"),
                ("publish_mode", "={{ $('Prepare Upload Payload').last().json.publish_mode }}", "string"),
                ("final_status", "={{ $('Prepare Upload Payload').last().json.final_status }}", "string"),
                ("title", "={{ $('Prepare Upload Payload').last().json.title }}", "string"),
                ("description", "={{ $('Prepare Upload Payload').last().json.description }}", "string"),
                ("tags_csv", "={{ $('Prepare Upload Payload').last().json.tags_csv }}", "string"),
                ("video_file_id", "={{ $('Prepare Upload Payload').last().json.video_file_id }}", "string"),
                ("thumb_file_id", "={{ $('Prepare Upload Payload').last().json.thumb_file_id }}", "string"),
                ("uploader", "={{ $('Prepare Upload Payload').last().json.uploader }}", "string"),
                ("created_at", "={{ $('Prepare Upload Payload').last().json.created_at }}", "string"),
                ("video_format", "={{ $('Prepare Upload Payload').last().json.video_format }}", "string"),
                ("duration_sec", "={{ $('Prepare Upload Payload').last().json.duration_sec }}", "string"),
                ("resolution", "={{ $('Prepare Upload Payload').last().json.resolution }}", "string"),
                ("format_warnings", "={{ $('Prepare Upload Payload').last().json.format_warnings }}", "string"),
                ("format_badge", "={{ $('Prepare Upload Payload').last().json.format_badge }}", "string"),
                ("recommended_url_prefix", "={{ $('Prepare Upload Payload').last().json.recommended_url_prefix }}", "string"),
                ("thumbnail_orientation_note", "={{ $('Prepare Upload Payload').last().json.thumbnail_orientation_note }}", "string"),
                ("GROUP_CHAT_ID", "={{ $('Prepare Upload Payload').last().json.GROUP_CHAT_ID }}", "string"),
                ("POSTED_FOLDER_ID", "={{ $('Prepare Upload Payload').last().json.POSTED_FOLDER_ID }}", "string"),
            ],
            1820, 2120, keep_other=False,
        ),
        if_node(
            "Has Custom Thumbnail?",
            "={{ $json.thumb_file_id }}",
            "",
            {"type": "string", "operation": "notEmpty", "singleValue": True},
            2080, 2120,
        ),
        # No thumbnail -> set skipped_none
        set_node("Thumb Status: Skipped", [("thumbnail_status", "skipped_none", "string")], 2340, 2340, keep_other=True),
        # Yes thumbnail -> format-aware wait (60s normal vs 180s short/unknown)
        if_node(
            "Is Normal Video Format?",
            "={{ $json.video_format }}",
            "normal",
            {"type": "string", "operation": "equals"},
            2340, 1920,
        ),
        {
            "parameters": {"amount": 60, "unit": "seconds"},
            "id": uid("L2.wait_60"),
            "name": "Wait 60s (Normal)",
            "type": "n8n-nodes-base.wait",
            "typeVersion": 1.1,
            "position": [2600, 1920],
            "webhookId": uid("L2.wait_60.wh"),
        },
        {
            "parameters": {"amount": 180, "unit": "seconds"},
            "id": uid("L2.wait_180"),
            "name": "Wait 180s (Short/Unknown)",
            "type": "n8n-nodes-base.wait",
            "typeVersion": 1.1,
            "position": [2600, 2120],
            "webhookId": uid("L2.wait_180.wh"),
        },
        {
            "parameters": {
                "operation": "download",
                "fileId": {"__rl": True, "mode": "id", "value": "={{ $('Extract YouTube Video ID').last().json.thumb_file_id }}"},
                "options": {"binaryPropertyName": "thumb"},
            },
            "id": uid("L2.dl_thumb"),
            "name": "Download Thumbnail from Drive",
            "type": "n8n-nodes-base.googleDrive",
            "typeVersion": 3,
            "position": [2860, 1920],
            "onError": "continueErrorOutput",
            "credentials": {
                "googleDriveOAuth2Api": {"id": "", "name": "Google Drive OAuth2 API (REPLACE)"}
            },
        },
        {
            "parameters": {
                "method": "POST",
                "url": "=https://youtube.googleapis.com/upload/youtube/v3/thumbnails/set?videoId={{ $('Extract YouTube Video ID').last().json.youtube_video_id }}&uploadType=media",
                "authentication": "predefinedCredentialType",
                "nodeCredentialType": "youTubeOAuth2Api",
                "sendBody": True,
                "contentType": "binaryData",
                "inputDataFieldName": "thumb",
                "options": {},
            },
            "id": uid("L2.thumb_1"),
            "name": "Upload Thumbnail (Attempt 1)",
            "type": "n8n-nodes-base.httpRequest",
            "typeVersion": 4.2,
            "position": [3120, 1920],
            "onError": "continueErrorOutput",
            "credentials": {
                "youTubeOAuth2Api": {"id": "", "name": "YouTube OAuth2 API (REPLACE)"}
            },
        },
        set_node("Thumb Status: Attached", [("thumbnail_status", "attached", "string")], 3380, 2120, keep_other=False),
        code_node("Restore Thumbnail Binary", restore_thumb_js, 3380, 1920),
        code_node("Check Thumb Quota Error", check_thumb_quota_js, 3640, 1920),
        if_node(
            "Thumb Retry Allowed?",
            "={{ $json.is_quota_error }}",
            "={{ false }}",
            {"type": "boolean", "operation": "equals"},
            3900, 1920,
        ),
        {
            "parameters": {"amount": 60, "unit": "seconds"},
            "id": uid("L2.wait_thumb_retry"),
            "name": "Wait 60s Before Thumb Retry",
            "type": "n8n-nodes-base.wait",
            "typeVersion": 1.1,
            "position": [4160, 1920],
            "webhookId": uid("L2.wait_thumb_retry.wh"),
        },
        {
            "parameters": {
                "method": "POST",
                "url": "=https://youtube.googleapis.com/upload/youtube/v3/thumbnails/set?videoId={{ $('Extract YouTube Video ID').last().json.youtube_video_id }}&uploadType=media",
                "authentication": "predefinedCredentialType",
                "nodeCredentialType": "youTubeOAuth2Api",
                "sendBody": True,
                "contentType": "binaryData",
                "inputDataFieldName": "thumb",
                "options": {},
            },
            "id": uid("L2.thumb_2"),
            "name": "Upload Thumbnail (Retry 1)",
            "type": "n8n-nodes-base.httpRequest",
            "typeVersion": 4.2,
            "position": [4420, 1920],
            "onError": "continueErrorOutput",
            "credentials": {
                "youTubeOAuth2Api": {"id": "", "name": "YouTube OAuth2 API (REPLACE)"}
            },
        },
        set_node("Thumb Status: Failed Review", [("thumbnail_status", "failed_needs_review", "string")], 4680, 1920, keep_other=False),
        # Upsert scheduled_videos (uses $json.thumbnail_status!)
        dt_upsert(
            "Upsert Scheduled Video Row",
            "scheduled_videos",
            [("submission_id", "eq", "={{ $('Extract YouTube Video ID').last().json.submission_id }}")],
            {
                "submission_id": "={{ $('Extract YouTube Video ID').last().json.submission_id }}",
                "target_date": "={{ $('Extract YouTube Video ID').last().json.target_date }}",
                "target_time": "={{ $('Extract YouTube Video ID').last().json.target_time }}",
                "publish_at_iso": "={{ $('Extract YouTube Video ID').last().json.publish_at_iso }}",
                "title": "={{ $('Extract YouTube Video ID').last().json.title }}",
                "description": "={{ $('Extract YouTube Video ID').last().json.description }}",
                "tags_csv": "={{ $('Extract YouTube Video ID').last().json.tags_csv }}",
                "video_file_id": "={{ $('Extract YouTube Video ID').last().json.video_file_id }}",
                "thumb_file_id": "={{ $('Extract YouTube Video ID').last().json.thumb_file_id }}",
                "uploader": "={{ $('Extract YouTube Video ID').last().json.uploader }}",
                "status": "={{ $('Extract YouTube Video ID').last().json.final_status }}",
                "youtube_video_id": "={{ $('Extract YouTube Video ID').last().json.youtube_video_id }}",
                "created_at": "={{ $('Extract YouTube Video ID').last().json.created_at }}",
                "video_format": "={{ $('Extract YouTube Video ID').last().json.video_format }}",
                "duration_sec": "={{ $('Extract YouTube Video ID').last().json.duration_sec }}",
                "resolution": "={{ $('Extract YouTube Video ID').last().json.resolution }}",
                "thumbnail_status": "={{ $json.thumbnail_status || 'skipped_none' }}",
            },
            4680, 2120,
        ),
        {
            "parameters": {
                "operation": "move",
                "fileId": {"__rl": True, "mode": "id", "value": "={{ $('Extract YouTube Video ID').last().json.video_file_id }}"},
                "driveId": {"__rl": True, "mode": "list", "value": "My Drive"},
                "folderId": {"__rl": True, "mode": "id", "value": "={{ $('Extract YouTube Video ID').last().json.POSTED_FOLDER_ID }}"},
            },
            "id": uid("L2.move_video"),
            "name": "Move Video to Posted Folder",
            "type": "n8n-nodes-base.googleDrive",
            "typeVersion": 3,
            "position": [4940, 2120],
            "onError": "continueRegularOutput",
            "credentials": {
                "googleDriveOAuth2Api": {"id": "", "name": "Google Drive OAuth2 API (REPLACE)"}
            },
        },
        if_node(
            "Has Thumbnail to Move?",
            "={{ $('Extract YouTube Video ID').last().json.thumb_file_id }}",
            "",
            {"type": "string", "operation": "notEmpty", "singleValue": True},
            5200, 2120,
        ),
        {
            "parameters": {
                "operation": "move",
                "fileId": {"__rl": True, "mode": "id", "value": "={{ $('Extract YouTube Video ID').last().json.thumb_file_id }}"},
                "driveId": {"__rl": True, "mode": "list", "value": "My Drive"},
                "folderId": {"__rl": True, "mode": "id", "value": "={{ $('Extract YouTube Video ID').last().json.POSTED_FOLDER_ID }}"},
            },
            "id": uid("L2.move_thumb"),
            "name": "Move Thumbnail to Posted Folder",
            "type": "n8n-nodes-base.googleDrive",
            "typeVersion": 3,
            "position": [5460, 1920],
            "onError": "continueRegularOutput",
            "credentials": {
                "googleDriveOAuth2Api": {"id": "", "name": "Google Drive OAuth2 API (REPLACE)"}
            },
        },
        telegram_send(
            "Telegram: Scheduled",
            "={{ $('Extract YouTube Video ID').last().json.GROUP_CHAT_ID }}",
            "={{ ($('Extract YouTube Video ID').last().json.final_status === 'published' ? '<b>Went LIVE on YouTube</b> ' : '<b>Scheduled on YouTube</b> ') + $('Extract YouTube Video ID').last().json.format_badge + '\\nTitle: ' + $('Extract YouTube Video ID').last().json.title + '\\nSlot: ' + $('Extract YouTube Video ID').last().json.target_date + ' ' + $('Extract YouTube Video ID').last().json.target_time + ' IST\\nUploader: ' + $('Extract YouTube Video ID').last().json.uploader + '\\nThumbnail: ' + ($('Upsert Scheduled Video Row').last().json.thumbnail_status || 'checked') + '\\nLink: ' + $('Extract YouTube Video ID').last().json.recommended_url_prefix + $('Extract YouTube Video ID').last().json.youtube_video_id + ($('Extract YouTube Video ID').last().json.format_warnings ? '\\nNote: ' + $('Extract YouTube Video ID').last().json.format_warnings : '') }}",
            5720, 2120,
        ),
        # Lower error / quota branch
        code_node("Classify Upload Error", classify_err_js, 1560, 2340),
        dt_upsert(
            "Record Error Status",
            "scheduled_videos",
            [("submission_id", "eq", "={{ $json.submission_id }}")],
            {
                "submission_id": "={{ $json.submission_id }}",
                "target_date": "={{ $json.target_date }}",
                "target_time": "={{ $json.target_time }}",
                "publish_at_iso": "={{ $json.publish_at_iso }}",
                "title": "={{ $json.title }}",
                "description": "={{ $json.description }}",
                "tags_csv": "={{ $json.tags_csv }}",
                "video_file_id": "={{ $json.video_file_id }}",
                "thumb_file_id": "={{ $json.thumb_file_id }}",
                "uploader": "={{ $json.uploader }}",
                "status": "error",
                "youtube_video_id": "",
                "created_at": "={{ $json.created_at }}",
                "video_format": "={{ $json.video_format }}",
                "duration_sec": "={{ $json.duration_sec }}",
                "resolution": "={{ $json.resolution }}",
                "thumbnail_status": "={{ $json.thumbnail_status }}",
            },
            1820, 2340,
        ),
        telegram_send(
            "Telegram Upload Error Alert",
            "={{ $('Classify Upload Error').last().json.GROUP_CHAT_ID }}",
            "={{ ($('Classify Upload Error').last().json.is_quota_error ? '<b>QUOTA ALERT — Upload Paused (No Retry)</b> ' : '<b>YouTube Upload Error</b> ') + $('Classify Upload Error').last().json.format_badge + '\\nSubmission: ' + $('Classify Upload Error').last().json.submission_id + '\\nTitle: ' + $('Classify Upload Error').last().json.title + '\\nSlot: ' + $('Classify Upload Error').last().json.target_date + ' ' + $('Classify Upload Error').last().json.target_time + ' IST\\nReason: ' + $('Classify Upload Error').last().json.error_reason }}",
            2080, 2340,
        ),
    ])

    connect(conns, "Publisher Entry", "Process One Video at a Time")
    connect(conns, "Process One Video at a Time", "Publisher Batch Done", src_idx=0)
    connect(conns, "Process One Video at a Time", "Prepare Upload Payload", src_idx=1)
    connect(conns, "Prepare Upload Payload", "Download Video from Drive")
    connect(conns, "Download Video from Drive", "Init YouTube Resumable Upload", src_idx=0)
    connect(conns, "Download Video from Drive", "Classify Upload Error", src_idx=1)
    connect(conns, "Init YouTube Resumable Upload", "Restore Video Binary", src_idx=0)
    connect(conns, "Init YouTube Resumable Upload", "Classify Upload Error", src_idx=1)
    connect(conns, "Restore Video Binary", "Upload Video Binary to YouTube")
    connect(conns, "Upload Video Binary to YouTube", "Extract YouTube Video ID", src_idx=0)
    connect(conns, "Upload Video Binary to YouTube", "Classify Upload Error", src_idx=1)
    connect(conns, "Extract YouTube Video ID", "Has Custom Thumbnail?")
    connect(conns, "Has Custom Thumbnail?", "Is Normal Video Format?", src_idx=0)
    connect(conns, "Has Custom Thumbnail?", "Thumb Status: Skipped", src_idx=1)
    connect(conns, "Thumb Status: Skipped", "Upsert Scheduled Video Row")
    connect(conns, "Is Normal Video Format?", "Wait 60s (Normal)", src_idx=0)
    connect(conns, "Is Normal Video Format?", "Wait 180s (Short/Unknown)", src_idx=1)
    connect(conns, "Wait 60s (Normal)", "Download Thumbnail from Drive")
    connect(conns, "Wait 180s (Short/Unknown)", "Download Thumbnail from Drive")
    connect(conns, "Download Thumbnail from Drive", "Upload Thumbnail (Attempt 1)", src_idx=0)
    connect(conns, "Download Thumbnail from Drive", "Thumb Status: Failed Review", src_idx=1)
    connect(conns, "Upload Thumbnail (Attempt 1)", "Thumb Status: Attached", src_idx=0)
    connect(conns, "Upload Thumbnail (Attempt 1)", "Restore Thumbnail Binary", src_idx=1)
    connect(conns, "Thumb Status: Attached", "Upsert Scheduled Video Row")
    connect(conns, "Restore Thumbnail Binary", "Check Thumb Quota Error")
    connect(conns, "Check Thumb Quota Error", "Thumb Retry Allowed?")
    connect(conns, "Thumb Retry Allowed?", "Wait 60s Before Thumb Retry", src_idx=0)
    connect(conns, "Thumb Retry Allowed?", "Thumb Status: Failed Review", src_idx=1)
    connect(conns, "Wait 60s Before Thumb Retry", "Upload Thumbnail (Retry 1)")
    connect(conns, "Upload Thumbnail (Retry 1)", "Thumb Status: Attached", src_idx=0)
    connect(conns, "Upload Thumbnail (Retry 1)", "Thumb Status: Failed Review", src_idx=1)
    connect(conns, "Thumb Status: Failed Review", "Upsert Scheduled Video Row")
    connect(conns, "Upsert Scheduled Video Row", "Move Video to Posted Folder")
    connect(conns, "Move Video to Posted Folder", "Has Thumbnail to Move?")
    connect(conns, "Has Thumbnail to Move?", "Move Thumbnail to Posted Folder", src_idx=0)
    connect(conns, "Has Thumbnail to Move?", "Telegram: Scheduled", src_idx=1)
    connect(conns, "Move Thumbnail to Posted Folder", "Telegram: Scheduled")
    connect(conns, "Telegram: Scheduled", "Process One Video at a Time")
    connect(conns, "Classify Upload Error", "Record Error Status")
    connect(conns, "Record Error Status", "Telegram Upload Error Alert")
    connect(conns, "Telegram Upload Error Alert", "Process One Video at a Time")

    # =========================================================================
    # LANE 3 — WF3: TELEGRAM CONFLICT RESOLVER (Single Telegram Trigger!)
    # Sticky: y = 2740..2880 | Upper: y = 2940 | Main: y = 3140
    # Lower: y = 3360 (bottom 3500)
    # =========================================================================
    nodes.append(
        sticky(
            "Lane 3 - WF3 Conflict Resolver",
            "## LANE 3: WF3 — Telegram Conflict Resolver (ONLY Telegram Trigger!)\n"
            "Telegram allows only **one** webhook per bot. Deduplicates via `tg_seen_updates`, checks `ADMIN_USER_IDS`, atomically locks `waiting` → `resolved`, shifts runner-up +1 day at same time, updates already-uploaded displaced rows (no double upload!), and wires unuploaded video(s) directly to **Lane 2 `Publisher Entry`**.",
            0, 2740, 1280, 140, 4,
        )
    )

    parse_cb_js = r"""const upd = $('Telegram Callback Trigger').first().json || {};
const cb = upd.callback_query || {};
const cfg = $('WF3 Config').first().json;

const updateId = String(upd.update_id || cb.id || '');
const queryId = String(cb.id || '');
const fromId = String((cb.from && cb.from.id) || '');
const fromName = String((cb.from && (cb.from.username ? '@' + cb.from.username : cb.from.first_name)) || fromId);
const chatId = String((cb.message && cb.message.chat && cb.message.chat.id) || cfg.GROUP_CHAT_ID);
const messageId = Number((cb.message && cb.message.message_id) || 0);
const data = String(cb.data || '');

const m = data.match(/^pick:(old|new):([A-Za-z0-9_-]{1,50})$/);
const choice = m ? m[1] : '';
const conflictId = m ? m[2] : '';

const admins = String(cfg.ADMIN_USER_IDS || '')
  .split(',')
  .map(s => s.trim())
  .filter(Boolean);
const isAdmin = Boolean(fromId && admins.includes(fromId));

return [{
  json: {
    update_id: updateId,
    query_id: queryId,
    from_id: fromId,
    from_name: fromName,
    chat_id: chatId,
    message_id: messageId,
    callback_data: data,
    choice,
    conflict_id: conflictId,
    valid_payload: Boolean(m),
    is_admin: isAdmin,
  }
}];"""

    pick_shift_js = r"""const rows = $input.all().map(i => i.json).filter(r => r && r.submission_id);
const cb = $('Parse Callback & Admin Check').first().json;
const conflict = $('Get Pending Conflict').first().json;
const cfg = $('WF3 Config').first().json;

let ids = { old_id: '', new_id: '' };
try { ids = JSON.parse(conflict.candidate_ids_json || '{}'); } catch (e) {}

const oldRow = rows.find(r => r.submission_id === ids.old_id);
const newRow = rows.find(r => r.submission_id === ids.new_id);

const winner = cb.choice === 'old' ? oldRow : newRow;
const runnerUp = cb.choice === 'old' ? newRow : oldRow;

if (!winner || !runnerUp) {
  throw new Error('Could not locate both conflicting submissions in scheduled_videos.');
}

const activeStatuses = new Set(['queued', 'conflict', 'scheduled', 'published']);
const occupied = new Set(
  rows
    .filter(r => activeStatuses.has(String(r.status || '').toLowerCase()))
    .map(r => `${r.target_date}|${r.target_time}`)
);
occupied.add(`${conflict.target_date}|${conflict.target_time}`);

function nextOpenDaySameTime(dateStr, timeStr) {
  const base = new Date(`${dateStr}T00:00:00Z`);
  const pad = n => String(n).padStart(2, '0');
  for (let d = 1; d <= 365; d++) {
    const dt = new Date(base.getTime() + d * 86400000);
    const cand = `${dt.getUTCFullYear()}-${pad(dt.getUTCMonth() + 1)}-${pad(dt.getUTCDate())}`;
    if (!occupied.has(`${cand}|${timeStr}`)) return cand;
  }
  throw new Error('No open slot found in next 365 days.');
}

function badgeFor(r) {
  const fmt = String(r.video_format || 'unknown');
  const dur = r.duration_sec ? Number(r.duration_sec) : null;
  const lbl = dur !== null && !isNaN(dur)
    ? `${Math.floor(Math.round(dur) / 60)}:${String(Math.round(dur) % 60).padStart(2, '0')}`
    : '';
  if (fmt === 'short') return `[SHORT${lbl ? ' • ' + lbl : ''}]`;
  if (fmt === 'normal') return `[VIDEO${lbl ? ' • ' + lbl : ''}]`;
  return `[FORMAT CHECK${lbl ? ' • ' + lbl : ''}]`;
}

const nowMs = Date.now();
const winIso = `${conflict.target_date}T${conflict.target_time}:00+05:30`;
const winMode = Date.parse(winIso) <= nowMs ? 'public_now' : 'scheduled';
const shiftedDate = nextOpenDaySameTime(conflict.target_date, conflict.target_time);
const shiftedIso = `${shiftedDate}T${conflict.target_time}:00+05:30`;

const winNeedsUpload = !winner.youtube_video_id;
const runNeedsUpload = !runnerUp.youtube_video_id;
const winBadge = badgeFor(winner);
const runBadge = badgeFor(runnerUp);
const alreadyNote = (!winNeedsUpload || !runNeedsUpload)
  ? '\nNote: Already-uploaded video was NOT re-uploaded (quota protected). Update publishAt in YouTube Studio if its slot shifted.'
  : '';

const summary =
  `Winner: ${winBadge} ${winner.title} -> ${conflict.target_date} ${conflict.target_time} IST\n` +
  `Shifted: ${runBadge} ${runnerUp.title} -> ${shiftedDate} ${conflict.target_time} IST${alreadyNote}`;

function pack(row, role, needsUpload, tDate, tTime, mode, pIso) {
  const fmt = String(row.video_format || 'unknown');
  return {
    json: {
      role,
      needs_upload: needsUpload,
      submission_id: row.submission_id,
      target_date: tDate,
      target_time: tTime,
      publish_mode: mode,
      publish_at_iso: pIso,
      title: row.title,
      description: row.description,
      tags_csv: row.tags_csv,
      video_file_id: row.video_file_id,
      thumb_file_id: row.thumb_file_id,
      uploader: row.uploader,
      created_at: row.created_at || new Date().toISOString(),
      video_format: fmt,
      duration_sec: String(row.duration_sec || ''),
      resolution: String(row.resolution || ''),
      format_warnings: '',
      format_badge: badgeFor(row),
      recommended_url_prefix: fmt === 'short' ? 'https://youtube.com/shorts/' : 'https://youtu.be/',
      thumbnail_orientation_note: '',
      GROUP_CHAT_ID: cfg.GROUP_CHAT_ID,
      POSTED_FOLDER_ID: cfg.POSTED_FOLDER_ID,
      DEFAULT_TIMEZONE: cfg.DEFAULT_TIMEZONE,
      DEFAULT_CATEGORY_ID: cfg.DEFAULT_CATEGORY_ID,
      resolved_summary: summary,
    }
  };
}

return [
  pack(winner, 'winner', winNeedsUpload, conflict.target_date, conflict.target_time, winMode, winMode === 'scheduled' ? winIso : ''),
  pack(runnerUp, 'runner_up', runNeedsUpload, shiftedDate, conflict.target_time, 'scheduled', shiftedIso),
];"""

    nodes.extend([
        {
            "parameters": {"updates": ["callback_query"], "additionalFields": {}},
            "id": uid("L3.tg_trigger"),
            "name": "Telegram Callback Trigger",
            "type": "n8n-nodes-base.telegramTrigger",
            "typeVersion": 1.2,
            "position": [0, 3140],
            "webhookId": uid("L3.tg_trigger.wh"),
            "credentials": {
                "telegramApi": {"id": "", "name": "Telegram Bot API (REPLACE)"}
            },
        },
        set_node(
            "WF3 Config",
            [
                ("GROUP_CHAT_ID", "REPLACE_WITH_GROUP_CHAT_ID", "string"),
                ("ADMIN_USER_IDS", "REPLACE_WITH_ADMIN_IDS_CSV", "string"),
                ("POSTED_FOLDER_ID", "REPLACE_WITH_POSTED_FOLDER_ID", "string"),
                ("DEFAULT_TIMEZONE", "Asia/Kolkata", "string"),
                ("DEFAULT_CATEGORY_ID", "22", "string"),
            ],
            260, 3140, keep_other=True,
        ),
        code_node("Parse Callback & Admin Check", parse_cb_js, 520, 3140),
        dt_get(
            "Check Seen Update ID",
            "tg_seen_updates",
            [("update_id", "eq", "={{ $json.update_id }}")],
            780, 3140, return_all=False, always_output=True,
        ),
        if_node(
            "Is New Update?",
            "={{ $json.update_id || '' }}",
            "",
            {"type": "string", "operation": "empty", "singleValue": True},
            1040, 3140,
        ),
        noop("Ignore Duplicate Update", 1300, 2940),
        dt_insert(
            "Record Seen Update ID",
            "tg_seen_updates",
            {"update_id": "={{ $('Parse Callback & Admin Check').first().json.update_id }}"},
            1300, 3140,
        ),
        if_node(
            "Is Authorized Admin?",
            "={{ $('Parse Callback & Admin Check').first().json.is_admin }}",
            "={{ true }}",
            {"type": "boolean", "operation": "equals"},
            1560, 3140,
        ),
        {
            "parameters": {
                "resource": "callback",
                "operation": "answerQuery",
                "queryId": "={{ $('Parse Callback & Admin Check').first().json.query_id }}",
                "additionalFields": {
                    "show_alert": True,
                    "text": "Only authorized admins can resolve schedule conflicts.",
                },
            },
            "id": uid("L3.ans_unauth"),
            "name": "Answer Unauthorized Tap",
            "type": "n8n-nodes-base.telegram",
            "typeVersion": 1.2,
            "position": [1820, 3360],
            "credentials": {
                "telegramApi": {"id": "", "name": "Telegram Bot API (REPLACE)"}
            },
        },
        {
            "parameters": {
                "resource": "callback",
                "operation": "answerQuery",
                "queryId": "={{ $('Parse Callback & Admin Check').first().json.query_id }}",
                "additionalFields": {"show_alert": False, "text": "Processing decision..."},
            },
            "id": uid("L3.ans_ok"),
            "name": "Answer Callback Spinner",
            "type": "n8n-nodes-base.telegram",
            "typeVersion": 1.2,
            "position": [1820, 3140],
            "credentials": {
                "telegramApi": {"id": "", "name": "Telegram Bot API (REPLACE)"}
            },
        },
        dt_get(
            "Get Pending Conflict",
            "pending_conflicts",
            [("conflict_id", "eq", "={{ $('Parse Callback & Admin Check').first().json.conflict_id }}")],
            2080, 3140, return_all=False, always_output=True,
        ),
        if_node(
            "Is Status Still Waiting?",
            "={{ $json.status || '' }}",
            "waiting",
            {"type": "string", "operation": "equals"},
            2340, 3140,
        ),
        {
            "parameters": {
                "resource": "message",
                "operation": "editMessageText",
                "chatId": "={{ $('Parse Callback & Admin Check').first().json.chat_id }}",
                "messageId": "={{ $('Parse Callback & Admin Check').first().json.message_id }}",
                "text": "={{ 'This conflict was already resolved' + ($json.resolved_by ? ' by ' + $json.resolved_by : '') + '.' }}",
                "replyMarkup": "none",
                "additionalFields": {"parse_mode": "HTML"},
            },
            "id": uid("L3.edit_already"),
            "name": "Edit Already Resolved",
            "type": "n8n-nodes-base.telegram",
            "typeVersion": 1.2,
            "position": [2600, 3360],
            "credentials": {
                "telegramApi": {"id": "", "name": "Telegram Bot API (REPLACE)"}
            },
        },
        dt_update(
            "Lock Conflict as Resolved",
            "pending_conflicts",
            [
                ("conflict_id", "eq", "={{ $('Parse Callback & Admin Check').first().json.conflict_id }}"),
                ("status", "eq", "waiting"),
            ],
            {
                "status": "resolved",
                "resolved_by": "={{ $('Parse Callback & Admin Check').first().json.from_name + ' (' + $('Parse Callback & Admin Check').first().json.from_id + ')' }}",
            },
            2600, 3140,
        ),
        dt_get("Get Scheduled Videos", "scheduled_videos", [], 2860, 3140, return_all=True, always_output=True),
        code_node("Pick Winner & Shift Runner-Up", pick_shift_js, 3120, 3140),
        {
            "parameters": {
                "aggregate": "aggregateAllItemData",
                "destinationFieldName": "decisions",
                "options": {},
            },
            "id": uid("L3.agg_edit"),
            "name": "Aggregate Once for Edit",
            "type": "n8n-nodes-base.aggregate",
            "typeVersion": 1,
            "position": [3380, 2940],
        },
        {
            "parameters": {
                "resource": "message",
                "operation": "editMessageText",
                "chatId": "={{ $('Parse Callback & Admin Check').first().json.chat_id }}",
                "messageId": "={{ $('Parse Callback & Admin Check').first().json.message_id }}",
                "text": "={{ '<b>Conflict Resolved</b>\\nBy: ' + $('Parse Callback & Admin Check').first().json.from_name + '\\nConflict ID: <code>' + $('Parse Callback & Admin Check').first().json.conflict_id + '</code>\\n\\n' + $('Pick Winner & Shift Runner-Up').first().json.resolved_summary }}",
                "replyMarkup": "none",
                "additionalFields": {"parse_mode": "HTML"},
            },
            "id": uid("L3.edit_done"),
            "name": "Edit Original Telegram Message",
            "type": "n8n-nodes-base.telegram",
            "typeVersion": 1.2,
            "position": [3640, 2940],
            "credentials": {
                "telegramApi": {"id": "", "name": "Telegram Bot API (REPLACE)"}
            },
        },
        if_node(
            "Needs YouTube Upload?",
            "={{ $json.needs_upload }}",
            "={{ true }}",
            {"type": "boolean", "operation": "equals"},
            3380, 3140,
        ),
        dt_update(
            "Update Already Uploaded Slot",
            "scheduled_videos",
            [("submission_id", "eq", "={{ $json.submission_id }}")],
            {
                "target_date": "={{ $json.target_date }}",
                "target_time": "={{ $json.target_time }}",
                "publish_at_iso": "={{ $json.publish_at_iso }}",
            },
            3640, 3360,
        ),
    ])

    connect(conns, "Telegram Callback Trigger", "WF3 Config")
    connect(conns, "WF3 Config", "Parse Callback & Admin Check")
    connect(conns, "Parse Callback & Admin Check", "Check Seen Update ID")
    connect(conns, "Check Seen Update ID", "Is New Update?")
    connect(conns, "Is New Update?", "Record Seen Update ID", src_idx=0)
    connect(conns, "Is New Update?", "Ignore Duplicate Update", src_idx=1)
    connect(conns, "Record Seen Update ID", "Is Authorized Admin?")
    connect(conns, "Is Authorized Admin?", "Answer Callback Spinner", src_idx=0)
    connect(conns, "Is Authorized Admin?", "Answer Unauthorized Tap", src_idx=1)
    connect(conns, "Answer Callback Spinner", "Get Pending Conflict")
    connect(conns, "Get Pending Conflict", "Is Status Still Waiting?")
    connect(conns, "Is Status Still Waiting?", "Lock Conflict as Resolved", src_idx=0)
    connect(conns, "Is Status Still Waiting?", "Edit Already Resolved", src_idx=1)
    connect(conns, "Lock Conflict as Resolved", "Get Scheduled Videos")
    connect(conns, "Get Scheduled Videos", "Pick Winner & Shift Runner-Up")
    connect(conns, "Pick Winner & Shift Runner-Up", "Aggregate Once for Edit")
    connect(conns, "Aggregate Once for Edit", "Edit Original Telegram Message")
    connect(conns, "Pick Winner & Shift Runner-Up", "Needs YouTube Upload?")
    # Wire unuploaded winner/runner-up directly into Lane 2 Publisher Entry!
    connect(conns, "Needs YouTube Upload?", "Publisher Entry", src_idx=0)
    connect(conns, "Needs YouTube Upload?", "Update Already Uploaded Slot", src_idx=1)

    # =========================================================================
    # LANE 4 — WF4a: LIVE TRACKER & UNRESOLVED CONFLICT REMINDERS
    # Sticky: y = 3760..3890 | Top: y = 3950 | Err: y = 4140 | Bot: y = 4320
    # =========================================================================
    nodes.append(
        sticky(
            "Lane 4 - WF4a Live Tracker",
            "## LANE 4: WF4a — Live Tracker & Unresolved Conflict Reminders (Every 30 min, IST)\n"
            "Top path checks `Check Tracker Cooldown` (6h pause on error using workflow static data), batches up to 50 `scheduled` IDs per `videos.list` (1 unit), resets cooldown on success, announces **LIVE** (`youtube.com/shorts/` vs `youtu.be/`), and alerts **only once** on error via `Set Cooldown & Alert Once`.\n"
            "Bottom path (unaffected by YouTube cooldown) pings Telegram for `waiting` conflicts `< 2 hrs` before slot.",
            0, 3760, 1280, 130, 4,
        )
    )

    check_cooldown_js = r"""// Gates YouTube videos.list polling using workflow static data (persists on active/published runs).
// After an error, pauses polling for 6 hours (TRACKER_COOLDOWN_HOURS) without affecting conflict reminders.
const staticData = $getWorkflowStaticData('global');
const nowMs = Date.now();
const cooldownUntil = Number(staticData.yt_tracker_cooldown_until || 0);

if (cooldownUntil > nowMs) {
  const minsLeft = Math.ceil((cooldownUntil - nowMs) / 60000);
  console.log(`YouTube tracker on cooldown for ${minsLeft} more minute(s). Skipping videos.list poll.`);
  return [];
}

return $input.all();"""

    set_cooldown_js = r"""// Sets a 6-hour pause on YouTube tracker polling and passes ONLY the 1st error to Telegram
// until a subsequent successful videos.list call resets the alert flag.
let cfg = {};
try { cfg = $('WF4a Config').first().json || {}; } catch (e) {}
const COOLDOWN_HOURS = Number(cfg.TRACKER_COOLDOWN_HOURS || 6);

const staticData = $getWorkflowStaticData('global');
const nowMs = Date.now();
const alreadyAlerted = Boolean(staticData.yt_tracker_alerted);

// Extend/set cooldown window on every error
staticData.yt_tracker_cooldown_until = nowMs + COOLDOWN_HOURS * 60 * 60 * 1000;

const raw = $input.first().json || {};
const msg = JSON.stringify(raw);
const isQuota = /quotaexceeded|resource_exhausted|uploadlimitexceeded/i.test(msg);
const isAuth = /\b401\b|invalid_grant|unauthenticated|unauthorized|token expired/i.test(msg);

let error_reason = 'Something unexpected went wrong while checking YouTube.';
let next_step = `Checking is paused for ${COOLDOWN_HOURS} hours, then we will try again automatically.`;
if (isQuota) {
  error_reason = "YouTube's daily limit has been reached.";
  next_step = `Checking is paused for ${COOLDOWN_HOURS} hours to protect your quota. We will try again automatically.`;
} else if (isAuth) {
  error_reason = 'The YouTube connection expired.';
  next_step = `Please ask the admin to reconnect the YouTube account. Checking is paused for ${COOLDOWN_HOURS} hours.`;
}

staticData.yt_tracker_last_error = error_reason;

// Block repeat Telegram pings until a successful videos.list call resets yt_tracker_alerted
if (alreadyAlerted) {
  return [];
}

staticData.yt_tracker_alerted = true;
const cooldownUntilIst = new Date(staticData.yt_tracker_cooldown_until + 5.5 * 3600 * 1000)
  .toISOString()
  .replace('T', ' ')
  .slice(0, 16) + ' IST';

return [{
  json: {
    error_reason,
    next_step,
    cooldown_hours: COOLDOWN_HOURS,
    cooldown_until_ist: cooldownUntilIst,
    is_quota_error: isQuota,
  }
}];"""

    batch_ids_js = r"""const rows = $input.all().map(i => i.json).filter(r => r && r.youtube_video_id);
const chunks = [];
for (let i = 0; i < rows.length; i += 50) {
  const slice = rows.slice(i, i + 50);
  chunks.push({ json: { ids_csv: slice.map(r => r.youtube_video_id).join(',') } });
}
return chunks;"""

    find_live_js = r"""// Reset any active YouTube tracker cooldown / alert flag upon a successful videos.list call
const staticData = $getWorkflowStaticData('global');
if (staticData.yt_tracker_cooldown_until || staticData.yt_tracker_alerted) {
  staticData.yt_tracker_cooldown_until = 0;
  staticData.yt_tracker_alerted = false;
  staticData.yt_tracker_last_error = '';
}

const resp = $input.first().json || {};
const items = Array.isArray(resp.items) ? resp.items : [];
const scheduledRows = $('Get Scheduled Videos (Tracker)').all().map(i => i.json);
const live = [];
for (const v of items) {
  if (v.status && v.status.privacyStatus === 'public') {
    const match = scheduledRows.find(r => r.youtube_video_id === v.id) || {};
    const fmt = String(match.video_format || 'unknown');
    const dur = match.duration_sec ? Number(match.duration_sec) : null;
    const lbl = dur !== null && !isNaN(dur)
      ? `${Math.floor(Math.round(dur) / 60)}:${String(Math.round(dur) % 60).padStart(2, '0')}`
      : '';
    const badge = fmt === 'short'
      ? `Short${lbl ? ' (' + lbl + ')' : ''}`
      : fmt === 'borderline_short'
        ? `Vertical video${lbl ? ' (' + lbl + ')' : ''}`
        : `Video${lbl ? ' (' + lbl + ')' : ''}`;
    const urlPrefix = fmt === 'short' ? 'https://youtube.com/shorts/' : 'https://youtu.be/';
    live.push({
      json: {
        youtube_video_id: v.id,
        submission_id: match.submission_id || '',
        title: (v.snippet && v.snippet.title) || match.title || 'Video',
        uploader: match.uploader || 'Team',
        video_format: fmt,
        format_badge: badge,
        live_url: urlPrefix + v.id,
      }
    });
  }
}
return live;"""

    find_urgent_js = r"""const rows = $input.all().map(i => i.json).filter(r => r && r.conflict_id && r.status === 'waiting');
const windowMin = Number($('WF4a Config').first().json.REMINDER_WINDOW_MINUTES || 120);
const nowMs = Date.now();
const urgent = [];
for (const r of rows) {
  if (!r.target_date || !r.target_time) continue;
  const slotMs = Date.parse(`${r.target_date}T${r.target_time}:00+05:30`);
  if (isNaN(slotMs)) continue;
  const minsLeft = Math.round((slotMs - nowMs) / 60000);
  if (minsLeft > 0 && minsLeft <= windowMin) {
    urgent.push({
      json: {
        conflict_id: r.conflict_id,
        target_date: r.target_date,
        target_time: r.target_time,
        minutes_left: minsLeft,
      }
    });
  }
}
return urgent;"""

    nodes.extend([
        {
            "parameters": {"rule": {"interval": [{"field": "minutes", "minutesInterval": 30}]}},
            "id": uid("L4.sched"),
            "name": "Every 30 Minutes (IST)",
            "type": "n8n-nodes-base.scheduleTrigger",
            "typeVersion": 1.2,
            "position": [0, 3950],
        },
        set_node(
            "WF4a Config",
            [
                ("GROUP_CHAT_ID", "REPLACE_WITH_GROUP_CHAT_ID", "string"),
                ("REMINDER_WINDOW_MINUTES", 120, "number"),
                ("TRACKER_COOLDOWN_HOURS", 6, "number"),
                ("DEFAULT_TIMEZONE", "Asia/Kolkata", "string"),
            ],
            260, 3950, keep_other=False,
        ),
        code_node("Check Tracker Cooldown", check_cooldown_js, 520, 3950),
        dt_get(
            "Get Scheduled Videos (Tracker)",
            "scheduled_videos",
            [("status", "eq", "scheduled")],
            780, 3950, return_all=True, always_output=True,
        ),
        code_node("Batch Video IDs (50 max)", batch_ids_js, 1040, 3950),
        {
            "parameters": {
                "method": "GET",
                "url": "=https://www.googleapis.com/youtube/v3/videos?part=status,snippet&id={{ encodeURIComponent($json.ids_csv) }}",
                "authentication": "predefinedCredentialType",
                "nodeCredentialType": "youTubeOAuth2Api",
                "options": {},
            },
            "id": uid("L4.yt_list"),
            "name": "YouTube videos.list (1 unit)",
            "type": "n8n-nodes-base.httpRequest",
            "typeVersion": 4.2,
            "position": [1300, 3950],
            "onError": "continueErrorOutput",
            "credentials": {
                "youTubeOAuth2Api": {"id": "", "name": "YouTube OAuth2 API (REPLACE)"}
            },
        },
        code_node("Find Newly Public Videos", find_live_js, 1560, 3950),
        dt_update(
            "Mark Video Published",
            "scheduled_videos",
            [("youtube_video_id", "eq", "={{ $json.youtube_video_id }}")],
            {"status": "published"},
            1820, 3950,
        ),
        telegram_send(
            "Telegram: Went LIVE",
            "={{ $('WF4a Config').first().json.GROUP_CHAT_ID }}",
            "={{ '<b>Your video is now LIVE!</b>\\nTitle: ' + $('Find Newly Public Videos').item.json.title + ' (' + $('Find Newly Public Videos').item.json.format_badge + ')\\nBy: ' + $('Find Newly Public Videos').item.json.uploader + '\\nWatch: ' + $('Find Newly Public Videos').item.json.live_url }}",
            2080, 3950,
        ),
        code_node("Set Cooldown & Alert Once", set_cooldown_js, 1560, 4140),
        telegram_send(
            "Telegram Tracker Error",
            "={{ $('WF4a Config').first().json.GROUP_CHAT_ID }}",
            "={{ '<b>Quick hiccup checking live videos</b>\\n\\n<b>What went wrong:</b> ' + $json.error_reason + '\\n<b>What to do next:</b> ' + $json.next_step + '\\n\\n<i>Next check after: ' + $json.cooldown_until_ist + '</i>' }}",
            1820, 4140,
        ),
        dt_get(
            "Get Waiting Conflicts",
            "pending_conflicts",
            [("status", "eq", "waiting")],
            520, 4320, return_all=True, always_output=True,
        ),
        code_node("Find Urgent Conflicts (<2h)", find_urgent_js, 780, 4320),
        telegram_send(
            "Telegram Unresolved Reminder",
            "={{ $('WF4a Config').first().json.GROUP_CHAT_ID }}",
            "={{ '<b>Friendly reminder — please pick a video soon</b>\\nTime slot: ' + $json.target_date + ' at ' + $json.target_time + ' IST\\nGoing live in about <b>' + $json.minutes_left + ' minutes</b>.\\n\\n<b>What to do next:</b> Please scroll up to the conflict message and tap <b>Keep Existing</b> or <b>Use New</b>.' }}",
            1040, 4320,
        ),
    ])

    connect(conns, "Every 30 Minutes (IST)", "WF4a Config")
    connect(conns, "WF4a Config", "Check Tracker Cooldown")
    connect(conns, "WF4a Config", "Get Waiting Conflicts")
    connect(conns, "Check Tracker Cooldown", "Get Scheduled Videos (Tracker)")
    connect(conns, "Get Scheduled Videos (Tracker)", "Batch Video IDs (50 max)")
    connect(conns, "Batch Video IDs (50 max)", "YouTube videos.list (1 unit)")
    connect(conns, "YouTube videos.list (1 unit)", "Find Newly Public Videos", src_idx=0)
    connect(conns, "YouTube videos.list (1 unit)", "Set Cooldown & Alert Once", src_idx=1)
    connect(conns, "Find Newly Public Videos", "Mark Video Published")
    connect(conns, "Mark Video Published", "Telegram: Went LIVE")
    connect(conns, "Set Cooldown & Alert Once", "Telegram Tracker Error")
    connect(conns, "Get Waiting Conflicts", "Find Urgent Conflicts (<2h)")
    connect(conns, "Find Urgent Conflicts (<2h)", "Telegram Unresolved Reminder")

    # =========================================================================
    # LANE 5 — WF4b: ERROR ALARM LANE
    # Sticky: y = 4720..4860 | Nodes: y = 4920..5060
    # =========================================================================
    nodes.append(
        sticky(
            "Lane 5 - WF4b Error Alarm",
            "## LANE 5: WF4b — Error Alarm Lane\n"
            "Flags HTTP `429`/`403` quota errors prominently. **Note:** Some n8n versions block selecting a workflow as its own Error Workflow in Settings — see `IMPORT_CHECKLIST.md`.",
            0, 4720, 980, 140, 3,
        )
    )

    fmt_err_js = r"""const data = $input.first().json || {};
const wfName = (data.workflow && data.workflow.name) || 'All-in-One YouTube Publisher';
const execId = (data.execution && data.execution.id) || 'N/A';
const execUrl = (data.execution && data.execution.url) || '';
const lastNode = (data.execution && data.execution.lastNodeExecuted) || 'Unknown Node';
const rawMsg = (data.execution && data.execution.error && data.execution.error.message) || JSON.stringify(data.execution || data);
const safeMsg = String(rawMsg).replace(/[<>]/g, '').slice(0, 1200);
const isQuota = /429|RESOURCE_EXHAUSTED|rateLimitExceeded|quotaExceeded/i.test(safeMsg);
const header = isQuota ? 'QUOTA / RATE LIMIT ALERT' : 'Workflow Error Alert';
const text =
  `<b>${header}</b>\n` +
  `Workflow: ${wfName}\n` +
  `Node: ${lastNode}\n` +
  `Execution ID: <code>${execId}</code>\n` +
  (execUrl ? `Link: ${execUrl}\n` : '') +
  `\nError:\n<code>${safeMsg}</code>`;
return [{ json: { text: text.slice(0, 4000), is_quota: isQuota } }];"""

    nodes.extend([
        {
            "parameters": {},
            "id": uid("L5.err_trigger"),
            "name": "Error Trigger",
            "type": "n8n-nodes-base.errorTrigger",
            "typeVersion": 1,
            "position": [0, 4920],
        },
        set_node(
            "WF4b Config",
            [
                ("GROUP_CHAT_ID", "REPLACE_WITH_GROUP_CHAT_ID", "string"),
                ("DEFAULT_TIMEZONE", "Asia/Kolkata", "string"),
            ],
            260, 4920, keep_other=True,
        ),
        code_node("Format Error Message", fmt_err_js, 520, 4920),
        telegram_send(
            "Telegram: Error Alert",
            "={{ $('WF4b Config').first().json.GROUP_CHAT_ID }}",
            "={{ $json.text }}",
            780, 4920,
        ),
    ])
    connect(conns, "Error Trigger", "WF4b Config")
    connect(conns, "WF4b Config", "Format Error Message")
    connect(conns, "Format Error Message", "Telegram: Error Alert")

    wf = {
        "name": "YouTube Auto-Publisher (All-in-One)",
        "nodes": nodes,
        "pinData": {},
        "connections": conns,
        "active": False,
        "settings": {"executionOrder": "v1", "timezone": "Asia/Kolkata"},
        "versionId": uid("aio.workflow.version"),
        "meta": {"templateCredsSetupCompleted": False},
        "tags": [],
    }
    with open(OUT_FILE, "w", encoding="utf-8") as f:
        json.dump(wf, f, indent=2, ensure_ascii=False)
    print(f"Wrote {OUT_FILE} ({len(nodes)} nodes)")


if __name__ == "__main__":
    build_all_in_one()
