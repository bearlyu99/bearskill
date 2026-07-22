#!/usr/bin/env python3
"""Export Getnote audio notes for a specific date."""

from __future__ import annotations

import argparse
import csv
import json
import os
from pathlib import Path
import re
import sys
import time
import urllib.parse
import urllib.request


BASE_URL = "https://openapi.biji.com"
DEFAULT_ENV_FILE = Path.home() / ".getnote.env"
AUDIO_TYPES = {
    "audio",
    "meeting",
    "local_audio",
    "internal_record",
    "class_audio",
    "recorder_audio",
    "recorder_flash_audio",
}


def parse_env_file(path: Path) -> dict[str, str]:
    env: dict[str, str] = {}
    if not path.exists():
        return env
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export ") :]
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        env[key.strip()] = value.strip().strip('"').strip("'")
    return env


def load_credentials(env_file: Path) -> tuple[str, str]:
    env_values = parse_env_file(env_file)
    api_key = os.environ.get("GETNOTE_API_KEY") or env_values.get("GETNOTE_API_KEY")
    client_id = os.environ.get("GETNOTE_CLIENT_ID") or env_values.get("GETNOTE_CLIENT_ID")
    missing = [name for name, value in {"GETNOTE_API_KEY": api_key, "GETNOTE_CLIENT_ID": client_id}.items() if not value]
    if missing:
        raise SystemExit(
            json.dumps(
                {
                    "ok": False,
                    "missing": missing,
                    "setup": f"python3 {Path(__file__).with_name('setup_getnote.py')} --open-browser",
                },
                ensure_ascii=False,
                indent=2,
            )
        )
    return str(api_key), str(client_id)


def request_json(url: str, headers: dict[str, str], *, max_tries: int = 3, timeout: int = 30) -> dict:
    last_error: Exception | None = None
    for attempt in range(1, max_tries + 1):
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=timeout) as response:
                return json.load(response)
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            time.sleep(1.2 * attempt)
    raise RuntimeError(f"request failed after {max_tries} tries: {last_error!r}")


