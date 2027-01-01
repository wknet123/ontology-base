# 本体数据中台（Ontology Base）设计与实现规划

- 状态：草案 v0.1（规划稿，供评审）
- 日期：2026-12-31
- 范围：产品定位、统一本体元模型、总体架构、数据接入、双引擎本体构建、存储、检索、控制台、MCP 中间件、技术选型、路线图与风险

---

## 0. 一页纸摘要

Ontology Base 是一个**以本体为核心的数据中台中间件**：把散落在文档、API、业务数据库、飞书网盘等来源中的数据，统一沉淀为「可治理、可溯源、可检索」的本体层，并以 REST + MCP 双协议向控制台和外部 Agent 客户端提供检索与问答服务。

核心设计决策：

1. **统一元模型，双引擎构建**：非结构化文档走「轻本体（knowledge-base 风格）schema 引导抽取」引擎；结构化数据走「auto-ontology 风格自动起草」引擎（参考 NVIDIA auto-ontology 的六要素与三段编译流水线）。两者产出落入同一套概念/属性/关系/映射/指标/认证元模型。
2. **领域（Domain）× 来源（Source）双维度组织**：天然支持分领域、分来源检索；跨领域检索通过对齐层（等价/上下位/相关关系 + 实体消解）实现。
3. **证据与血缘一等公民**：每个概念、实例、指标都回链到原始表列或文档 chunk/span；答案必须带出处。
4. **人机协同**：自动生成只是初稿（Auto 的含义），专家编辑与认证（draft → reviewed → certified）是必经环节；增量编译永不覆盖人工编辑。
5. **中间件产品形态**：独立部署、API Token 鉴权、域级权限；MCP Server 暴露只读检索工具，任何 MCP 客户端（Cursor、Claude Desktop、DSH 等）即插即用；本体定义以 Ossie YAML 导入导出，保证互操作。
6. **存储从简**：PostgreSQL 17 + pgvector 作为唯一事实源（与 auto-ontology 对齐），图展示用关系表 + 递归查询起步，不引入独立图数据库作为前置依赖。
7. **技术栈（已确认）**：React + Tailwind 前后端分离 / Python + FastAPI / PostgreSQL(pgvector) / MCP 独立服务 / docker-compose 容器化；开发环境位于远程 rtx4090:`/data/myrepos/ontology-base`（见 §10.3）。

---

## 1. 背景、目标与定位

### 1.1 要解决的问题

- 企业知识分散在文档（PDF/Word/飞书云文档）、业务库、外部 API 中，语义不统一：同名不同义、同义不同名、口径冲突。
- Agent 直接面向原始数据做检索/Text-to-SQL 不可靠：缺业务概念定义、缺表间关联、缺指标口径、缺可信度标记。
- 已有语义模型（数仓语义层、知识库标签）各自为政，无法跨领域复用与治理。

### 1.2 产品定位

**面向 Agent 与应用的本体中间件**（Ontology Middleware），不是又一个知识库问答产品：

- 上游：多源数据接入与本体化（结构化 + 非结构化）。
- 中游：本体治理（编辑、认证、版本、血缘、对齐）。
- 下游：以标准协议（REST / MCP）输出「概念检索、实例检索、关系遍历、带口径的数据查询、带证据的问答」。
- 控制台是运营与治理界面，不是唯一消费入口。

### 1.3 设计原则

| 原则 | 含义 |
| --- | --- |
| 轻本体优先 | 用 YAML/JSON 声明概念类型、属性、关系、同义词与约束，不做 OWL/RDF 重推理；够用、可演进 |
| 证据可溯源 | 任何本体元素与检索结果都能回链到源表列 / 文档 chunk+span |
| 人机协同 | 自动起草 + 专家认证；认证状态影响展示与信任标记 |
| 增量不覆盖 | 重编译只处理未建模对象，保留人工编辑（auto-ontology 的关键经验） |
| 标准互操作 | MCP 协议、Ossie YAML 导入导出、OpenAI 兼容模型接入 |
| 可评测 | 用「有本体 vs 无本体」的答案准确率提升来度量价值（借鉴 auto-ontology-eval） |

### 1.4 与 NVIDIA auto-ontology 的关系

参考仓库：<https://github.com/NVIDIA/auto-ontology>（Apache-2.0）。其可直接借鉴的资产：

- **六要素元模型**：Concept（是什么）、Mapping（在哪里）、Relationship（怎么连）、Metric（怎么算）、Lineage（从哪来）、Certification（可否信任）。
- **三段编译流水线**：Catalog ingest（SQL 抽 schema/键/查询历史 + 嵌入）→ Per-table pass（采样画像、FK 候选、列描述、术语命名）→ Cross-table pass（term families、语义 FK 数据验证、查询历史提炼 SQL 指标、桥表指标、属性描述）。
- **服务化形态**：FastAPI 后端 + Next.js 前端 + FastMCP 只读工具 + Postgres/pgvector；模型分 REASONING / NON_REASONING / EMBED / RERANK 四角色。
- **认证与增量语义**：编辑即重嵌入；编译只处理尚无 term 的表；certified 标记随检索结果返回。

本平台的差异点：auto-ontology 目前聚焦结构化 Text-to-SQL；Ontology Base 把**非结构化轻本体**与**跨领域对齐**补齐，并统一到一个元模型与一套检索服务之下。

> 集成策略（详见 §5.2）：短期可选「直接部署 auto-ontology 作为结构化引擎 + 本体同步适配器」快速验证；中长期推荐「自研同构流水线」，以便与非结构化引擎共享元模型、治理与检索。

---

## 2. 核心概念与统一本体元模型

### 2.1 术语表

| 概念 | 说明 |
| --- | --- |
| Domain 领域 | 业务语义命名空间（如 财务、供应链、客服）。本体元素归属一个主领域，可被对齐到其他领域 |
| Source 来源 | 一个具体数据接入实例（一个库连接、一个飞书文件夹、一个 API、一批上传文档）。来源类型 ≠ 来源实例 |
| Concept / Term 概念 | 业务术语（客户、发票行、活跃用户），含描述、同义词、显示名 |
| Attribute 属性 | 概念的属性；结构化场景下绑定到表列（column attribute），非结构化场景下绑定到抽取字段 |
| Relationship 关系 | 概念间联系；结构化场景下是 join 路径（含桥表），非结构化场景下是抽取出的实体关系类型 |
| Mapping 映射 | 概念/属性 → 物理位置（库.表.列 或 文档类型.字段）的绑定，是血缘的载体 |
| Metric 指标 | 带口径的计算定义：结构化 = 已审核 SQL；非结构化 = 抽取/聚合规则 |
| Instance 实例 | 概念的具体个体（某客户、某合同），非结构化引擎产出为主 |
| Evidence 证据 | 实例/属性值的出处：文档 chunk + 字符 span + 置信度；结构化场景为表列引用 |
| Alignment 对齐 | 跨领域/跨来源的概念关系：equivalent / broader / narrower / related，附置信度与依据 |
| Certification 认证 | 元素级状态机：draft → reviewed → certified → deprecated，记录认证人与时间 |
| Version 版本 | 本体快照与变更集，支持发布、回滚、diff |

### 2.2 六问映射（继承 auto-ontology 并扩展）

| 问题 | 元素 | 结构化引擎 | 非结构化引擎 |
| --- | --- | --- | --- |
| 是什么 | Concept | 表/列聚类命名出的术语 | 轻本体 schema 中的实体/事件类型 |
| 在哪里 | Mapping | 表列绑定 | 文档类型 + 抽取字段 + 证据 chunk |
| 怎么连 | Relationship | 声明 FK + 数据验证过的语义 FK | 类型间关系定义 + 实例级关系抽取 |
| 怎么算 | Metric | 查询历史提炼的 SQL 口径 | 抽取/聚合规则（如 合同金额=…） |
| 从哪来 | Lineage | 源库表列 + 答案附 SQL | 文档 chunk/span + 答案附引文 |
| 可否信 | Certification | 专家认证标记 | 置信度 + 抽检 + 专家认证 |

### 2.3 元模型关系图

