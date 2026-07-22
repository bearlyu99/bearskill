# bearskill

> 给做生意、做内容的人的 AI skill 库。现在包含 `bear-knowledge` 和 `bear-getnote`：一个管本地生意知识库，一个管 Get笔记/得到大脑录音安全导出。

[![License: MIT](https://img.shields.io/badge/license-MIT-16A34A.svg?style=flat-square)](LICENSE)

bearskill 由 Bear 创建。背后是一套从真实生意里长出来的 AI 工作流方法：不是把文件和录音堆起来，而是让 AI 能长期拿到真材料、知道来源、别乱编。

## 这个库解决什么

大多数人用 AI 的第一道坎，不是不会写提示词，是 AI 手里没有「你自己的料」——它不知道你的真实客户案例、你的产品卖点、你踩过的坑，只能凭空编。编出来的东西，就是那股一眼假的 AI 味。

`bear-knowledge` 把这件事反过来：先花十分钟，把你已经有的素材建成一个知识库，之后每次写朋友圈、写文案、答客户，AI 都从这个库里取你的真料，而不是编。

`bear-getnote` 解决另一件很具体的事：客户或伙伴用 Get笔记/得到大脑录了很多沟通音频，但这些录音散在账号里。它会引导客户本人安全配置 API Key，然后按日期导出录音、转写、原始 JSON 和索引表。

## bear-knowledge 能做五件事

| 能做 | 说明 |
|---|---|
| **建** | 把新文件夹建成生意知识库，或让已有文件夹长出知识库导航 |
| **存** | 把新素材放到合适位置，保留来源，处理重名、版本和隐私 |
| **查** | 从库里定位原始文件，综合回答，并说清依据和时效 |
| **喂** | 写内容时，主动从库里取真实案例、卖点、原话喂给写作，让 AI 用真料而不是空编 |
| **体检** | 检查失效路径、过期数字、版本冲突、散落素材和隐私裸奔 |

比通用知识库工具多一个「喂」——库的终点不是被查询，是每次创作时把你的真实案例喂给写作，反 AI 味。

## bear-getnote 能做什么

| 能做 | 说明 |
|---|---|
| **教客户配置** | 给客户一份手把手教程：自己登录、自己复制 API Key / Client ID |
| **自动打开平台** | 运行配置脚本后自动打开 `https://www.biji.com/openapi` |
| **安全保存凭证** | 凭证只写入本机 `~/.getnote.env`，日志只显示打码后的 key |
| **按日期导出** | 按 `YYYY-MM-DD` 拉取当天 Get笔记/得到大脑录音 |
| **整理交付物** | 输出 `audio/`、`transcripts/`、`raw/`、`manifest.csv`、`index.md` |

边界很清楚：Codex 可以自动把客户带到开放平台门口，但登录、验证码、创建和复制 API Key 必须由客户本人完成。

## 三条让库信得过的纪律

- **真源红线**：读不到的文件当场停、不装读过；过期数字不算数，以最新那条为准。
- **路由收口**：一类事只认一个入口，避免 AI 每次随机挑一个、结果漂移。
- **级联同步**：改一处，所有引用它的地方一次对齐，不留死链。

## 安装

### Claude Code 插件市场

```bash
claude plugin marketplace add bearlyu99/bearskill
claude plugin install bear-knowledge@bear-skills
claude plugin install bear-getnote@bear-skills
```

### 手动安装

```bash
git clone https://github.com/bearlyu99/bearskill.git
cp -r bearskill/skills/bear-knowledge ~/.claude/skills/
cp -r bearskill/skills/bear-getnote ~/.claude/skills/
```

装好后，直接对 AI 说「帮我把这个文件夹建成知识库」或「写条朋友圈，用一下我库里的真实案例，别编」即可。

如果要配置 Get笔记，对 AI 说：

```text
使用 $bear-getnote 帮我配置 Get笔记。
```

手动运行也可以：

```bash
python3 skills/bear-getnote/scripts/setup_getnote.py --open-browser
python3 skills/bear-getnote/scripts/export_getnote_audio.py --date 2026-07-22
```

安全提醒：不要把完整 API Key 发到微信、群聊、GitHub issue 或 AI 聊天窗口；只粘贴到本机终端提示框里。

## 为什么不是又一个知识库工具

很多工具能把文件夹变成知识库。bear-knowledge 的不同在两处：它面向做生意、做内容的人，预设客户案例、产品卖点、成交话术这些目录；而且比「能查」多走一步——靠真源红线、路由收口、级联同步三条纪律让 AI 一直信得过这个库，还能把真料直接喂给写作、反 AI 味。

bear-getnote 则把“客户录音 → 可用素材”这一步标准化。它不代替客户登录，不碰验证码，不收集明文 key；只在客户授权后，把录音和转写导出来，变成后续知识库和内容生产能用的材料。

## 许可证

[MIT](LICENSE) © 2026 Bear
