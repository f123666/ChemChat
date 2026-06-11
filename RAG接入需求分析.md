# ChemChat 分子图像 RAG 接入需求分析

## 1. 背景与目标

当前 ChemChat 已具备用户登录、会话保存、图片上传、单轮/带上下文模型问答能力。用户上传分子式或分子结构图像后，系统会调用多模态模型识别分子信息，但回答主要依赖模型自身知识，缺少可追溯的文献证据。

本阶段目标是在“输入为分子式/结构图像”的场景中接入 RAG：系统先识别图像中的化学结构或关键描述，再从本地文献向量数据库中检索相关论文片段、图注和分子描述，最后让模型基于检索证据生成解释，并在回答中展示来源。

初始化知识库来自 `benchmark/`：

- `benchmark/*.pdf`：10 篇化学综述文章，作为初始文献库。
- `benchmark/extracted_images/`：筛选后用于 RAG 检索与展示的合格图像目录，应作为图片主来源。
- `benchmark/benchmark_filtered.md`：筛选后的 158 条高质量分子图像标注，包含图像文件名、页码、图注、原文分子描述和待完善 GT，可作为 RAG 初始索引与评估集。

核心目标：

1. 当用户上传分子图像时，自动触发文献检索增强回答。
2. 回答必须尽量引用可追溯来源，包括文章、页码、图像文件、图注片段。
3. 检索链路支持后续批量插入更多 PDF、Markdown 标注和图片。
4. 向量数据库与索引 schema 要能承载文本、图片、元数据和评估标签。

## 2. 用户场景

### 2.1 图像解释

用户上传一张分子式/结构图，提问“解释这个分子”“它可能有什么性质”“这个结构在文献中怎么描述”。系统需要：

1. 识别图像中的分子式、SMILES、结构特征或可见基团。
2. 根据识别结果检索相关文献片段。
3. 结合文献证据回答，不把未经检索支持的推测说成事实。
4. 展示命中的文献来源。

### 2.2 文献溯源

用户希望看到某个结构来自哪篇文章、哪一页、哪张图。系统需要返回：

- 文献标题或文件名。
- PDF 文件路径或 DOI/URL。
- 页码。
- 图像文件名。
- 图注。
- 原文描述摘录。
- 可选：在 `benchmark_filtered.md` 中出现的起止行号。

### 2.3 扩展知识库

后续新增更多文献时，管理员希望传入 PDF、图片目录、caption/metadata 文件，系统自动抽取、清洗、切分、向量化并增量入库，不能依赖硬编码的 10 篇 benchmark 文章。

## 3. 必要功能

### 3.1 RAG 触发与路由

必须支持以下触发条件：

- 当前消息包含至少一张图片，且 MIME 类型为 `image/png`、`image/jpeg`、`image/jpg` 或 `image/webp`。
- 用户文本包含“解释、文献、来源、图注、性质、机制、合成、结构”等问题意图时提高 RAG 权重。
- 若用户只上传图像且无文本，默认按“识别并基于文献解释该分子结构”处理。

推荐流程：

```text
/api/chat/send
  -> 保存用户消息和上传图片
  -> 多模态模型识别图片，得到 molecular_formula / smiles / structure_keywords / answer draft
  -> RAG 检索服务生成 evidence package
  -> 将 evidence package 注入最终回答 prompt
  -> 保存 assistant message，model_result 中包含 rag 字段
```

### 3.2 文献初始化导入

必须提供初始化导入脚本或管理接口：

```text
benchmark/benchmark_filtered.md
benchmark/extracted_images/
benchmark/*.pdf
  -> 解析每条图像记录
  -> 建立 document / figure / chunk 三类数据
  -> 生成文本向量、可选图片向量
  -> 写入向量数据库和关系型元数据表
```

解析字段至少包括：

- `article_id`：文章编号，如 `article_1`。
- `article_title`：文章标题或 PDF 文件名规整后的标题。
- `pdf_path`：本地 PDF 路径。
- `figure_id`：如 `article_1_img_12`。
- `image_path`：如 `benchmark/extracted_images/article_1/img_3.jpg`。
- `page_number`：页码。
- `caption`：图注。
- `molecule_description`：原文分子描述。
- `gt`：benchmark 中待完善或已完善的组成、连接性、构型、其他特征。
- `source_md_path`：`benchmark/benchmark_filtered.md`。
- `source_line_start` / `source_line_end`：该条记录在标注文件中的行号，便于定位和评估。
- `content_hash`：用于去重和增量更新。

