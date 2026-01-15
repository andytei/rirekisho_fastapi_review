from openpyxl import load_workbook
import os

def find_label_coord(ws, label_text):
    for r in range(1, 40):
        for c in range(1, 15):
            val = ws.cell(row=r, column=c).value
            if val and label_text in str(val):
                return (r, c)
    return None

def analyze(path):
    if not os.path.exists(path):
        return
    print(f"File: {os.path.basename(path)}")
    wb = load_workbook(path, data_only=True)
    ws = wb.active
    
    labels = ["氏名", "フリガナ", "生年月日", "住所", "性別", "学歴", "日付"]
    for label in labels:
        coord = find_label_coord(ws, label)
        if coord:
            # Check cell to the right or below
            right = ws.cell(row=coord[0], column=coord[1]+1).value
            below = ws.cell(row=coord[0]+1, column=coord[1]).value
            print(f"  {label}: {coord} (Right: {right}, Below: {below})")
        else:
            print(f"  {label}: Not found")

analyze('data/templates/業務経歴書_O.M_202601_template.xlsx')
analyze('data/templates/業務経歴書_X.ZW_202601_template.xlsx')