```mermaid
flowchart LR
  D[Domain 领域] --> C[Concept 概念]
  S[Source 来源] --> M[Mapping 映射]
  C --> A[Attribute 属性]
  C --> R[Relationship 关系]
  C --> ME[Metric 指标]
  A --> M
  R --> M
  C --> I[Instance 实例]
  I --> E[Evidence 证据]
  E --> CH[Chunk 文档块]
  M --> COL[表列 / 文档字段]
  C -. Alignment 对齐 .- C2[其他领域 Concept]
  C --> CERT[Certification 认证]
```

### 2.4 轻本体定义（knowledge-base 风格，非结构化）

采用「schema-first」：先由领域专家（或冷启动自动提议）声明一份轻量 YAML，作为抽取与校验的契约。不引入 OWL 推理机，约束用 JSON Schema 表达。

```yaml
# domains/finance/light-ontology.yaml
domain: finance
version: 3
entity_types:
  - name: Contract
    display_name: 合同
    description: 与客户或供应商签署的商务合同
    synonyms: [协议, 契约]
    attributes:
      - { name: contract_no, type: string, required: true, description: 合同编号 }
      - { name: amount, type: decimal, description: 合同金额（元） }
      - { name: sign_date, type: date }
    extraction_hint: 关注标题、甲乙方条款、金额与签署日期段落
  - name: Party
    display_name: 签约主体
    attributes:
      - { name: name, type: string, required: true }
      - { name: role, type: enum, values: [甲方, 乙方, 丙方] }
relation_types:
  - { name: signed_by, from: Contract, to: Party, cardinality: many_to_many }
  - { name: supersedes, from: Contract, to: Contract, description: 替代旧合同 }
metrics:
  - name: active_contract_amount
    description: 生效中合同总金额
    rule: sum(Contract.amount where status = active)
```

要点：

- 轻本体是**类型层（TBox 的轻量版）**；实例与证据是数据层。类型层可演进，实例按版本重抽取或增量补齐。
- `extraction_hint`、同义词、枚举值直接进 LLM 抽取提示词，显著降低幻觉与漏抽。
- 无 schema 冷启动：先对语料做类型发现（聚类 + LLM 提议类型草案）→ 人工确认成轻本体 → 再正式抽取。
- 与知识库产品的标签/元数据实践兼容：可导入既有标签体系作为轻本体初稿。

> 说明：此处「knowledge-base 轻本体」按知识库类产品的轻量定义实践理解（类型/属性/关系/同义词的 YAML 声明 + schema 引导抽取）。若指向某个具体 knowledge-base 项目的定义格式，评审时确认后可做格式适配层。

---

## 3. 总体架构

### 3.1 架构图

```mermaid
flowchart LR
  subgraph clients[客户端]
    ui[控制台 Web UI]
    rest[应用脚本 REST API]
    mcp[MCP 客户端 Cursor / Claude / DSH / 自研 Agent]
  end
  gw[API 网关 + 认证 + 域级 ACL]
  mcps[MCP Server 只读检索工具]
  subgraph services[服务层]
    ing[接入服务 连接器/解析/导入作业]
    build[本体构建服务 轻本体引擎 + 自动本体引擎 + 对齐]
    gov[治理服务 编辑/认证/版本/血缘]
    ret[检索服务 混合召回/图遍历/问答代理]
  end
  subgraph storage[存储层]
    pg[(PostgreSQL 17 + pgvector 本体/目录/实例/证据/向量)]
    oss[(对象存储 原始文件)]
    rd[(Redis 队列/缓存)]
  end
  subgraph external[外部]
    src[数据源 业务库 / API / 飞书网盘 / 上传]
    llm[模型网关 OpenAI 兼容 reasoning/embed/rerank]
  end
  ui --> gw
  rest --> gw
  mcp --> mcps --> gw
  gw --> ing & build & gov & ret
  ing --> rd
  ing --> src
  build --> llm
  ret --> llm
  ing & build & gov & ret --> pg
  ing --> oss
```

### 3.2 服务拆分与部署形态

| 组件 | 技术 | 职责 | 建议端口 |
| --- | --- | --- | --- |
| console | React 18 + Vite + Tailwind（nginx 托管 + 反代） | 控制台 UI、API 网关（前后端分离） | 3000 |
| core-api | FastAPI（Python 3.12+） | 本体/目录/治理/检索 API，问答代理 | 3001 |
| ingestion | FastAPI + 任务队列 | 连接器调度、文档解析、语义编译 | 3002 |
| mcp-server | FastMCP（或官方 TS SDK） | 只读 MCP 工具，转调 core-api 公共 API | 3003 |
| postgres | PostgreSQL 17 + pgvector | 唯一事实源 | 5432 |
| redis | Redis 7 | 作业队列、缓存、限流 | 6379 |
| minio（可选） | MinIO/S3 | 原始文档对象存储 | 9000 |

部署原则（借鉴 auto-ontology 的安全实践）：

- 起步用 docker-compose 单机交付；core-api 与 ingestion 只暴露在内网，所有外部流量经 console 网关或 MCP Server。
- 所有服务共享同一 AUTH_SECRET；内部服务拒绝非网关来源请求（健康检查除外）。
- 数据源凭据加密存储（起步：应用层信封加密；可选接入 Vault）。
- 模型接入统一走 OpenAI 兼容网关，四角色可分别配置：REASONING（抽取/编译/问答）、NON_REASONING（改写/轻量任务）、EMBED、RERANK。

### 3.3 数据流（端到端）

```mermaid
flowchart TD
  a[接入 连接器拉取/上传] --> b[原始层 文件/表目录/采样]
  b --> c{数据类型}
  c -->|非结构化| d[轻本体引擎 schema 引导抽取 + 证据绑定]
  c -->|结构化| e[自动本体引擎 三段编译起草]
  d --> f[统一本体存储 概念/实例/映射/血缘]
  e --> f
  f --> g[跨领域对齐 + 实体消解]
  g --> h[治理 编辑/认证/版本发布]
  h --> i[检索服务 分领域/分来源/跨领域]
  i --> j[控制台 / REST / MCP 客户端]
```

---

## 4. 数据接入层（Connectors）

### 4.1 连接器框架

统一接口（Python 抽象基类），新增来源只需实现一个连接器：

```python
class Connector(Protocol):
    kind: str                      # upload / api / database / feishu_drive / ...
    def test(self, cred) -> HealthReport: ...
    def discover(self) -> list[SourceObject]: ...        # 库表 / 文件夹 / endpoint / 文件清单
    def pull_schema(self, obj) -> SchemaSnapshot: ...    # 结构化: 表列键; 文档: 可解析元数据
    def pull_data(self, obj, cursor) -> DataBatch: ...   # 增量游标 / 分页 / 变更令牌
    def pull_query_history(self) -> list[QueryRecord]: ...  # 可选, 供指标提炼
```

框架职责：凭据保管与轮换、调度（定时 + 手动 + webhook 触发）、增量游标持久化、限速与重试（指数退避）、作业状态机（queued → running → succeeded / failed / partial）、幂等（同批次重放不产生重复数据）。

### 4.2 首批四类连接器

| 连接器 | 范围 | 关键点 |
| --- | --- | --- |
| 文档上传 | PDF / DOCX / MD / TXT / HTML / PPTX / XLSX | 解析（如 unstructured / docling）、版面还原、分块（语义分块 + 重叠）、保留页码/标题路径用于证据定位；原始文件进对象存储 |
| API | REST 拉取 + Webhook 推送 | 鉴权（API Key / OAuth2 / 签名）、分页与游标、JSONPath 映射到轻本体字段、速率限制；推送型走 webhook 接收 + 验签 |
| 业务数据库 | MySQL / PostgreSQL 起步，扩展 SQL Server / Oracle / ClickHouse 等 | 只读账号；抽 schema/主外键/视图/注释；采样画像（上限行数、distinct 比例、空值率）；可选查询历史（如 pg_stat_statements）；可选 CDC 增量 |
| 飞书网盘 | 云文档 / 知识库 wiki / 文件夹 / 上传文件 | 飞书开放平台 API：tenant_access_token 刷新、文件夹递归遍历、文档导出（docx → 结构化块）、权限与频控、按 edit_time 增量；后续可扩展飞书消息/多维表格 |

