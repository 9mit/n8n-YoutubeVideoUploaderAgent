/**
 * Google Form -> n8n All-in-One Workflow Webhook Sender (Asia/Kolkata IST)
 *
 * SETUP:
 * 1. Open your Google Form -> 3-dots menu -> Script editor.
 * 2. Paste this entire file into Code.gs and Save.
 * 3. Go to Project Settings -> Script Properties and add:
 *      - N8N_WEBHOOK_URL : https://<your-n8n-host>/webhook/yt-submit
 *      - N8N_AGENT_TOKEN : <strong random secret matching n8n Header Auth credential>
 *    (Do NOT hardcode secrets in this file!)
 * 4. Run `installTrigger()` once and approve Drive/Forms/UrlFetch permissions.
 * 5. Run `testWebhook()` optionally to verify connectivity with Lane 1 (WF1).
 *
 * Expected Google Form question titles (10 fields):
 *   1. Video Title             (Short answer, optional)
 *   2. Upload Date             (Date, required)
 *   3. Upload Time             (Time, required)
 *   4. Caption / Description   (Paragraph, optional)
 *   5. Hashtags / Tags         (Short answer / Paragraph, optional)
 *   6. Caption Handling Mode   (Multiple choice: "Keep my wording" vs "Clean up & generate missing")
 *   7. Video Type              (Multiple choice, optional: "Auto-detect", "YouTube Short", "Normal Video")
 *   8. Video File              (File upload, required, video only, max 1 file)
 *   9. Thumbnail Image         (File upload, optional, image only, max 1 file)
 *  10. Submitted By            (Short answer, required)
 */

const TIMEZONE = 'Asia/Kolkata';

const QUESTION_MAP = {
  video_title: 'Video Title',
  upload_date: 'Upload Date',
  upload_time: 'Upload Time',
  caption_description: 'Caption / Description',
  hashtags_tags: 'Hashtags / Tags',
  caption_handling_mode: 'Caption Handling Mode',
  video_type: 'Video Type',
  video_file: 'Video File',
  thumbnail_image: 'Thumbnail Image',
  submitted_by: 'Submitted By',
};

function getProp_(key) {
  const val = PropertiesService.getScriptProperties().getProperty(key);
  if (!val) {
    throw new Error('Missing Script Property: ' + key + '. Add it in Project Settings -> Script Properties.');
  }
  return val.trim();
}

function getFileMetadata_(fileIds) {
  if (!fileIds || !fileIds.length) return [];
  const list = Array.isArray(fileIds) ? fileIds : [fileIds];
  return list
    .map(function (rawId) {
      const id = String(rawId || '').trim();
      if (!id) return null;
      try {
        const f = DriveApp.getFileById(id);
        return {
          id: f.getId(),
          name: f.getName(),
          mime_type: f.getMimeType(),
          size_bytes: f.getSize(),
        };
      } catch (err) {
        return { id: id, name: '', mime_type: '', error: String(err) };
      }
    })
    .filter(Boolean);
}

function formatDateValue_(raw) {
  if (!raw) return '';
  if (Object.prototype.toString.call(raw) === '[object Date]' && !isNaN(raw.getTime())) {
    return Utilities.formatDate(raw, TIMEZONE, 'yyyy-MM-dd');
  }
  const s = String(raw).trim();
  if (/^\d{4}-\d{2}-\d{2}$/.test(s)) return s;
  const parsed = new Date(s);
  if (!isNaN(parsed.getTime())) {
    return Utilities.formatDate(parsed, TIMEZONE, 'yyyy-MM-dd');
  }
  return s;
}

function formatTimeValue_(raw) {
  if (!raw) return '';
  if (Object.prototype.toString.call(raw) === '[object Date]' && !isNaN(raw.getTime())) {
    return Utilities.formatDate(raw, TIMEZONE, 'HH:mm');
  }
  const s = String(raw).trim();
  const m24 = s.match(/^(\d{1,2}):(\d{2})(?::\d{2})?$/);
  if (m24) return String(m24[1]).padStart(2, '0') + ':' + m24[2];
  const m12 = s.match(/^(\d{1,2}):(\d{2})\s*(AM|PM)$/i);
  if (m12) {
    let h = parseInt(m12[1], 10);
    const min = m12[2];
    const ap = m12[3].toUpperCase();
    if (ap === 'PM' && h < 12) h += 12;
    if (ap === 'AM' && h === 12) h = 0;
    return String(h).padStart(2, '0') + ':' + min;
  }
  return s;
}

