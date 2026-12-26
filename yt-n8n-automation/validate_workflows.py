#!/usr/bin/env python3
"""
Validator for the single consolidated n8n YouTube Auto-Publisher workflow.

Checks:
1. Exactly ONE active workflow .json file directly in this directory:
   youtube_auto_publisher_all_in_one.json
2. Valid JSON, required top-level keys (name, nodes, connections, settings)
3. Unique node IDs and unique node names
4. Every connection source and target exists (including LangChain ai_* wires)
5. Zero executeWorkflow calls or REPLACE_WITH_WF2_ID (Lane 1 & 3 must wire to Publisher Entry)
6. Strict bounding-box overlap check across BOTH regular nodes (240x140) AND sticky notes (exact width x height)
7. Exactly ONE Telegram Trigger node on the entire canvas
8. Zero hardcoded secrets/tokens (gsk_, AIza, Telegram token regex, Bearer tokens)
9. All Telegram callback_data expressions/literals <= 64 UTF-8 bytes
10. AI Agent has hasOutputParser: true, maxIterations <= 5, Think Tool connected via ai_tool
11. Deterministic Shorts/Normal classification paths exist (short, normal, borderline_short, unknown, 178-185s, #shorts)
"""

import json
import re
import sys
from pathlib import Path

EXPECTED_FILE = "youtube_auto_publisher_all_in_one.json"
REQUIRED_TOP_KEYS = {"name", "nodes", "connections", "settings"}

SECRET_PATTERNS = [
    ("Groq API key", re.compile(r"\bgsk_[A-Za-z0-9_-]{16,}\b")),
    ("Google API key", re.compile(r"\bAIza[0-9A-Za-z_-]{30,}\b")),
    ("Telegram bot token", re.compile(r"\b\d{8,11}:[A-Za-z0-9_-]{30,}\b")),
    ("Hardcoded Bearer token", re.compile(r"Bearer\s+[A-Za-z0-9._\-]{20,}", re.IGNORECASE)),
]

NODE_W = 240
NODE_H = 140


def scan_strings(obj, path=""):
    if isinstance(obj, str):
        yield path, obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            yield from scan_strings(v, f"{path}.{k}" if path else k)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from scan_strings(v, f"{path}[{i}]")


def rects_overlap(a, b) -> bool:
    # Strict interior overlap (touching edges are okay, overlapping area is an error)
    ax1, ay1, ax2, ay2 = a
    bx1, by1, bx2, by2 = b
    return ax1 < bx2 and ax2 > bx1 and ay1 < by2 and ay2 > by1