扩展位：对象存储（S3/OSS）、Confluence/Notion、消息队列、Git 仓库等，均按同一框架接入。

### 4.3 统一原始层

- 非结构化：`raw_object`（对象存储指针、哈希、来源、版本）→ `document`（解析结果、标题路径）→ `chunk`（文本、位置、嵌入）。
- 结构化：`connection` → `catalog_table` / `catalog_column` / `catalog_key` / `query_history` / `column_profile`（采样统计）。
- 所有原始层记录带 `source_id`、`sync_batch_id`、`ingested_at`，支撑「分来源检索」与血缘。

---

## 5. 本体构建：双引擎 + 对齐 + 治理

### 5.1 轻本体引擎（非结构化，knowledge-base 方式）

流水线：

```mermaid
flowchart LR
  s0[轻本体 YAML 定义/导入] --> s1[文档解析与分块]
  s1 --> s2[候选召回 按类型 hint 定位相关 chunk]
  s2 --> s3[LLM 结构化抽取 实体/属性/关系 受 JSON Schema 约束]
  s3 --> s4[归一化 单位/日期/枚举/同义词]
  s4 --> s5[实体消解  embedding + 规则 + LLM 确认]
  s5 --> s6[证据绑定 chunk + span + 置信度]
  s6 --> s7[实例入库 + 待审队列]
  s7 --> s8[人工抽检/认证 → 发布]
```

关键机制：

- **schema 约束输出**：抽取结果必须通过轻本体 JSON Schema 校验，非法字段拒收并重试，抑制幻觉。
- **证据强制**：每个属性值必须携带 chunk_id + 字符 span；无证据的值标记为 inferred 并降权。
- **置信度分层**：模型自报置信度 × 证据强度（原文精确匹配 > 语义改写）× 类型约束满足度，低于阈值进人工审核队列。
- **冷启动**：无轻本体时，先抽样语料做类型发现，LLM 提议类型草案（含属性与关系），专家确认后固化为 YAML。
- **增量**：文档新版本到达时按 chunk 哈希 diff，只重抽变化部分；轻本体升版时按影响分析选择性重抽。

### 5.2 自动本体引擎（结构化，auto-ontology 方式）

对照 NVIDIA auto-ontology 的三段编译（绿色=模型调用，灰色=确定性 SQL/规则）：

| 阶段 | 步骤 | 类型 |
| --- | --- | --- |
| Catalog ingest | 抽表/列/键/视图/查询历史 | SQL |
| | PII 检测打标（可选） | 规则 + LLM |
| | 表/列嵌入 pgvector | EMBED |
| Per-table | 采样画像：distinct 比例、低基数枚举、空列、日期格式 | SQL + 规则 |
| | FK 候选与桥表识别（合并声明键） | LLM |
| | 列描述生成 | LLM |
| | 术语命名（分批：先全表概览命名，再逐批归列） | LLM |
| | 术语嵌入 | EMBED |
| Cross-table | 同构副本归并为 term families | 规则 |
| | 语义 FK：嵌入召回 + LLM 选择 + **数据验证**（值包含/键唯一性）才保留 | EMBED + LLM + SQL |
| | 未匹配 FK 列挂回术语 / 桥表新术语 | LLM |
| | 从查询历史提炼 SQL 指标口径 | 解析 + LLM |
| | 桥表指标 + RERANK 选归属术语 | LLM + RERANK |
| | 属性一句话描述 | LLM |
| 输出 | 本体 + 嵌入入库；Ossie YAML 导入导出；Chat/API 试问 → 编辑 → 认证 | 人机协同 |

必须继承的工程经验：

- **推断关系必须经数据验证**（值匹配、目标键非空且唯一），验证失败不入库，留待下轮。
- **增量编译只处理尚无术语的表**；人工编辑过的描述/术语永不被覆盖；编辑即重嵌入。
- 模型命名失败时落 fallback 占位术语并记日志，避免整表卡死。
- 编译并发限流（如同时 6 个 LLM 请求），采样行数上限（如 1000 行）控制成本。

集成策略（二选一，评审决策）：

| 选项 | 做法 | 优点 | 代价 |
| --- | --- | --- | --- |
| A 快速验证 | 直接部署 auto-ontology，作为结构化引擎；写同步适配器把其术语/映射/FK/指标拉入统一元模型 | 数周内获得成熟 Text-to-SQL 能力 | 双套存储与治理、元模型映射损耗、升级受制于上游 |
| B 自研同构（推荐） | 按上表自研流水线，复用其公开设计（Apache-2.0 可参考实现），共享统一元模型/治理/检索 | 一套元模型、跨领域对齐自然、长期可控 | 首期工作量更大 |

建议：M2 用 A 做能力验证与评测基线，M3 起按 B 替换，A 期间沉淀的术语与认证结果通过 Ossie YAML 迁移。

### 5.3 跨领域对齐与实体消解

- **概念对齐**：候选生成（同义词/嵌入相似）→ LLM 判定关系类型（equivalent / broader / narrower / related）→ 人工确认。对齐边带置信度与依据，进入跨领域检索的展开路径。
- **实例消解**：跨来源同一实体（如 CRM 客户 vs 合同甲方）用「键规则 + 嵌入相似 + LLM 确认」合并，保留合并痕迹可拆分。
- **冲突治理**：同名不同义概念强制加领域限定显示；口径冲突（如 收入 确认方式不同）并列展示并标注来源，不做静默合并。
- 对齐结果本身也是本体元素：可编辑、可认证、可回滚。

### 5.4 治理：版本、认证、血缘

- 元素级认证状态机：`draft → reviewed → certified → deprecated`；认证记录人、时间、依据；检索结果携带认证标记。
- 本体版本：每次发布生成快照 + 变更集（新增/修改/删除/对齐变化），支持 diff 与回滚；实例层按本体版本打标。
- 血缘：概念 → 映射 → 表列/文档字段 → 原始对象；答案 → 使用的概念/指标/SQL/证据，全链路可查。
- 变更影响分析：修改概念/轻本体类型时，列出受影响的映射、实例、指标与下游检索视图。

---

## 6. 存储设计

### 6.1 选型

- **PostgreSQL 17 + pgvector 为唯一事实源**（与 auto-ontology 一致，降低集成与运维成本）：关系型存元模型与目录，pgvector 存嵌入（HNSW 索引），全文检索用内置 tsvector（中文配 zhparser 或外置 ES/Meilisearch，见 §7）。
- **图展示与遍历**：关系表 + 递归 CTE 起步；规模或交互复杂度上来后，可选 Apache AGE（PG 内图扩展）或 Neo4j 只读投影，不作为前置依赖。
- **对象存储**：本地盘起步，生产 MinIO/S3；原始文件永不丢失，解析产物可重建。
- **Redis**：作业队列（arq/Celery）、缓存、限流。

### 6.2 核心表（示意）

```text
domain(id, name, description, owner, created_at)
source(id, kind, domain_id, config_ref, credential_ref, sync_cursor, status)
concept(id, domain_id, name, display_name, description, synonyms[],
        gen_status, cert_state, version, embedding vector)
attribute(id, concept_id, name, dtype, description, cert_state, embedding)
relationship(id, from_concept, to_concept, kind, join_path_json,
             validated_bool, confidence, cert_state)
mapping(id, subject_type, subject_id, source_id, locator_json)   -- 表列或文档字段
metric(id, concept_id, name, description, sql_text, rule_json, cert_state)
instance(id, concept_id, natural_key, attrs_jsonb, ontology_version, confidence)
evidence(id, instance_id, attr_name, chunk_id, span_start, span_end, score)
alignment(id, left_concept, right_concept, kind, confidence, basis, cert_state)
certification(id, subject_type, subject_id, state, actor, at, note)
ontology_version(id, domain_id, snapshot_jsonb, changeset_jsonb, published_at)
document(id, source_id, raw_object_id, title, parsed_jsonb, hash)
chunk(id, document_id, seq, text, heading_path, page, embedding vector)
catalog_table / catalog_column / catalog_key / query_history / column_profile
ingest_job(id, source_id, kind, state, cursor, stats_jsonb, error)
api_token(id, user_id, scopes, domain_acl[], hashed_secret, expires_at)
```

