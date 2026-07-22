---
name: bear-getnote
description: Bear 专用的 Get笔记/得到大脑连接与录音导出 Skill。用户说“导出 Get笔记录音”“爬取 Get笔记某天录音”“把今天/某天得到大脑音频拉出来”“帮伙伴配置 Get笔记 API Key”“打开 Get笔记开放平台让客户自己拿 key”“给客户 Get笔记配置教程”时使用。支持客户自助拿 API Key/Client ID、本地安全配置、凭证校验、按日期导出录音 mp3、转写 Markdown、原始 JSON、manifest.csv 和 index.md。
---

# Bear Getnote

## 适用边界

用这个 Skill 做三件事：

1. **给客户教程**：客户本人如何登录 Get笔记开放平台、复制 API Key / Client ID、完成授权。
2. **配置凭证**：打开开放平台，让客户本人登录、创建并复制凭证；脚本把凭证写入本机 `~/.getnote.env` 并校验。
3. **导出录音**：按日期从 Get笔记官方 OpenAPI 拉列表、筛录音、拉详情、下载音频、保存转写和索引。

详细客户教程见 `references/client-setup-guide.md`。当 Bear 要把教程发给客户，先读取那份 reference，再按客户视角输出。

优先使用官方接口 `https://openapi.biji.com`，不要把它说成网页黑爬。只有官方 API 不可用且 Bear 明确要求网页登录导出时，才考虑浏览器/RPA 辅助。

执行脚本时，优先按当前 `SKILL.md` 所在目录解析 `scripts/`。如果是从 GitHub 仓库手动运行，下面命令默认在仓库根目录执行。

## 安全硬规则

- 不要让客户把完整 API Key 发进聊天。
- 不要在命令参数、日志、最终回复里展示完整 key；只允许打码，如 `gk_liv...abcd`。
- 登录、验证码、授权、创建 key 由客户本人完成。
- 默认把凭证写入 `~/.getnote.env`，权限应为 `0600`。不要写入 git 仓库。
- 如果当前目录是 git 仓库，确认 `.env` / `*.env` 不被提交；不确定就用 `~/.getnote.env`。
- 导出的录音、转写、raw JSON 都可能含隐私，最终回复只报数量、路径和校验结果，不展开客户原话。

## 快速命令

配置客户/伙伴电脑：

```bash
python3 skills/bear-getnote/scripts/setup_getnote.py --open-browser
```

检查本机是否已配好：

```bash
python3 skills/bear-getnote/scripts/setup_getnote.py --check
```

导出某天录音到当前项目：

```bash
python3 skills/bear-getnote/scripts/export_getnote_audio.py --date 2026-07-22
```

导出到指定目录：

```bash
python3 skills/bear-getnote/scripts/export_getnote_audio.py --date 2026-07-22 --output ./outputs/getnote_recordings_2026-07-22
```

只看会导出哪些录音，不下载音频：

```bash
python3 skills/bear-getnote/scripts/export_getnote_audio.py --date 2026-07-22 --dry-run
```

## 工作流

### 1. 给客户发配置说明

客户第一次接入前，读取 `references/client-setup-guide.md`，把里面的“客户需要自己做什么”发给客户。

核心边界：

- Codex 可以自动打开页面、接收本地粘贴、校验接口。
- 客户必须自己登录、自己收验证码、自己创建/复制 API Key。
- API Key 不发微信、不发群、不发聊天窗口，只粘贴到本机终端提示框。

### 2. 判断是否已有凭证

先运行：

```bash
python3 skills/bear-getnote/scripts/setup_getnote.py --check
```

如果显示 `ok: true`，直接进入导出。

如果缺凭证，运行：

```bash
python3 skills/bear-getnote/scripts/setup_getnote.py --open-browser
```

脚本会自动打开 `https://www.biji.com/openapi`，客户完成登录和复制后，回到终端粘贴。

### 3. 导出录音

运行导出脚本，至少提供 `--date YYYY-MM-DD`。

脚本会输出：

- `audio/`：下载的 mp3/m4a 等音频
- `transcripts/`：每条录音的元数据、AI 摘要、原始转写
- `raw/`：列表页和每条详情 JSON
- `manifest.csv`：表格索引
- `manifest.json`：结构化索引
- `index.md`：人看的总索引

默认输出目录是当前目录下：

```text
outputs/getnote_recordings_YYYY-MM-DD/
```

## 验收

导出完成后必须检查脚本返回的 JSON 摘要：

- `date_note_count`：当天笔记总数
- `date_audio_count`：当天录音类数量
- `downloaded_audio_files`：实际下载音频数
- `missing_or_empty`：必须为空
- `errors`：必须为空

再用文件数复核：

```bash
find <output>/audio -type f | wc -l
find <output>/transcripts -type f | wc -l
find <output>/raw -name 'detail_*.json' -type f | wc -l
du -sh <output>
```

只有 `downloaded_audio_files == date_audio_count` 且没有空文件，才能汇报 `✅ 已可用`。

## API 说明

认证头：

```text
Authorization: $GETNOTE_API_KEY
X-Client-ID: $GETNOTE_CLIENT_ID
```

接口：

```text
GET /open/api/v1/resource/note/list?since_id=0
GET /open/api/v1/resource/note/detail?id={note_id}
```

录音类型：

```text
audio
meeting
local_audio
internal_record
class_audio
recorder_audio
recorder_flash_audio
```

详情字段：

- `data.note.audio.original`：原始转写
- `data.note.content`：AI 摘要
- `data.note.attachments[]`：附件
- `attachments[].url`：带签名的下载地址
- `attachments[].duration`：通常为毫秒

## 常见失败

- `not_member` / `10201`：账号可能不是会员或开放平台权限不足，让客户在 Get笔记里确认会员/API 权限。
- `401/403`：key 或 client id 错、过期、复制不完整。
- 当天没有录音：先看 `date_note_count`，可能当天只有链接/文字笔记。
- 下载 URL 过期：重新跑导出脚本，它会重新拉详情拿新的签名 URL。
