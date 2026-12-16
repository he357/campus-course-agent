# 校园课程智能助手（campus-course-agent）

学生可以在「课程助手」中查询自己的课表、根据课程资料提问，并把生成的复习计划保存到「学习计划」。管理员负责维护用户、课程、排课和共享资料。

| 使用场景 | 需要运行的服务 | 需要的模型配置 |
| --- | --- | --- |
| 登录、课程管理、课表查询、手动管理学习计划 | MySQL、FastAPI、Vue 前端 | 无 |
| 对话、通过助手查课表或保存计划 | 基础服务 + MCP | 对话模型 |
| 管理员上传资料并入库 | 基础服务 + Chroma | 向量模型 |
| 通过助手检索课程资料 | 基础服务 + MCP + Chroma | 对话模型和向量模型 |

**首次体验**　仓库不含默认账号、个人课表、上传文件或向量库。启动后先注册自己的账号，再按下方说明设置管理员。

## 本地运行

以下命令适用于 Windows PowerShell。每个终端都从项目根目录开始。建议使用 Python 3.13、MySQL 8.0 及以上版本。Node.js 版本需满足 [package.json](frontend/package.json) 中的 `^22.18.0 || >=24.12.0`。

### 1. 初始化本地数据库

[backend.sql](sql/backend.sql) 仅保留用户表结构，不含账号数据。请在空的本地开发库中操作。

在项目根目录打开 MySQL 客户端。

```powershell
mysql --default-character-set=utf8mb4 -u root -p
```

在 `mysql>` 提示符下依次执行以下命令。也可以在数据库管理工具中选中新库后运行 SQL 文件。

```sql
CREATE DATABASE backend DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE backend;
SOURCE sql/backend.sql
EXIT
```

FastAPI 启动时通过 SQLAlchemy 的 `create_all` 创建缺失的表，包括 `users`、`courses`、`schedules`、`study_plan` 和 `kb_documents`。它不会更新已有表的字段或约束。旧库升级时请特别核对 [学习计划模型](backend/app/models/study_plan.py) 的 `turn_id` 字段及联合唯一约束。

**首次设置管理员**　完成下方配置并启动前后端后，先在注册页创建账号。新账号默认为学生。若需管理课程，请在自己管理的本地数据库中核对账号 ID，将下面的占位符换成该账号的数字 ID 后执行，再重新登录。另注册两个普通账号即可测试学生甲和学生乙的数据隔离。

```sql
USE backend;
SELECT id, username, role FROM users;
UPDATE users SET role = 'admin' WHERE id = <账号ID> AND role = 'student';
```

### 2. 安装依赖

在项目根目录执行。已有可用的 `backend/.venv` 时可跳过第一行。以下命令直接指定虚拟环境中的程序，无需手动激活环境。

```powershell
python -m venv backend/.venv
.\backend\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
if (-not (Test-Path backend/.env)) { Copy-Item backend/.env.example backend/.env }
Set-Location frontend
npm ci
Set-Location ..
```

### 3. 配置后端

编辑 `backend/.env`。将 `DATABASE_URL` 中的 `DB_USER` 和 `DB_PASSWORD` 换成本地数据库凭据，库名与第一步保持一致。将下面命令生成的随机密钥填入 `JWT_SECRET_KEY`，不要留空。请勿提交真实的 `.env` 文件。

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

[配置模板](backend/.env.example) 已包含可用字段。使用对话助手时填写 `LLM_API_KEY`，检索课程资料时填写 `EMBEDDING_API_KEY`。

- 模板中的地址和模型名来自 [config.py](backend/app/config.py) 的默认值。请按服务商实际提供的模型填写对应密钥和模型名。对话模型需支持工具调用，切换服务商时检查 [模型构建代码](backend/app/services/agent_service.py) 中的 `thinking` 参数是否兼容。
- FastAPI 与 MCP 共用同一个 `backend/.env`。修改后重启这两个进程。资料入库和查询应使用相同的向量模型与集合。
- 使用远程模型时，对话内容及工具返回的数据可能发送给对话服务，文档片段和检索问题会发送给向量服务。请使用适合共享和处理的资料。

### 4. 启动服务

确保 MySQL 已运行。下面每个代码块使用一个独立的 PowerShell 终端，保持进程运行。只体验基础功能时，启动 FastAPI 和前端即可。

