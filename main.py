import os, uuid, json, shutil, logging
from datetime import datetime
from fastapi import FastAPI, UploadFile, File, Form, Request
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
from fastapi.templating import Jinja2Templates
import psycopg2
from dotenv import load_dotenv
from pydantic import BaseModel, Field, ValidationError
from app.preprocess_excel import excel_to_layout_json
from app.extractor import extract_candidate
from app.normalize import normalize_candidate
from app.semantic_fill import auto_map_fields, write_values
from app.export_pdf import excel_to_pdf
from app.rag import seed_rag_from_file

# ロギング設定
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)-8s | %(name)s | %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)

load_dotenv()
app = FastAPI()
templates = Jinja2Templates(directory="templates")


@app.on_event("startup")
async def startup_event():
    """起動時にRAGデータベースを初期化"""
    logger.info("=" * 80)
    logger.info("🚀 アプリケーション起動 - 履歴書AIシステム")
    logger.info("=" * 80)
    logger.info("📊 RAGデータベースを初期化中...")
    try:
        conn = psycopg2.connect(os.getenv("DATABASE_URL"))
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM rag_docs")
        count = cur.fetchone()[0]
        cur.close()
        conn.close()
        if count == 0:
            logger.warning("⚠️ RAGデータベースが空です。データをシード中...")
            seed_rag_from_file('app/rag_seed/ja_rirekisho_schema_synonyms.json')
            logger.info("✅ RAGデータのシード完了！")
        else:
            logger.info(f"✅ RAGデータベース準備完了（{count}件のドキュメント）")
    except Exception as e:
        logger.error(f"❌ RAG初期化エラー: {e}")
    logger.info("=" * 80)
    logger.info("🌐 サーバーがリクエストを受け付ける準備が整いました http://0.0.0.0:8000")
    logger.info("=" * 80)


REQUIRED_FIELDS = ["氏名", "フリガナ", "生年月日", "住所", "電話番号", "メール"]


class CandidateModel(BaseModel):
    氏名: str = Field(min_length=1)
    フリガナ: str = Field(min_length=1)
    生年月日: str = Field(min_length=4)
    性別: str | None = None
    郵便番号: str | None = None
    住所: str = Field(min_length=1)
    電話番号: str = Field(min_length=7)
    メール: str = Field(min_length=3)
    国籍: str | None = None
    在留資格: str | None = None
    日本語レベル: str | None = None
    最終学歴: str | None = None
    学歴: list[str] | None = None
    職歴: list[str] | None = None
    資格: list[str] | None = None
    希望勤務地: str | None = None
    希望職種: str | None = None
    希望年収: str | None = None
    自己PR: str | None = None
    備考: str | None = None


DATABASE_URL = os.getenv("DATABASE_URL")
UPLOAD_DIR = os.getenv("UPLOAD_DIR", "./data/uploads")
OUTPUT_DIR = os.getenv("OUTPUT_DIR", "./data/output")
DRAFT_DIR = os.getenv("DRAFT_DIR", "./data/drafts")
LIBRE_BIN = os.getenv("LIBREOFFICE_BIN", "/usr/bin/soffice")

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs(DRAFT_DIR, exist_ok=True)


def get_conn():
    return psycopg2.connect(DATABASE_URL)


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.get('/schema')
async def get_schema():
    return JSONResponse(json.load(open('app/schemas/candidate.schema.json', 'r', encoding='utf-8')))


@app.get('/drafts')
async def list_drafts():
    items = []
    for f in os.listdir(DRAFT_DIR):
        if f.endswith('.json'):
            path = os.path.join(DRAFT_DIR, f)
            try:
                obj = json.load(open(path, 'r', encoding='utf-8'))
                created_time = os.path.getctime(path)
                items.append({
                    "id": obj.get('id'),
                    "source_file": obj.get('source_file'),
                    "created_time": created_time
                })
            except Exception:
                pass
    items.sort(key=lambda x: x.get('created_time', 0), reverse=True)
    return {"items": items}


