import os
import json
import requests
import sys
import logging
from typing import Dict

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)-8s | %(name)s | %(message)s',
    stream=sys.stderr,
    force=True,
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)


class LLMClient:
    def __init__(self):
        self.provider = os.getenv("AI_PROVIDER", "google").lower()
        self.ollama_url = os.getenv("OLLAMA_URL", "http://localhost:11434")
        self.ollama_model = os.getenv("OLLAMA_MODEL", "qwen2.5-coder:3b")
        self.gemini_key = os.getenv("GEMINI_API_KEY")
        self.gemini_model = os.getenv("GEMINI_MODEL", "gemini-3-flash-preview")
        self.gemini_base = os.getenv("GEMINI_API_BASE", "https://generativelanguage.googleapis.com")

    def generate_json(self, prompt: str) -> Dict:
        logger.info(f"🤖 JSON生成中 | プロバイダー: {self.provider} | モデル: {self.ollama_model if self.provider=='ollama' else self.gemini_model}")
        try:
            if self.provider == 'ollama':
                payload = {
                    "model": self.ollama_model,
                    "prompt": prompt,
                    "temperature": 0.1,
                    "format": "json",
                    "stream": False
                }
                logger.info(f"🔗 Ollamaにリクエスト送信中: {self.ollama_url}")
                r = requests.post(f"{self.ollama_url}/api/generate", json=payload, timeout=300)
                if r.status_code != 200:
                    logger.error(f"❌ Ollamaエラー ({r.status_code}): {r.text[:200]}")
                    return {}
                j = r.json()
                response_text = j.get("response", "{}")
                logger.info(f"✓ Ollama応答: {len(response_text)}文字")
                return json.loads(response_text)
            elif self.provider == 'google':
                url = f"{self.gemini_base}/v1beta/models/{self.gemini_model}:generateContent?key={self.gemini_key}"
                body = {
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {"temperature": 0.1, "responseMimeType": "application/json"}
                }
                r = requests.post(url, json=body, timeout=180)
                if r.status_code != 200:
                    logger.error(f"❌ Google APIエラー ({r.status_code}): {r.text[:500]}")
                    return {}
                j = r.json()
                
                # 安全フィルタなどでブロックされた場合
                if not j.get('candidates'):
                    logger.warning(f"⚠️ Google APIが候補(candidates)を返しませんでした。原因: {j.get('promptFeedback')}")
                    return {}
                
                text = j.get('candidates', [{}])[0].get('content', {}).get('parts', [{}])[0].get('text', '')
                if not text:
                    logger.warning(f"⚠️ Google APIが空のテキストを返しました。FinishReason: {j.get('candidates', [{}])[0].get('finishReason')}")
                    return {}
                
                logger.info(f"✓ Google応答: {len(text)}文字")
                try:
                    return json.loads(text)
                except json.JSONDecodeError as e:
                    logger.error(f"❌ JSONデコード失敗: {e} | Text: {text[:200]}...")
                    return {}
            else:
                return {}
        except Exception as e:
            logger.error(f"❌ LLM Client 実行エラー: {type(e).__name__}: {e}")
            return {}


def embed_text(text: str) -> list:
    provider = os.getenv("AI_PROVIDER", "google").lower()
    logger.info(f"🧮 テキスト埋め込み中 | プロバイダー: {provider} | テキスト長: {len(text)}文字")
    
    # テキスト長を制限 (nomic-embed-textは8192トークン制限、安全のため2000に設定)
    MAX_CHARS = 2000
    if len(text) > MAX_CHARS:
        original_len = len(text)
        text = text[:MAX_CHARS]
        logger.warning(f"⚠️ テキストが長すぎます: {original_len} -> {MAX_CHARS}文字に短縮")
    
    try:
        if provider == "google":
            api_key = os.getenv("GEMINI_API_KEY")
            if not api_key or api_key == "YOUR_GOOGLE_API_KEY":
                logger.warning("⚠️ 有効なGEMINI_API_KEYが見つかりません。RAGスキップします")
                return [0.0] * 768
            url = f"https://generativelanguage.googleapis.com/v1beta/models/text-embedding-004:embedContent?key={api_key}"
            body = {"content": {"parts": [{"text": text}]}}
            r = requests.post(url, json=body, timeout=60)
            if r.status_code == 200:
                embedding = r.json().get("embedding", {}).get("values", [])
                logger.info(f"✓ Google埋め込み: {len(embedding)}次元")
                return embedding
            else:
                logger.error(f"❌ Google埋め込み失敗 ({r.status_code}): {r.text[:200]}")
                return [0.0] * 768
        else:
            url = os.getenv("OLLAMA_URL", "http://ollama:11434")
            model = os.getenv("EMBED_MODEL", "nomic-embed-text")
            logger.info(f"🔗 Ollama: {url} | モデル: {model}")
            try:
                r = requests.post(f"{url}/api/embeddings", json={"model": model, "prompt": text}, timeout=30)
                logger.debug(f"Ollama response status: {r.status_code}")
                if r.status_code == 200:
                    resp_json = r.json()
                    embedding = resp_json.get("embedding", [])
                    if embedding and len(embedding) > 0:
                        logger.info(f"✓ Ollama埋め込み: {len(embedding)}次元")
                        return embedding
                    else:
                        logger.error(f"❌ Ollama埋め込みが空です: {resp_json}")
                        return [0.0] * 768
                else:
                    error_msg = r.text[:300]
                    logger.error(f"❌ Ollama埋め込み失敗 ({r.status_code}): {error_msg}")
                    return [0.0] * 768
            except requests.Timeout:
                logger.error(f"❌ Ollama接続タイムアウト: {url}")
                return [0.0] * 768
            except requests.ConnectionError as ce:
                logger.error(f"❌ Ollama接続エラー: {ce}")
                return [0.0] * 768
    except Exception as e:
        logger.error(f"❌ Embedding error: {type(e).__name__}: {e}")
        return [0.0] * 768