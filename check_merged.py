from openpyxl import load_workbook
import os

def check_merged(path):
    print(f"\n--- {os.path.basename(path)} ---")
    wb = load_workbook(path)
    ws = wb.active
    for merge in ws.merged_cells.ranges:
        print(f"  Merged: {merge}")

check_merged('data/templates/業務経歴書_O.M_202601_template.xlsx')
check_merged('data/templates/業務経歴書_X.ZW_202601_template.xlsx')