def download_file(url: str, dest: Path, *, max_tries: int = 3) -> int:
    last_error: Exception | None = None
    for attempt in range(1, max_tries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Codex/GetnoteAudioExport/1.0"})
            with urllib.request.urlopen(req, timeout=90) as response, dest.open("wb") as file:
                while True:
                    chunk = response.read(1024 * 512)
                    if not chunk:
                        break
                    file.write(chunk)
            return dest.stat().st_size
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            if dest.exists():
                dest.unlink()
            time.sleep(1.2 * attempt)
    raise RuntimeError(f"download failed after {max_tries} tries: {last_error!r}")


def safe_name(text: str | None, limit: int = 56) -> str:
    text = re.sub(r'[\\/:*?"<>|\n\r\t]+', "_", text or "未命名")
    text = re.sub(r"\s+", " ", text).strip(" ._")
    return (text[:limit].strip() or "未命名")


def ext_from_url(url: str) -> str:
    suffix = Path(urllib.parse.urlparse(url).path).suffix.lower()
    if suffix in {".mp3", ".m4a", ".wav", ".aac", ".flac", ".ogg"}:
        return suffix
    return ".mp3"


def extract_note(detail: dict) -> dict:
    data = detail.get("data") or {}
    return data.get("note") or detail.get("note") or {}


def list_until_date(date: str, headers: dict[str, str], max_pages: int) -> tuple[list[dict], list[dict]]:
    notes: list[dict] = []
    pages: list[dict] = []
    cursor: int | str = 0
    for _ in range(max_pages):
        url = f"{BASE_URL}/open/api/v1/resource/note/list?since_id={cursor}"
        data = request_json(url, headers)
        payload = data.get("data") or data
        page_notes = payload.get("notes") or []
        pages.append(
            {
                "cursor": cursor,
                "count": len(page_notes),
                "first": page_notes[0].get("created_at") if page_notes else None,
                "last": page_notes[-1].get("created_at") if page_notes else None,
                "has_more": payload.get("has_more"),
                "next_cursor": payload.get("next_cursor"),
            }
        )
        notes.extend(page_notes)
        if not page_notes:
            break
        oldest_date = str(page_notes[-1].get("created_at", ""))[:10]
        if oldest_date and oldest_date < date:
            break
        if not payload.get("has_more") or not payload.get("next_cursor"):
            break
        cursor = payload.get("next_cursor")
    else:
        raise RuntimeError(f"hit --max-pages={max_pages}; increase it to search older notes")
    return notes, pages


def write_markdown(path: Path, note: dict, list_note: dict, downloaded: list[dict]) -> None:
    title = note.get("title") or list_note.get("title") or "未命名录音"
    note_id = str(note.get("note_id") or list_note.get("note_id") or list_note.get("id"))
    summary = note.get("content") or list_note.get("content") or ""
    original = ((note.get("audio") or {}).get("original")) or ""
    tags = [tag.get("name") if isinstance(tag, dict) else str(tag) for tag in (note.get("tags") or [])]
    topics = [topic.get("name") if isinstance(topic, dict) else str(topic) for topic in (note.get("topics") or [])]
    lines = [
        f"# {title}",
        "",
        "## 元数据",
        "",
        f"- note_id: {note_id}",
        f"- note_type: {note.get('note_type') or list_note.get('note_type')}",
        f"- created_at: {note.get('created_at') or list_note.get('created_at') or ''}",
        f"- updated_at: {note.get('updated_at') or list_note.get('updated_at') or ''}",
        f"- tags: {', '.join(tags)}",
        f"- topics: {', '.join(topics)}",
    ]
    if downloaded:
        lines.append(f"- audio_file: {downloaded[0]['path']}")
    lines.extend(["", "## AI 摘要", "", summary.strip() or "（空）", "", "## 原始转写", "", original.strip() or "（空）", ""])
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Export Getnote audio notes for a date.")
    parser.add_argument("--date", required=True, help="Target date, YYYY-MM-DD. Uses Getnote created_at date.")
    parser.add_argument("--output", help="Output directory. Defaults to ./outputs/getnote_recordings_YYYY-MM-DD")
    parser.add_argument("--env-file", default=str(DEFAULT_ENV_FILE), help="Credential env file path.")
    parser.add_argument("--max-pages", type=int, default=200, help="Safety cap while paging older notes.")
    parser.add_argument("--dry-run", action="store_true", help="List matched audio notes without details/downloads.")
    parser.add_argument("--no-download", action="store_true", help="Fetch details/transcripts but skip audio downloads.")
    args = parser.parse_args()

    if not re.match(r"^\d{4}-\d{2}-\d{2}$", args.date):
        raise SystemExit("--date must be YYYY-MM-DD")

    env_file = Path(args.env_file).expanduser()
    api_key, client_id = load_credentials(env_file)
    headers = {
        "Authorization": api_key,
        "X-Client-ID": client_id,
        "User-Agent": "Codex/GetnoteAudioExport/1.0",
    }

    output = Path(args.output).expanduser() if args.output else Path.cwd() / "outputs" / f"getnote_recordings_{args.date}"
    raw_dir = output / "raw"
    audio_dir = output / "audio"
    transcripts_dir = output / "transcripts"
    for directory in (raw_dir, audio_dir, transcripts_dir):
        directory.mkdir(parents=True, exist_ok=True)

    notes, pages = list_until_date(args.date, headers, args.max_pages)
    raw_dir.joinpath("list_pages_until_target_date.json").write_text(
        json.dumps({"pages": pages, "notes": notes}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    date_notes = [note for note in notes if str(note.get("created_at", "")).startswith(args.date)]
    audio_notes = [note for note in date_notes if note.get("note_type") in AUDIO_TYPES]
    audio_notes.sort(key=lambda note: note.get("created_at", ""))

    if args.dry_run:
        print(
            json.dumps(
                {
                    "ok": True,
                    "dry_run": True,
                    "output_dir": str(output),
                    "pages_checked": pages,
                    "date_note_count": len(date_notes),
                    "date_audio_count": len(audio_notes),
                    "audio_notes": [
                        {
                            "created_at": note.get("created_at"),
                            "note_type": note.get("note_type"),
                            "note_id": note.get("note_id") or note.get("id"),
                            "title": note.get("title"),
                        }
                        for note in audio_notes
                    ],
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0

    manifest: list[dict] = []
    errors: list[dict] = []
    for index, list_note in enumerate(audio_notes, 1):
        note_id = str(list_note.get("note_id") or list_note.get("id"))
        detail_url = f"{BASE_URL}/open/api/v1/resource/note/detail?id={urllib.parse.quote(note_id)}"
        detail = request_json(detail_url, headers)
        note = extract_note(detail)
        raw_detail_path = raw_dir / f"detail_{note_id}.json"
        raw_detail_path.write_text(json.dumps(detail, ensure_ascii=False, indent=2), encoding="utf-8")

        title = note.get("title") or list_note.get("title") or "未命名录音"
        created_at = note.get("created_at") or list_note.get("created_at") or ""
        time_part = created_at[11:19].replace(":", "") if len(created_at) >= 19 else f"{index:02d}"
        base_name = f"{index:02d}_{time_part}_{safe_name(title)}_{note_id}"
        attachments = [
            attachment
            for attachment in (note.get("attachments") or [])
            if attachment.get("type") == "audio" and attachment.get("url")
        ]

        downloaded: list[dict] = []
        if not args.no_download:
            for attachment_index, attachment in enumerate(attachments, 1):
                suffix = ext_from_url(attachment.get("url", ""))
                suffix_part = f"_{attachment_index}" if len(attachments) > 1 else ""
                audio_path = audio_dir / f"{base_name}{suffix_part}{suffix}"
                try:
                    size = download_file(attachment["url"], audio_path)
                    downloaded.append(
                        {
                            "path": str(audio_path),
                            "size_bytes": size,
                            "duration_ms": attachment.get("duration"),
                            "attachment_title": attachment.get("title") or "",
                        }
                    )
                except Exception as exc:  # noqa: BLE001
                    errors.append({"note_id": note_id, "title": title, "download_error": repr(exc)})

        transcript_path = transcripts_dir / f"{base_name}.md"
        write_markdown(transcript_path, note, list_note, downloaded)
        summary = note.get("content") or list_note.get("content") or ""
        original = ((note.get("audio") or {}).get("original")) or ""
        tags = [tag.get("name") if isinstance(tag, dict) else str(tag) for tag in (note.get("tags") or [])]
        duration_ms = sum((item.get("duration_ms") or 0) for item in downloaded) or None

        manifest.append(
            {
                "index": index,
                "note_id": note_id,
                "title": title,
                "note_type": note.get("note_type") or list_note.get("note_type"),
                "created_at": created_at,
                "updated_at": note.get("updated_at") or list_note.get("updated_at") or "",
                "duration_ms": duration_ms,
                "duration_seconds": round(duration_ms / 1000, 3) if duration_ms else None,
                "audio_files": [item["path"] for item in downloaded],
                "audio_size_bytes": sum(item["size_bytes"] for item in downloaded),
                "transcript_file": str(transcript_path),
                "raw_detail_file": str(raw_detail_path),
                "summary_chars": len(summary),
                "original_transcript_chars": len(original),
                "tags": tags,
            }
        )

    output.joinpath("manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    with output.joinpath("manifest.csv").open("w", encoding="utf-8-sig", newline="") as file:
        fieldnames = [
            "index",
            "created_at",
            "note_type",
            "note_id",
            "title",
            "duration_seconds",
            "audio_size_bytes",
            "audio_files",
            "transcript_file",
            "raw_detail_file",
            "summary_chars",
            "original_transcript_chars",
            "tags",
        ]
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        for row in manifest:
            csv_row = row.copy()
            csv_row["audio_files"] = " | ".join(row["audio_files"])
            csv_row["tags"] = " | ".join(row["tags"])
            writer.writerow({key: csv_row.get(key, "") for key in fieldnames})

    index_lines = [
        f"# Get笔记 {args.date} 录音导出",
        "",
        f"- 导出时间: {time.strftime('%Y-%m-%d %H:%M:%S')}",
        f"- 列表分页: {len(pages)} 页，首末页范围: {pages[0].get('first') if pages else ''} -> {pages[-1].get('last') if pages else ''}",
        f"- {args.date} 笔记数: {len(date_notes)}",
        f"- {args.date} 录音数: {len(audio_notes)}",
        f"- 音频下载错误: {len(errors)}",
        "",
        "| # | 时间 | 类型 | 标题 | 时长秒 | 转写 | 音频 |",
        "|---:|---|---|---|---:|---|---|",
    ]
    for row in manifest:
        title = row["title"].replace("|", "/")
        audio_cell = "<br>".join(Path(path).name for path in row["audio_files"]) if row["audio_files"] else "未下载"
        transcript_cell = Path(row["transcript_file"]).name
        index_lines.append(
            f"| {row['index']} | {row['created_at']} | {row['note_type']} | {title} | {row.get('duration_seconds') or ''} | transcripts/{transcript_cell} | audio/{audio_cell} |"
        )
    if errors:
        index_lines.extend(["", "## 下载错误", ""])
        for error in errors:
            index_lines.append(f"- {error['note_id']} {error['title']}: {error['download_error']}")
    output.joinpath("index.md").write_text("\n".join(index_lines) + "\n", encoding="utf-8")

    audio_files = sorted(audio_dir.glob("*"))
    transcript_files = sorted(transcripts_dir.glob("*.md"))
    raw_details = sorted(raw_dir.glob("detail_*.json"))
    missing_or_empty: list[str] = []
    if not args.no_download:
        for row in manifest:
            for path_text in row["audio_files"]:
                path = Path(path_text)
                if not path.exists() or path.stat().st_size <= 0:
                    missing_or_empty.append(path_text)
            if not row["audio_files"]:
                missing_or_empty.append(f"no_audio_downloaded:{row['note_id']}")

    print(
        json.dumps(
            {
                "ok": not errors and not missing_or_empty,
                "output_dir": str(output),
                "pages_checked": pages,
                "date_note_count": len(date_notes),
                "date_audio_count": len(audio_notes),
                "downloaded_audio_files": sum(len(row["audio_files"]) for row in manifest),
                "audio_files": len(audio_files),
                "transcripts": len(transcript_files),
                "raw_details": len(raw_details),
                "total_audio_bytes": sum(path.stat().st_size for path in audio_files if path.is_file()),
                "missing_or_empty": missing_or_empty,
                "errors": errors,
                "manifest": str(output / "manifest.csv"),
                "index": str(output / "index.md"),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0 if not errors and not missing_or_empty else 4


if __name__ == "__main__":
    sys.exit(main())
