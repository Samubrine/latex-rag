import os
import json
import hashlib
from datetime import datetime, timezone

FREEZE_FILE = "config/freeze.json"

def sha256_file(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()

def ensure_freeze_gate(task_file_paths):
    os.makedirs(os.path.dirname(FREEZE_FILE), exist_ok=True)
    if not os.path.exists(FREEZE_FILE):
        freeze_data = {
            "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
            "files": {}
        }
        for p in task_file_paths:
            if os.path.exists(p):
                freeze_data["files"][p] = sha256_file(p)
        with open(FREEZE_FILE, "w", encoding="utf-8") as f:
            json.dump(freeze_data, f, indent=2)
        return

    with open(FREEZE_FILE, "r", encoding="utf-8") as f:
        freeze_data = json.load(f)

    for p in task_file_paths:
        current_hash = sha256_file(p)
        recorded_hash = freeze_data.get("files", {}).get(p)
        if recorded_hash and current_hash != recorded_hash:
            raise ValueError(f"FREEZE GATE VIOLATION: {p} hash {current_hash} differs from frozen hash {recorded_hash}")

def build_manifest(tasks, arm, model_id, seed, prompt_builder):
    manifest_rows = []
    for t in tasks:
        prompt = prompt_builder(t)
        prompt_sha = hashlib.sha256(prompt.encode("utf-8")).hexdigest()
        manifest_rows.append({
            "task_id": t["id"],
            "arm": arm,
            "model_id": model_id,
            "seed": seed,
            "prompt": prompt,
            "prompt_sha256": prompt_sha
        })
    return manifest_rows