**FastAPI 后端** · [运行状态](http://127.0.0.1:8000/) · [Swagger 接口文档](http://127.0.0.1:8000/docs)

```powershell
Set-Location backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

**Chroma 向量数据库** · 资料入库和检索需要此服务。每次启动请使用相同的持久化目录。

```powershell
Set-Location backend
.\.venv\Scripts\chroma.exe run --path .\data\chroma --host 127.0.0.1 --port 8002
```

**MCP 工具服务** · 默认地址为 `http://127.0.0.1:8001/mcp`。助手在每轮对话开始时都会加载工具，闲聊也需要此服务。

```powershell
Set-Location backend
.\.venv\Scripts\python.exe mcp_server.py
```

**Vue 前端** · 打开 [http://127.0.0.1:5173](http://127.0.0.1:5173)。

```powershell
Set-Location frontend
npm run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

前端默认通过 [Vite 开发代理](frontend/vite.config.js) 把 `/api` 和 `/uploads` 转发到 `http://127.0.0.1:8000`。如需直连，可复制 `frontend/.env.example` 为 `frontend/.env.development`，设置 `VITE_API_BASE_URL` 后重启前端。前端变量对浏览器可见，请勿填写密钥。

## 验证主要功能

| 步骤 | 操作 | 预期结果 |
| --- | --- | --- |
| 1. 排课 | 用 管理员账号 登录，在「课程管理」创建课程，再到「课表管理」为 学生甲 新增明天的课，填写节次和地点 | 管理员能按学生、日期查到这条记录 |
| 2. 核对课表 | 切换到 学生甲，查看「我的课表」，然后问助手“我明天有什么课？在哪里上？” | 回答中的日期、节次、课程和地点与页面一致 |
| 3. 保存计划 | 先问“帮我制定三天复习计划”，再在同一对话中说“把刚才的计划保存下来” | 第一次只生成文字，明确要求保存后可在「学习计划」查看记录 |
| 4. 导入资料 | 用 管理员账号 在「文档管理」上传 UTF-8 文件 `考核说明.txt`，示例正文为“本课程期末考试占总评的 60%。” | 点击「上传并入库」后，“已入库”显示“是”，预览能看到正文 |
| 5. 检索资料 | 用 学生甲 或 学生乙 提问“根据考核说明，期末考试占总评多少？请注明来源。” | 回答应包含 60% 和来源文件名 |
| 6. 核对数据归属 | 用 学生乙 打开「我的课表」和「学习计划」 | 看不到为 学生甲 单独创建的课表和计划，仍可检索共享资料 |

## 实现与数据范围

前端使用 Vue 3、Element Plus 和 Axios，聊天页使用 Fetch 读取流式响应。FastAPI 通过 JWT 识别用户，使用 SQLAlchemy 访问 MySQL。LangChain Agent 根据问题选择由 FastMCP 提供的工具。

| MCP 工具 | 行为与范围 |
| --- | --- |
| `get_my_schedules` | 按登录身份查询本人课表。可传单日 `YYYY-MM-DD`，省略时查询全部。管理员跨用户查询使用「课表管理」 |
| `search_course_docs` | 在全站共享的课程资料中检索，最多返回 3 个相似片段及来源。只有管理员能管理原文档 |
| `save_study_plan` | 将计划写入当前账号，每条最多 2,000 个字符。同一用户同一对话轮次最多保存一次。学生也可以在页面手动添加和删除计划 |

### 对话接口

[聊天页](frontend/src/views/Chat.vue) 在页面内维护历史消息，每次请求携带 `question` 和 `history`。刷新页面会丢失当前对话，已保存的学习计划保留在 MySQL 中。

两个接口都需要 `Authorization: Bearer <token>`，请求体示例如下。

```json
{
  "question": "我明天有什么课？",
  "history": []
}
```

- `POST /api/chat/stream` 是前端使用的 SSE 接口，事件包括 `status`、`token`、`tool_start`、`tool_end`、`done` 和 `error`。
- `POST /api/chat/ask` 一次返回完整结果，响应的 `data` 中包含 `answer` 和 `tools_used`。

### 课程资料与存储

管理员可批量上传、预览文本、重新入库和删除资料。支持 UTF-8 编码的 TXT、Markdown，以及含文字层的 PDF 和 DOCX。单文件上限为 100 MiB，同名文件不可重复上传。批量上传中任一文件失败时，系统会尝试撤销整批操作。

[资料处理服务](backend/app/services/rag_service.py) 提取纯文本，按每段最多 500 个字符、目标重叠 50 个字符切分，再调用向量模型写入 Chroma。扫描件需先做文字识别。

| 位置 | 内容 |
| --- | --- |
| MySQL | 账号、课程、课表、学习计划和文档元数据 |
| `backend/data/kb/` | 课程资料原文件 |
| `backend/data/chroma/` | 按上述启动命令持久化的向量索引与文本片段 |
| `backend/uploads/` | 头像等通用上传文件，通过 `/uploads` 公开访问 |

## 常见问题

| 现象 | 排查方法 |
| --- | --- |
| 登录成功但课表为空 | 检查管理员是否给当前账号排了对应日期的课。新账号没有预置课表 |
| 登录失效或返回 401 | 重新登录。如果只有工具鉴权失败，确认 MCP 和 FastAPI 使用相同的 JWT 配置 |
| 提示“加载课程工具失败” | 检查 MCP 终端是否正常运行，并核对 `MCP_HOST`、`MCP_PORT` 和 `MCP_PATH` |
| 对话提示模型错误 | 核对 `LLM_API_KEY`、模型名、接口地址及工具调用支持情况，查看 FastAPI 日志 |
| 上传失败或检索不可用 | 检查 Chroma 端口、向量模型密钥及文档能否提取文字。核对管理页的入库状态，必要时重新入库 |
| 检索正常但找不到已有资料 | 核对持久化目录、集合名和向量模型。更换向量模型时建议使用新集合，重新为资料入库 |
| 助手提示保存状态不确定 | 先打开「学习计划」核对，避免在新一轮对话中重复保存 |
| 旧库报缺少字段 | 对照 [ORM 模型](backend/app/models/) 迁移表结构，避免重复运行初始化脚本 |

## 源码导读

| 想了解的功能 | 入口 |
| --- | --- |
| 页面与菜单 | [前端路由](frontend/src/router/index.js) · [角色菜单](frontend/src/layouts/Layout.vue) · [页面目录](frontend/src/views/) |
| 接口与认证 | [FastAPI 入口](backend/app/main.py) · [接口注册](backend/app/api/__init__.py) · [认证依赖](backend/app/dependencies/auth.py) |
| 对话与工具调用 | [流式请求](frontend/src/api/chat.js) · [对话接口](backend/app/api/chat.py) · [Agent 实现](backend/app/services/agent_service.py) · [MCP 工具](backend/mcp_server.py) |
| 文档入库与检索 | [文档管理](backend/app/services/document_service.py) · [RAG 实现](backend/app/services/rag_service.py) |
