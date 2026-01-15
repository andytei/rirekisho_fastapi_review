import math
import os
from openpyxl import load_workbook
from app.llm_client import embed_text

# 硬编码模板映射：文件名 -> { 字段名: (行, 列) }
HARDCODED_MAPPINGS = {
    "業務経歴書_O.M_202601_template.xlsx": {
        "作成年月.年": (3, 32),
        "作成年月.月": (3, 36),
        "氏名": (7, 5),
        "フリガナ": (5, 5),
        "英字": (6, 5),
        "性別": (6, 18),
        "国籍": (6, 23),
        "既婚/未婚": (6, 30),
        "生年月日.年": (6, 34),
        "生年月日.月": (6, 36),
        "実務年数.年": (8, 18),
        "実務年数.月": (8, 22),
        "最终学歴.学歴": (11, 5),
        "最终学歴.卒業年月.年": (11, 12),
        "最终学歴.卒業年月.月": (11, 16),
        "最终学歴.学校名": (11, 19),
        "最终学歴.専攻": (11, 30),
        "最寄駅.線": (12, 5),
        "最寄駅.駅": (13, 5),
        "保有資格(取得年)": (14, 5),
        "アピール事項等": (13, 19),
        "言語种別（英語）.総合レベル": (21, 5),
        "言語种別（英語）.仕様書作成": (21, 21),
        "言語种別（英語）.読み書き": (21, 26),
        "言語种別（英語）.専門会話": (21, 31),
        "言語种別（英語）.日常会話": (21, 36),
        "OS.Windows": (25, 5),
        "OS.UNIX/AIX": (25, 9),
        "OS.Linux": (25, 13),
        "OS.Solaris": (25, 17),
        "OS.AS400": (25, 21),
        "OS.Mainflame": (25, 25),
        "DataBase.DB2": (27, 5),
        "DataBase.ORACLE": (27, 9),
        "DataBase.SQLServer": (27, 13),
        "開発言語.Java": (29, 5),
        "開発言語.SQL": (29, 9),
        "開発言語.JavaScript": (29, 13),
        "開発言語.python": (29, 17),
        "開発言語.PHP": (29, 21),
        "開発言語.Perl": (29, 25),
        "開発言語.PL/SQL": (29, 29),
        "開発言語.Shell": (29, 33),
        "開発言語.ABAP": (29, 37),
        "開発言語.COBOL": (31, 5),
        "開発言語.JCL": (31, 9),
        "開発言語.ASM": (31, 13),
        "開発言語.VBScript": (31, 17),
        "開発言語.C": (31, 21),
        "開発言語.ASP": (31, 25),
        "開発言語.VB.NET": (31, 29),
        "その他.Server構築": (33, 5),
        "その他.ネットワーク": (33, 9),
        "その他.NOTES": (33, 13),
        "その他.Intramart": (33, 17),
        "その他.Flamework": (33, 21),
        "その他.TSO操作": (33, 25),
        "その他.EZSource": (33, 29),
        "業務知識.電気・電子回路": (35, 5),
        "業務知識.計測": (35, 9),
        "業務知識.証券": (35, 13),
        "業務知識.保険": (35, 17),
        "業務知識.人材派遣": (35, 21),
        "業務知識.流通": (35, 25),
        "業務知識.販売管理": (35, 29),
        "業務知識.生産管理": (35, 33),
        "業務知識.クレジットカード": (35, 37),
        "管理経験.メンバー人数": (39, 1),
        "管理経験.累計管理月数": (39, 6),
        "管理経験.該当PJ项番": (39, 11),
        "得意分野.開発技術": (38, 25),
        "得意分野.業務知識": (39, 25),
    },
    "業務経歴書_X.ZW_202601_template.xlsx": {
        "氏名": (7, 5),
        "フリガナ": (5, 5),
        "ピンイン": (6, 5),
        "学歴": (11, 5),
        "最終学歴": (11, 5),
        "卒業年月": (11, 12),
        "最寄駅": (12, 5),
        "保有資格": (15, 1),
        "郵便番号": (6, 39),
        "住所": (6, 44),
        "電話番号": (6, 49),
        "メールアドレス": (6, 54),
        "年齢": (6, 59),
    }
}

def cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb + 1e-9)


def auto_map_fields(template_path, field_defs, synonyms):
    import logging
    logger = logging.getLogger(__name__)
    
    filename = os.path.basename(template_path)
    # 检查是否命中硬编码模板
    if filename in HARDCODED_MAPPINGS:
        logger.info(f"🚀 检测到硬编码模板: {filename}，使用预定义坐标。")
        hc_map = HARDCODED_MAPPINGS[filename]
        mapping = {}
        for field in field_defs.keys():
            if field in hc_map:
                r, c = hc_map[field]
                mapping[field] = {
                    "label_coord": None, # 手动填充通常不需要记录标签坐标
                    "label_row": r,
                    "label_col": c,
                    "confidence": 1.0
                }
                logger.debug(f"  [Manual] {field} -> [{r},{c}]")
            else:
                # 如果个别字段未在硬编码中定义，可选择跳过或回退到 AI
                mapping[field] = {"label_row": None, "label_col": None, "confidence": 0}
        return mapping

    # AI 自动匹配逻辑 (原有逻辑)
    logger.info(f"🔍 使用 AI 语义匹配模式: {filename}")
    wb = load_workbook(template_path, data_only=True)
    ws = wb.active
    label_cells = []
    for row in ws.iter_rows(values_only=False):
        for cell in row:
            val = cell.value
            if isinstance(val, str) and val.strip():
                label_cells.append({
                    "coord": cell.coordinate,
                    "text": val.strip(),
                    "row": cell.row,
                    "col": cell.column
                })
    
    logger.info(f"🔍 模板中检测到 {len(label_cells)} 个标签单元格")
    
    label_vecs = [(lc, embed_text(lc['text'])) for lc in label_cells]
    mapping = {}
    
    for field, value in field_defs.items():
        queries = [field] + synonyms.get(field, [])
        qvecs = [embed_text(q) for q in queries]
        best = (None, -1.0)
        for lc, lvec in label_vecs:
            sim = max(cosine(qv, lvec) for qv in qvecs)
            if sim > best[1]:
                best = (lc, sim)
        
        if best[0]:
            logger.debug(f"✓ {field}: [{best[0]['row']},{best[0]['col']}] (置信度: {best[1]:.3f})")
        else:
            logger.warning(f"⚠️ {field}: 匹配失败")
        
        mapping[field] = {
            "label_coord": best[0]['coord'] if best[0] else None,
            "label_row": best[0]['row'] if best[0] else None,
            "label_col": best[0]['col'] if best[0] else None,
            "confidence": best[1]
        }
    return mapping


def write_values(template_path, output_path, mapping, values):
    import logging
    logger = logging.getLogger(__name__)
    
    wb = load_workbook(template_path)
    ws = wb.active
    
    logger.info(f"🔄 正在根据映射写入 {len(mapping)} 个字段...")
    
    written_count = 0
    for field, m in mapping.items():
        if not m.get('label_row'):
            continue
        
        row = m['label_row']
        col = m['label_col']
        value = values.get(field)
        
        if value is None:
            continue

        try:
            cell = ws.cell(row=row, column=col)
            # 处理合并单元格的情况（如果是被合并的副格，会跳过，写入主格即可）
            if hasattr(cell, '__class__') and cell.__class__.__name__ == 'MergedCell':
                # 在某些 openpyxl 版本中，对合并单元格的副格赋值会报错
                logger.debug(f"⊘ {field}: 合并单元格跳过直接赋值")
                # 依然尝试通过 ws.cell 赋给该地址，或记录 warning
                continue
            
            cell.value = value
            written_count += 1
            logger.debug(f"✓ {field}: [{row},{col}] = {value}")
        except Exception as e:
            logger.warning(f"❌ {field}: 写入失败 - {e}")
    
    wb.save(output_path)
    logger.info(f"✓ 成功写入 {written_count}/{len(mapping)} 个字段")