### 3.3 检索增强回答

必须支持以下检索输入：

- 用户原始文本。
- 图像识别出的 `molecular_formula`。
- 图像识别出的 `smiles`。
- 图像识别出的结构关键词，例如 metal complex、Pt(IV)、hydroxido ligand、indole alkaloid。
- 图像 OCR 或 VLM 提取的图中文字。
- 当前会话记忆中的已识别分子信息。

返回结果至少包含：

```json
{
  "query": {
    "text": "...",
    "molecular_formula": "...",
    "smiles": "...",
    "keywords": ["..."]
  },
  "hits": [
    {
      "score": 0.83,
      "article_title": "...",
      "pdf_path": "benchmark/xxx.pdf",
      "page_number": 4,
      "figure_id": "article_1_img_12",
      "image_path": "benchmark/extracted_images/article_1/img_3.jpg",
      "caption": "...",
      "molecule_description": "...",
      "source_md_path": "benchmark/benchmark_filtered.md",
      "source_line_start": 80,
      "source_line_end": 113,
      "match_reasons": ["caption_vector", "keyword: Pt(IV)", "page_metadata"]
    }
  ]
}
```

### 3.4 前端展示

回答区域需要展示 RAG 来源，不要求第一阶段做复杂阅读器，但必须有可读的证据卡片：

- 文献标题/文件名。
- 页码。
- 图像缩略图。
- 图注片段。
- 原文描述片段。
- 相似度分数或置信等级。
- “查看来源”入口。

来源展示应作为 assistant message 的一部分，由后端返回并存入 `model_result.rag`，前端 `AnswerCard` 或 `MessageList` 根据该字段渲染。

### 3.5 可观测与日志

每次 RAG 调用必须记录：

- 检索输入。
- 命中 topK。
- 向量库 collection/index 名称。
- embedding 模型名称和版本。
- reranker 模型名称，如果启用。
- 检索耗时。
- 最终注入 prompt 的证据内容。
- 是否触发 fallback。

可复用现有 `ModelCallLog.request_payload` 和 `parsed_response`，也可新增 `rag_query_logs` 表。

## 4. 加分功能

### 4.1 文献超链接

若 PDF 文件名中可解析 DOI，例如 `d4qi00459k`，可生成 RSC 或 DOI 链接：

```text
https://doi.org/10.1039/d4qi00459k
```

若无法确定 DOI，则至少提供本地 PDF 下载/打开链接：

```text
/api/rag/documents/{document_id}/pdf
```

### 4.2 对应出现行号

导入 `benchmark_filtered.md` 时记录每条样本的起止行号。回答来源中展示：

```text
benchmark/benchmark_filtered.md:L80-L113
```

这对评估和人工排错很有价值：可以快速确认检索是否命中正确图像记录。

### 4.3 PDF 定位

第一阶段展示页码即可。后续可增强为：

- PDF 页面预览。
- 跳转到指定页。
- 高亮图注或相关段落。
- 图像 bbox 定位，前提是导入阶段保存图像在 PDF 页面中的坐标。

### 4.4 多模态图片向量检索

除了文本向量，也可以为 `extracted_images` 中的合格结构图生成图片向量。用户上传图片后先做图片-图片检索，再和文本检索融合。

优点：

- 当 VLM 没有准确识别 SMILES/分子式时，仍可能通过视觉相似命中。
- 对结构图、反应式、配合物示意图更友好。

风险：

- 需要引入多模态 embedding 模型。
- 图片相似不一定等于化学结构等价，需要 rerank 或规则校验。

### 4.5 化学结构标准化与校验

若 VLM 输出 SMILES，可用 RDKit 做：

- SMILES canonicalization。
- InChIKey 生成。
- 分子式计算。
- 子结构匹配。
- 结构相似度，如 Morgan fingerprint Tanimoto。

