from openpyxl import load_workbook
import os

def inspect(path):
    if not os.path.exists(path):
        print(f"File not found: {path}")
        return
    print(f"--- Inspecting {path} ---")
    wb = load_workbook(path, data_only=True)
    ws = wb.active
    # Print non-empty cells in a reasonable range
    for r in range(1, 31):
        for c in range(1, 15):
            val = ws.cell(row=r, column=c).value
            if val:
                print(f"[{r},{c}] {val}")

if __name__ == '__main__':
    inspect('data/templates/業務経歴書_O.M_202601_template.xlsx')
    print('\n' + '='*30 + '\n')
    inspect('data/templates/業務経歴書_X.ZW_202601_template.xlsx')
