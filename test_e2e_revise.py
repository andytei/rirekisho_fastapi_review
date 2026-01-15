#!/usr/bin/env python3
"""
Complete end-to-end test of the revision save feature
Simulates the user workflow: review page -> form filled -> click "修訂保存"
"""
import requests
import json
import time

BASE_URL = 'http://localhost:8000'

print('=' * 60)
print('🧪 TESTING REVISION SAVE FEATURE')
print('=' * 60)

# Step 1: Verify draft exists
print('\n1️⃣  Fetching draft list...')
r = requests.get(f'{BASE_URL}/drafts')
drafts = r.json()['items']
print(f'   ✅ Found {len(drafts)} draft(s)')

if not drafts:
    print('   ❌ No drafts found!')
    exit(1)

draft_id = drafts[0]['id']
print(f'   📝 Using draft: {draft_id}')

# Step 2: Get review page (to see what data is displayed)
print(f'\n2️⃣  Fetching review page for draft {draft_id}...')
r = requests.get(f'{BASE_URL}/review?draft_id={draft_id}')
if r.status_code != 200:
    print(f'   ❌ Failed to get review page: {r.status_code}')
    exit(1)
print('   ✅ Review page retrieved')

# Extract the raw_json from the HTML (it should be in the template variables)
# For now, let's assume we have the draft data and test the /revise endpoint directly
print(f'\n3️⃣  Testing /revise endpoint directly...')

# Get the draft file content to know what data to send
import os
draft_path = f'/app/data/drafts/{draft_id}.json'
try:
    with open(draft_path, 'r', encoding='utf-8') as f:
        draft_data = json.load(f)
except Exception as e:
    print(f'   ❌ Could not read draft file: {e}')
    exit(1)
raw_json = draft_data.get('raw_json', {})

print(f'   📋 Draft has {len(raw_json)} fields')
print(f'   📋 Fields: {", ".join(raw_json.keys())}')

# Step 4: Send /revise request (simulating form submission)
print(f'\n4️⃣  Sending /revise request (simulating saveRevision button click)...')

payload = {
    'raw_json': json.dumps(raw_json, ensure_ascii=False),
    'editor': 'テスト太郎'
}

r = requests.post(f'{BASE_URL}/revise', data=payload)
print(f'   Status: {r.status_code}')

if r.status_code != 200:
    result = r.json()
    print(f'   ❌ FAILED')
    print(f'   Error: {result.get("error")}')
    if 'message' in result:
        print(f'   Message: {result["message"]}')
    if 'fields' in result:
        print(f'   Missing fields: {", ".join(result["fields"])}')
    exit(1)

result = r.json()
candidate_id = result['candidate_id']
revision_id = result['revision_id']

print(f'   ✅ SUCCESS!')
print(f'   🆔 Candidate ID: {candidate_id}')
print(f'   📝 Revision ID: {revision_id}')

# Step 5: Verify revision was saved
print(f'\n5️⃣  Verifying revision history...')
r = requests.get(f'{BASE_URL}/revisions?candidate_id={candidate_id}')
if r.status_code != 200:
    print(f'   ❌ Failed to get revisions: {r.status_code}')
    exit(1)

revisions = r.json()['items']
print(f'   ✅ Found {len(revisions)} revision(s)')
for rev in revisions:
    print(f'      • {rev["edited_at"]} by {rev["edited_by"]}: {rev["revision_id"]}')

print('\n' + '=' * 60)
print('✅ ALL TESTS PASSED!')
print('=' * 60)