该能力可显著提高检索精度，但 RDKit 安装和化学图像到结构的准确识别需要单独验证。

## 5. 检索策略

### 5.1 索引粒度

建议同时建立三种粒度：

1. `figure_record`：以 benchmark 中一张图像为一个检索单元，组合图注、原文描述、GT、文章标题和页码。
2. `caption_chunk`：单独索引图注，适合匹配图编号、Scheme、compound name。
3. `article_chunk`：从 PDF 正文抽取段落后切分，适合回答背景、机制、应用。

第一阶段优先实现 `figure_record`，因为 `benchmark_filtered.md` 已经把图像和相关描述对齐，成本低且可评估。

### 5.2 查询构造

针对图像输入，建议构造多路 query：

```text
query_text = 用户文本
query_formula = VLM 识别分子式
query_smiles = VLM 识别 SMILES
query_keywords = VLM 识别结构关键词 + OCR 文本 + 会话记忆中的分子名
query_caption_style = "chemical structure of {keywords}; molecule {formula}; {user_text}"
```

每路 query 单独检索 topK，再进行融合。

### 5.3 混合检索

推荐采用混合检索，而不是只用向量相似度：

- 稠密向量检索：匹配语义相似的图注和描述。
- 关键词/BM25 检索：匹配分子式、金属元素、compound 编号、Figure/Scheme 编号、专有名词。
- 元数据过滤：按文章、页码、图像类型、数据来源过滤。
- 化学结构检索：如果有 canonical SMILES/InChIKey，则精确匹配或指纹相似匹配。

融合策略：

```text
final_score =
  0.45 * dense_score +
  0.25 * bm25_score +
  0.20 * chemistry_score +
  0.10 * metadata_score
```

第一阶段可以简化为：

```text
topK_dense = 20
topK_keyword = 20
merge by figure_id
rerank top 10
return top 3-5
```

### 5.4 重排序

必须预留 rerank 接口。第一阶段可使用规则重排：

- 命中相同分子式，加分。
- 命中相同金属元素或核心骨架，加分。
- caption 和 molecule_description 同时命中，加分。
- 图片文件名与 benchmark 记录完全匹配，加分。
- 低质量或缺少描述的记录降权。

后续可接入 cross-encoder reranker 或通义/本地 rerank 模型。

### 5.5 回答生成约束

最终 prompt 应明确要求模型：

- 优先依据检索证据回答。
- 若证据不足，说明“不确定”。
- 引用来源编号，例如 `[S1]`、`[S2]`。
- 不要把相似结构当作同一分子。
- 区分“图像识别结果”和“文献检索结果”。

## 6. 向量数据库选型

### 6.1 推荐方案：PostgreSQL + pgvector

当前后端已经使用 SQLAlchemy，并且模型定义中使用 PostgreSQL `JSONB` 和 `UUID`。因此首选 `pgvector`：

优点：

- 与现有 PostgreSQL 元数据、用户、会话、消息表共库，事务和备份简单。
- 支持向量索引和 JSONB 元数据过滤。
- 适合当前 10 篇到数万篇文献以内的规模。
- 部署复杂度低，不需要额外维护 Milvus/Qdrant 服务。
- 便于在同一条 SQL 中联表返回文献、图像、页码、行号等元数据。

建议新增依赖：

```text
pgvector
sentence-transformers 或调用外部 embedding API
rank-bm25 或 PostgreSQL full-text search
pypdf / pymupdf
```

建议 collection/table：

```text
rag_documents
rag_figures
rag_chunks
rag_embeddings
rag_ingest_jobs
rag_query_logs
```

### 6.2 备选方案：Qdrant

如果后续需要独立向量服务、HNSW 性能、图片/文本多 collection 管理、水平扩展，可选择 Qdrant。

优点：

- 向量检索能力成熟，payload filter 好用。
- 本地 Docker 启动简单。
- 支持多向量和量化能力，适合多模态扩展。

缺点：

- 需要额外服务和备份策略。
- 元数据仍建议落 PostgreSQL，系统复杂度更高。

### 6.3 不建议第一阶段使用 Milvus

Milvus 更适合大规模向量集群，但当前项目初始数据只有 10 篇文章和 158 条筛选图像记录。第一阶段使用 Milvus 会提高部署和调试成本，收益不明显。

