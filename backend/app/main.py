import os, json, hashlib, secrets, time
from collections import defaultdict
from datetime import date
from fastapi import FastAPI, Depends, HTTPException, Request, UploadFile, File, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session as DBSession
from .models import Scheme, AuditLog, Source, Session, init_db
from .seed import seed
from .core import detect_language, extract_profile, relevant_categories, evaluate, QUESTIONS, AIProvider, explain_document_text

app = FastAPI(title="AI Sarkari Sahayak API", version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:3000").split(","),
                   allow_methods=["*"], allow_headers=["*"])
ai = AIProvider()
_hits = defaultdict(list)

@app.middleware("http")
async def rate_limit(request: Request, call_next):
    ip = request.client.host if request.client else "unknown"
    now = time.time(); limit = int(os.getenv("RATE_LIMIT_PER_MINUTE", "120"))
    _hits[ip] = [t for t in _hits[ip] if now - t < 60]
    if len(_hits[ip]) >= limit: raise HTTPException(429, "Too many requests")
    _hits[ip].append(now)
    return await call_next(request)

def db():
    s = Session()
    try: yield s
    finally: s.close()

@app.on_event("startup")
def startup():
    init_db(); seed()

DISCLAIMER = {
 "hi": "यह एक स्वतंत्र सहायता सेवा है, सरकारी वेबसाइट नहीं। पात्रता की अंतिम पुष्टि संबंधित विभाग ही करता है।",
 "en": "This is an independent assistance service, not an official government platform. Final eligibility is decided by the concerned department.",
 "hinglish": "Yeh ek independent sahayata service hai, sarkari website nahi. Final eligibility sambandhit vibhag hi tay karta hai."}

@app.get("/api/health")
def health():
    return {"status": "ok", "ai_configured": ai.configured, "disclaimer": DISCLAIMER["en"]}

@app.get("/api/schemes")
def list_schemes(q: str = "", category: str = "", state: str = "", level: str = "", s: DBSession = Depends(db)):
    rows = s.query(Scheme).filter_by(is_active=True).all()
    out = []
    for r in rows:
        d = r.to_dict()
        if category and d["category"] != category: continue
        if level and d["level"] != level: continue
        if state and "ALL" not in d["states"] and state not in d["states"]: continue
        if q and q.lower() not in (d["name"] + d["hindi_name"] + d["description"] + d["category"]).lower(): continue
        out.append(d)
    return {"schemes": out, "count": len(out)}

@app.get("/api/schemes/{slug}")
def get_scheme(slug: str, s: DBSession = Depends(db)):
    r = s.query(Scheme).filter_by(slug=slug).first()
    if not r: raise HTTPException(404, "Scheme not found")
    return r.to_dict()

class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    profile: dict = {}
    language: str | None = None

@app.post("/api/chat")
def chat(body: ChatIn, s: DBSession = Depends(db)):
    lang = body.language or detect_language(body.message)
    if lang not in ("hi", "en", "hinglish"): lang = "en"
    profile = extract_profile(body.message, body.profile)
    cats = relevant_categories(body.message)
    rows = [r.to_dict() for r in s.query(Scheme).filter_by(is_active=True).all()]
    if cats:
        matched = [d for d in rows if d["category"] in cats]
    else:
        words = [w for w in body.message.lower().split() if len(w) > 3]
        matched = [d for d in rows if any(w in (d["name"] + d["hindi_name"] + d["description"]).lower() for w in words)] or rows
    results, missing = [], set()
    for d in matched:
        ev = evaluate(d, profile)
        missing.update(ev["missing"])
        results.append({**d, "eligibility_result": ev})
    order = {"potentially_eligible": 0, "more_info_required": 1, "not_eligible": 2}
    results.sort(key=lambda x: order[x["eligibility_result"]["label"]])
    followups = [QUESTIONS[m][lang] for m in sorted(missing) if m in QUESTIONS]
    # Grounded explanation: AI only over retrieved records, else deterministic template
    explanation, ai_used = None, False
    if ai.configured:
        grounded = json.dumps([{k: r[k] for k in ("name", "hindi_name", "benefits", "procedure", "application_url", "source_url")} | {"eligibility_result": r["eligibility_result"]} for r in results], ensure_ascii=False)
        explanation = ai.complete(
            "You are AI Sarkari Sahayak. Answer ONLY from the scheme records provided. Never invent eligibility, amounts or URLs. Never guarantee approval. Reply in the user's language: " + lang,
            f"User: {body.message}\nProfile: {profile}\nScheme records: {grounded}")
        ai_used = explanation is not None
    if not explanation:
        intro = {"hi": "आपके सवाल के आधार पर ये योजनाएँ मिलीं।", "en": "Based on your question, these schemes matched.",
                 "hinglish": "Aapke sawal ke aadhar par yeh yojanayein mili."}[lang]
        explanation = intro + ("" if ai.configured else " " + {
            "hi": "(संवादात्मक AI अभी उपलब्ध नहीं है; नीचे सत्यापित रिकॉर्ड से जानकारी दी गई है।)",
            "en": "(Conversational AI is not configured; showing verified-record search results.)",
            "hinglish": "(Conversational AI abhi uplabdh nahi hai; neeche verified records se jankari di gayi hai.)"}[lang])
    return {"language": lang, "profile": profile, "explanation": explanation, "ai_used": ai_used,
            "ai_available": ai.configured, "follow_up_questions": followups,
            "results": results, "disclaimer": DISCLAIMER[lang]}

