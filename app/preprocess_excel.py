from openpyxl import load_workbook


def excel_to_layout_json(path: str) -> dict:
    wb = load_workbook(path, data_only=True)
    res = {"sheets": []}
    for ws in wb.worksheets:
        cells = []
        for row in ws.iter_rows(values_only=False):
            for cell in row:
                val = cell.value
                if val is None:
                    continue
                text = str(val).strip()
                if not text:
                    continue
                cells.append({
                    "r": cell.row,
                    "c": cell.column,
                    "coord": cell.coordinate,
                    "text": text
                })
        res["sheets"].append({"name": ws.title, "cells": cells})
    return res