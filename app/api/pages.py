from fastapi import APIRouter, Request, Depends, HTTPException, Form
from fastapi.templating import Jinja2Templates
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from app.database.db import get_db
from app.models.report import Report
from app.models.norm_doc import NormativeDocument
from app.models.object import Object
from app.models.measurement import Measurement
from app.models.expert import Expert
from app.models.company import CompanySettings
from app.config import TEMPLATES_DIR

router = APIRouter()
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

# --- Функция проверки авторизации ---
def check_auth(request: Request):
    if not request.session.get("user"):
        return False
    return True

@router.get("/")
def index(request: Request, db: Session = Depends(get_db)):
    if not check_auth(request):
        return RedirectResponse(url="/login", status_code=303)
        
    reports = db.query(Report).all()
    objects = db.query(Object).all()
    norm_docs = db.query(NormativeDocument).all()
    return templates.TemplateResponse("index.html", {
        "request": request, "reports": reports, "objects": objects, "norm_docs": norm_docs
    })

@router.get("/report/{report_id}")
def report_detail(request: Request, report_id: str, db: Session = Depends(get_db)):
    if not check_auth(request):
        return RedirectResponse(url="/login", status_code=303)
        
    report = db.query(Report).filter(Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Отчёт не найден")
    measurements = db.query(Measurement).filter(Measurement.report_id == report_id).all()
    experts = db.query(Expert).all()
    return templates.TemplateResponse("report_detail.html", {
        "request": request, "report": report, "measurements": measurements, "experts": experts
    })

@router.get("/experts")
def experts_page(request: Request, db: Session = Depends(get_db)):
    if not check_auth(request):
        return RedirectResponse(url="/login", status_code=303)
        
    experts = db.query(Expert).all()
    return templates.TemplateResponse("experts.html", {"request": request, "experts": experts})

@router.get("/settings")
def settings_page(request: Request, db: Session = Depends(get_db)):
    if not check_auth(request):
        return RedirectResponse(url="/login", status_code=303)
        
    settings = db.query(CompanySettings).first()
    return templates.TemplateResponse("settings.html", {"request": request, "settings": settings})

# --- Страницы авторизации ---
@router.get("/login")
def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})

@router.post("/login")
def login_post(request: Request, username: str = Form(...), password: str = Form(...)):
    if username == "admin" and password == "admin":
        request.session["user"] = "admin"
        return RedirectResponse(url="/", status_code=303)
    else:
        return templates.TemplateResponse("login.html", {"request": request, "error": "Неверный логин или пароль"})

@router.get("/logout")
def logout(request: Request):
    request.session.pop("user", None)
    return RedirectResponse(url="/login", status_code=303)