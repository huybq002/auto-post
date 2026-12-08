# auto-post

Mỗi ngày Claude Code tự động: tìm tin công nghệ hot → viết bài tăng tương tác → đăng lên Fanpage Facebook.

## Setup
1. Tạo Facebook App, xin quyền `pages_manage_posts`, `pages_read_engagement`; lấy **Page Access Token dài hạn** (long-lived) và **Page ID**.
2. Repo → Settings → Secrets: `ANTHROPIC_API_KEY`, `FB_PAGE_ID`, `FB_PAGE_ACCESS_TOKEN`. (Tuỳ chọn) Variable `PAGE_NICHE` mô tả page để chỉnh giọng văn.
3. Actions → *Daily tech post* → Run workflow với `dry_run=true` để xem thử, sau đó để cron chạy (08:00 VN).

Chạy local: `DRY_RUN=1 python3 scripts/daily_post.py`

## Về group
Facebook đã gỡ API đăng bài vào group, và bot/automation đăng group vi phạm điều khoản (dễ bị khoá tài khoản cá nhân + page). Script chỉ tạo sẵn **bản nháp cho group** (in ra log và GitHub Step Summary) để bạn copy-paste thủ công trong 30 giây.