class DocIn(BaseModel):
    text: str = Field(min_length=1, max_length=50000)
    language: str = "hi"

@app.post("/api/documents/explain")
def explain_doc(body: DocIn):
    return explain_document_text(body.text, body.language)

@app.post("/api/documents/explain-pdf")
async def explain_pdf(file: UploadFile = File(...)):
    data = await file.read()
    if len(data) > 10 * 1024 * 1024: raise HTTPException(413, "File too large (max 10 MB)")
    try:
        import fitz  # PyMuPDF
        doc = fitz.open(stream=data, filetype="pdf")
        text = "\n".join(page.get_text() for page in doc)
    except Exception as e:
        raise HTTPException(400, f"Could not read PDF: {e}")
    if not text.strip():
        return {"kind": "scanned_pdf", "summary_excerpt": "", "dates_mentioned": [], "amounts_mentioned": [],
                "suggested_actions": ["This looks like a scanned PDF. OCR (Tesseract) is optional and not enabled in this deployment; please paste the text instead."],
                "disclaimer": "Plain-language aid only."}
    return explain_document_text(text)

# ---- Admin ----
_tokens = set()
class LoginIn(BaseModel):
    username: str; password: str

@app.post("/api/admin/login")
def admin_login(body: LoginIn):
    user = os.getenv("ADMIN_USERNAME", "admin")
    pw_hash = os.getenv("ADMIN_PASSWORD_HASH", "")  # sha256 hex
    ok = secrets.compare_digest(body.username, user) and pw_hash and secrets.compare_digest(
        hashlib.sha256(body.password.encode()).hexdigest(), pw_hash)
    if not ok: raise HTTPException(401, "Invalid credentials (set ADMIN_USERNAME / ADMIN_PASSWORD_HASH)")
    token = secrets.token_urlsafe(32); _tokens.add(token)
    return {"token": token}

def require_admin(authorization: str = Header(default="")):
    if authorization.removeprefix("Bearer ").strip() not in _tokens:
        raise HTTPException(401, "Admin authentication required")

class SchemeIn(BaseModel):
    slug: str; name: str; hindi_name: str = ""; description: str = ""; department: str = ""
    level: str = "central"; states: list = ["ALL"]; category: str = "general"
    eligibility: dict = {}; documents: list = []; benefits: str = ""; procedure: str = ""
    application_url: str = ""; source_url: str = ""

def _apply(r: Scheme, body: SchemeIn):
    r.slug, r.name, r.hindi_name, r.description, r.department = body.slug, body.name, body.hindi_name, body.description, body.department
    r.level, r.category, r.benefits, r.procedure = body.level, body.category, body.benefits, body.procedure
    r.states_json = json.dumps(body.states); r.eligibility_json = json.dumps(body.eligibility, ensure_ascii=False)
    r.documents_json = json.dumps(body.documents, ensure_ascii=False)
    r.application_url, r.source_url = body.application_url, body.source_url

