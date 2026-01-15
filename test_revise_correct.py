#!/usr/bin/env python3
import requests
import json
import sys

test_data = {
    '氏名': 'テスト太郎',
    'フリガナ': 'テストタロウ',
    '生年月日': '1990-01-01',
    '住所': '東京都渋谷区',
    '電話番号': '09012345678',
    'メール': 'test@example.com'
}

response = requests.post(
    'http://localhost:8000/revise',
    data={
        'raw_json': json.dumps(test_data, ensure_ascii=False),
        'editor': 'テスト'
    }
)
print(f'Status: {response.status_code}')
result = response.json()
if response.status_code == 200:
    print(f'✅ Success!')
    print(f'Candidate ID: {result.get("candidate_id")}')
    print(f'Revision ID: {result.get("revision_id")}')
else:
    print(f'❌ Error: {result}')
