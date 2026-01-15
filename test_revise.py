#!/usr/bin/env python3
import requests
import json
import time
import sys

time.sleep(3)  # Wait for app to start

test_data = {
    'name': 'テスト太郎',
    'current_position': 'エンジニア',
    'email': 'test@example.com',
    'phone': '09012345678',
    'place': '東京',
    'desired_position': 'シニアエンジニア'
}

print(f"Testing /revise endpoint...")
print(f"Payload: {test_data}")

response = requests.post(
    'http://localhost:8000/revise',
    data={
        'raw_json': json.dumps(test_data, ensure_ascii=False),
        'editor': 'テスト'
    }
)

print(f'Status: {response.status_code}')
try:
    print(f'Response: {response.json()}')
except:
    print(f'Response: {response.text}')
