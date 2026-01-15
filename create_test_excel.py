#!/usr/bin/env python3
import openpyxl
from openpyxl.styles import Font
import os

# Create test Excel file
wb = openpyxl.Workbook()
ws = wb.active
ws.title = "Resume"

# Add test data with Japanese headers
ws['A1'] = '氏名'
ws['A2'] = 'テスト太郎'

ws['B1'] = 'フリガナ'
ws['B2'] = 'テストタロウ'

ws['C1'] = '生年月日'
ws['C2'] = '1990-01-01'

ws['D1'] = '住所'
ws['D2'] = '東京都渋谷区渋谷1-1-1'

ws['E1'] = '電話番号'
ws['E2'] = '09012345678'

ws['F1'] = 'メール'
ws['F2'] = 'test@example.com'

output_path = 'test_resume.xlsx'
wb.save(output_path)
print(f'✅ Created test file: {output_path}')