### 6.3 向量与索引策略

- 嵌入对象：概念（名+描述+同义词）、属性、文档 chunk、实例摘要；分表存放，统一 EMBED 模型版本字段，模型升级触发重嵌任务。
- HNSW 索引 + 按 domain 过滤的部分索引；检索时先过滤域/来源再 ANN，避免跨域噪声。
- 编辑即重嵌入（同步小任务），保证检索与治理一致。

---

## 7. 检索服务

### 7.1 检索对象分层

| 层 | 对象 | 典型问题 |
| --- | --- | --- |
| 本体层 | 概念、属性、关系、指标、对齐 | 「活跃用户怎么定义」「收入口径是什么」「客户和订单怎么连」 |
| 实例/证据层 | 实例、属性值、文档证据 | 「A 客户的合同金额」「哪些文档提到续约条款」 |
| 数据查询层 | 带口径的 SQL / 聚合规则执行 | 「上季度华东区收入」→ 生成并执行 SQL，返回行+SQL+步骤 |

### 7.2 混合检索管线

```mermaid
flowchart LR
  q[查询] --> u[查询理解 领域/来源识别 术语归一 意图分类]
  u --> r1[关键词召回 BM25/全文]
  u --> r2[向量召回 ANN]
  u --> r3[图扩展 关系/对齐 1-2 跳]
  r1 & r2 & r3 --> rr[融合重排 RRF + RERANK]
  rr --> p[证据组装 映射/血缘/认证标记]
  p --> out[结构化结果 含出处与置信度]
```

- 查询理解：识别领域/来源限定词；用同义词表归一业务术语；分类意图（本体信息 / 实例查找 / 数据计算）。
- 多路召回并行，RRF 融合，可选 RERANK 精排；图扩展沿 relationship 与 alignment 走 1–2 跳并衰减权重。
- 结果统一携带：命中对象、所属领域/来源、认证状态、血缘指针、置信度。

### 7.3 三种检索形式

| 形式 | 语义 | 实现 |
| --- | --- | --- |
| 分领域 | 限定一个领域内检索 | 召回前按 domain_id 过滤；向量走域内部分索引；图扩展不越域 |
| 分来源 | 限定一个/多个来源实例 | 按 source_id 过滤映射与证据；适合「只看飞书某文件夹」「只查 ERP 库」 |
| 跨领域 | 跨域联合检索 | 查询术语经对齐层展开到各域等价概念 → 各域并行召回 → 融合重排；结果标注各自领域与口径差异，冲突并列不静默合并 |

### 7.4 问答代理（可选增强，M4）

参考 auto-ontology 的 ReAct 循环，模型自选工具：

- `retrieve`：按语义与名称检索本体（概念/列含义/指标/join 路径），缺什么再搜什么。
- `run_sql`：执行前校验表列名 against 目录与 retrieve 结果；只读、限行数、超时。
- `fetch_evidence`：取文档 chunk 原文与 span，用于非结构化回答。
- `submit`：提交最终答案；数据类答案附 SQL 与步骤，文档类答案附引文；纯概念问题直接文字作答。
- 工具调用次数上限；超限明确报告「现有数据无法回答」。

### 7.5 检索 API（示意）

```http
POST /api/v1/search
{
  "query": "华东区上季度收入",
  "scope": { "mode": "cross_domain", "domains": ["finance", "sales"], "sources": [] },
  "layers": ["ontology", "instance", "data"],
  "top_k": 10,
  "filters": { "certified_only": false }
}
```

响应含：hits（对象+分数+领域/来源+认证）、expanded_terms（对齐展开痕迹）、lineage、可选 answer（SQL/引文/步骤）。

---

## 8. 控制台设计

### 8.1 信息架构

| 页面 | 内容 |
| --- | --- |
| 总览 Dashboard | **本体与数据类型汇总**：领域数/概念数/属性数/关系数/指标数/实例数；按来源类型（文档/API/数据库/飞书）的数据量与接入状态；认证覆盖率、待审队列、最近编译/同步作业、质量与用量趋势 |
| 数据接入 | **默认分类检索列表**（全部/数据库/飞书/上传/API 页签 + 名称搜索）；**新建以弹窗对话框**（类型选择 + 对应定制表单：数据库结构化连接字段、飞书文件夹/token 模式、上传拖拽+轻本体）。**数据库浏览器**：库→schema→表（勾选）→字段（PK/FK）→记录预览，选表接入（`/database/ingest-select`）；**上下布局**（表清单在上、字段/记录预览在下，记录表横向滚动 contained）防溢出。**飞书目录树**：已授权根目录/配置文件夹懒加载展开 + 文件预览（`/feishu/root`、`/tree`、`/preview`）。**上传**：XHR 进度条 + 状态机（上传/抽取/完成/取消）+ 结果预览 + 确认保留/取消删除（`DELETE /documents/{id}`）。来源 CRUD + 动作 `run`；**列表名称链接直达浏览**、**编辑/删除图标化**、**测试连接内置编辑弹窗**（保存并测试）；**文档视图**（已摄入文档列表 + 全文分块 + 抽取实例，upload 名称链接/各来源文档图标进入，`/documents?source_id=`、`/documents/{id}/instances`）；nginx 同源反代 ingestion |
| 本体管理 | 概念列表与编辑（描述/同义词/属性/指标）、轻本体 YAML 编辑器（校验+版本）、**本体关系图谱**、对齐管理、认证工作台 |
| 检索工作台 | 分领域/分来源/跨领域三种模式切换；结果分层展示（本体/实例/数据）；每条结果可钻取血缘与证据；问答模式展示 SQL/引文/步骤 |
| 治理 | 版本发布与 diff、变更影响分析、认证审计、PII 标记管理 |
| 设置 | 模型四角色配置、API Token 管理、域级权限、导入导出（Ossie YAML）、评测任务 |

### 8.2 本体关系图谱

- 技术：AntV G6 或 React Flow（节点=概念，边=关系/对齐；节点大小=实例数，颜色=领域，徽标=认证状态）。
- 交互：按领域/来源/认证状态过滤；点击节点钻取属性、映射、证据；双击展开 1–2 跳邻居；跨域对齐边虚线显示；支持从检索结果一键定位图中位置。
- 大图性能：分层聚合（先领域级概览，再概念级展开），服务端分页取子图。

### 8.3 汇总指标口径（Dashboard）

- 本体规模：各元素计数按领域/来源类型双维度透视。
- 数据类型汇总：结构化（表/列/键数）vs 非结构化（文档/chunk 数）vs 半结构化（API 记录数）。
- 治理健康：认证覆盖率、待审积压、对齐冲突数、fallback 术语数。
- 运行健康：同步成功率、编译时长、LLM 用量与成本、检索 P95 延迟。

---

## 9. 中间件与 MCP 服务

### 9.1 产品形态

- 独立部署的中间件：docker-compose 一键起；对外只暴露 console（3000）与 MCP（3003）。
- 双协议：REST（API Token）+ MCP（streamable HTTP；stdio 场景用 mcp-remote 桥接）。
- 鉴权与授权：API Token 绑定用户与 scope；**域级 ACL**（token 只能读授权领域）；MCP 每次调用以该用户权限执行；审计日志记录调用方与查询。
- 只读原则：MCP 工具只读；写操作（编辑/认证/接入）仅走控制台与受控 REST。

### 9.2 MCP 工具清单（首版）

| 工具 | 用途 |
| --- | --- |
| check_readiness | 部署是否可回答（有无已认证本体/可用来源） |
| list_domains | 领域清单与规模摘要 |
| search_ontology | 混合检索概念/属性/关系/指标，支持 domain/source/cross_domain 三种 scope |
| get_concept | 概念详情：描述、同义词、属性、映射、认证 |
| get_relations | 概念的关系与 join 路径（含跨域对齐） |
| get_metric | 指标口径（SQL/规则）与血缘 |
| search_instances | 实例与证据检索（带 chunk 引文） |
| query_data | 受控只读 SQL/聚合执行，返回行+SQL+步骤 |
| ask | 问答代理入口（retrieve/run_sql/fetch_evidence/submit 循环） |
| get_lineage | 任一对象/答案的血缘链 |

