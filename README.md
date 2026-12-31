# Ontology Base · 本体数据中台

> 以本体为核心的数据中台中间件：把散落在文档、API、业务数据库、飞书网盘中的数据，统一沉淀为**可治理、可溯源、可检索**的本体层，并以 REST + MCP 双协议向控制台与外部 Agent 提供检索与问答服务。

## 为什么需要本体

Agent 直接面向原始数据做检索/Text-to-SQL 不可靠：缺业务概念定义、缺表间关联、缺指标口径、缺可信度标记。Ontology Base 用本体补齐这些上下文。评测显示（见 [评测结果](#评测结果)）：

- 检索 recall@5：关键词基线 **0.714 → 混合检索 1.0**
- 答案准确率：无本体 **0.25 → 有本体 1.0**（**+0.75**），并抑制幻觉（如把客户表名答成 SAP KNA1）

## 核心特性

- **双引擎本体化**：非结构化走「轻本体 schema 引导抽取」（knowledge-base 风格）；结构化走「auto-ontology 风格自动编译」（参考 [NVIDIA auto-ontology](https://github.com/NVIDIA/auto-ontology)）。
- **多源接入**：文档上传、API、业务数据库（PostgreSQL/MySQL，schema 感知）、飞书网盘（文件夹增量 + doc_tokens）。
- **证据与血缘**：每个实例/属性回链到文档 chunk+span 或源表列；答案带出处。
- **实体消解**：硬标识符（电话/合同号）优先 + 名称冲突守卫 + 嵌入兜底，避免误并。
- **跨领域对齐**：自动发现等价/上下位概念，跨域检索联通结构化与非结构化知识。
- **混合检索**：关键词 + 向量（halfvec/pgvector）→ RRF 融合 → Nemotron rerank；分领域/分来源/跨领域三模式。
- **治理认证**：draft→reviewed→certified 状态机、待审队列、版本血缘。
- **控制台**：总览/数据接入/本体管理/检索/**G6 图谱**/治理认证/设置。
- **MCP 中间件**：只读检索工具，任何 MCP 客户端即插即用。
- **评测体系**：有/无本体对照，量化检索与答案提升。

## 架构设计

### 总体架构

```mermaid
flowchart LR
  subgraph clients[客户端]
    ui[控制台 React+Tailwind]
    rest[应用脚本 REST]
    mcp[MCP 客户端 Cursor/Claude/DSH]
  end
  gw[API 网关 + Token 鉴权]
  mcps[MCP Server 只读工具]
  subgraph services[服务层 FastAPI]
    core[core-api 本体/治理/检索/评测]
    ing[ingestion 接入/解析/抽取/编译]
  end
  subgraph storage[存储层]
    pg[(PostgreSQL 17 + pgvector)]
    rd[(Redis 队列/缓存)]
  end
  subgraph external[外部]
    src[数据源 文档/API/业务库/飞书]
    llm[模型网关 reasoning/embed/rerank]
  end
  ui --> gw
  rest --> gw
  mcp --> mcps --> gw
  gw --> core
  gw --> ing
  core --> pg
  ing --> pg
  ing --> rd
  ing --> src
  core --> llm
  ing --> llm
```

### 本体构建双引擎数据流

```mermaid
flowchart TD
  a[接入 连接器拉取/上传] --> b[原始层 文件/表目录/采样]
  b --> c{数据类型}
  c -->|非结构化| d[轻本体引擎 schema 引导抽取 + 证据绑定]
  c -->|结构化| e[自动本体引擎 catalog→单表术语→跨表FK/指标]
  d --> f[统一元模型 概念/属性/关系/映射/实例/证据]
  e --> f
  f --> g[实体消解 + 跨领域对齐]
  g --> h[治理 编辑/认证/版本]
  h --> i[混合检索 分领域/分来源/跨领域]
  i --> j[控制台 / REST / MCP]
```

### 检索管线

```mermaid
flowchart LR
  q[查询] --> u[查询理解 领域/来源识别]
  u --> r1[关键词召回 ILIKE]
  u --> r2[向量召回 halfvec 余弦]
  u --> r3[对齐展开 跨域等价概念]
  r1 & r2 & r3 --> rr[RRF 融合 + Nemotron rerank]
  rr --> p[证据组装 血缘/认证标记]
  p --> out[分层结果 concept/instance/chunk]
```

## 技术栈

| 层 | 选型 |
| --- | --- |
| 前端 | React 18 + Vite + Tailwind + AntV G6（nginx 托管，前后端分离） |
| 后端 | Python 3.12 + FastAPI + SQLAlchemy 2 |
| 数据库 | PostgreSQL 17 + pgvector（halfvec 2048）；Redis |
| 模型 | OpenAI 兼容网关，四角色 reasoning/embed/rerank（NVIDIA NIM / 本地推理） |
| MCP | 官方 python-sdk FastMCP（streamable HTTP） |
| 部署 | docker-compose |

## 快速开始

### 前置要求

- Docker + Docker Compose
- 可用的 OpenAI 兼容模型端点（推理/嵌入/重排）；嵌入维度需与 `EMBED_DIM` 一致（默认 2048）

### 本地启动

```bash
git clone git@github.com:wknet123/ontology-base.git
cd ontology-base
cp .env.example .env        # 按需修改模型端点/凭据/端口
docker compose up -d --build
docker compose ps
```

### 远程部署（GPU 服务器）

```bash
# 本地编辑后一键同步并构建（默认远端别名 rtx4090，目录 /data/myrepos/ontology-base）
bash scripts/remote-deploy.sh
# 仅同步：bash scripts/remote-sync.sh
```

### 服务端口（宿主机映射）

| 服务 | 容器端口 | 默认宿主机端口 | 说明 |
| --- | --- | --- | --- |
| console | 80 | 3100 | 控制台 UI |
| core-api | 3001 | 3101 | 本体/治理/检索/评测 API（/docs） |
| ingestion | 3002 | 3102 | 接入/解析/抽取/编译 |
| mcp-server | 3003 | 3103 | MCP 只读检索（/mcp） |
| postgres | 5432 | 127.0.0.1:5433 | pgvector |
| redis | 6379 | 127.0.0.1:6380 | 队列/缓存 |

> 端口可在 `.env` 调整。容器内经 `host.docker.internal` 访问宿主机模型端点。

## 配置说明（.env）

| 键 | 说明 |
| --- | --- |
| `POSTGRES_USER/PASSWORD/DB` | 数据库凭据 |
| `API_TOKEN` / `AUTH_SECRET` | API 鉴权 Token / 服务密钥 |
| `LLM_BASE_URL` / `LLM_MODEL` | 推理端点（思考型模型自动关思考抽取） |
| `EMBED_BASE_URL` / `EMBED_MODEL` / `EMBED_DIM` | 嵌入端点与维度（默认 2048） |
| `RERANK_BASE_URL` / `RERANK_MODEL` | 重排端点（Jina 风格 /v1/rerank） |
| `FEISHU_APP_ID` / `FEISHU_APP_SECRET` | 飞书自建应用凭据（来源 config 未填时回退） |
| `SEED_DEMO` | 启动是否注入演示领域（默认 true） |

## 使用指南

### 控制台

访问 `http://<host>:3100`，默认 Token `ontology-dev-token`（设置页可改）。七个页面：

- **总览**：本体与数据类型汇总仪表盘
- **数据接入**：连接器管理、来源创建、作业监控
- **本体管理**：概念列表/详情（属性/关系/指标）
- **本体检索**：分领域/分来源/跨领域三模式
- **本体图谱**：G6 力导图，节点按领域着色、对齐虚线、点击钻取+认证
- **治理认证**：待审概念/低置信实例/对齐，一键认证
- **设置**：Token、健康检查、MCP 接入信息

### 数据接入

**文档上传**（PDF/DOCX/MD/TXT）：
```bash
curl -X POST http://<host>:3102/api/v1/upload \
  -H 'Authorization: Bearer ontology-dev-token' \
  -F 'file=@contract.pdf' -F 'domain_id=<DOMAIN_ID>' \
  -F 'light_ontology=<domains/finance.yaml'
```

**飞书网盘**：先创建企业自建应用（开「机器人」能力 + `drive:drive:readonly`/`docx:document:readonly`/`wiki:wiki:readonly` 权限并发布，把应用加为文件夹协作者），凭据填入 `.env`。
```bash
# 创建来源（文件夹模式 或 doc_tokens 模式）
curl -X POST http://<host>:3101/api/v1/sources -H 'Authorization: Bearer ontology-dev-token' \
  -H 'Content-Type: application/json' \
  -d '{"kind":"feishu_drive","name":"feishu-prod","domain_id":"<ID>","config":{"folder_token":"<TOKEN>"}}'
# 预览 / 同步
curl 'http://<host>:3102/api/v1/feishu/files?source_id=<SID>'
curl -X POST http://<host>:3102/api/v1/feishu/sync -H 'Content-Type: application/json' -d '{"source_id":"<SID>"}'
```

**业务数据库**（PostgreSQL/MySQL，schema 感知）：
```bash
curl -X POST http://<host>:3101/api/v1/sources -H 'Authorization: Bearer ontology-dev-token' \
  -H 'Content-Type: application/json' \
  -d '{"kind":"database","name":"erp","domain_id":"<ID>","config":{"url":"postgresql+psycopg://user:pw@host:5432/db","schema":"sales"}}'
curl -X POST http://<host>:3102/api/v1/database/ingest -H 'Content-Type: application/json' -d '{"source_id":"<SID>"}'
curl -X POST http://<host>:3102/api/v1/database/compile -H 'Content-Type: application/json' -d '{"source_id":"<SID>"}'
# 指标口径（saved SQL）
curl -X POST http://<host>:3102/api/v1/database/metrics -H 'Content-Type: application/json' \
  -d '{"source_id":"<SID>","queries":["SELECT COUNT(*) FROM customers"]}'
```

### 检索

```bash
curl -X POST http://<host>:3101/api/v1/search -H 'Authorization: Bearer ontology-dev-token' \
  -H 'Content-Type: application/json' \
  -d '{"query":"客户订单金额","mode":"cross_domain","top_k":10,"pipeline":"hybrid"}'
```
`mode`：domain / source / cross_domain；`pipeline`：keyword / vector / hybrid（消融用）；`layers`：concept/instance/chunk。

### 跨域对齐与治理

```bash
curl -X POST http://<host>:3101/api/v1/alignments/discover -H 'Authorization: Bearer ontology-dev-token' -H 'Content-Type: application/json' -d '{"threshold":0.2}'
curl -X POST http://<host>:3101/api/v1/certify -H 'Authorization: Bearer ontology-dev-token' -H 'Content-Type: application/json' -d '{"subject_type":"concept","subject_id":"<ID>","state":"certified"}'
```

### 评测

```bash
curl -X POST http://<host>:3101/api/v1/eval/run -H 'Authorization: Bearer ontology-dev-token' -H 'Content-Type: application/json' -d '{"mode":"all","k":5}'
```

## MCP 对接

MCP Server 暴露只读检索工具，任何 MCP 客户端可接入：

```json
{
  "mcpServers": {
    "ontology-base": { "url": "http://<host>:3103/mcp" }
  }
}
```

首版工具：`check_readiness` / `list_domains` / `search_ontology`（domain/source/cross_domain）/ `get_concept` / `list_sources`。

## 项目结构

```text
ontology-base/
  apps/
    console/          React + Vite + Tailwind + G6 控制台
    core-api/         FastAPI 本体/治理/检索/对齐/评测
    ingestion/        FastAPI 接入/解析/抽取/结构化编译
    mcp-server/       FastMCP 只读检索服务
  packages/
    metamodel/        统一元模型（SQLAlchemy + pgvector）
    model_gateway/    OpenAI 兼容四角色模型网关
    light_ontology/   轻本体 schema/解析/分块/归一化
  domains/            领域轻本体 YAML 示例（finance/xinlv）
  evals/              评测数据集
  scripts/            部署/同步/演示/评测脚本
  docker-compose.yml
  DESIGN.md           完整设计与实现文档
```

## 评测结果

| 管线 | recall@5 | MRR |
| --- | --- | --- |
| keyword（基线） | 0.714 | 0.643 |
| hybrid_no_rerank | 0.929 | 0.821 |
| hybrid（向量+rerank） | 1.0 | 1.0 |

答案准确率：有本体 **1.0** vs 无本体 **0.25**（**LIFT +0.75**）。详见 [DESIGN.md §18](./DESIGN.md)。

## 路线图

- [x] M0 骨架 + 部署
- [x] M1 非结构化（轻本体抽取/证据/飞书/上传/消解）
- [x] M2 结构化（catalog/术语/FK/语义FK/指标/term families/增量）
- [x] 跨领域对齐 + 混合检索 + 治理认证
- [x] 控制台 G6 图谱 + 评测体系
- [ ] MCP 工具扩充（对齐/实例/指标/图遍历）
- [ ] 查询历史自动采集（pg_stat_statements）
- [ ] MySQL 连接器验证 / ingestion 鉴权 / Alembic 迁移

## 参考

- [NVIDIA Auto Ontology](https://github.com/NVIDIA/auto-ontology)
- [Auto Ontology Eval](https://github.com/NVIDIA/auto-ontology-eval)
- [Apache Ossie](https://ossie.apache.org/) · [MCP 协议](https://modelcontextprotocol.io)
- 完整设计：[DESIGN.md](./DESIGN.md)
