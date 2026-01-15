import os
import json
import requests
from dotenv import load_dotenv

# Load .env
# load_dotenv()

from app.llm_client import LLMClient

def test_generate_json():
    client = LLMClient()
    prompt = "あなたは日本語履歴書の情報抽出AIです。以下のExcelセルデータから候補者情報を抽出し、JSONを返してください。{\"氏名\": \"値またはnull\"}\n\n【Excelデータ】\n山田太郎"
    
    print(f"Testing with provider: {client.provider}, model: {client.gemini_model}")
    result = client.generate_json(prompt)
    print(f"Result: {result}")

if __name__ == "__main__":
    test_generate_json()
