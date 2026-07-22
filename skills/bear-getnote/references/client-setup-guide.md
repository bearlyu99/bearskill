# Bear Getnote 客户配置教程

这份教程给客户看。目标只有一个：让客户自己完成 Get笔记/得到大脑授权，然后 Codex 才能安全导出她指定日期的录音。

## 一句话说明

你只需要做三件事：

1. 自己登录 Get笔记开放平台。
2. 自己复制 `API Key` 和 `Client ID`。
3. 把这两段内容粘贴到本机终端提示框里，不要发到微信、群聊或 AI 聊天窗口。

后面导出录音、转写、整理文件，都由工具自动完成。

## 开始前准备

请先确认：

- 你有 Get笔记/得到大脑账号，并且能正常登录。
- 你知道自己要授权导出哪一天的录音。
- 你身边有人在电脑上运行 Bear 给你的配置脚本。
- 电脑能打开浏览器。

如果你之前没有用过 Get笔记开放平台，也没关系，照下面做就行。

## 第 0 步：先记住安全边界

API Key 相当于“读取你 Get笔记内容的钥匙”。

所以请记住三条：

1. 不要把完整 API Key 发到微信。
2. 不要把完整 API Key 发到群里。
3. 不要把完整 API Key 发给 AI 聊天窗口。

正确做法是：只粘贴到电脑终端弹出来的输入框里。输入时通常不会显示出来，这是正常的。

看到终端最后出现 `ok: true`，就说明配置成功。

## 第 1 步：运行配置脚本

如果是通过 Codex / Claude 插件安装，让操作电脑的人直接对 AI 说：

```text
使用 $bear-getnote 帮我配置 Get笔记。
```

如果是从 GitHub 仓库手动运行，让操作电脑的人在仓库根目录运行：

```bash
python3 skills/bear-getnote/scripts/setup_getnote.py --open-browser
```

你会看到浏览器自动打开 Get笔记开放平台：

```text
https://www.biji.com/openapi
```

验收标准：

- 浏览器打开了 Get笔记/得到大脑相关页面。
- 如果页面要求登录，你能看到登录入口、扫码入口或验证码入口。

## 第 2 步：你自己登录 Get笔记

你需要自己完成登录。

可能出现的登录方式：

- 手机号验证码
- 微信扫码
- 得到账号登录

这一步必须你本人操作。别人不要替你收验证码，也不要替你扫码。

验收标准：

- 页面不再停留在登录状态。
- 你能看到开放平台、API Key、Client ID、应用、令牌、创建、复制之类的入口。

## 第 3 步：找到 API Key 和 Client ID

在开放平台页面里，找到类似下面的区域：

```text
API Key
Client ID
创建
复制
Token
开放接口
```

如果还没有 API Key，就点“创建”或类似按钮。

如果已经有 API Key，就直接点复制。

你需要拿到两段内容：

```text
GETNOTE_API_KEY
GETNOTE_CLIENT_ID
```

常见格式大概长这样：

```text
API Key: gk_live_xxx...
Client ID: cli_xxx...
```

验收标准：

- API Key 看起来以 `gk_live_` 或 `gk_test_` 开头。
- Client ID 看起来以 `cli_` 开头。
- 两个都复制到了剪贴板或临时安全位置。

注意：不要截图发出来，不要发完整明文。

## 第 4 步：回到终端粘贴

回到刚才运行脚本的终端。

它会提示你输入：

```text
GETNOTE_API_KEY:
GETNOTE_CLIENT_ID:
```

你分别粘贴进去。

输入时屏幕上可能什么都不显示，这是为了保护密钥，不是卡住。

验收标准：

- 粘贴第一段后按回车。
- 粘贴第二段后按回车。
- 等待 5 到 30 秒。

## 第 5 步：看到配置成功

如果成功，终端会出现类似结果：

```json
{
  "ok": true,
  "env_file": "/Users/xxx/.getnote.env",
  "api_key": "gk_liv...abcd",
  "client_id": "cli_xx...wxyz",
  "api_result": {
    "success": true,
    "total": 123,
    "sample_count": 20
  }
}
```

看到 `ok: true` 就算成功。

你不需要理解里面所有字段，只要确认：

```text
ok: true
```

如果看到 `ok: false`，把错误截图发给操作员，但不要截完整 API Key。

## 第 6 步：告诉操作员要导出哪一天

配置成功后，你只需要告诉操作员日期。

例如：

```text
请导出 2026-07-22 的录音。
```

操作员会运行：

```bash
python3 skills/bear-getnote/scripts/export_getnote_audio.py --date 2026-07-22
```

导出成功后，会生成：

```text
audio/          音频文件
transcripts/    转写文本
raw/            原始接口数据
manifest.csv    表格索引
index.md        总目录
```

验收标准：

- 录音文件数量和接口识别的录音数量一致。
- 没有空文件。
- 没有下载错误。

## 常见问题

### 页面打不开

先确认网络能访问：

```text
https://www.biji.com/openapi
```

如果公司网络拦截，换手机热点或家庭网络。

### 找不到 API Key

可能原因：

- 没登录对账号。
- 页面叫“开放平台”“开发者”“令牌”“Token”，不一定直接叫 API Key。
- 账号没有开放平台权限或会员权限。

处理方式：先在 Get笔记里确认会员/API 权限，再刷新开放平台页面。

### 粘贴后显示 401 或 403

通常是这几个原因：

- API Key 复制少了字符。
- Client ID 复制错了。
- API Key 过期了。
- API Key 和 Client ID 不是同一个账号/同一个应用下的。

处理方式：重新复制一遍，别手打。

### 显示 not_member 或 10201

说明当前账号可能没有 API 权限或会员权限。

处理方式：到 Get笔记/得到大脑里确认会员状态，或者在开放平台页面查看权限提示。

### 终端输入时看不到字

这是正常的。密钥输入默认隐藏，是为了防止旁边的人看到。

### 我能不能把 Key 发给 Bear？

不建议。

最安全做法是：只在你的电脑本地粘贴，脚本自动保存到 `~/.getnote.env`。之后 Bear 或操作员只看打码结果，不看完整 key。

## 给客户的最终确认话术

你可以直接回复操作员：

```text
我这边已经看到 ok: true 了，可以导出。
日期是：YYYY-MM-DD。
```

如果失败，就回复：

```text
我这边没有看到 ok: true，页面/终端提示是：XXX。
```

注意：失败截图里不要露出完整 API Key。