客户端配置示例（Cursor / Claude Desktop / DSH 同理）：

```json
{
  "mcpServers": {
    "ontology-base": { "url": "http://localhost:3003/mcp" }
  }
}
```

### 9.3 互操作

- 本体导入导出：Ossie YAML（与 auto-ontology / Apache Ossie 生态互通），含概念/属性/关系/指标/认证。
- 轻本体 YAML 作为非结构化领域的交换格式，随版本发布。
- 对外 SDK：Python / TypeScript 薄封装 REST；MCP 即 Agent 侧 SDK。

---

## 10. 技术选型与仓库结构

### 10.1 选型表

| 层 | 选型 | 理由 / 备选 |
| --- | --- | --- |
| 后端 | Python 3.12 + FastAPI + SQLAlchemy + Pydantic | 与 auto-ontology 生态一致，LLM/数据工具链成熟；备选 NestJS（全 TS 团队时） |
| 任务队列 | Redis + arq（起步）/ Celery（规模化） | 轻量、可观测 |
| 存储 | PostgreSQL 17 + pgvector | 唯一事实源；备选独立向量库（规模上来再评估） |
| 全文检索 | PG tsvector + zhparser 起步 | 中文召回不足时引入 Meilisearch/ES |
| 文档解析 | unstructured / docling + 自研分块 | 版面与标题路径保留 |
| 前端 | React 18 + Vite + **Ant Design 5**（暗色主题/中文）+ Tailwind + AntV G6 | 前后端分离；nginx 托管反代 /api；全站 antd 组件化（Layout/Menu/Tabs/Table/Modal/Form/Upload/Tree/Progress/message），图谱 G6 |
| MCP | FastMCP（Python） | 与后端同栈；备选官方 TS SDK |
| 模型 | OpenAI 兼容网关，四角色分离 | reasoning/non-reasoning/embed/rerank 可独立换型 |
| 凭据 | 应用层信封加密起步，可选 Vault | 与 auto-ontology 可选 Vault 对齐 |
| 部署 | docker-compose → Helm（可选） | 中间件交付形态 |
| 评测 | 借鉴 auto-ontology-eval 思路自建 | 有/无本体对照 + 检索指标 |

### 10.2 仓库结构（monorepo）

```text
ontology-base/
  DESIGN.md                  # 本文档
  docker-compose.yml
  apps/
    console/                 # React + Vite + Tailwind 控制台（nginx 托管 + 反代 /api）
    core-api/                # FastAPI: 本体/治理/检索/问答
    ingestion/               # FastAPI: 连接器/解析/编译调度
    mcp-server/              # FastMCP 只读工具
  packages/
    metamodel/               # 统一元模型 Pydantic + DB schema + 迁移
    connectors/              # upload / api / database / feishu_drive
    light-ontology/          # YAML schema、校验、抽取、证据绑定
    auto-ontology-engine/    # 三段编译流水线
    alignment/               # 对齐与实体消解
    retrieval/               # 混合召回、重排、问答代理
    shared/                  # 模型网关、凭据、作业框架、审计
  domains/                   # 各领域轻本体 YAML 示例
  evals/                     # 评测集与脚本
  docs/                      # 架构、API、MCP、运维文档
```

---

### 10.3 开发与部署环境（已确认）

- 开发/部署主机：远程 GPU 服务器 `rtx4090`（SSH 别名，61.49.53.30:60022，用户 adminad，Ubuntu，RTX 4090）。
- 代码目录：`/data/myrepos/ontology-base`（已含 git 仓库）。本地工作区为编辑副本，经 rsync 同步到远端后由 docker-compose 构建运行。
- 技术栈：前端 React 18 + Vite + Tailwind（前后端分离，nginx 托管静态产物并反代 /api）；后端 Python 3.12 + FastAPI；数据库 PostgreSQL 17 + pgvector；MCP 独立服务（官方 python-sdk FastMCP，streamable HTTP）；Redis 作业队列；docker-compose 容器化。
- 宿主机端口映射（该机器已运行 auto-ontology/ragflow 等服务，3000–3002/5432/6379 被占用，故改用 31xx 段）：

| 服务 | 容器端口 | 宿主机端口 |
| --- | --- | --- |
| console | 80 | 3100 |
| core-api | 3001 | 3101 |
| ingestion | 3002 | 3102 |
| mcp-server | 3003 | 3103 |
| postgres | 5432 | 127.0.0.1:5433 |
| redis | 6379 | 127.0.0.1:6380 |

- 现成可复用资源（同机，已验证）：auto-ontology 已部署（选项 A 验证环境现成）；模型网关四角色端点已实测可用——qwen4-35b-a3b 推理（:8090，llama.cpp）、Nemotron-3.5-Embed-1B（:8001，dim=2048）、Nemotron-3.5-Rerank-8B（:8002，/v1/rerank）。详见 §14。
- 同步与部署：`scripts/remote-deploy.sh`（rsync 增量同步 + 远端 docker compose up -d --build）。
- GPU：8× RTX 4090，驱动 580.196.11（NVML 驱动/库不匹配已修复）。

---

## 11. 实施路线图

| 里程碑 | 周期（建议） | 交付 | 验收标准 |
| --- | --- | --- | --- |
| M0 骨架 | 1–2 周 | monorepo、compose（PG+pgvector/Redis）、元模型与迁移、认证与 API Token、模型网关 | 一键起服务；健康检查通过；Token 鉴权生效 |
| M1 接入+轻本体 | 3–4 周 | 文档上传与飞书网盘连接器、解析分块、轻本体 YAML 引擎、证据绑定、控制台接入页+总览雏形 | 上传/同步一批文档 → 按轻本体抽出实例与证据 → 可人工审核 |
| M2 结构化引擎 | 3–4 周 | 数据库连接器、三段编译（选项 A 集成或 B 自研首版）、术语/映射/FK/指标入库、认证工作台 | 对一个真实业务库起草本体；FK 经数据验证；编辑不被重编译覆盖 |
| M3 检索+图谱 | 3–4 周 | 混合检索管线、分领域/分来源/跨领域三模式、关系图谱页、检索工作台、API 连接器 | 三种检索模式可用；跨域结果带对齐痕迹与口径标注；图谱可钻取 |
| M4 MCP 中间件 | 2–3 周 | MCP Server 全量只读工具、域级 ACL、问答代理、Ossie 导入导出、SDK | Cursor/Claude/DSH 接入即查；ask 答案带 SQL/引文与血缘 |
| M5 治理+评测 | 持续 | 版本/diff/影响分析、PII、对齐治理、评测体系、多租户与 Helm | 有/无本体准确率提升可量化；检索 recall@k / MRR 达标；发布可回滚 |

评测设计（贯穿）：

- 检索层：标注查询集，recall@k、MRR、跨域对齐准确率。
- 抽取层：抽检精确率/召回率，证据可定位率。
- 答案层：固定业务问题集 + 金标准，同一模型有/无本体对照（准确率、工具调用数、token 成本），借鉴 auto-ontology-eval。

---

## 12. 风险与对策

| 风险 | 对策 |
| --- | --- |
| LLM 抽取/命名幻觉 | schema 约束输出 + 证据强制 + 置信度分层 + 人工认证；fallback 占位不阻塞 |
| 推断关系错误导致错误 SQL | 语义 FK 必须数据验证；run_sql 前校验表列 against 目录与 retrieve 结果 |
| 重编译覆盖人工编辑 | 增量只处理未建模对象；编辑即重嵌入；版本快照可回滚 |
| 跨域对齐误合并 | 对齐边带置信度与依据，人工确认后才参与展开；口径冲突并列展示 |
| 中文全文召回弱 | zhparser 起步，必要时 Meilisearch/ES；向量召回兜底 |
| 数据源凭据泄露 | 信封加密/可选 Vault；只读账号；审计日志；PII 打标与域级 ACL |
| LLM 成本失控 | 采样上限、并发限流、增量编译、四角色按需选便宜模型、用量看板 |
| 大图渲染性能 | 分层聚合 + 服务端子图分页 |
| 上游 auto-ontology 演进分歧 | 选项 A 仅作验证基线；元模型自有，Ossie YAML 保证迁移 |
| 飞书 API 频控/权限 | 令牌刷新、退避重试、增量游标、按文件夹授权最小化 |

