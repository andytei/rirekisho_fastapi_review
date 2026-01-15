import os
import subprocess


def excel_to_pdf(xlsx_path: str, out_dir: str, soffice_bin: str = '/usr/bin/soffice'):
    os.makedirs(out_dir, exist_ok=True)
    cmd = [soffice_bin, '--headless', '--convert-to', 'pdf', '--outdir', out_dir, xlsx_path]
    try:
        subprocess.run(cmd, check=True)
        return True
    except Exception:
        return False