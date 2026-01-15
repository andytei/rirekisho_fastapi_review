#!/usr/bin/env python
import sys
sys.path.insert(0, '/app')
from app.llm_client import LLMClient
import requests
import json
print("=== Testing Ollama LLM ===")
# Test 1: Direct Ollama API
print("\n1. Testing Ollama API directly...")
url = "http://ollama:11434/api/generate"
data = {
"model": "qwen2.5-coder-3b:latest",
"prompt": "Return only this JSON without any explanation: {\"name\": \"test\", \"age\": 25}",
"stream": False,
"format": "json"
}
try:
r = requests.post(url, json=data, timeout=60)
print(f" Status: {r.status_code}")
if r.status_code == 200:
resp_json = r.json()
print(f" Response keys: {list(resp_json.keys())}")
response_text = resp_json.get("response", "")
print(f" Response text: {response_text[:200]}")
try:
parsed = json.loads(response_text)
print(f" Parsed JSON: {parsed}")
except:
print(f" Failed to parse as JSON")
else:
print(f" Error: {r.text[:300]}")
except Exception as e:
print(f" Exception: {e}")
# Test 2: LLMClient
print("\n2. Testing LLMClient...")
client = LLMClient()
result = client.generate_json("Return only this JSON: {\"name\": \"test\", \"age\": 25}")
print(f" Result: {result}")
print(f" Result type: {type(result)}")
print(f" Result keys: {list(result.keys()) if result else 'None'}")