---

## 13. 待评审决策点

1. 「knowledge-base 轻本体」是否指向某个具体项目的定义格式？若是，提供仓库/样例以做格式适配。
2. 结构化引擎集成策略：A（先集成 NVIDIA auto-ontology）还是 B（直接自研同构流水线）？建议 A 验证 → B 替换。（rtx4090 上已部署 auto-ontology，选项 A 环境现成。）
3. ~~团队技术栈偏好~~ 已确认：React + Tailwind 前端、Python + FastAPI 后端、PostgreSQL、MCP 独立服务、docker-compose 部署（见 §10.3）。
4. 首批业务库类型与飞书租户权限范围（决定连接器优先级）。
5. 是否需要多租户/私有化交付形态（影响 M5 与部署设计）。
6. 模型供应商与四角色选型（reasoning/embed/rerank 的可用端点）。

---

## 14. M1 启动评估（结论：GO，已就绪）

### 14.1 模型网关（已实现并验证）

`packages/model_gateway` 提供 OpenAI 兼容四角色客户端；core-api 暴露 `GET /api/v1/models` 与 `GET /api/v1/models/health`。容器内经 `host.docker.internal` 访问宿主机端点，实测全部可用（`ready:true`）：

| 角色 | 端点 | 模型 | 关键事实 |
| --- | --- | --- | --- |
| REASONING / NON_REASONING | :8090/v1 | qwen4-35b-a3b（llama.cpp，多模态，262k ctx） | 思考型：content=最终答案、reasoning_content=思维链；`chat_template_kwargs.enable_thinking=false` 可关思考（实测输出干净 JSON）；抽取需给足 max_tokens |
| EMBED | :8001/v1/embeddings | nvidia/Nemotron-3.5-Embed-1B-BF16（vLLM） | **dim=2048**；pgvector 列用 Vector(2048) |
| RERANK | :8002/v1/rerank | nvidia/Nemotron-3.5-Rerank-8B-BF16（vLLM） | Jina 风格 query/documents → relevance_score（实测排序正确） |

### 14.2 M1 范围与步骤

目标：非结构化文档 → 轻本体 schema 引导抽取 → 实例+证据入库 → 可审核；打通上传与飞书网盘两类来源。

| 步骤 | 内容 | 状态 |
| --- | --- | --- |
| M1.1 模型网关 | 四角色客户端 + health + 容器接线 | 已完成并验证 |
| M1.2 向量层 | metamodel 增 embedding halfvec(2048)（concept/chunk）；pgvector HNSW；概念创建即嵌入 | 已完成并验证 |
| M1.3 轻本体 schema | YAML 加载/JSON Schema 校验；domains/finance.yaml 示例；按领域存储 | 已完成并验证 |
| M1.4 文档解析分块 | upload 连接器：PDF/DOCX/MD/TXT 解析（pypdf/python-docx 轻量）+ 分块 + 标题路径/页码 → document/chunk | 已完成并验证 |
| M1.5 抽取引擎 | schema 约束 LLM 抽取（think=False）→ 归一化 → 消解 → 证据绑定（chunk+span+置信度）→ instance/evidence/instance_relation | 已完成并验证 |
| M1.6 飞书网盘连接器 | tenant token/文件夹遍历/docx 导出/文件下载/增量游标 + doc_tokens 模式 | live 验证通过（文件夹枚举 + 增量跳过 + doc_tokens） |
| M1.7 审核与检索增强 | 待审队列 + 概念认证；混合检索（关键词+向量→RRF→Nemotron rerank，三层三模式+对齐展开） | 已完成并验证 |

### 14.3 验收标准

- 上传一批文档 → 按轻本体抽出实例与证据，证据可定位到 chunk/span。
- 飞书文件夹增量同步 → 同上。
- 检索 recall 较 M0 关键词版提升（向量+rerank）；跨领域对齐展开可用。
- 抽取精确率抽检达标（阈值评审定），低置信进人工审核。

### 14.4 实现注记（M1.2–M1.5 落地）

- **halfvec(2048)**：pgvector 的 HNSW 对 `vector` 类型上限 2000 维，嵌入 2048 维改用 `halfvec`（HNSW 支持至 4000 维，float16 存储）；M1.7 向量检索需用 halfvec 算子。
- **解析选型**：M1 用 pypdf + python-docx（轻量）；docling/unstructured 与扫描件 OCR 后置。
- **幂等迁移**：`init_schema` 用 `ADD COLUMN IF NOT EXISTS` + `CREATE INDEX IF NOT EXISTS` 升级 M0 旧表；Alembic 正式迁移后置。
- **抽取闭环已验证**：样例合同 → 4 实体/3 关系/9 证据/0 错误；金额 decimal 归一化、日期 ISO、枚举校验、证据精确 span（score=1.0）。
- **实体消解增强（已验证）**：实例加 halfvec 嵌入 + HNSW。消解策略＝硬标识符（phone/contract_no/invoice_no 等）优先 → 名称软冲突守卫 → 嵌入余弦兜底（阈值 0.15）。纯嵌入会误并（实测滴滴/美团客服热线 dist=0.084、赵赫/钱越=0.082，比真重复还小），硬标识符+名称守卫避免误并。抽取时 `resolve_instance` 防新增重复；`POST /api/v1/instances/resolve` 对存量贪心聚类合并并重指证据/关系。实测 xinlv 32→27、联系人 9→4，滴滴/美团与赵赫/钱越均未误并；规范实例聚合 12 条证据来自 4 chunk。轻本体可配 `identity_attributes`（默认 name）。
- **待补**：ingestion API 鉴权（当前开放，仅开发用）；冷启动类型发现未做。

- **混合检索**：关键词 ILIKE + halfvec 余弦向量召回（concept/chunk）→ RRF 融合 → Nemotron rerank 精排；分数取 rerank logit 的 sigmoid。覆盖 concept/instance/chunk 三层；instance 经 chunk→evidence 反查。cross_domain 沿 equivalent 对齐展开。`certified_only` 目前仅过滤概念层。
- **治理**：`POST /api/v1/certify`（概念级状态机）+ `GET /api/v1/review-queue`（draft 概念 + 低置信实例）；实例级认证后置。

- **飞书连接器**：`FeishuClient`（token 缓存刷新 + 429/频控退避重试）；`sync_source` 按 `token→modified_time` 增量跳过；docx 走 `/docx/v1/documents/{id}/raw_content`，上传文件走 `/drive/v1/files/{token}/download`。API：`POST /api/v1/feishu/sync`、`GET /api/v1/feishu/files?source_id=`。来源经 core-api `POST /api/v1/sources`（kind=feishu_drive，config={app_id,app_secret,folder_token}）创建。
- **飞书权限**：应用需 `drive:drive:readonly` + `docx:document:readonly`，且目标文件夹对应用可见（加协作者/共享）。wiki 知识库、子文件夹递归、旧版 doc 导出任务后置。
- **凭据安全**：M1 开发期 app_secret 存于 source.config（明文）；信封加密/Vault 与 GET 脱敏后置。

- **飞书 live 已验证**：真实 docx 经 `doc_tokens` 模式导出→解析→嵌入→抽取闭环跑通（chunk has_embedding=true）。`config.doc_tokens=[token...]` 绕过文件夹枚举，`sync_version` 控制重抽。
- **飞书接入坑（实测）**：① 应用须开启「机器人」能力才能被加为文档协作者（否则分享搜索搜不到）；② 能力/权限变更须重新发布版本；③ 文件夹清单为空曾因**文件夹本身为空**——放入文档后 `drive/v1/files` 正常枚举（`drive:drive:readonly` 即可），增量按 `modified_time` 跳过（二次同步 synced=0/skipped=2）。wiki 遍历为可选扩展（`wiki:wiki:readonly` 已开通，当前文件夹非 wiki）。

### 14.5 M1 特定风险与对策

- 思考模型 token 成本：抽取默认 think=False + 合理 max_tokens；复杂关系抽取再开思考。
- 嵌入维度锁定 2048：换 embed 模型需重嵌全量（版本字段标记）。
- 飞书频控/权限：退避重试 + 增量游标 + 最小授权。
- 解析质量：保留标题路径/页码用于证据；扫描件 OCR 后置。