def main():
    base = Path(__file__).resolve().parent
    errors = []
    warnings = []

    # 1. Exactly ONE workflow JSON directly in folder
    json_files = sorted(base.glob("*.json"))
    if len(json_files) != 1 or json_files[0].name != EXPECTED_FILE:
        errors.append(
            f"Expected exactly 1 workflow JSON ({EXPECTED_FILE}), found: {[p.name for p in json_files]}"
        )
        print(f"[FAIL] Folder check: {errors[-1]}")
        sys.exit(1)

    target = json_files[0]
    try:
        raw_text = target.read_text(encoding="utf-8")
        data = json.loads(raw_text)
    except Exception as exc:
        print(f"[FAIL] Invalid JSON: {exc}")
        sys.exit(1)

    # 2. Top-level keys
    missing = REQUIRED_TOP_KEYS - set(data.keys())
    if missing:
        errors.append(f"Missing top-level keys: {sorted(missing)}")

    nodes = data.get("nodes", [])
    connections = data.get("connections", {})

    # 3. Unique IDs and names
    seen_ids = set()
    seen_names = set()
    node_map = {}
    for idx, n in enumerate(nodes):
        nid, nname = n.get("id"), n.get("name")
        if not nid or nid in seen_ids:
            errors.append(f"Missing/duplicate node id at index {idx}: {nid!r}")
        else:
            seen_ids.add(nid)
        if not nname or nname in seen_names:
            errors.append(f"Missing/duplicate node name at index {idx}: {nname!r}")
        else:
            seen_names.add(nname)
            node_map[nname] = n

    # 4. Connection integrity
    for src, by_type in connections.items():
        if src not in seen_names:
            errors.append(f"Connection source does not exist: '{src}'")
            continue
        for ctype, branches in by_type.items():
            for b_idx, targets in enumerate(branches):
                for t in targets:
                    dst = t.get("node")
                    if dst not in seen_names:
                        errors.append(f"Connection target does not exist: '{src}' --({ctype}[{b_idx}])--> '{dst}'")

    # 5. No executeWorkflow / REPLACE_WITH_WF2_ID; direct wires into Publisher Entry
    for nname, n in node_map.items():
        if n.get("type") == "n8n-nodes-base.executeWorkflow":
            errors.append(f"Forbidden Execute Sub-workflow node found: '{nname}'")
    if "REPLACE_WITH_WF2_ID" in raw_text:
        errors.append("Found leftover 'REPLACE_WITH_WF2_ID' placeholder")
    if "Publisher Entry" not in node_map:
        errors.append("Missing shared 'Publisher Entry' node in Lane 2")
    else:
        inbound = set()
        for src, by_type in connections.items():
            for branches in by_type.values():
                for targets in branches:
                    for t in targets:
                        if t.get("node") == "Publisher Entry":
                            inbound.add(src)
        if "Pass Ready Item to Publisher" not in inbound:
            errors.append("Lane 1 READY ('Pass Ready Item to Publisher') is not wired directly into 'Publisher Entry'")
        if "Needs YouTube Upload?" not in inbound:
            errors.append("Lane 3 ('Needs YouTube Upload?') is not wired directly into 'Publisher Entry'")

    # 6. Strict bounding-box overlap check (regular nodes + sticky notes)
    boxes = []
    for nname, n in node_map.items():
        pos = n.get("position")
        if not isinstance(pos, list) or len(pos) != 2:
            errors.append(f"Node '{nname}' missing valid [x, y] position")
            continue
        x, y = pos
        if n.get("type") == "n8n-nodes-base.stickyNote":
            p = n.get("parameters", {})
            w = float(p.get("width", 240))
            h = float(p.get("height", 140))
            kind = "sticky"
        else:
            w, h = float(NODE_W), float(NODE_H)
            kind = "node"
        boxes.append((nname, kind, (x, y, x + w, y + h)))

    for i in range(len(boxes)):
        n1, k1, r1 = boxes[i]
        for j in range(i + 1, len(boxes)):
            n2, k2, r2 = boxes[j]
            if rects_overlap(r1, r2):
                errors.append(
                    f"Bounding-box overlap: [{k1}] '{n1}' {r1} vs [{k2}] '{n2}' {r2}"
                )

    # 7. Exactly ONE Telegram Trigger
    tg_triggers = [nname for nname, n in node_map.items() if n.get("type") == "n8n-nodes-base.telegramTrigger"]
    if len(tg_triggers) != 1:
        errors.append(f"Expected exactly 1 Telegram Trigger node, found {len(tg_triggers)}: {tg_triggers}")

    # 8. Secret scan
    for spath, sval in scan_strings(data):
        for label, pat in SECRET_PATTERNS:
            if pat.search(sval):
                errors.append(f"Possible hardcoded {label} at '{spath}'")

    # 9. callback_data <= 64 UTF-8 bytes
    for spath, sval in scan_strings(data):
        if spath.endswith(".callback_data"):
            if sval.startswith("="):
                # Worst-case pick:old: (9B) + conflictId (max 32B) = 41B <= 64B
                if "conflict_id" not in sval:
                    warnings.append(f"Verify dynamic callback_data length at '{spath}': {sval}")
                static_len = len(re.sub(r"\$\([^)]+\)\.[^\s+]+", "", sval).encode("utf-8"))
                if static_len > 32:
                    errors.append(f"Dynamic callback_data static part too long at '{spath}': {sval}")
            elif len(sval.encode("utf-8")) > 64:
                errors.append(f"callback_data exceeds 64 UTF-8 bytes at '{spath}': '{sval}'")

    # 10. AI Agent checks + Think Tool wired via ai_tool
    agents = [nname for nname, n in node_map.items() if n.get("type") == "@n8n/n8n-nodes-langchain.agent"]
    if len(agents) != 1:
        errors.append(f"Expected 1 AI Agent node, found {len(agents)}")
    for aname in agents:
        params = node_map[aname].get("parameters", {})
        opts = params.get("options", {})
        if params.get("hasOutputParser") is not True:
            errors.append(f"AI Agent '{aname}' must have hasOutputParser: true")
        max_it = opts.get("maxIterations")
        if not isinstance(max_it, (int, float)) or max_it > 5:
            errors.append(f"AI Agent '{aname}' must have maxIterations <= 5 (got {max_it!r})")
        think_wired = any(
            node_map.get(src, {}).get("type") == "@n8n/n8n-nodes-langchain.toolThink"
            and any(t.get("node") == aname for br in by_type.get("ai_tool", []) for t in br)
            for src, by_type in connections.items()
        )
        if not think_wired:
            errors.append(f"AI Agent '{aname}' is missing Think Tool wired via ai_tool")

    # 11. Deterministic Shorts/Normal classification checks
    cls_node = node_map.get("Classify Short vs Normal")
    if not cls_node:
        errors.append("Missing 'Classify Short vs Normal' Code node")
    else:
        js = cls_node.get("parameters", {}).get("jsCode", "")
        required_tokens = [
            "'short'",
            "'normal'",
            "'borderline_short'",
            "'unknown'",
            "178",
            "185",
            "shorts_tag_conflict",
            "format_mismatch",
            "youtube.com/shorts/",
            "youtu.be/",
        ]
        for tok in required_tokens:
            if tok not in js:
                errors.append(f"Shorts classifier missing required logic token: {tok}")

    status = "PASS" if not errors else "FAIL"
    print(f"[{status}] {target.name} ({len(nodes)} nodes, errors={len(errors)}, warnings={len(warnings)})")
    for w in warnings:
        print(f"  WARN: {w}")
    for e in errors:
        print(f"  ERROR: {e}")

    print(f"\nSummary: 1 file(s) checked, {len(errors)} error(s), {len(warnings)} warning(s).")
    if errors:
        sys.exit(1)


if __name__ == "__main__":
    main()
