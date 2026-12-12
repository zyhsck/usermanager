# 用户管理系统 · 一体化部署版

原项目需要 Redis、多个数据库 bind、uWSGI/gunicorn。本版本改为**单进程 + 单个 SQLite 文件**，无需任何外部服务。

## 快速启动（Windows）

1. 安装 Python 3.9+，安装时勾选 **Add Python to PATH**。
2. 双击 `start.bat`。
3. 首次运行自动创建 `.venv`、安装依赖、生成密钥、建表、创建管理员，并打开 `http://127.0.0.1:5004`。
4. 管理员账号密码打印在终端，同时写入 `instance/INITIAL_ADMIN.txt`。

## macOS / Linux

```bash
chmod +x start.sh
./start.sh
```

## Docker（可选，单容器无外部依赖）

```bash
docker compose up -d --build
```

访问 `http://127.0.0.1:5004`，凭据见 `instance/INITIAL_ADMIN.txt`。停止：`docker compose down`。

## 数据与配置

| 项目 | 位置 |
| --- | --- |
| 数据库（所有表共用） | `instance/usermanager.db` |
| 管理员初始凭据 | `instance/INITIAL_ADMIN.txt` |
| 密钥与环境变量 | `.env` |
| 上传文件 | `static/uploads/` |

可选环境变量（写在 `.env` 或启动前设置）：`PORT`、`HOST`、`ADMIN_USERNAME`、`ADMIN_PASSWORD`、`SECRET_KEY`。设置 `REDIS_URL` 才会启用 Redis，默认完全不需要。

备份：停止服务后复制整个 `instance` 目录即可。

## 相对原项目的修复

- 补齐原仓库缺失的 `models.py`（`index.py` 和 `common/db_setup.py` 都依赖它）。
- 统一 4 个 SQLite bind 到同一个数据库文件。
- 移除 Redis 硬依赖；Redis 连接失败自动降级，不再阻断启动。
- 修复 `common.config` 大小写导入（Linux/Docker 下原本必崩）。
- 修复 OAuth 的 `verify_password` 缺失和 `OAUTH_TOKEN_LENGTH` 未定义。
- 首次启动自动生成管理员，不再需要手工初始化。

端口冲突：`python boot.py --port 8080`。不开浏览器：加 `--no-browser`。

## 设置页已补全的功能

- **个人资料**：头像上传（png/jpg/gif/webp，≤5MB）、密码、邮箱、电话、真实姓名、简介、所在地、个人网站，保存后立即生效。
- **服务器设置（管理员）**：服务器令牌、名称、注册开关、人数上限、会话超时、日志级别、维护模式与提示消息。保存后立即生效：关闭注册/人数上限会拦住新注册；维护模式挡住普通用户（管理员不受影响）。
- **邮件服务器**：SMTP 配置可保存并"发送测试邮件"；开启后，权限申请提交与审核结果会通知用户填写的邮箱。未启用时测试按钮给出明确提示，不会报错崩溃。
- **OAuth 客户端**：新增、编辑、删除、启用/停用；创建时显示一次密钥。

自检：服务运行后执行 `.venv/Scripts/python.exe selftest.py`（Linux/macOS 用 `.venv/bin/python selftest.py`），覆盖注册、登录、用户数据、改密、OAuth、设置项生效、邮件测试、头像上传等共 26 项，测试结束自动清理账号、客户端和上传文件。

根目录的 `oauth.db` 是原仓库遗留文件，新版本不使用；实际数据全在 `instance/usermanager.db`。