---

## 15. M2 结构化自动本体引擎（首版已验证）

### 15.1 路线

选项 B 自研同构流水线（与统一元模型/治理/检索原生集成）；同机 auto-ontology 留作选项 A 基线对照。

### 15.2 已实现（演示 ERP 库验证）

- 数据库连接器 `db_catalog.introspect`：表/列/主外键/注释/行数/样本（PostgreSQL；MySQL 同接口）。
- catalog 摄入 → `catalog_table`/`catalog_column`。
- 单表语义编译：LLM（think=False）命名业务术语 + 列描述 → Concept/Attribute + 嵌入。
- 跨表编译：声明外键 → Relationship（validated=True，join_path 血缘）；桥表 order_items 双 FK。
- 映射血缘：Concept → source.locator{table}。
- API：`POST /api/v1/database/ingest`、`POST /api/v1/database/compile`。
- 实测：5 表 → 5 概念（Customer/Invoice/OrderItem/Product/Sales Order）/27 属性/4 外键关系/0 错误；语义检索「客户订单金额」→ Sales Order 居首。

### 15.3 高级特性（已验证）

- **语义外键推断**：无声明 FK 的键列（*_id/_ref/_no/_code）→ LLM 选目标主键 → **数据验证**（目标键唯一非空 + 源值包含性）通过才建关系。实测 payments.order_ref→orders、orders_archive.customer_id→customers。
- **term families**：同构表（列签名一致）归并并标注。实测 orders/orders_archive 同构族。
- **指标口径**：`POST /api/v1/database/metrics` 从 saved SQL → LLM 命名指标 + 关联术语 → Metric。实测 completed_order_total_sales_amount→Sales Order、total_customer_count→Customer。
- **增量编译保留编辑**：已认证/人工概念跳过重编译。实测认证 Customer 后重编译 skipped=1、新增概念=0。

### 15.4 待补

- 真实业务库接入（换 connection url + 只读账号；MySQL 连接器验证）。
- 查询历史自动采集（pg_stat_statements 等）替代手工 saved SQL。
- 认证工作台前端 UI（API 已就绪）。

---

### 15.5 真实业务库验证（Wide World Importers）

- 目标：同机 auto-ontology PostgreSQL 的 `wideworldimporters.sales`（13 表，真实 ERP 结构）。连接器加 schema 支持（`src.config.schema`，SQL 全限定）。
- 结果：13 概念 / **182 属性** / 15 声明外键关系 / **3 同构族**（customers、buyinggroups、customercategories 各与 archive）/ 0 错误。
- Customer：31 属性、8 关系（含自引用 billtocustomerid→customers，及 invoices/customertransactions 反指）、同构族标注；语义检索「客户订单发票」→ Invoice 居首。
- 语义 FK 在 WWI 为空属正常：archive 引用跨 schema（application.*）超出 sales 编译范围，数据验证机制正确地未误建（语义 FK 能力已在演示库证明）。

---

## 16. 跨领域对齐（已验证）

- **对齐发现**：名称归一/嵌入候选（阈值 0.2）→ LLM 判定 equivalent/broader/narrower（跳过 related/unrelated 降噪）→ Alignment(draft) → 认证。
- **API**：`GET/POST /api/v1/alignments`、`POST /alignments/discover`、`POST /alignments/{id}/certify`、`DELETE /alignments/{id}`。
- **跨域检索**：cross_domain 沿 equivalent 对齐展开等价概念（响应 `expanded_terms`）。
- **实测**：6 条结构性对齐——Customer 簇（crm/erp/wwi 的 Customer ↔ finance.Client）、OrderItem↔OrderLine(0.93)、SalesOrder↔Sales Order(0.95)；清理 43 条 related 噪声。
- **跨域检索效果**：「订单明细」→ OrderItem(erp)+OrderLine(wwi)；「客户」→ 四域 Customer/Client 同现；「往来单位」→ Client(finance) 展开 Customer。结构化（erp/wwi）+ 非结构化衍生（crm/finance/xinlv）知识联通。
- **细粒度判断**：finance Invoice（合同锚定）vs wwi Invoice（订单锚定）被判 related 而非 equivalent，避免错误统一口径。

---

## 17. 控制台图谱可视化与治理认证（已实现）

- **图数据 API**：`GET /api/v1/graph?domain_id=&include_alignments=` → 概念节点（领域/认证态/实例数）+ 关系边（实线）+ 对齐边（虚线）；跨域对齐自动补全对端节点。
- **前端 G6（v4）图谱页**：节点按领域着色、大小随实例数、绿框=已认证；关系实线/对齐虚线；gForce 力导布局；拖拽/缩放/拖动节点；点击节点钻取详情 + 一键认证。
- **治理认证页**：待审概念（draft）+ 低置信实例（<0.8）+ 已认证概念 + 跨域对齐列表；一键认证（`/certify`、`/alignments/{id}/certify`）与**撤销认证**（`/revoke`、`/alignments/{id}/revoke`，回 draft + 审计留痕）。撤销后概念不再被增量编译跳过；图谱详情面板亦可认证/撤销。
- **实测**：全图 30 节点/32 边（26 关系 + 6 对齐）；ERP 子图 11/10；console `/` 与 `/graph` 均 200。
- 注：G6 渲染需浏览器查看（`http://<host>:3100/graph`）；数据 API 与前端构建已验证。

---

## 18. 评测体系（已验证）

借鉴 auto-ontology-eval「有/无本体对照」。数据集 `evals/dataset.yaml`（检索 gold + 答案 gold）。

- **检索消融**：search `pipeline` 开关 keyword/vector/hybrid；指标 recall@k、MRR。
- **答案对照**：有本体（检索概念/属性/指标/映射/实例作上下文）vs 无本体（LLM 直答）→ LLM-as-judge 0/1 打分。
- **API**：`POST /api/v1/eval/run {mode, k, dataset}`。

实测结果：

| 管线 | recall@5 | MRR |
| --- | --- | --- |
| keyword（基线） | 0.714 | 0.643 |
| hybrid_no_rerank | 0.929 | 0.821 |
| hybrid（向量+rerank） | 1.0 | 1.0 |

- 向量+rerank 提升 recall +0.286；「合同金额」「免报销」keyword 漏召、hybrid 命中。
- **答案准确率：有本体 1.0 vs 无本体 0.25，LIFT +0.75**。无本体幻觉（客户表名答成 SAP KNA1）；有本体给出精确指标 SQL（SUM total_amount）、真实表名（customers）、实例事实（12306 代取/免取票）。
- 价值：量化证明本体提升检索召回与答案准确性、抑制幻觉。

---

## 19. 检索结果组织（knowledge-base 风格，已实现）

- 每条结果：引用编号 `[index]` + 标题 + 高亮正文（`<em>`，HTML 转义防注入）+ 来源/定位 + 引用串（标题·来源文档）+ 结构化属性标签 + 证据原文（chunk span 实文）。
- 按来源文档分组（响应 `groups`），控制台可切换平铺/分组。
- 三层统一富内容：concept（描述/同义词/属性/指标/源表）、instance（属性键值 + 证据原文 + 来源文档）、chunk（全文 + 标题路径 + 页码）。
- 实测：「火车票取票」→ 按 feishu-xinlv 分组，免取票/12306 代取/03 火车票 三条带引用与证据原文。

---

## 20. 删除引用保护（已实现）

- 被本体引用的资源禁止静默删除：**来源**（概念映射/文档/表目录）、**文档**（证据引用）、**概念**（实例/对齐/关系/映射/指标）。
- 删除前检查引用计数，被引用返回 **409 + references 明细**；需 `force=true` 才级联删除。
- 引用查询接口：`/sources/{id}/references`、`/concepts/{id}/references`、`/documents/{id}/references`。
- 控制台删除先查引用，弹窗展示引用计数并要求强制确认；上传取消用 force 删除新建文档；本体页概念删除带保护。
- 实测：来源(14 引用)/概念(11 引用)/文档(6 证据) 无 force 均 409；无引用资源正常删除。