function onFormSubmit(e) {
  const webhookUrl = getProp_('N8N_WEBHOOK_URL');
  const agentToken = getProp_('N8N_AGENT_TOKEN');

  const formResp = e && e.response ? e.response : null;
  if (!formResp) {
    throw new Error('No form response event received. Trigger this via Google Form submission.');
  }

  const byTitle = {};
  const itemResponses = formResp.getItemResponses();
  for (let i = 0; i < itemResponses.length; i++) {
    const ir = itemResponses[i];
    const title = String(ir.getItem().getTitle() || '').trim();
    byTitle[title] = ir.getResponse();
  }

  const payload = {
    submission_id: 'gf_' + formResp.getId(),
    submitted_at: Utilities.formatDate(formResp.getTimestamp(), TIMEZONE, "yyyy-MM-dd'T'HH:mm:ssXXX"),
    respondent_email: formResp.getRespondentEmail() || '',
    fields: {
      video_title: String(byTitle[QUESTION_MAP.video_title] || '').trim(),
      upload_date: formatDateValue_(byTitle[QUESTION_MAP.upload_date]),
      upload_time: formatTimeValue_(byTitle[QUESTION_MAP.upload_time]),
      caption_description: String(byTitle[QUESTION_MAP.caption_description] || '').trim(),
      hashtags_tags: String(byTitle[QUESTION_MAP.hashtags_tags] || '').trim(),
      caption_handling_mode: String(byTitle[QUESTION_MAP.caption_handling_mode] || 'Keep my wording').trim(),
      video_type: String(byTitle[QUESTION_MAP.video_type] || 'Auto-detect').trim(),
      submitted_by: String(byTitle[QUESTION_MAP.submitted_by] || '').trim(),
    },
    files: {
      video_files: getFileMetadata_(byTitle[QUESTION_MAP.video_file] || []),
      thumbnail_files: getFileMetadata_(byTitle[QUESTION_MAP.thumbnail_image] || []),
    },
  };

  sendToN8n_(webhookUrl, agentToken, payload);
}

function sendToN8n_(url, token, payload) {
  const resp = UrlFetchApp.fetch(url, {
    method: 'post',
    contentType: 'application/json',
    headers: { 'X-Agent-Token': token },
    payload: JSON.stringify(payload),
    muteHttpExceptions: true,
  });
  const code = resp.getResponseCode();
  if (code < 200 || code >= 300) {
    throw new Error('n8n webhook failed (HTTP ' + code + '): ' + resp.getContentText());
  }
  Logger.log('Sent submission ' + payload.submission_id + ' -> HTTP ' + code);
}

function installTrigger() {
  const form = FormApp.getActiveForm();
  const triggers = ScriptApp.getProjectTriggers();
  for (let i = 0; i < triggers.length; i++) {
    if (triggers[i].getHandlerFunction() === 'onFormSubmit') {
      Logger.log('onFormSubmit trigger already exists.');
      return;
    }
  }
  ScriptApp.newTrigger('onFormSubmit').forForm(form).onFormSubmit().create();
  Logger.log('Installed onFormSubmit trigger for form: ' + form.getTitle());
}

function testWebhook() {
  const webhookUrl = getProp_('N8N_WEBHOOK_URL');
  const agentToken = getProp_('N8N_AGENT_TOKEN');
  const nowIst = Utilities.formatDate(new Date(), TIMEZONE, "yyyy-MM-dd'T'HH:mm:ssXXX");
  sendToN8n_(webhookUrl, agentToken, {
    submission_id: 'test_' + Date.now(),
    submitted_at: nowIst,
    respondent_email: 'smoke-test@example.com',
    fields: {
      video_title: '',
      upload_date: Utilities.formatDate(new Date(), TIMEZONE, 'yyyy-MM-dd'),
      upload_time: '23:55',
      caption_description: '',
      hashtags_tags: '',
      caption_handling_mode: 'Keep my wording',
      video_type: 'Auto-detect',
      submitted_by: 'Apps Script Smoke Test',
    },
    files: { video_files: [], thumbnail_files: [] },
  });
}
