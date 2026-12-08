#!/usr/bin/env python3
"""Daily job: Claude Code researches hot tech news -> writes a post -> publishes to a Facebook Page.

Group sharing is NOT automated (Facebook removed the Groups posting API and bans bot posting);
instead the script produces ready-to-paste drafts for each group.

Env vars:
  FB_PAGE_ID, FB_PAGE_ACCESS_TOKEN   required to publish (otherwise dry-run)
  DRY_RUN=1                          force dry-run
  CLAUDE_BIN                         path to claude CLI (default: claude)
  PAGE_NICHE                         optional page description to tailor tone
"""
import datetime as dt
import json
import os
import re
import subprocess
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
POSTS_DIR = ROOT / "posts"
GRAPH = "https://graph.facebook.com/v21.0"


def recent_topics(n=7):
    files = sorted(POSTS_DIR.glob("*.json"))[-n:]
    out = []
    for f in files:
        try:
            out.append(json.loads(f.read_text())["topic"])
        except Exception:
            pass
    return out


def build_prompt(today, avoid):
    niche = os.environ.get("PAGE_NICHE", "trang tin công nghệ cho cộng đồng người Việt")
    avoid_txt = "\n".join(f"- {t}" for t in avoid) or "(chưa có)"
    return f"""Hôm nay là {today}. Bạn là biên tập viên của {niche}.

Nhiệm vụ:
1. Dùng WebSearch để tìm 1 tin công nghệ HOT nhất trong 24-48 giờ qua (AI, phần mềm, phần cứng, bảo mật, startup...). Ưu tiên nguồn uy tín, xác minh bằng ít nhất 2 nguồn.
2. KHÔNG chọn các chủ đề đã đăng gần đây:
{avoid_txt}
3. Viết 1 bài đăng Facebook tiếng Việt: 
   - Dòng đầu là hook gây tò mò (không clickbait sai sự thật), 
   - 3-5 ý chính ngắn gọn, dễ hiểu, có emoji vừa phải, 
   - Chỉ nêu sự thật có trong nguồn, không bịa số liệu, 
   - Kết thúc bằng 1 câu hỏi mở để kích thích bình luận, 
   - 2-4 hashtag. Tối đa 1200 ký tự.
4. Viết thêm 1 bản ngắn hơn (<=500 ký tự) dành để chia sẻ vào group công nghệ, giọng thảo luận, không quảng cáo.

CHỈ trả về một JSON hợp lệ (không markdown, không giải thích) dạng:
{{"topic": "...", "post": "...", "group_post": "...", "link": "URL nguồn chính", "sources": ["url1", "url2"]}}"""


def run_claude(prompt):
    claude = os.environ.get("CLAUDE_BIN", "claude")
    cmd = [claude, "-p", prompt, "--output-format", "json",
           "--allowedTools", "WebSearch", "WebFetch", "--max-turns", "15"]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    if res.returncode != 0:
        sys.exit(f"claude failed ({res.returncode}): {res.stderr[:500]}")
    envelope = json.loads(res.stdout)
    text = envelope.get("result", "")
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        sys.exit(f"No JSON in claude output: {text[:500]}")
    data = json.loads(m.group(0))
    for k in ("topic", "post", "group_post", "link"):
        if not data.get(k):
            sys.exit(f"Missing field '{k}' in claude output")
    return data


def publish_to_page(message, link):
    page_id = os.environ["FB_PAGE_ID"]
    token = os.environ["FB_PAGE_ACCESS_TOKEN"]
    body = urllib.parse.urlencode(
        {"message": message, "link": link, "access_token": token}).encode()
    req = urllib.request.Request(f"{GRAPH}/{page_id}/feed", data=body)
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())


def main():
    today = dt.date.today().isoformat()
    out_file = POSTS_DIR / f"{today}.json"
    if out_file.exists():
        sys.exit(f"Already posted today ({out_file}); skipping.")

    data = run_claude(build_prompt(today, recent_topics()))
    dry = os.environ.get("DRY_RUN") == "1" or not (
        os.environ.get("FB_PAGE_ID") and os.environ.get("FB_PAGE_ACCESS_TOKEN"))

    if dry:
        print("[DRY RUN] would post to page:\n")
    else:
        data["facebook"] = publish_to_page(data["post"], data["link"])
        print("Published:", data["facebook"])

    print(data["post"])
    print("\n--- Draft for tech groups (paste manually) ---\n" + data["group_post"])

    if not dry:
        POSTS_DIR.mkdir(exist_ok=True)
        out_file.write_text(json.dumps(data, ensure_ascii=False, indent=2))

    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a") as f:
            f.write(f"## {data['topic']}\n\n{data['post']}\n\n### Draft cho group\n\n{data['group_post']}\n")


if __name__ == "__main__":
    main()