@app.delete('/drafts/{draft_id}')
async def delete_draft(draft_id: str):
    logger.info(f"🗑️ 草稿削除リクエスト: {draft_id}")
    path = os.path.join(DRAFT_DIR, f"{draft_id}.json")
    if not os.path.exists(path):
        logger.warning(f"⚠️ 草稿が見つかりません: {draft_id}")
        return JSONResponse({"error": "草稿が見つかりません"}, status_code=404)
    try:
        os.remove(path)
        logger.info(f"✅ 草稿削除完了: {draft_id}")
        return {"ok": True, "message": "草稿を削除しました"}
    except Exception as e:
        logger.error(f"❌ 草稿削除エラー: {e}")
        return JSONResponse({"error": f"削除に失敗しました: {str(e)}"}, status_code=500)


@app.post("/ingest")
async def ingest(file: UploadFile = File(...)):
    logger.info("=" * 60)
    logger.info(f"📤 新規ファイルアップロード: {file.filename}")
    logger.info("=" * 60)
    ts = datetime.now().strftime('%Y%m%d_%H%M%S')
    safe_name = file.filename
    save_path = os.path.join(UPLOAD_DIR, f"{ts}_{safe_name}")
    with open(save_path, 'wb') as f:
        shutil.copyfileobj(file.file, f)
    logger.info(f"💾 ファイル保存完了: {save_path}")
    
    logger.info("📊 ExcelをレイアウトJSONに変換中...")
    layout = excel_to_layout_json(save_path)
    sheet_count = len(layout.get('sheets', []))
    logger.info(f"✓ {sheet_count}シート解析完了")
    
    logger.info("🤖 AIで候補者データを抽出中...")
    cand = extract_candidate(layout) or {}
    field_count = len(cand.keys()) if cand else 0
    if field_count > 5:
        logger.info(f"✓ {field_count}フィールド抽出: {', '.join(list(cand.keys())[:5])}...")
    else:
        logger.info(f"✓ {field_count}フィールド抽出: {', '.join(cand.keys())}")
    
    draft_id = str(uuid.uuid4())
    draft_obj = {"id": draft_id, "source_file": save_path, "raw_json": cand}
    draft_path = os.path.join(DRAFT_DIR, f"{draft_id}.json")
    json.dump(draft_obj, open(draft_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    logger.info(f"📝 草稿作成完了: {draft_id}")
    logger.info("=" * 60)
    logger.info("✅ アップロード完了")
    logger.info("=" * 60)
    return JSONResponse({"draft_id": draft_id, "review_url": f"/review?draft_id={draft_id}"})


@app.get('/review', response_class=HTMLResponse)
async def review(request: Request, draft_id: str):
    path = os.path.join(DRAFT_DIR, f"{draft_id}.json")
    if not os.path.exists(path):
        return HTMLResponse("草稿不存在", status_code=404)
    obj = json.load(open(path, 'r', encoding='utf-8'))
    raw_json_str = json.dumps(obj.get('raw_json', {}), ensure_ascii=False, indent=2)
    return templates.TemplateResponse("review.html", {
        "request": request,
        "draft_id": draft_id,
        "source_file": obj.get('source_file'),
        "raw_json": raw_json_str
    })


@app.post('/commit')
async def commit(draft_id: str = Form(...), raw_json: str = Form(...), editor: str | None = Form(None)):
    logger.info("=" * 60)
    logger.info(f"💾 コミットリクエスト: draft_id={draft_id}, 編集者={editor or '匿名'}")
    logger.info("=" * 60)
    
    try:
        edited = json.loads(raw_json)
        logger.info(f"✓ JSON解析成功（{len(edited)}フィールド）")
    except Exception as e:
        logger.error(f"❌ JSON解析エラー: {e}")
        return JSONResponse({"error": f"JSON形式が不正です: {e}"}, status_code=400)
    
    try:
        _ = CandidateModel(**edited)
        logger.info("✓ Pydanticバリデーション成功")
    except ValidationError as ve:
        logger.warning(f"⚠️ バリデーション失敗: {len(ve.errors())}件のエラー")
        errors = []
        for err in ve.errors():
            field = '.'.join(str(loc) for loc in err['loc'])
            msg = err['msg']
            errors.append(f"{field}: {msg}")
            logger.warning(f"  - {field}: {msg}")
        return JSONResponse({
            "error": "フィールド検証失敗",
            "message": "以下のフィールドが要件を満たしていません：\n" + "\n".join(errors),
            "details": ve.errors()
        }, status_code=422)
    
    missing = []
    for k in REQUIRED_FIELDS:
        v = edited.get(k)
        if v is None or (isinstance(v, str) and not v.strip()):
            missing.append(k)
    if missing:
        logger.error(f"❌ 必須フィールド不足: {', '.join(missing)}")
        return JSONResponse({"error": "必須フィールドが不足しています", "fields": missing}, status_code=400)
    
    logger.info("🔄 候補者データを正規化中...")
    edited_norm = normalize_candidate(edited)
    cand_id = str(uuid.uuid4())
    
    path = os.path.join(DRAFT_DIR, f"{draft_id}.json")
    source_file = None
    if os.path.exists(path):
        obj = json.load(open(path, 'r', encoding='utf-8'))
        source_file = obj.get('source_file')
        logger.info(f"📄 元ファイル: {source_file}")
    
    logger.info("💾 データベースに保存中...")
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO candidates(id, raw_json, normalized_json, source_file) VALUES (%s,%s,%s,%s)",
        (cand_id, json.dumps(edited, ensure_ascii=False), json.dumps(edited_norm, ensure_ascii=False), source_file)
    )
    conn.commit()
    logger.info(f"✓ 候補者保存完了: {cand_id}")
    
    rev_id = str(uuid.uuid4())
    cur.execute(
        "INSERT INTO candidate_revisions(revision_id, candidate_id, raw_json, normalized_json, edited_by) VALUES (%s,%s,%s,%s,%s)",
        (rev_id, cand_id, json.dumps(edited, ensure_ascii=False), json.dumps(edited_norm, ensure_ascii=False), editor)
    )
    conn.commit()
    cur.close()
    conn.close()
    logger.info(f"✓ リビジョン保存完了: {rev_id}")
    
    try:
        os.remove(path)
        logger.info(f"🗑️ 草稿ファイル削除完了: {draft_id}")
    except Exception:
        pass
    
    logger.info("=" * 60)
    logger.info("✅ コミット完了")
    logger.info("=" * 60)
    return {"candidate_id": cand_id, "fill_url": "/fill"}


@app.post("/fill")
async def fill(candidate_id: str = Form(...), template: UploadFile | None = File(None), template_name: str | None = Form(None)):
    logger.info(f"📄 /fill リクエスト: candidate_id={candidate_id}, template_name={template_name}")
    
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT normalized_json, source_file FROM candidates WHERE id=%s", (candidate_id,))
    row = cur.fetchone()
    cur.close()
    conn.close()
    
    if not row:
        logger.error(f"❌ 候補者が見つかりません: {candidate_id}")
        return JSONResponse({"error": "候補者が見つかりません"}, status_code=404)
    
    cand_json = row[0]
    source_file = row[1]
    
    if template_name:
        cand_tpl = os.path.join("data", "templates", template_name)
        if not os.path.exists(cand_tpl):
            logger.error(f"❌ テンプレートが見つかりません: {cand_tpl}")
            return JSONResponse({"error": "テンプレートが見つかりません"}, status_code=404)
        template_path = cand_tpl
        logger.info(f"✓ 指定テンプレート使用: {template_name}")
    elif template is None and source_file:
        template_path = source_file
        logger.info(f"✓ ソースファイルをテンプレートとして使用: {source_file}")
    elif template is None and not source_file:
        # ソースファイルがない場合、最初に利用可能なテンプレートを使用
        templates_dir = os.path.join("data", "templates")
        if os.path.exists(templates_dir):
            template_files = [f for f in os.listdir(templates_dir) if f.endswith('.xlsx')]
            if template_files:
                template_path = os.path.join(templates_dir, template_files[0])
                logger.info(f"⚠️ デフォルトテンプレートを使用: {template_files[0]}")
            else:
                logger.error(f"❌ 利用可能なテンプレートがありません")
                return JSONResponse({"error": "利用可能なテンプレートがありません"}, status_code=404)
        else:
            logger.error(f"❌ テンプレートディレクトリが見つかりません")
            return JSONResponse({"error": "テンプレートディレクトリが見つかりません"}, status_code=404)
    else:
        ts = datetime.now().strftime('%Y%m%d_%H%M%S')
        tpath = os.path.join(UPLOAD_DIR, f"{ts}_TEMPLATE_{template.filename}")
        with open(tpath, 'wb') as f:
            shutil.copyfileobj(template.file, f)
        template_path = tpath
        logger.info(f"✓ アップロード済みテンプレートを使用: {template.filename}")
    
    logger.info(f"✓ テンプレートパス: {template_path}")
    
    try:
        synonyms = json.load(open('app/rag_seed/ja_rirekisho_schema_synonyms.json', 'r', encoding='utf-8'))['synonyms']
        values = {}
        for k in synonyms.keys():
            if k in cand_json:
                v = cand_json[k]
                if isinstance(v, list):
                    values[k] = json.dumps(v, ensure_ascii=False)
                else:
                    values[k] = v
        
        logger.info(f"✓ マッピングデータを準備中... ({len(values)} フィールド)")
        mapping = auto_map_fields(template_path, values, synonyms)
        
        # マッピング結果を詳細ログ
        high_conf = sum(1 for m in mapping.values() if m.get('confidence', 0) > 0.7)
        mid_conf = sum(1 for m in mapping.values() if 0.5 <= m.get('confidence', 0) <= 0.7)
        low_conf = sum(1 for m in mapping.values() if m.get('confidence', 0) < 0.5)
        logger.info(f"📊 マッピング信頼度: 高({high_conf}) 中({mid_conf}) 低({low_conf})")
        
        out_xlsx = os.path.join(OUTPUT_DIR, f"filled_{candidate_id}.xlsx")
        
        logger.info(f"✓ Excelファイルを生成中: {out_xlsx}")
        write_values(template_path, out_xlsx, mapping, values)
        
        # ファイルが存在し、正しく生成されたか確認
        if not os.path.exists(out_xlsx):
            logger.error(f"❌ 出力ファイルが生成されていません: {out_xlsx}")
            return JSONResponse({"error": "ファイル生成に失敗しました"}, status_code=500)
        
        file_size = os.path.getsize(out_xlsx)
        logger.info(f"✓ Excelファイル生成完了 ({file_size} bytes)")
        
        return FileResponse(
            out_xlsx,
            media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            filename=os.path.basename(out_xlsx)
        )
    except Exception as e:
        logger.error(f"❌ /fill処理エラー: {str(e)}", exc_info=True)
        return JSONResponse({"error": f"ファイル生成エラー: {str(e)}"}, status_code=500)


@app.post("/export")
async def export(candidate_id: str = Form(...)):
    out_xlsx = os.path.join(OUTPUT_DIR, f"filled_{candidate_id}.xlsx")
    if not os.path.exists(out_xlsx):
        return JSONResponse({"error": "入力済みExcelが見つかりません。先に/fillを実行してください。"}, status_code=404)
    ok = excel_to_pdf(out_xlsx, OUTPUT_DIR, LIBRE_BIN)
    if not ok:
        return JSONResponse({"error": "PDFエクスポート失敗（LibreOfficeが見つかりません）"}, status_code=500)
    out_pdf = os.path.join(OUTPUT_DIR, os.path.splitext(os.path.basename(out_xlsx))[0] + '.pdf')
    return FileResponse(out_pdf, media_type='application/pdf', filename=os.path.basename(out_pdf))


@app.get('/revisions')
async def list_revisions(candidate_id: str):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT revision_id, edited_by, edited_at FROM candidate_revisions WHERE candidate_id=%s ORDER BY edited_at DESC", (candidate_id,))
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return {"items": [{"revision_id": r[0], "edited_by": r[1], "edited_at": r[2].isoformat()} for r in rows]}


@app.get('/revision')
async def get_revision(revision_id: str):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT candidate_id, raw_json, normalized_json, edited_by, edited_at FROM candidate_revisions WHERE revision_id=%s", (revision_id,))
    row = cur.fetchone()
    cur.close()
    conn.close()
    if not row:
        return JSONResponse({"error": "リビジョンが見つかりません"}, status_code=404)
    return {"candidate_id": row[0], "raw_json": row[1], "normalized_json": row[2], "edited_by": row[3], "edited_at": row[4].isoformat()}


@app.post('/revise')
async def revise(candidate_id: str | None = Form(None), draft_id: str | None = Form(None), raw_json: str = Form(...), editor: str | None = Form(None), note: str | None = Form(None)):
    logger.info(f"📝 /revise受信: candidate_id={candidate_id}, draft_id={draft_id}, editor={editor}")
    logger.info(f"📝 raw_json長: {len(raw_json)} bytes")
    try:
        edited = json.loads(raw_json)
        logger.info(f"✅ JSON解析成功: {list(edited.keys())}")
    except Exception as e:
        logger.error(f"❌ JSON解析失敗: {e}")
        return JSONResponse({"error": f"JSON形式が不正です: {e}"}, status_code=400)
    
    try:
        _ = CandidateModel(**edited)
    except ValidationError as ve:
        errors = []
        for err in ve.errors():
            field = '.'.join(str(loc) for loc in err['loc'])
            msg = err['msg']
            errors.append(f"{field}: {msg}")
        return JSONResponse({
            "error": "フィールド検証失敗",
            "message": "以下のフィールドが要件を満たしていません：\n" + "\n".join(errors),
            "details": ve.errors()
        }, status_code=422)
    
    missing = []
    for k in REQUIRED_FIELDS:
        v = edited.get(k)
        if v is None or (isinstance(v, str) and not v.strip()):
            missing.append(k)
    if missing:
        return JSONResponse({"error": "必須フィールドが不足しています", "fields": missing}, status_code=400)
    
    edited_norm = normalize_candidate(edited)
    conn = get_conn()
    cur = conn.cursor()
    
    if not candidate_id:
        logger.info("🆕 初回保存：新しい候補者IDを生成中...")
        candidate_id = str(uuid.uuid4())
        source_file = None
        if draft_id:
            draft_path = os.path.join(DRAFT_DIR, f"{draft_id}.json")
            if os.path.exists(draft_path):
                draft_obj = json.load(open(draft_path, 'r', encoding='utf-8'))
                source_file = draft_obj.get('source_file')
                logger.info(f"📄 元ファイル: {source_file}")
        cur.execute(
            "INSERT INTO candidates(id, raw_json, normalized_json, source_file) VALUES (%s,%s,%s,%s)",
            (candidate_id, json.dumps(edited, ensure_ascii=False), json.dumps(edited_norm, ensure_ascii=False), source_file)
        )
        logger.info(f"✅ 新規候補者作成: {candidate_id}")
        if draft_id:
            draft_path = os.path.join(DRAFT_DIR, f"{draft_id}.json")
            try:
                if os.path.exists(draft_path):
                    os.remove(draft_path)
                    logger.info(f"🗑️ 草稿削除: {draft_id}")
            except Exception:
                pass
    else:
        cur.execute("SELECT id FROM candidates WHERE id=%s", (candidate_id,))
        row = cur.fetchone()
        if not row:
            cur.close()
            conn.close()
            return JSONResponse({"error": "候補者が見つかりません"}, status_code=404)
        cur.execute(
            "UPDATE candidates SET raw_json=%s, normalized_json=%s WHERE id=%s",
            (json.dumps(edited, ensure_ascii=False), json.dumps(edited_norm, ensure_ascii=False), candidate_id)
        )
        logger.info(f"🔄 候補者更新: {candidate_id}")
    
    rev_id = str(uuid.uuid4())
    cur.execute(
        "INSERT INTO candidate_revisions(revision_id, candidate_id, raw_json, normalized_json, edited_by) VALUES (%s,%s,%s,%s,%s)",
        (rev_id, candidate_id, json.dumps(edited, ensure_ascii=False), json.dumps(edited_norm, ensure_ascii=False), editor)
    )
    conn.commit()
    cur.close()
    conn.close()
    logger.info(f"✅ リビジョン保存: {rev_id}")
    return {"ok": True, "candidate_id": candidate_id, "revision_id": rev_id}


@app.get("/files", response_class=HTMLResponse)
async def files_page(request: Request):
    return templates.TemplateResponse("files.html", {"request": request})


@app.get("/files/list")
async def list_uploaded_files():
    logger.info("📁 アップロードファイル一覧を取得中...")
    files_info = []
    upload_dir = './data/uploads'
    
    conn = None
    try:
        conn = psycopg2.connect(DATABASE_URL)
        cur = conn.cursor()
        
        if os.path.exists(upload_dir):
            for filename in os.listdir(upload_dir):
                filepath = os.path.join(upload_dir, filename)
                if os.path.isfile(filepath):
                    stat = os.stat(filepath)
                    upload_time = datetime.fromtimestamp(stat.st_mtime).strftime('%Y-%m-%d %H:%M:%S')
                    size_kb = round(stat.st_size / 1024, 2)
                    size = f"{size_kb} KB"
                    
                    cur.execute("""
                        SELECT id, raw_json
                        FROM candidates
                        WHERE source_file LIKE %s
                        ORDER BY created_at DESC
                        LIMIT 1
                    """, (f'%{filename}%',))
                    candidate_row = cur.fetchone()
                    
                    candidate_id = None
                    candidate_name = None
                    if candidate_row:
                        candidate_id = candidate_row[0]
                        try:
                            raw_json = json.loads(candidate_row[1]) if isinstance(candidate_row[1], str) else candidate_row[1]
                            candidate_name = raw_json.get('氏名') or raw_json.get('名前')
                        except:
                            pass
                    
                    files_info.append({
                        "filename": filename,
                        "filepath": filepath,
                        "upload_time": upload_time,
                        "size": size,
                        "candidate_id": candidate_id,
                        "candidate_name": candidate_name
                    })
        cur.close()
    except Exception as e:
        logger.error(f"❌ ファイル一覧取得中のDBエラー: {e}")
        # DBが失敗してもファイル一覧だけは表示し続ける
        if not files_info and os.path.exists(upload_dir):
             for filename in os.listdir(upload_dir):
                filepath = os.path.join(upload_dir, filename)
                if os.path.isfile(filepath):
                    stat = os.stat(filepath)
                    upload_time = datetime.fromtimestamp(stat.st_mtime).strftime('%Y-%m-%d %H:%M:%S')
                    size_kb = round(stat.st_size / 1024, 2)
                    files_info.append({
                        "filename": filename,
                        "filepath": filepath,
                        "upload_time": upload_time,
                        "size": f"{size_kb} KB",
                        "candidate_id": None,
                        "candidate_name": None
                    })
    finally:
        if conn:
            conn.close()
            
    files_info.sort(key=lambda x: x['upload_time'], reverse=True)
    logger.info(f"✅ {len(files_info)}件のファイルを取得")
    return {"items": files_info}


@app.post("/files/delete")
async def delete_uploaded_file(request: Request):
    data = await request.json()
    filepath = data.get('filepath')
    if not filepath:
        return JSONResponse({"error": "ファイルパスが指定されていません"}, status_code=400)
    
    logger.info(f"🗑️ ファイル削除リクエスト: {filepath}")
    try:
        if os.path.exists(filepath):
            os.remove(filepath)
            logger.info(f"✅ ファイル削除完了: {filepath}")
            return {"ok": True, "message": "ファイルを削除しました"}
        else:
            logger.warning(f"⚠️ ファイルが存在しません: {filepath}")
            return JSONResponse({"error": "ファイルが存在しません"}, status_code=404)
    except Exception as e:
        logger.error(f"❌ ファイル削除エラー: {str(e)}")
        return JSONResponse({"error": str(e)}, status_code=500)


@app.get("/candidates", response_class=HTMLResponse)
async def candidates_page(request: Request):
    return templates.TemplateResponse("candidates.html", {"request": request})


@app.get("/candidates/list")
async def list_candidates():
    logger.info("👥 候補者一覧を取得中...")
    candidates = []
    conn = None
    try:
        conn = psycopg2.connect(DATABASE_URL)
        cur = conn.cursor()
        cur.execute("""
            SELECT id, raw_json, created_at
            FROM candidates
            ORDER BY created_at DESC
        """)
        
        for row in cur.fetchall():
            candidate_id = row[0]
            created_at = row[2].strftime('%Y-%m-%d %H:%M:%S') if row[2] else None
            try:
                raw_json = row[1] if isinstance(row[1], dict) else json.loads(row[1])
                candidates.append({
                    "id": candidate_id,
                    "氏名": raw_json.get('氏名') or raw_json.get('名前'),
                    "フリガナ": raw_json.get('フリガナ') or raw_json.get('ふりがな'),
                    "メール": raw_json.get('メール') or raw_json.get('メールアドレス') or raw_json.get('Email'),
                    "電話番号": raw_json.get('電話番号') or raw_json.get('携帯電話') or raw_json.get('連絡先'),
                    "生年月日": raw_json.get('生年月日'),
                    "created_at": created_at
                })
            except Exception as e:
                logger.warning(f"⚠️ 候補者データ解析エラー ({candidate_id}): {str(e)}")
        
        cur.close()
    except Exception as e:
        logger.error(f"❌ 候補者一覧取得エラー: {e}")
        return JSONResponse({"error": "データベース接続エラー"}, status_code=500)
    finally:
        if conn:
            conn.close()
    
    logger.info(f"✅ {len(candidates)}件の候補者を取得")
    return {"items": candidates}


@app.get("/templates/list")
async def list_templates():
    logger.info("📋 テンプレート一覧を取得中...")
    templates_dir = './data/templates'
    templates_list = []
    if os.path.exists(templates_dir):
        for filename in os.listdir(templates_dir):
            if filename.endswith('.xlsx'):
                filepath = os.path.join(templates_dir, filename)
                stat = os.stat(filepath)
                size_kb = round(stat.st_size / 1024, 2)
                templates_list.append({
                    "name": filename,
                    "filepath": filepath,
                    "size": f"{size_kb} KB"
                })
    logger.info(f"✅ {len(templates_list)}件のテンプレートを取得")
    return {"items": templates_list}


@app.get("/templates", response_class=HTMLResponse)
async def templates_page(request: Request):
    return templates.TemplateResponse("templates.html", {"request": request})


@app.post("/templates/upload")
async def upload_template(file: UploadFile = File(...)):
    logger.info(f"📤 テンプレートアップロード: {file.filename}")
    templates_dir = './data/templates'
    os.makedirs(templates_dir, exist_ok=True)
    filepath = os.path.join(templates_dir, file.filename)
    try:
        with open(filepath, 'wb') as f:
            content = await file.read()
            f.write(content)
        logger.info(f"✅ テンプレート保存完了: {file.filename}")
        return {"ok": True, "filename": file.filename}
    except Exception as e:
        logger.error(f"❌ テンプレートアップロードエラー: {str(e)}")
        return JSONResponse({"error": str(e)}, status_code=500)


@app.post("/templates/delete")
async def delete_template(request: Request):
    data = await request.json()
    filepath = data.get('filepath')
    if not filepath:
        return JSONResponse({"error": "ファイルパスが指定されていません"}, status_code=400)
    
    logger.info(f"🗑️ テンプレート削除リクエスト: {filepath}")
    try:
        if os.path.exists(filepath):
            os.remove(filepath)
            logger.info(f"✅ テンプレート削除完了: {filepath}")
            return {"ok": True, "message": "テンプレートを削除しました"}
        else:
            logger.warning(f"⚠️ ファイルが存在しません: {filepath}")
            return JSONResponse({"error": "ファイルが存在しません"}, status_code=404)
    except Exception as e:
        logger.error(f"❌ テンプレート削除エラー: {str(e)}")
        return JSONResponse({"error": str(e)}, status_code=500)


@app.get("/templates/download")
async def download_template(filepath: str):
    logger.info(f"⬇️ テンプレートダウンロード: {filepath}")
    if not os.path.exists(filepath):
        return JSONResponse({"error": "ファイルが存在しません"}, status_code=404)
    return FileResponse(filepath, media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')