### 6.4 结论

第一阶段选择：

```text
PostgreSQL + pgvector + PostgreSQL full-text search + 规则 rerank
```

预留抽象接口：

```python
class VectorStore:
    def upsert(records): ...
    def search(query_embedding, filters, top_k): ...
    def delete_by_document(document_id): ...
```

这样后续可替换为 Qdrant，而不影响 chat 主流程。

## 7. 数据模型建议

### 7.1 rag_documents

保存文献级信息：

- `id`
- `source_type`：`pdf` / `markdown` / `manual`
- `title`
- `authors`
- `doi`
- `url`
- `pdf_path`
- `source_path`
- `content_hash`
- `created_at`
- `updated_at`

### 7.2 rag_figures

保存图像级信息：

- `id`
- `document_id`
- `figure_id`
- `image_path`
- `page_number`
- `caption`
- `molecule_description`
- `gt`
- `source_md_path`
- `source_line_start`
- `source_line_end`
- `content_hash`

### 7.3 rag_chunks

保存可检索文本块：

- `id`
- `document_id`
- `figure_id`，可为空。
- `chunk_type`：`figure_record` / `caption` / `article_text` / `gt`
- `text`
- `page_number`
- `source_line_start`
- `source_line_end`
- `metadata`
- `content_hash`

### 7.4 rag_embeddings

保存向量：

- `id`
- `chunk_id`
- `embedding_model`
- `embedding_dim`
- `embedding`
- `modality`：`text` / `image`
- `created_at`

若使用 pgvector，可直接把 embedding 字段放在 `rag_chunks`，但拆表更便于未来多模型、多模态扩展。

## 8. API 设计

### 8.1 初始化导入

```http
POST /api/rag/ingest/benchmark
```

参数：

```json
{
  "benchmark_md_path": "benchmark/benchmark_filtered.md",
  "image_dir": "benchmark/extracted_images",
  "pdf_dir": "benchmark",
  "rebuild": false
}
```

返回：

```json
{
  "job_id": "...",
  "documents": 10,
  "figures": 158,
  "chunks": 158,
  "status": "completed"
}
```

### 8.2 增量插入文献

```http
POST /api/rag/documents
```

支持 multipart 或 JSON manifest：

```json
{
  "pdf_path": "uploads/papers/example.pdf",
  "metadata_path": "uploads/papers/example.md",
  "image_dir": "uploads/papers/images",
  "source_url": "https://doi.org/...",
  "upsert_policy": "skip_same_hash"
}
```

必须支持：

- 单篇 PDF。
- 批量 PDF 目录。
- 外部已抽取图片目录。
- 外部 caption/metadata JSON 或 Markdown。
- 重复文献跳过。
- 同一文献更新后重新入库。

### 8.3 手动检索

```http
POST /api/rag/search
```

用于调试和评估：

```json
{
  "text": "Pt(IV) complex with hydroxido axial ligands",
  "molecular_formula": null,
  "smiles": null,
  "image_file_id": null,
  "top_k": 5
}
```

### 8.4 Chat 集成

现有 `/api/chat/send` 响应不一定要改顶层结构，建议在 assistant message 的 `model_result` 中加入：

```json
{
  "molecular_formula": "...",
  "smiles": "...",
  "answer": "...",
  "reasoning_summary": "...",
  "confidence": 0.82,
  "rag": {
    "enabled": true,
    "query": {},
    "hits": [],
    "used_source_ids": ["S1", "S2"],
    "retrieval_latency_ms": 123
  }
}
```

前端类型 `AnswerResult` 后续扩展 `rag?: RagResult`。

## 9. 扩展性要求

### 9.1 插入更多文献

文献导入能力不能写死 benchmark。应抽象为：

```text
IngestSource
  - BenchmarkMarkdownSource
  - PdfSource
  - MetadataJsonSource
  - ManualRecordSource
```

每个 source 统一输出：

```text
DocumentRecord
FigureRecord
ChunkRecord
AssetRecord
```

### 9.2 去重与更新

必须基于 hash 做幂等：

- PDF 文件 hash。
- 图片文件 hash。
- chunk 文本 hash。
- `document_id + figure_id + chunk_type` 唯一约束。

