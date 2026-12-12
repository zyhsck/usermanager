# 用户管理系统 · 一体化版

一个装好就能用的用户中心：**Web 界面 + API + OAuth 授权**都在同一个程序里。

不需要另外安装数据库，不需要 Redis，不需要写配置。双击一个脚本就能跑起来。

> 本文是唯一现行文档。旧文件 `README-with-examples.md` 记录的是原版接口，部分参数已失效，请勿照抄。

---

## 先看目录

| 章节 | 内容 |
| --- | --- |
| [1. 它能做什么](#1-它能做什么) | 功能一览 |
| [2. 五分钟跑起来](#2-五分钟跑起来) | Windows / Linux / Docker 启动 |
| [3. 第一次登录](#3-第一次登录) | 管理员账号在哪 |
| [4. 名词解释](#4-名词解释) | 新手容易懵的词 |
| [5. Web 界面全攻略](#5-web-界面全攻略) | 每个页面怎么点 |
| [6. API 接口手册](#6-api-接口手册) | 所有接口 + 例子 |
| [7. OAuth 接入指南](#7-oauth-接入指南) | 第三方登录怎么接 |
| [8. 配置文件和数据在哪](#8-配置文件和数据在哪) | 备份、改配置 |
| [9. 日常维护](#9-日常维护) | 自检、日志、故障排查 |
| [10. 安全提醒](#10-安全提醒) | 上线前必做 |

---

## 1. 它能做什么

| 模块 | 能做的事 |
| --- | --- |
| 账号 | 注册、登录、退出、改密码、头像、邮箱/电话/个人资料 |
| 权限 | VIP / 管理员 / API 使用权，用户申请、管理员审核 |
| 用户管理 | 管理员直接加人、删人、改权限 |
| 用户数据 | 给每个用户存自定义键值对，支持单个和批量读写 |
| 服务器设置 | 注册开关、人数上限、会话超时、日志级别、维护模式、SMTP 邮件 |
| OAuth | 签发令牌、校验令牌、刷新令牌，供第三方应用接入 |
| 多语言 | 中文 / 英文切换 |

技术上是 Flask 单进程 + 一个 SQLite 文件。数据全部在项目目录里，拷走目录就是备份。

---

## 2. 五分钟跑起来

### Windows（最常见）

1. 装 Python 3.9 以上：https://www.python.org/downloads/ ，安装时**勾选 “Add Python to PATH”**。
2. 把整个项目文件夹解压到一个简单路径，例如 `D:\usermanager`（路径别带中文和空格更省心）。
3. **双击 `start.bat`**。
4. 第一次会看到终端依次打印：建虚拟环境 → 装依赖 → 生成密钥 → 初始化，约 30～60 秒。
5. 浏览器自动打开 `http://127.0.0.1:5004`。以后再启动只需等 2 秒。

> 终端窗口不要关，关了服务就停了。要停服务按 `Ctrl+C`。

### macOS / Linux

```bash
cd usermanager
chmod +x start.sh
./start.sh
```

### Docker（可选）

```bash
cd usermanager
docker compose up -d --build
```

访问 `http://127.0.0.1:5004`。停止：`docker compose down`。

### 手动启动（想自己控制时）

```bash
python boot.py                  # 自动建环境 + 启动 + 打开浏览器
python boot.py --no-browser     # 不开浏览器
python boot.py --port 8080      # 换端口，访问 http://127.0.0.1:8080
```

### 启动后检查

浏览器看到登录页就成功了。如果打不开，先看[常见问题](#常见问题)。

---

## 3. 第一次登录

首次启动会自动创建管理员，账号密码在**两个地方**：

1. 终端打印的 “首次启动完成” 信息里；
2. 文件 `instance/INITIAL_ADMIN.txt`：

```text
USERNAME=admin
PASSWORD=xxxxxxxxxxxxxxxx
URL=http://127.0.0.1:5004
```

用这里的用户名密码登录。**登录后第一件事**：进「设置 → 个人资料」把密码改掉。

想自定义初始管理员，在启动前设置环境变量 `ADMIN_USERNAME` / `ADMIN_PASSWORD` 即可。

---

## 4. 名词解释

| 词 | 大白话 |
| --- | --- |
| **会话（session）** | 你登录后在浏览器里存的“已登录”小票。只要浏览器不清理，就不用重复登录。 |
| **普通用户** | 注册就能当。能看自己的资料、申请权限、改设置。 |
| **VIP** | 一个标记位，目前仅用于展示和令牌内容，业务上不额外放行接口。 |
| **管理员（admin）** | 能审核申请、管理用户、看所有用户数据、改服务器设置。 |
| **api_token** | 用户级别的 API 密码。管理员批准你的“API 使用权”申请后自动生成。 |
| **server_token** | 服务器级别的管理员密码，写在「服务器设置」里。程序之间调用接口时用。 |
| **OAuth 客户端** | 一个第三方应用。注册后拿到 `client_id` 和 `client_secret`，用它换令牌。 |
| **access_token / refresh_token** | 访问令牌（1 小时有效）和刷新令牌（30 天有效），第三方应用用来证明“我是谁”。 |
| **key / value** | 用户数据的“键”和“值”。比如 `key=theme`、`value=dark`。键最长 50 字符，值最长 1000 字符。 |

---

## 5. Web 界面全攻略

### 5.1 页面地图

```
/  ──→ /home（登录后显示成功提示）
        └──→ /dashboard 仪表盘（所有功能入口都在这）
             ├── /apply          申请权限（所有人）
             ├── /apply_change   审核权限（管理员）
             ├── /user_manage    用户管理（管理员）
             ├── /user_data_manage 用户数据管理（管理员）
             ├── /setting        设置（个人资料所有人；服务器/OAuth 仅管理员）
             └── /logout         退出登录
```

没登录访问任何功能页都会自动跳到 `/login`。管理员开着维护模式时，普通用户访问任意页面都会看到维护提示（HTTP 503），管理员不受影响。

### 5.2 注册

打开 `http://127.0.0.1:5004/signup`，填写用户名、密码，点「注册」→ 自动跳到登录页。

如果管理员关了注册或人数已满，页面会提示「当前系统已关闭注册」或「用户数量已达上限」。

### 5.3 登录 / 退出

登录页 `/login` 输入用户名、密码。成功后跳 `/home`，点页面里的「仪表盘」进入主界面。密码错误会红字提示。

点仪表盘底部「登出」即退出（`/logout`）。

右上角有 `English | 中文` 切换，语言选择存浏览器 Cookie 30 天。

### 5.4 仪表盘 `/dashboard`

- 顶部一排图标：申请权限、修改权限、用户管理、用户数据、设置（后三个中的管理类图标只给管理员看）。
- 中间：头像、用户名、VIP 状态、管理员状态。点头像直接进设置。
- 底部：登出。

### 5.5 申请权限 `/apply`（普通用户）

1. 仪表盘点「申请权限」。
2. 下拉选权限：`vip` / `admin`（管理员）/ `api`（API 使用权）。
3. 填申请理由，点「提交申请」。
4. 同一种权限**只能申请一次**，重复提交会提示「您已经申请过该权限」。
5. 开启邮件后，提交成功和审核结果都会发到你设置页填的邮箱。

### 5.6 审核权限 `/apply_change`（管理员）

仪表盘点「修改权限」。列表按申请时间倒序：

- 「待审核」：点「通过」或「拒绝」。
- 已处理：点「是」/「否」可以改判。

通过 `api` 申请后，系统会给该用户生成一个 `api_token`。

### 5.7 用户管理 `/user_manage`（管理员）

仪表盘点「用户管理」。

| 操作 | 怎么点 |
| --- | --- |
| 加用户 | 右上「添加用户」→ 填用户名、密码 → 可勾选 VIP / admin → 「添加」 |
| 改权限 | 对应用户行点「更多」→ 弹窗里勾 VIP / admin → 「保存」 |
| 删用户 | 对应用户行点「删除」→ 确认弹窗点确定 |

注意：删除用户不可恢复；改自己的管理员标记前想清楚，改完自己就进不来管理页了。

### 5.8 用户数据管理 `/user_data_manage`（管理员）

仪表盘点「用户数据」。列表显示所有用户的数据（用户名、键、值）。

- 「添加数据」：用户名默认是你自己，管理员可改成任意用户名；填键、值 → 保存。
- 「编辑」：值和用户名可改，**键不可改**（改键请用“删除 + 新增”）。
- 「删除」：弹窗确认。

这个页面走的是普通登录态接口，管理员不需要手填 api_token。

### 5.9 设置 `/setting`

设置页顶部三个图标，点哪个显示哪块内容：

#### ① 个人资料（所有人）

| 项目 | 说明 |
| --- | --- |
| 头像 | 点「选择文件」上传。支持 png/jpg/jpeg/gif/webp，最大 5MB。保存后预览立刻刷新。 |
| 用户名 | 只读，不能改。 |
| 密码 | 留空 = 不修改；填了至少 6 位，保存后立即生效，下次登录用新密码。 |
| 邮箱 | 用于接收权限申请通知邮件。 |
| 电话 / 真实姓名 / 简介 / 位置 / 个人网站 | 普通资料，随便填。 |

填完点「保存个人信息」，右上角会弹提示。

#### ② 服务器设置（仅管理员）

| 项目 | 说明 |
| --- | --- |
| 服务器令牌 | 程序间调用的管理员密码。**默认是 `zyhisgood`，上线前一定要改。** 留空或显示掩码表示不修改。 |
| 服务器名称 | 系统显示名，也是邮件落款名。 |
| 允许注册 | 关掉后新用户无法注册，老用户不受影响。 |
| 最大用户数 | 达到上限后拒绝新注册，范围 1～1000000。 |
| 会话超时 | 秒数，范围 60 秒～30 天，默认 86400（1 天）。 |
| 日志级别 | debug / info / warning / error。 |
| 维护模式 | 开启后普通用户看到维护页，管理员照常用。 |
| 维护消息 | 维护页上显示的文字。 |

#### ③ 邮件服务器（在服务器设置同一页下方）

| 项目 | 说明 |
| --- | --- |
| 启用邮件 | 不开的话下面配置不生效，测试按钮会提示「邮件功能未启用」。 |
| SMTP 服务器 / 端口 | 例如 QQ 邮箱：`smtp.qq.com` / `587`。 |
| SMTP 用户名 / 密码 | 邮箱账号和授权码（不是登录密码）。密码框显示掩码时表示沿用已保存的值。 |
| 使用 TLS | 一般端口 587 勾选；465 端口可不勾（程序会自动走 SSL）。 |
| 发件人邮箱 | 显示的发件地址。 |
| 测试收件人 | 留空就发到发件人邮箱。 |

流程：**先点「保存服务器设置」，再点「发送测试邮件」**。收到邮件说明配置正确。

#### ④ OAuth 客户端（仅管理员）

- 点「添加新客户端」→ 填名称、重定向 URI → 勾选启用 → 保存。
- 创建成功后弹窗显示 `client_id` 和 `client_secret`，**密钥只显示这一次**，立刻复制保存。
- 列表里可以「编辑」「停用/启用」「删除」。停用的客户端不能换令牌。
- 重定向 URI 必须与第三方应用里填的**一字不差**，且必须是 `http://` 或 `https://` 开头。

### 5.10 维护模式效果

管理员打开维护模式后，普通用户刷新任意页面会看到 `templates/maintenance.html` 的内容（含管理员设置的提示语），状态码 503。关掉开关立即恢复。

---

## 6. API 接口手册

### 6.1 认证方式一览

| 方式 | 怎么用 | 适用接口 |
| --- | --- | --- |
| 浏览器会话 | 先 POST `/login`，之后带上 Cookie | 几乎所有 Web 和 API 接口 |
| `api_token` | JSON 或查询参数里带用户的 api_token | `/api/<action>`、`/api/user_data` 的单键读和删 |
| `server_token` | JSON 或查询参数里带服务器令牌，等价于管理员，配合 `username` 指定目标用户 | `/api/user_data` |
| OAuth 令牌 | 请求头 `Authorization: Bearer <access_token>` | 第三方应用自己的资源接口（本项目只负责签发和校验） |

所有 JSON 接口都要设置请求头 `Content-Type: application/json`。

常见状态码：

| 码 | 含义 |
| --- | --- |
| 200 | 成功 |
| 400 | 参数错了或没带全 |
| 401 | 未登录 / 令牌无效 |
| 403 | 权限不够 / token 不对 |
| 404 | 数据或用户不存在 |
| 500 | 服务端出错，看日志 |

---

### 6.2 用户数据：`/api/user_data`

#### GET —— 读数据

| 参数 | 位置 | 说明 |
| --- | --- | --- |
| `key` | 查询串 | 可选。不填 = 返回自己全部数据；填了 = 只返回这一条 |
| `api_token` | 查询串 | **带 `key` 时必须带**，值为该用户的 api_token；未开通 API 权限的账号留空即可 |
| `username` | 查询串 | 管理员或 server_token 时指定目标用户 |
| `server_token` | 查询串 | 管理员令牌，带上后可按 `username` 读任意用户数据 |

```bash
# 读自己全部数据（登录后带 Cookie）
curl -b cookies.txt http://127.0.0.1:5004/api/user_data

# 读自己的某个键
curl -b cookies.txt "http://127.0.0.1:5004/api/user_data?key=theme&api_token=用户的token"

# 服务器读指定用户的数据
curl "http://127.0.0.1:5004/api/user_data?username=zhangsan&server_token=你的服务器令牌"
```

返回单条示例：

```json
{
  "id": 1,
  "user_id": "zhangsan",
  "data_key": "theme",
  "data_value": "dark",
  "created_at": "2026-12-12 10:00:00",
  "updated_at": "2026-12-12 10:05:00"
}
```

不指定 `key` 时返回数组。值原本是 JSON 对象/数组的会自动解析成对象。

#### POST —— 写数据（有则更新，无则新增）

请求体：`key`（必填，≤50 字符）、`value`（必填，≤1000 字符，可为字符串/对象/数组）、可选 `username`、`server_token`。

```bash
curl -b cookies.txt -X POST http://127.0.0.1:5004/api/user_data \
  -H 'Content-Type: application/json' \
  -d '{"key":"theme","value":"dark"}'
```

特殊键 `profile`：值必须是对象，新内容会**合并**进已有 profile，不会整体覆盖。

```bash
curl -b cookies.txt -X POST http://127.0.0.1:5004/api/user_data \
  -H 'Content-Type: application/json' \
  -d '{"key":"profile","value":{"name":"张三","age":30}}'
```

管理员/服务器写他人数据时，还需在查询串带 `api_token`（值为目标用户的 token；目标未开通则可留空），例如：

```bash
curl -X POST "http://127.0.0.1:5004/api/user_data?api_token=目标用户的token" \
  -H 'Content-Type: application/json' \
  -d '{"key":"vip_level","value":"3","username":"zhangsan","server_token":"你的服务器令牌"}'
```

#### DELETE —— 删数据

| 参数 | 位置 | 说明 |
| --- | --- | --- |
| `key` | 查询串 | 必填，要删的键 |
| `api_token` | 查询串 | 需要；未开通 API 权限的账号留空即可 |
| `username` | 查询串 | 管理员指定目标用户 |
| `server_token` | 查询串 | 管理员令牌 |

```bash
curl -b cookies.txt -X DELETE \
  "http://127.0.0.1:5004/api/user_data?key=theme&api_token=用户的token"
```

---

### 6.3 批量数据：`/api/user_data/bulk`

一次操作多条，**只操作当前登录用户自己的数据**，不支持管理员代操作。

#### POST —— 批量增改查

```bash
curl -b cookies.txt -X POST http://127.0.0.1:5004/api/user_data/bulk \
  -H 'Content-Type: application/json' \
  -d '{
    "operations": [
      {"key":"k1","value":"v1","action":"add"},
      {"key":"k2","value":"v2","action":"update"},
      {"key":"k1","value":"占位","action":"get"}
    ]
  }'
```

`action` 取值：

| 值 | 行为 |
| --- | --- |
| `add` | 键已存在则记为失败 |
| `update` | 键不存在则记为失败 |
| `get` | 读取该键；注意校验要求每项都要带 `value` 字段，随便给个占位值即可 |

返回示例：

```json
{
  "message": "批量操作完成，成功 2 条，失败 1 条",
  "success_count": 2,
  "total_count": 3,
  "failed_operations": [{"key": "k2", "error": "数据不存在"}]
}
```

#### DELETE —— 批量删

两种写法都对：

```bash
# 写法一：直接给键名数组
curl -b cookies.txt -X DELETE http://127.0.0.1:5004/api/user_data/bulk \
  -H 'Content-Type: application/json' -d '["k1","k2"]'

# 写法二：operations 数组
curl -b cookies.txt -X DELETE http://127.0.0.1:5004/api/user_data/bulk \
  -H 'Content-Type: application/json' \
  -d '{"operations":[{"key":"k1","action":"delete"}]}'
```

---

### 6.4 账号类：`/api/<action>`

四个动作，统一 `POST`，请求体都要带 `username` 和该用户的 `api_token`。

| 路径 | 作用 | 额外参数 |
| --- | --- | --- |
| `/api/get_user_info` | 查用户信息（含 api_token、邮箱、资料等） | — |
| `/api/get_server_info` | 查服务器信息（用户数、时间、SMTP 配置，密码打码） | — |
| `/api/get_user_list` | 拿全部用户名数组 | — |
| `/api/delete_user` | 删除指定用户 | `witch_user`：要删的用户名（注意是这个拼写） |

```bash
curl -X POST http://127.0.0.1:5004/api/get_user_info \
  -H 'Content-Type: application/json' \
  -d '{"username":"zhangsan","api_token":"用户的api_token"}'

curl -X POST http://127.0.0.1:5004/api/delete_user \
  -H 'Content-Type: application/json' \
  -d '{"username":"admin","api_token":"管理员的api_token","witch_user":"zhangsan"}'
```

`api_token` 缺失返回 400，错误返回 403。

---

### 6.5 设置类接口

| 接口 | 权限 | 说明 |
| --- | --- | --- |
| `POST /api/settings/profile` | 登录用户 | 个人资料；支持 JSON 或表单上传（头像） |
| `POST /api/settings/server` | 管理员 | 服务器设置，保存即生效 |
| `POST /api/settings/mail/test` | 管理员 | 发测试邮件 |

#### 改个人资料

```bash
curl -b cookies.txt -X POST http://127.0.0.1:5004/api/settings/profile \
  -H 'Content-Type: application/json' \
  -d '{"email":"a@b.com","phone":"13800000000","password":"新密码"}'
```

可写字段：`email`、`phone`、`real_name`、`bio`、`location`、`website`、`usericon_url`、`password`。密码至少 6 位，留空不改。头像上传用 `multipart/form-data`，字段名 `usericon`。

#### 改服务器设置

```bash
curl -b cookies.txt -X POST http://127.0.0.1:5004/api/settings/server \
  -H 'Content-Type: application/json' \
  -d '{
    "server_name":"我的用户中心",
    "allow_registration":false,
    "max_users":100,
    "session_timeout":3600,
    "log_level":"info",
    "maintenance_mode":false,
    "maintenance_message":"",
    "server_token":",
    "smtp_settings":{
      "enabled":false,"server":"","port":587,"username":"",
      "password":"********","use_tls":true,"from_email":""
    }
  }'
```

`server_token` 和 SMTP 密码传空字符串或 `********` 表示沿用旧值。改完立即生效，不用重启。

#### 测邮件

```bash
curl -b cookies.txt -X POST http://127.0.0.1:5004/api/settings/mail/test \
  -H 'Content-Type: application/json' -d '{"to":"you@example.com"}'
```

没启用邮件会返回：`{"error":"邮件功能未启用，请先在服务器设置中开启"}`，HTTP 400。

---

### 6.6 OAuth 客户端管理：`/api/oauth/clients`

需登录。所有客户端只属于创建者，管理员也只能管自己建的。

| 方法 | 说明 | 参数 |
| --- | --- | --- |
| `GET` | 列出自己的客户端；带 `?client_id=xxx` 查单个 | — |
| `POST` | 新建 | JSON：`name`、`redirect_uri`、`is_active`（可选，默认 true） |
| `PUT` | 编辑 | JSON：`client_id`（必填）、`name`、`redirect_uri`、`is_active` |
| `DELETE` | 删除 | 查询串 `?client_id=xxx` |

```bash
# 新建（返回的 client_secret 只显示这一次）
curl -b cookies.txt -X POST http://127.0.0.1:5004/api/oauth/clients \
  -H 'Content-Type: application/json' \
  -d '{"name":"我的应用","redirect_uri":"http://127.0.0.1:3000/callback","is_active":true}'

# 停用
curl -b cookies.txt -X PUT http://127.0.0.1:5004/api/oauth/clients \
  -H 'Content-Type: application/json' \
  -d '{"client_id":"你的client_id","is_active":false}'

# 删除
curl -b cookies.txt -X DELETE \
  "http://127.0.0.1:5004/api/oauth/clients?client_id=你的client_id"
```

编辑时只传要改的字段即可，不会把没传的字段清空。

---

## 7. OAuth 接入指南

### 7.1 准备

1. 在「设置 → OAuth 客户端」里建一个客户端，拿到 `client_id`、`client_secret`。
2. 填好第三方应用的回调地址，例如 `http://127.0.0.1:3000/callback`，必须和注册时完全一致。
3. 客户端必须是「启用」状态。

### 7.2 方式 A：浏览器授权（隐式流程）

把用户浏览器跳转到：

```text
http://127.0.0.1:5004/oauth/authorize?client_id=你的ID&redirect_uri=http%3A%2F%2F127.0.0.1%3A3000%2Fcallback&response_type=token&state=随机串
```

- 用户没登录会先跳到登录页，登录完自动继续授权。
- 授权成功后跳回你的回调地址，URL 查询串里带 `access_token`、`refresh_token`、`token_type=Bearer`、`expires_in=3600`、`state`。
- 回调地址必须带 `http://` 或 `https://`，不支持纯内网协议。

### 7.3 方式 B：服务端换令牌（密码模式）

```bash
curl -X POST http://127.0.0.1:5004/oauth/token \
  -H 'Content-Type: application/json' \
  -H 'Client-ID: 你的client_id' \
  -H 'Client-Secret: 你的client_secret' \
  -d '{"grant_type":"password","username":"zhangsan","password":"用户密码"}'
```

返回：

```json
{
  "success": true,
  "access_token": "eyJhbGci...",
  "token_type": "Bearer",
  "expires_in": 3600,
  "refresh_token": "eyJhbGci..."
}
```

刷新令牌：

```bash
curl -X POST http://127.0.0.1:5004/oauth/token \
  -H 'Client-ID: 你的client_id' -H 'Client-Secret: 你的client_secret' \
  -H 'Content-Type: application/json' \
  -d '{"grant_type":"refresh_token","refresh_token":"旧的refresh_token"}'
```

只返回新的 `access_token`，不返回新的刷新令牌。

### 7.4 校验令牌

```bash
curl -X POST http://127.0.0.1:5004/oauth/verify \
  -H 'Client-ID: 你的client_id' -H 'Client-Secret: 你的client_secret' \
  -H 'Content-Type: application/json' \
  -d '{"token":"access_token"}'
```

成功返回：

```json
{
  "success": true,
  "token_info": {
    "type": "access",
    "username": "zhangsan",
    "vip": false,
    "admin": false,
    "client_id": "你的client_id",
    "iat": "2026-12-12T10:00:00",
    "exp": "2026-12-12T11:00:00"
  }
}
```

令牌用客户端密钥做 HS256 签名，访问令牌 1 小时过期，刷新令牌 30 天过期。令牌里带着用户的 VIP / 管理员状态，验证时会重新查一次用户确认还存在。

> 令牌撤销（revoke）目前没有实现，别把它当已支持的功能用。

---

## 8. 配置文件和数据在哪

### 8.1 文件清单

| 文件/目录 | 作用 |
| --- | --- |
| `instance/usermanager.db` | **唯一数据库**，所有表（用户、申请、OAuth、用户数据）都在这 |
| `instance/flask_session/` | 登录会话文件 |
| `instance/INITIAL_ADMIN.txt` | 初始管理员账号密码 |
| `server_config.json` | 设置页保存的服务器配置（含 server_token、SMTP 配置） |
| `.env` | 随机生成的 `SECRET_KEY`、启动配置 |
| `static/uploads/` | 用户上传的头像 |
| `logs/` | 运行日志 |
| `oauth.db` | 原仓库遗留文件，**新版完全不用**，可以无视 |

### 8.2 环境变量（写在 `.env` 或启动前设置）

| 变量 | 默认值 | 说明 |
| --- | --- | --- |
| `PORT` | `5004` | 端口 |
| `HOST` | `127.0.0.1` | 监听地址，改成 `0.0.0.0` 才能被别的机器访问 |
| `SECRET_KEY` | 自动生成 | Flask 会话签名密钥，别泄露 |
| `ADMIN_USERNAME` | `admin` | 首次启动创建的管理员名 |
| `ADMIN_PASSWORD` | 随机 16 位 | 首次启动创建的管理员密码 |
| `AUTO_BOOTSTRAP` | `1` | 设 `0` 可跳过自动建库/建管理员 |
| `INSTANCE_DIR` | 项目内 `instance` | 数据目录位置 |
| `DATABASE_URL` | SQLite 单文件 | 覆盖数据库连接串 |
| `REDIS_URL` | 空 | **可选**，只有设置了才用 Redis 存会话；连不上会自动降级，不阻断启动 |
| `FLASK_DEBUG` | `0` | 设 `1` 开调试模式 |

### 8.3 备份与恢复

停掉服务，复制这几样：

- `instance/` 整个目录
- `server_config.json`
- `.env`
- `static/uploads/`

恢复时放回去，重新启动即可。正在运行时直接复制数据库文件可能得到不完整备份。

---

## 9. 日常维护

### 9.1 一键自检

服务运行时执行：

```bash
# Windows
.venv\Scripts\python.exe selftest.py

# macOS / Linux
.venv/bin/python selftest.py
```

共 26 项检查：注册、登录、用户数据、改密、OAuth 签发校验、设置保存回显、注册开关/人数上限/维护模式生效、邮件提示、OAuth 编辑启停、头像上传等。测试结束会自动恢复原配置、删除测试账号/客户端/头像文件。看到「全部通过」即可。

### 9.2 看日志

- 终端实时输出；
- `logs/app.log`、`log.log`；
- 日志级别在「设置 → 服务器设置」里改，立即生效。

### 9.3 常见问题

| 症状 | 原因 / 处理 |
| --- | --- |
| 双击 `start.bat` 没反应 | 确认 Python 装了且勾选了 PATH；把项目路径改到没有中文和空格的地方。 |
| 端口被占用 | `python boot.py --port 8080`，然后访问 `:8080`。 |
| 浏览器提示连接被拒绝 | 终端窗口是不是被关掉了？重新双击 `start.bat`。 |
| 忘记管理员密码 | 看 `instance/INITIAL_ADMIN.txt`；改过密码就只能用新密码。完全丢失可删库重建（数据会没），先备份。 |
| 注册提示已关闭 / 已满 | 管理员在「服务器设置」里打开注册或调大上限。 |
| 用户突然都打不开页面 | 管理员开了维护模式，关掉即可。 |
| 测试邮件发不出去 | 先保存 SMTP 配置，再确认「启用邮件」已勾、授权码正确、端口和 TLS 匹配。 |
| OAuth 一直跳回登录页 | 确认客户端启用、回调地址一字不差、注册的是 `http(s)://` 地址。 |
| Linux/Docker 下报大小写导入错 | 已修复，若仍出现请确认用的是本一体化版本的 `common/config.py` 和 `common/Config.py` 两个文件都在。 |

---

## 10. 安全提醒

上线到公网前至少做这几件事：

1. **改掉默认 `server_token`**（默认 `zyhisgood`），在「服务器设置」里改。
2. **改掉初始管理员密码**，并定期更换。
3. **不要泄露 `.env` 里的 `SECRET_KEY`** 和 OAuth 客户端密钥。
4. 公网访问要配 HTTPS（前面挂 Nginx 之类），否则密码和令牌明文传输。
5. 按需改 `HOST`；不需要外部访问就保持默认的 `127.0.0.1`。
6. 定期备份 `instance/` 和 `server_config.json`。
7. 当前 `/api/*` 和 `/oauth/*` 允许跨域访问，公网部署时建议在代码里把 CORS 的 `origins` 改成自己的域名。

---

### 附：项目里的主要文件

| 文件 | 说明 |
| --- | --- |
| `index.py` | 主程序：Web 路由和 API |
| `boot.py` | 一键启动器 |
| `start.bat` / `start.sh` | Windows / Linux 启动脚本 |
| `Dockerfile` / `docker-compose.yml` | 容器部署 |
| `common/Config.py` | 配置读写 |
| `common/UserInformation.py` | 用户、权限、OAuth 客户端逻辑 |
| `common/oauth_routes.py`、`common/token_manager.py` | OAuth 签发与校验 |
| `common/mailer.py` | SMTP 邮件发送 |
| `models.py` | 用户数据表模型 |
| `templates/` | 页面 |
| `static/js/` | 页面交互脚本 |
| `selftest.py` | 自检脚本 |
| `README-一键部署.md` | 部署速查（本文有更完整说明） |
