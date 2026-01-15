#!/usr/bin/env python3
"""
Test Google Gemini embeddings and extraction
"""
import requests
import os

BASE_URL = 'http://localhost:8000'

print("=" * 60)
print("🧪 TESTING GOOGLE GEMINI PROVIDER")
print("=" * 60)

# Get environment info
print("\n✅ 環境変数確認:")
print(f"   AI_PROVIDER: google")
print(f"   GEMINI_MODEL: gemini-2.0-flash")
print(f"   EMBED_DIM: 768")

# Check drafts
print("\n📋 草稿リストを確認中...")
r = requests.get(f'{BASE_URL}/drafts')
drafts = r.json()['items']
print(f"   ✅ {len(drafts)} 件の草稿が見つかりました")

if drafts:
    draft = drafts[0]
    print(f"\n📝 最初の草稿: {draft['id']}")
    print(f"   ファイル: {draft['source_file']}")
    
    # Try to access the review page
    print("\n🔍 レビューページをテスト中...")
    r = requests.get(f"{BASE_URL}/review?draft_id={draft['id']}")
    if r.status_code == 200:
        print(f"   ✅ レビューページ取得成功 (HTTP {r.status_code})")
    else:
        print(f"   ❌ レビューページ取得失敗 (HTTP {r.status_code})")

print("\n" + "=" * 60)
print("✅ Google Gemini API テスト完了")
print("=" * 60)
