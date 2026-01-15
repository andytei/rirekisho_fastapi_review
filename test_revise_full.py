#!/usr/bin/env python3
"""Test revise endpoint with comprehensive data"""
import requests
import json
import sys

# Complete data matching CandidateModel requirements
test_data = {
    "氏名": "Nilar Htun",
    "フリガナ": "ニラートゥン",
    "生年月日": "1997-12-27",
    "性別": "女性",
    "郵便番号": "〒10270",
    "住所": "268 196 Samrong Nuea, Mueang Samut Prakan District, Thailand.",
    "電話番号": "0650561094",
    "メール": "nilarhtunbb@gmail.com",
    "国籍": "ミャンマー",
    "在留資格": "無",
    "日本語レベル": "N2",
    "最終学歴": "ヤンゴンコンピューター大学 バーC.Sc(ソフトウェア) 経済学部",
    "学歴": ["大学1"],
    "職歴": ["2020年-現在: Company A"],
    "資格": ["JLPT N2"],
    "希望勤務地": "東京",
    "希望職種": "エンジニア",
    "希望年収": "400万",
    "自己PR": "テスト自己PR",
    "備考": "テスト備考"
}

try:
    r = requests.post(
        'http://localhost:8000/revise',
        data={
            'raw_json': json.dumps(test_data, ensure_ascii=False),
            'editor': 'テスト太郎'
        },
        timeout=10
    )
    
    print(f'✅ Status: {r.status_code}')
    result = r.json()
    
    if r.status_code == 200:
        print(f'✅ SUCCESS!')
        print(f'   Candidate ID: {result.get("candidate_id")}')
        print(f'   Revision ID: {result.get("revision_id")}')
    else:
        print(f'❌ ERROR')
        if 'error' in result:
            print(f'   Error: {result["error"]}')
        if 'message' in result:
            print(f'   Message: {result["message"]}')
        if 'fields' in result:
            print(f'   Missing fields: {", ".join(result["fields"])}')
            
except Exception as e:
    print(f'❌ Exception: {e}')
    sys.exit(1)