---

## 21. 删除同步更新本体（已实现）

强制删除资源时同步清理派生本体元素，避免孤儿：

- **删文档**：移除仅由该文档证据支撑的实例（连同证据/实例关系）；多文档支撑的实例仅移除本文档证据，实例保留。
- **删来源**：逐文档清理派生实例 + 回收所属领域中「无实例 / 无其他来源映射 / 无对齐」的自动生成概念（certified/reviewed 概念保留）。
- 共享 `cleanup_document`/`cleanup_source`（metamodel 包），core-api 与 ingestion 删除端点共用；删除响应返回 `ontology_cleanup` 统计。
- 概念回收按领域孤儿判定，兼容结构化（映射）与非结构化（证据）两种来源关联。
- 实测：临时域上传合同（4 实例 2 概念）→ 强制删来源 → 实例 0 / 概念 0，pruned_concepts=2。

---

## 22. 数据源 ↔ 本体检索联动（已实现）

- 来源列表每行「检索」图标 → 跳转检索页并锁定该来源（`/search?mode=source&source=id`），自动展示其本体内容。
- 检索页支持 URL 参数预填（mode/source/domain/q），锁定来源/领域横幅提示；空查询浏览全部（keyword 管线）。
- **来源作用域检索修复**：分来源检索同时覆盖「概念映射」（结构化）与「文档→证据→实例」（非结构化）两条关联链，上传/飞书来源也能检索到其摄入本体。
- 实测：demo-upload 检索图标 → 锁定来源 + 自动返回 6 条（含合同实例）。
- **接入状态反馈**：来源列表「接入状态」列（已接入·N文档/N表 vs 未接入，按文档/表目录计数判定）；接入按钮据状态显示「接入/重新接入」（飞书「同步/重新同步」），执行后刷新状态、仍可重复执行。

---

## 23. 接入 ↔ 断开（软断开，已实现）

- **断开**（`POST /sources/{id}/disconnect`）：来源 `status=disconnected`，**保留本体**（区别于删除的硬清理），返回受影响统计（概念/关系/实例/文档）。
- **本体更新**：`disconnected_sets` 经「概念映射 + 文档证据」两条链计算受影响的断开概念/实例/文档集合。
- **检索影响**：`SearchRequest.include_disconnected`（默认 true）；命中 `extra.disconnected` 标记（前端标红+降透明）；false 时排除断开来源内容。
- **图谱影响**：断开概念节点与相关边置灰（opacity）。
- **重连**：接入（run）置 `status=active` 恢复；按钮据状态显示 接入/重新接入/断开。
- 实测：demo-erp-db 断开 → 7 概念 6 关系受影响、检索 true 7 条标红 / false 0 条、图谱 7 节点 10 边置灰；重连 → active。

---

## 24. MinIO 对象存储（文档原始文件，已实现）

- 引入 MinIO 兼容容器（`pgsty/silo` 镜像，复用已拉取镜像），compose 服务 `minio`（API 9002 / 控制台 9003，避让 ragflow 9000/9001），bucket `ontology-docs`，卷 `miniodata`。
- **存储**：上传/飞书摄入将原始文件存 MinIO，对象 key=`{领域}/{来源id}/{doc_id}/{filename}`（**桶只是底层存储分类**，逻辑按领域→来源组织；领域独立于来源，一领域可含多来源），`Document.raw_uri=bucket/key`。桶 `ontology-docs`。
- **修改**：`POST /documents/{id}/replace` 替换文件 → 删旧对象 + 存新 + 重解析重抽取。
- **删除**：`DELETE /documents/{id}` 同步删 MinIO 对象 + 清理派生本体。
- **下载**：`GET /documents/{id}/raw` 从 MinIO 流式返回原件。
- 前端文档浏览器：下载原件 + 替换文件按钮。
- 实测：上传下载 200/285B、替换后 200/98B + 重抽取、删除后 404 + 清理 1 实例。
- **飞书镜像同步**：`Document.external_id` 追踪飞书 token；同步按 token 去重（变更则替换）、并移除文件夹中已不存在的文档（reconcile），使计数与源一致。实测 feishu-prod 移除 2 篇历史文档、同步当前 1 篇，计数 2→1。

---

## 25. 数据问答 Text-to-SQL（选项 B，与 auto-ontology 结果一致）

补齐 auto-ontology 的「基于本体生成 SQL 查业务库」能力（此前仅本体检索，不算实际数据）。

- `POST /api/v1/query {question, source_id}`：本体上下文（catalog 表列 + 指标口径 + join_path）→ LLM grounded Text-to-SQL（think=False）→ 只读校验（仅 SELECT，禁写）→ 查源库（statement_timeout 15s，限 100 行）→ 返回 SQL + rows + explanation。
- 前端「数据问答」页：选数据库来源 + 问题 → SQL + 结果表。
- **与 auto-ontology 对照验证**（同库 wideworldimporters，登录其 API 取答案）：客户数 663、订单数 73595、SUM 数量 9310904、AVG 单价 45.20706575285638 —— B 与 auto-ontology **数值精确一致**，SQL 语义等价。
- **富 grounding 增强**：上下文含列描述 + 样本值（子查询限 1000 行采样防超时）+ 概念描述 + join_path；SQL 执行失败自动重试修正；优先名称列而非 ID/地理坐标列。
- **多 schema catalog**：CatalogTable.schema 字段，introspect 支持 `*`/逗号列表；wwi 扩展 sales+warehouse（27 表）。
- **复杂查询对照**：分组计数 B=AO；按城市销售额 B 选对城市列（AO 反而失败）；Top 库存项 B 与 AO **join warehouse.stockitems 取名称、结果完全一致**（207324…）。
- **多跳连接+过滤**：「USB food flash drive - sushi roll 在 Pennsylvania 2015 年 6 月的收入」需 orderlines→orders→customers→application.cities→stateprovinces 多跳 join + 州名/日期过滤。catalog 扩 application schema + revenue 口径约定（orderlines quantity×unitprice + orderdate）后，B 返回 **512**，与 auto-ontology/ground-truth 一致。
- **相对日期+发货语义**：「上周发货订单数」AO 用 pickingcompletedwhen（拣货完成≈发货）并锚定数据最大日期（历史数据非 CURRENT_DATE）得 434；B 原用 orderdate+CURRENT_DATE 得 0。grounding 增约定（相对时间锚定 MAX(col)、shipped 用 pickingcompletedwhen）后 B 返回 **434** 与 AO 一致。
- **补货语义方向**：「库存满足补货水平的商品」AO 解为需补货 quantityonhand<=reorderlevel（2 项），B 原解为 >=（高库存大量项）。grounding 增约定（补货水平＝需补货＝库存<=reorderlevel，stockitemholdings join stockitems 取名称）后 B 返回同 2 项且带名称，与 AO 一致。

---

## 26. 领域语义规则层（可配置，已实现）

将硬编码 grounding 约定改为**存库、按领域注入、可 CRUD** 的语义规则，贴近 auto-ontology 的本体驱动方式。

- `SemanticRule` 模型：domain_id（可空＝全局）/name/category（metric/date_anchor/column_semantics/term_direction/general）/rule_text/enabled。
- CRUD API：`/api/v1/semantic-rules`（GET 按领域+全局、POST/PUT/DELETE）。
- SQL 生成：按来源领域 + 全局取启用规则，注入提示词「领域语义规则」，移除硬编码业务约定。
- 默认 5 规则（从既有约定迁移）：销售额口径、相对日期锚定、发货标记列、地理名称列、补货水平方向。
- 前端「语义规则」页：列表 + 新建/编辑/删除 + 启用开关。
- 验证：规则驱动下三查询仍与 auto-ontology 一致（512 / 434 / 补货 2 项）；新增业务约定无需改代码。

---

## 附：参考

- NVIDIA Auto Ontology：<https://github.com/NVIDIA/auto-ontology>（README 与 docs/architecture.md，Apache-2.0）
- Auto Ontology Eval：<https://github.com/NVIDIA/auto-ontology-eval>
- Apache Ossie（本体交换格式）：<https://ossie.apache.org/>
- MCP 协议：<https://modelcontextprotocol.io>
