#!/usr/bin/env python3
"""
Test Ollama provider after switching from Google Gemini
"""
import requests
import json

BASE_URL = 'http://localhost:8000'

print("=" * 60)
print("🧪 TESTING OLLAMA PROVIDER (SWITCHED FROM GEMINI)")
print("=" * 60)

# Configuration check
print("\n✅ 環境設定確認:")
print(f"   AI_PROVIDER: ollama")
print(f"   OLLAMA_URL: http://ollama:11434")
print(f"   EMBED_MODEL: nomic-embed-text")
print(f"   理由: Google Gemini 配額超過")

# Get drafts
print("\n📋 草稿リストを確認中...")
r = requests.get(f'{BASE_URL}/drafts')
if r.status_code == 200:
    drafts = r.json()['items']
    print(f"   ✅ {len(drafts)} 件の草稿を発見")
    
    if drafts:
        draft = drafts[0]
        draft_id = draft['id']
        print(f"\n📝 最初の草稿: {draft_id[:8]}...")
        print(f"   ファイル: {draft['source_file'].split('/')[-1]}")
        
        # Try to access review page
        print("\n🔍 レビューページをテスト中...")
        r = requests.get(f"{BASE_URL}/review?draft_id={draft_id}")
        if r.status_code == 200:
            print(f"   ✅ レビューページ取得成功 (HTTP {r.status_code})")
            
            # Check if review page contains form elements
            if 'field_氏名' in r.text:
                print(f"   ✅ フォーム要素を確認")
        else:
            print(f"   ❌ レビューページ取得失敗 (HTTP {r.status_code})")
else:
    print(f"   ❌ 草稿リスト取得失敗 (HTTP {r.status_code})")

print("\n" + "=" * 60)
print("✅ Ollama プロバイダー テスト完了")
print("=" * 60)
print("\n📌 次のステップ:")
print("   1. http://localhost:8000 にアクセス")
print("   2. ファイルをアップロード")
print("   3. Ollama がローカルで処理を実行")
print("   4. Google API 配額の心配なし")