当新增文献重复时跳过；当内容 hash 变化时更新 chunk 和 embedding。

### 9.3 Embedding 模型可替换

配置项：

```text
RAG_EMBEDDING_PROVIDER=local|dashscope|openai|custom
RAG_EMBEDDING_MODEL=...
RAG_EMBEDDING_DIM=...
RAG_VECTOR_STORE=pgvector|qdrant
RAG_TOP_K=5
RAG_RERANK_ENABLED=false
```

不要在业务代码中直接绑定具体 embedding SDK。

### 9.4 多租户与权限

第一阶段 benchmark 文献可作为全局公共知识库。后续若用户上传私有文献，需要支持：

- `visibility`：`public` / `private` / `team`。
- `owner_user_id`。
- 检索时按当前用户权限过滤。

## 10. 评估方案

### 10.1 Benchmark 评估集

`benchmark/benchmark_filtered.md` 中 158 条记录可作为初始评估集。每条样本以图像为 query，正确答案为同一 `figure_id` 的图注和原文描述。

评估指标：

- Recall@1 / Recall@3 / Recall@5。
- MRR。
- 命中文献正确率。
- 命中页码正确率。
- 回答引用覆盖率。
- 无证据幻觉率。

### 10.2 测试用例

至少覆盖：

1. 输入 benchmark 中已有图片，top5 应命中同一 `figure_id`。
2. 输入图片但 VLM 没有给出 SMILES，仍能通过关键词或图片向量召回。
3. 输入只包含文本关键词，如 “hydroxido axial ligands Pt(IV)”，能命中对应文章图像。
4. 新增一篇文献后，无需重建全库即可检索到新增内容。
5. 删除或更新文献后，旧 chunk 不再出现在检索结果中。

### 10.3 人工评审维度

- 回答是否正确区分识别结果和文献证据。
- 来源是否可点击、可定位。
- 是否错误引用相似但不同的分子。
- 是否在证据不足时明确说明不确定。

## 11. 分阶段实施建议

### 第一阶段：最小可用 RAG

- 解析 `benchmark_filtered.md`。
- 建立 `figure_record` 文本索引。
- 使用 pgvector 存储文本向量。
- `/api/rag/ingest/benchmark` 初始化入库。
- `/api/rag/search` 调试检索。
- `/api/chat/send` 在图片输入时调用 RAG。
- 前端展示 top3 来源卡片。

### 第二阶段：检索质量增强

- 增加 PostgreSQL full-text/BM25 风格关键词检索。
- 增加规则 rerank。
- 保存并展示 `source_line_start` / `source_line_end`。
- DOI/文献超链接解析。
- 基于 158 条 benchmark 自动评估 Recall@K。

### 第三阶段：扩展文献与多模态

- 支持新增 PDF/Markdown/JSON manifest。
- 支持 PDF 正文抽取和段落 chunk。
- 增加图片向量检索。
- 可选接入 RDKit 做 SMILES/InChIKey 校验和结构相似检索。

## 12. 风险与注意事项

1. `benchmark_filtered.md` 当前是抽取数据，不等于完整论文正文。第一阶段回答应以“该图及附近描述”为主，不要宣称覆盖全文所有结论。
2. VLM 对化学结构图的 SMILES 识别可能不稳定，需要允许只用关键词检索。
3. 图片视觉相似可能导致错误匹配，必须结合图注、元素、分子式或结构关键词重排。
4. 文献 PDF 可能受版权限制。系统应展示短摘录和来源链接，不应大段复制原文。
5. 若 embedding 模型更换，需记录模型版本并支持重建索引。

## 13. 验收标准

第一阶段完成后应满足：

- 能从 `benchmark_filtered.md` 成功导入不少于 158 条图像记录。
- 上传 benchmark 中任意代表性分子图像，RAG 返回 top5 来源。
- assistant message 的 `model_result.rag.hits` 包含文章、页码、图像文件、图注、原文描述和来源路径。
- 前端能展示至少 top3 来源卡片。
- 支持再次运行导入脚本且不会重复插入相同记录。
- 新增一条模拟文献记录后，可以通过相同检索接口查到。
