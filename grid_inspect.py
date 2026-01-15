from openpyxl import load_workbook
import os

def print_grid(ws, r_start, r_end, c_start, c_end):
    for r in range(r_start, r_end + 1):
        row_vals = []
        for c in range(c_start, c_end + 1):
            cell = ws.cell(row=r, column=c)
            val = cell.value
            coord = cell.coordinate
            row_vals.append(f"{coord}:{val}")
        print(" | ".join(row_vals))

def analyze(path):
    print(f"\n--- {os.path.basename(path)} ---")
    wb = load_workbook(path, data_only=True)
    ws = wb.active
    print_grid(ws, 4, 15, 1, 10)

analyze('data/templates/業務経歴書_O.M_202601_template.xlsx')
analyze('data/templates/業務経歴書_X.ZW_202601_template.xlsx')
