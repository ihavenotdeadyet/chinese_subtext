# chinese_subtext 后端调试台（FastAPI）

针对 main 里的 V3 语料（corpus_v3.json，147 条）做的一个**后端调试/测试界面**：
语料浏览/筛选、统计、一键校验、LLM 检索（top-k + 相关性分）、LLM 潜台词解码。

## 运行步骤

1. 装依赖（一次性）
   cd server
   pip install -r requirements.txt

2. 填密钥（只有你有真 key 才能真解码/打分）
   copy .env.example .env     # 然后编辑 .env，填入 BUPT_API_KEY / BUPT_BASE_URL / BUPT_CHAT_MODEL
   （.env 已加进 .gitignore，不会被提交）

3. 启动
   python -m uvicorn app.main:app --reload --port 8000

4. 打开调试页
   http://127.0.0.1:8000        （网页调试界面）
   http://127.0.0.1:8000/docs   （FastAPI 自带交互式接口文档）

## 接口一览

| 方法 | 路径 | 说明 |
|---|---|---|
| GET  | /api/meta        | 语料信息 + 是否已配置模型密钥 |
| GET  | /api/corpus      | 语料分页/筛选（q/scene/device/target_speaker/source） |
| GET  | /api/corpus/{id} | 单条详情（13 字段） |
| GET  | /api/stats       | device / scene / relation 分布、self vs other 计数 |
| POST | /api/retrieve    | 输入一句话，LLM 对每条打相关性分，返回 top-k |
| POST | /api/decode      | 输入一句话，LLM 解码出 literal/intent/emotion/alternative/device |
| GET  | /api/verify      | 跑 verify_v3 全部校验，返回通过/失败明细 |

## 安全
- 真实密钥只在本地 .env，绝不硬编码、绝不提交。
- 若未配置密钥：/api/retrieve 与 /api/decode 返回 503 并提示去填 .env；其余功能照常可用。

## 目录结构
server/
  app/           后端代码（config/llm/retrieval/decode/verify/main）
  static/        网页调试界面 index.html
  data/          corpus_v3.json + V2 基线（校验用）
  .env.example   密钥模板
  requirements.txt
