＜|
# 履歴書解析 FastAPI（审阅+修订+模板库+RAG 强化）
＜|
- Postgres 端口：**5432**（宿主）→ 5432（容器）。数据使用 **named volume** `pgdata` 持久化，重启不丢失（Compose 顶层 `volumes` 定义）。参见 Docker 文档与 Compose 规范。
- https://docs.docker.com/reference/compose-file/volumes/
- https://github.com/compose-spec/compose-spec/blob/main/07-volumes.md
- 启动后自动执行 `docker-entrypoint-initdb.d` 的 SQL 脚本：启用 `vector` 扩展、创建业务表与 **HNSW** 索引（`vector_cosine_ops`）。pgvector 支持近似最近邻与多个距离度量。
- https://supabase.com/docs/guides/ai/vector-indexes/hnsw-indexes
- https://github.com/pgvector/pgvector
- 前端 **Ajv** 做 JSON Schema 校验（浏览器端、高性能），后端 **Pydantic** 二次校验（422 字段级错误）。
- https://ajv.js.org/
- https://betterstack.com/community/guides/scaling-nodejs/ajv-validation/
＜|
## 运行（Compose）
```bash
cp .env.example .env # 填好 GEMINI_API_KEY 等
make up
# 可选：
make pull-embed # 拉取 nomic-embed-text
make pull-coder # 拉取 qwen2.5-coder:3b
make init-db # 如需重跑初始化 SQL
```
访问 `http://localhost:8000/`。
＜|
## 审阅与修订
1. 上传 Excel → 生成 AI 草稿 → 审阅页（可编辑 raw_json）。
2. **校正完了→入库→回填Excel**：按钮会依次调用 `/commit` → `/fill`，并下载回填后的 Excel（可再 `/export` 生成 PDF）。
3. **保存修订**：在审阅页点击“保存修订”，会调用 `/revise`，把当前 JSON 作为 **最新版本**写回 `candidates` 并在 `candidate_revisions` 留存一条审计记录。
- 修订历史在页面下方显示，来源 `/revisions`。
＜|
## 模板库
- 页面：`/templates`，支持上传/删除；审阅页的下拉直接读取库中的候选模板。
＜|
## RAG 强化
- 运行 `make seed-rag` 把 `rag_seed/ja_rirekisho_schema_synonyms.json` 入库为 `rag_docs` 并生成嵌入（`nomic-embed-text` 768 维）。抽取时使用 **Top‑K** 召回，拼接到 Prompt。
＜|
## PDF 导出
- 容器内安装了 LibreOffice，`soffice --headless --convert-to pdf` 生成 PDF（需要时可扩展为 PDF/A）。
```
参考:
- Ajv JSON Schema（前端校验）: https://ajv.js.org/
- FastAPI + Pydantic（服务端校验）: https://www.compilenrun.com/docs/framework/fastapi/fastapi-pydantic/fastapi-model-validation/
- Docker Compose Volumes（持久化）: https://docs.docker.com/reference/compose-file/volumes/
- pgvector HNSW / 距离运算符: https://supabase.com/docs/guides/ai/vector-indexes/hnsw-indexes
```
＜|