from openpyxl import load_workbook
import os

def find_all_labels(path):
    print(f"\n--- {os.path.basename(path)} ---")
    wb = load_workbook(path, data_only=True)
    ws = wb.active
    for r in range(1, 40):
        for c in range(1, 30):
            val = ws.cell(row=r, column=c).value
            if val and isinstance(val, str):
                print(f"  [{r},{c}] {val.strip()}")

find_all_labels('data/templates/業務経歴書_O.M_202601_template.xlsx')
find_all_labels('data/templates/業務経歴書_X.ZW_202601_template.xlsx')
