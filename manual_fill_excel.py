import os
from openpyxl import load_workbook

def fill_excel_manual(template_path, output_path, mapping):
    """
    手动填充 Excel 模板，不使用 AI。
    :param template_path: 模板文件路径
    :param output_path: 输出文件路径
    :param mapping: 键值对字典，格式为 {(row, col): value}
    """
    if not os.path.exists(template_path):
        print(f"Error: 模板文件不存在 {template_path}")
        return

    print(f"正在处理模板: {template_path}")
    wb = load_workbook(template_path)
    ws = wb.active

    for (row, col), value in mapping.items():
        print(f"  填充 [{row}, {col}] = {value}")
        ws.cell(row=row, column=col).value = value

    wb.save(output_path)
    print(f"成功保存到: {output_path}")

if __name__ == "__main__":
    # 定义 O.M 模板的填充内容
    om_template = "data/templates/業務経歴書_O.M_202601_template.xlsx"
    om_output = "data/output/業務経歴書_O.M_filled.xlsx"
    om_data = {
        (5, 5): "ヤマダ タロウ",       # フリガナ
        (6, 5): "YAMADA TARO",       # 英字
        (7, 5): "山田 太郎",           # 氏名
        (11, 5): "東京大学",          # 学歴 (推测位置)
        (11, 12): "2020年3月",        # 卒業年月 (推测位置)
    }

    # 定义 X.ZW 模板的填充内容
    xzw_template = "data/templates/業務経歴書_X.ZW_202601_template.xlsx"
    xzw_output = "data/output/業務経歴書_X.ZW_filled.xlsx"
    xzw_data = {
        (5, 5): "リ ウ",              # フリガナ
        (6, 5): "LI WU",             # ピンイン
        (7, 5): "李 五",              # 氏名
        (11, 5): "北京大学",          # 学历 (推测位置)
        (11, 12): "2018年6月",        # 毕业年月 (推测位置)
    }

    # 执行填充
    os.makedirs("data/output", exist_ok=True)
    fill_excel_manual(om_template, om_output, om_data)
    fill_excel_manual(xzw_template, xzw_output, xzw_data)
