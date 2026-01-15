import json
import sys
import logging
from typing import List
from app.llm_client import LLMClient, embed_text
from app.rag import hnsw_topk

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)-8s | %(name)s | %(message)s',
    stream=sys.stderr,
    force=True,
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)


def build_prompt(layout_json: dict, rag_texts: List[str]) -> str:
    try:
        with open('app/schemas/candidate.schema.json', 'r', encoding='utf-8') as f:
            schema = json.load(f)
        required_fields = ["氏名", "フリガナ", "生年月日", "性別", "郵便番号", "住所", "電話番号", "メール",
                          "国籍", "在留資格", "日本語レベル", "最終学歴"]
    except:
        required_fields = ["氏名", "フリガナ", "生年月日", "性別", "郵便番号", "住所", "電話番号", "メール"]
    
    rag_block = "\n".join(rag_texts[:500]) if rag_texts else ""
    
    simplified_cells = []
    for sheet in layout_json.get('sheets', []):
        for cell in sheet.get('cells', [])[:200]:
            text = cell.get('text', '')
            if text and len(str(text).strip()) > 0:
                simplified_cells.append(str(text).strip())
    cell_text = '\n'.join(simplified_cells[:100])
    
    example_json = {field: "値またはnull" for field in required_fields}
    example_str = json.dumps(example_json, ensure_ascii=False, indent=2)
    
    return f"""あなたは日本語履歴書の情報抽出AIです。以下のExcelセルデータから候補者情報を抽出し、JSONを返してください。

【重要】
- 有効なJSONのみを出力
- 以下の全フィールドを含める
- 値が見つからない場合は null
- JSON以外の説明は不要

【出力例】
{example_str}

【参考情報】
{rag_block[:300]}

【Excelデータ】
{cell_text}

上記から候補者情報JSONを返してください："""


def rag_query_from_layout(layout_json: dict) -> str:
    parts = []
    for sheet in layout_json.get('sheets', []):
        for cell in sheet.get('cells', []):
            t = cell.get('text')
            if isinstance(t, str):
                parts.append(t)
    return " \n".join(parts)[:4000]


def extract_candidate(layout_json: dict) -> dict:
    logger.info("🔍 候補者抽出を開始...")
    qtext = rag_query_from_layout(layout_json)
    logger.info(f"📝 クエリテキスト: {len(qtext)}文字 | プレビュー: {qtext[:80]}...")
    
    logger.info("🧠 埋め込みベクトルを生成中...")
    qvec = embed_text(qtext)
    logger.info(f"✓ 埋め込み: {len(qvec) if qvec else 0}次元")
    
    # 埋め込みが失敗してもRAGをスキップして処理を続行
    rag_texts = []
    if qvec and any(v != 0.0 for v in qvec):
        logger.info("🔎 RAGデータベースを検索中...")
        try:
            docs = hnsw_topk('rag_docs', qvec, k=5)
            logger.info(f"✓ {len(docs)}件の関連ドキュメントを発見")
            rag_texts = [d['content'] for d in docs]
        except Exception as e:
            logger.warning(f"⚠️ RAG検索失敗: {e}。RAGスキップします")
    else:
        logger.warning("⚠️ 有効な埋め込みベクトルが得られません。RAGをスキップします")
    
    logger.info("🤖 LLM用のプロンプトを構築中...")
    client = LLMClient()
    prompt = build_prompt(layout_json, rag_texts)
    logger.info(f"✓ プロンプト準備完了: {len(prompt)}文字")
    
    logger.info("⚙️ JSON生成のためLLMを呼び出し中...")
    result = client.generate_json(prompt)
    
    if result:
        field_count = len(result.keys())
        logger.info(f"✅ LLM抽出完了: {field_count}フィールド抽出")
        logger.info(f"  フィールド: {', '.join(list(result.keys())[:8])}{'...' if field_count > 8 else ''}")
    else:
        logger.warning("⚠️ LLMが空の結果を返しました")
    
    return result