@app.post("/api/admin/schemes", dependencies=[Depends(require_admin)])
def admin_create(body: SchemeIn, s: DBSession = Depends(db)):
    if s.query(Scheme).filter_by(slug=body.slug).first(): raise HTTPException(409, "Slug exists")
    r = Scheme(); _apply(r, body); s.add(r); s.flush()
    s.add(AuditLog(scheme_id=r.id, action="create", details=body.slug)); s.commit()
    return r.to_dict()

@app.put("/api/admin/schemes/{slug}", dependencies=[Depends(require_admin)])
def admin_update(slug: str, body: SchemeIn, s: DBSession = Depends(db)):
    r = s.query(Scheme).filter_by(slug=slug).first()
    if not r: raise HTTPException(404, "Not found")
    _apply(r, body); r.version += 1; r.verification_status = "needs_reverification"
    s.add(AuditLog(scheme_id=r.id, action="update", details=f"version {r.version}")); s.commit()
    return r.to_dict()

@app.post("/api/admin/schemes/{slug}/verify", dependencies=[Depends(require_admin)])
def admin_verify(slug: str, s: DBSession = Depends(db)):
    r = s.query(Scheme).filter_by(slug=slug).first()
    if not r: raise HTTPException(404, "Not found")
    r.verification_status = "verified"; r.last_verified = date.today().isoformat()
    s.add(AuditLog(scheme_id=r.id, action="verify", details=r.last_verified)); s.commit()
    return r.to_dict()

@app.get("/api/admin/stale", dependencies=[Depends(require_admin)])
def admin_stale(days: int = 90, s: DBSession = Depends(db)):
    out = []
    for r in s.query(Scheme).all():
        stale = r.verification_status != "verified"
        if r.last_verified:
            try: stale = stale or (date.today() - date.fromisoformat(r.last_verified)).days > days
            except ValueError: stale = True
        if stale: out.append(r.to_dict())
    return {"stale": out, "count": len(out)}

@app.get("/api/admin/audit", dependencies=[Depends(require_admin)])
def admin_audit(s: DBSession = Depends(db)):
    return {"audit": [{"id": a.id, "scheme_id": a.scheme_id, "actor": a.actor, "action": a.action,
                       "details": a.details, "created_at": str(a.created_at)} for a in s.query(AuditLog).order_by(AuditLog.id.desc()).limit(200)]}

@app.get("/api/admin/sources", dependencies=[Depends(require_admin)])
def admin_sources(s: DBSession = Depends(db)):
    return {"sources": [{"id": x.id, "name": x.name, "url": x.url, "status": x.status,
                         "last_checked": x.last_checked} for x in s.query(Source).all()]}

@app.post("/api/admin/sources/{source_id}/check", dependencies=[Depends(require_admin)])
def admin_source_check(source_id: int, s: DBSession = Depends(db)):
    """Change detection only — never auto-publishes. Respects rate limits (manual trigger)."""
    x = s.get(Source, source_id)
    if not x: raise HTTPException(404, "Source not found")
    try:
        import httpx
        r = httpx.get(x.url, timeout=15, follow_redirects=True, headers={"User-Agent": "AI-Sarkari-Sahayak/0.1 (source verification)"})
        h = hashlib.sha256(r.content).hexdigest()
    except Exception as e:
        x.status = "failed"; x.last_checked = date.today().isoformat(); s.commit()
        return {"id": x.id, "status": "failed", "error": str(e)}
    changed = bool(x.content_hash) and x.content_hash != h
    x.content_hash = h; x.last_checked = date.today().isoformat()
    x.status = "changed_pending_review" if changed else "approved"
    s.add(AuditLog(action="source_check", details=f"{x.url} changed={changed}")); s.commit()
    return {"id": x.id, "status": x.status, "changed": changed,
            "note": "Changes go to manual review; nothing is auto-published."}

# Static fallback frontend (also used if Next.js frontend not running)
_static = os.path.join(os.path.dirname(__file__), "static")
if os.path.isdir(_static):
    app.mount("/static", StaticFiles(directory=_static), name="static")
    @app.get("/")
    def index(): return FileResponse(os.path.join(_static, "index.html"))
