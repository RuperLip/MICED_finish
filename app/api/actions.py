from fastapi import APIRouter, UploadFile, File, Form, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse, FileResponse
from sqlalchemy.orm import Session
from app.database.db import get_db
from app.models.norm_doc import NormativeDocument
from app.models.object import Object
from app.models.report import Report
from app.models.measurement import Measurement
from app.models.expert import Expert
from app.models.element import ObjectElement
from app.models.company import CompanySettings
from app.models.schematic import Schematic
from app.config import UPLOAD_DIR
from app.services.document_gen import generate_expertise_word
import shutil
from datetime import datetime
import os
import uuid
from PIL import Image
from urllib.parse import quote

router = APIRouter()

# Вспомогательная функция для проверки
def check_auth(request: Request):
    return request.session.get("user") is not None

@router.post("/upload_norm_doc")
async def upload_doc(
    request: Request,
    title: str = Form(...), 
    file: UploadFile = File(...), 
    db: Session = Depends(get_db)
):
    if not check_auth(request):
        return RedirectResponse(url="/login", status_code=303)
        
    existing_doc = db.query(NormativeDocument).filter(NormativeDocument.title == title).first()
    
    # Безопасное имя файла
    ext = os.path.splitext(file.filename)[1]
    filename = f"{uuid.uuid4().hex}{ext}"
    file_location = UPLOAD_DIR / "docs" / filename
    
    with open(file_location, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
        
    if existing_doc:
        existing_doc.file_path = str(file_location)
        try:
            ver = int(float(existing_doc.version)) + 1
        except ValueError:
            ver = 2
        existing_doc.version = str(ver)
        db.commit()
    else:
        new_doc = NormativeDocument(title=title, file_path=str(file_location))
        db.add(new_doc)
        db.commit()
    return RedirectResponse(url="/", status_code=303)

@router.post("/create_report")
async def create_report(
    request: Request,
    customer: str = Form(...),
    customer_address: str = Form(""),
    object_name: str = Form(...),
    object_address: str = Form(""),
    workshop: str = Form(""),
    contract_number: str = Form(""),
    contract_date: str = Form(""),
    object_type: str = Form("Трубопровод"),
    norm_doc_id: str = Form("1"),
    db: Session = Depends(get_db)
):
    if not check_auth(request):
        return RedirectResponse(url="/login", status_code=303)
        
    new_object = Object(
        customer=customer, 
        customer_address=customer_address,
        name=object_name, 
        object_address=object_address,
        workshop=workshop,
        obj_type=object_type
    )
    db.add(new_object)
    db.commit()
    db.refresh(new_object)

    year = datetime.now().year
    last = (
        db.query(Report)
        .filter(Report.report_number.like(f"ТО-{year}-%"))
        .order_by(Report.report_number.desc())
        .first()
    )
    if last:
        try:
            last_num = int(last.report_number.split("-")[-1])
        except ValueError:
            last_num = 0
    else:
        last_num = 0
    report_number = f"ТО-{year}-{(last_num + 1):04d}"

    new_report = Report(
        report_number=report_number,
        object_id=new_object.id,
        norm_doc_id=norm_doc_id,
        contract_number=contract_number,
        contract_date=contract_date
    )
    db.add(new_report)
    db.commit()
    return RedirectResponse(url=f"/report/{new_report.id}", status_code=303)

@router.post("/add_measurement/{report_id}")
async def add_measurement(
    request: Request,
    report_id: str,
    control_type: str = Form(...),
    node_name: str = Form(...),
    defect_description: str = Form(...),
    norm_reference: str = Form(""),
    photo: UploadFile = File(None),
    db: Session = Depends(get_db)
):
    if not check_auth(request):
        return RedirectResponse(url="/login", status_code=303)
        
    photo_path = None
    if photo and photo.filename:
        filename = save_image_as_png(photo, UPLOAD_DIR / "photos")
        photo_path = f"/static/uploads/photos/{filename}"

    new_measurement = Measurement(
        report_id=report_id,
        control_type=control_type,
        node_name=node_name,
        defect_description=defect_description,
        norm_reference=norm_reference,
        photo_path=photo_path,
        is_included_in_photos="true"
    )
    db.add(new_measurement)
    db.commit()
    return {"status": "ok"}

@router.get("/download_report/{report_id}")
async def download_report(request: Request, report_id: str, db: Session = Depends(get_db)):
    if not check_auth(request):
        return RedirectResponse(url="/login", status_code=303)
        
    report = db.query(Report).filter(Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Отчёт не найден")
    
    measurements = db.query(Measurement).filter(Measurement.report_id == report_id).all()
    file_path = generate_expertise_word(report, measurements, db)
    
    # Только латиница — FileResponse не умеет кириллицу в имени файла
    filename_ascii = f"Report_{report.report_number}.docx"
    
    return FileResponse(
        path=file_path,
        filename=filename_ascii,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )

@router.post("/add_expert")
async def add_expert(
    request: Request,
    expert_type: str = Form(...),
    full_name: str = Form(...),
    role: str = Form(...),
    certificate: str = Form(...),
    area: str = Form(...),
    valid_until: str = Form(...),
    issued_by: str = Form(""),
    db: Session = Depends(get_db)
):
    if not check_auth(request):
        return RedirectResponse(url="/login", status_code=303)
        
    new_expert = Expert(
        expert_type=expert_type,
        full_name=full_name, role=role, certificate=certificate, area=area,
        certificate_until=valid_until,
        issued_by=issued_by
    )
    db.add(new_expert)
    db.commit()
    return RedirectResponse(url="/experts", status_code=303)

@router.post("/add_element/{report_id}")
async def add_element(
    request: Request,
    report_id: str,
    title: str = Form(...),
    characteristic: str = Form(...),
    db: Session = Depends(get_db)
):
    if not check_auth(request):
        return RedirectResponse(url="/login", status_code=303)
        
    new_el = ObjectElement(report_id=report_id, title=title, characteristic=characteristic)
    db.add(new_el)
    db.commit()
    return {"status": "ok"}

@router.post("/update_company")
async def update_company(
    request: Request,
    description: str = Form(""),
    main_expert: str = Form(...),
    license_number: str = Form(""),
    license_org: str = Form(""),
    license_date: str = Form(""),
    lab_cert_number: str = Form(""),
    lab_cert_org: str = Form(""),
    lab_cert_date: str = Form(""),
    db: Session = Depends(get_db)
):
    if not check_auth(request):
        return RedirectResponse(url="/login", status_code=303)
        
    settings = db.query(CompanySettings).first()
    if not settings:
        settings = CompanySettings(id="main")
        db.add(settings)
    
    settings.description = description
    settings.main_expert = main_expert
    settings.license_number = license_number
    settings.license_org = license_org
    settings.license_date = license_date
    settings.lab_cert_number = lab_cert_number
    settings.lab_cert_org = lab_cert_org
    settings.lab_cert_date = lab_cert_date
    db.commit()
    return RedirectResponse(url="/settings", status_code=303)

@router.post("/save_report_experts/{report_id}")
async def save_report_experts(
    request: Request,
    report_id: str,
    expert_1_id: str = Form(None),
    expert_2_id: str = Form(None),
    expert_3_id: str = Form(None),
    db: Session = Depends(get_db)
):
    if not check_auth(request):
        return RedirectResponse(url="/login", status_code=303)
        
    report = db.query(Report).filter(Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Отчёт не найден")
    report.expert_1_id = expert_1_id if expert_1_id else None
    report.expert_2_id = expert_2_id if expert_2_id else None
    report.expert_3_id = expert_3_id if expert_3_id else None
    db.commit()
    return {"status": "ok"}

@router.post("/add_schematic/{report_id}")
async def add_schematic(
    request: Request,
    report_id: str,
    title: str = Form(...),
    photo: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    if not check_auth(request):
        return RedirectResponse(url="/login", status_code=303)
        
    photo_path = None
    if photo and photo.filename:
        filename = save_image_as_png(photo, UPLOAD_DIR / "schemas")
        photo_path = f"/static/uploads/schemas/{filename}"

    new_schematic = Schematic(
        report_id=report_id,
        title=title,
        photo_path=photo_path
    )
    db.add(new_schematic)
    db.commit()
    return {"status": "ok"}

@router.post("/add_uzt/{report_id}")
async def add_uzt(
    request: Request,
    report_id: str,
    node_name: str = Form(...),
    steel: str = Form(...),
    diameter: str = Form(...),
    t1: str = Form(...),
    t2: str = Form(...),
    t3: str = Form(...),
    t4: str = Form(...),
    db: Session = Depends(get_db)
):
    if not check_auth(request):
        return RedirectResponse(url="/login", status_code=303)
        
    data_string = f"{steel}|{diameter}|{t1}|{t2}|{t3}|{t4}"
    
    new_measurement = Measurement(
        report_id=report_id,
        control_type="УЗТ",
        node_name=node_name,
        defect_description=data_string,
        is_included_in_photos="false"
    )
    db.add(new_measurement)
    db.commit()
    return {"status": "ok"}

@router.post("/add_tv/{report_id}")
async def add_tv(
    request: Request,
    report_id: str,
    zone: str = Form(...),
    steel: str = Form(...),
    actual_val: str = Form(...),
    min_val: str = Form(...),
    max_val: str = Form(...),
    db: Session = Depends(get_db)
):
    if not check_auth(request):
        return RedirectResponse(url="/login", status_code=303)
        
    data_string = f"{steel}|{min_val}|{max_val}|{actual_val}"
    
    new_measurement = Measurement(
        report_id=report_id,
        control_type="ТВ",
        node_name=zone,
        defect_description=data_string,
        is_included_in_photos="false"
    )
    db.add(new_measurement)
    db.commit()
    return {"status": "ok"}

@router.post("/delete_measurement/{report_id}/{measurement_id}")
async def delete_measurement(
    request: Request,
    report_id: str,
    measurement_id: str,
    db: Session = Depends(get_db)
):
    if not check_auth(request):
        return RedirectResponse(url="/login", status_code=303)
        
    measurement = db.query(Measurement).filter(Measurement.id == measurement_id).first()
    if measurement:
        db.delete(measurement)
        db.commit()
    return RedirectResponse(url=f"/report/{report_id}", status_code=303)

@router.post("/save_conclusion/{report_id}")
async def save_conclusion(
    request: Request,
    report_id: str,
    conclusion: str = Form(...),
    tv_conclusion: str = Form(...),
    db: Session = Depends(get_db)
):
    if not check_auth(request):
        return RedirectResponse(url="/login", status_code=303)
        
    report = db.query(Report).filter(Report.id == report_id).first()
    if report:
        report.conclusion_text = conclusion
        report.tv_conclusion_text = tv_conclusion
        db.commit()
    return {"status": "ok"}

@router.post("/save_params/{report_id}")
async def save_params(
    request: Request,
    report_id: str,
    working_environment: str = Form(""),
    pressure: str = Form(""),
    temp_low: str = Form(""),
    temp_high: str = Form(""),
    object_purpose: str = Form(""),
    operation_mode: str = Form(""),
    db: Session = Depends(get_db)
):
    print("=== SAVE_PARAMS ===")
    print("report_id:", report_id)
    print("working_environment:", repr(working_environment))
    print("pressure:", repr(pressure))
    print("temp_low:", repr(temp_low))
    print("temp_high:", repr(temp_high))
    print("object_purpose:", repr(object_purpose))
    print("operation_mode:", repr(operation_mode))

    if not check_auth(request):
        return RedirectResponse(url="/login", status_code=303)
        
    report = db.query(Report).filter(Report.id == report_id).first()
    print("REPORT FOUND:", report)
    if report:
        report.working_environment = working_environment
        report.pressure = pressure
        report.temp_low = temp_low
        report.temp_high = temp_high
        report.object_purpose = object_purpose
        report.operation_mode = operation_mode
        db.commit()
        print("COMMITTED OK")
    else:
        print("REPORT NOT FOUND!")
    return {"status": "ok"}


@router.post("/save_control_numbers/{report_id}")
async def save_control_numbers(
    request: Request,
    report_id: str,
    control_number_vik: str = Form(""),
    control_number_uzt: str = Form(""),
    control_number_tv: str = Form(""),
    db: Session = Depends(get_db)
):
    if not check_auth(request):
        return RedirectResponse(url="/login", status_code=303)
    report = db.query(Report).filter(Report.id == report_id).first()
    if report:
        report.control_number_vik = control_number_vik
        report.control_number_uzt = control_number_uzt
        report.control_number_tv = control_number_tv
        db.commit()
    return {"status": "ok"}

@router.post("/delete_report/{report_id}")
async def delete_report(request: Request, report_id: str, db: Session = Depends(get_db)):
    if not check_auth(request):
        return RedirectResponse(url="/login", status_code=303)
    report = db.query(Report).filter(Report.id == report_id).first()
    if report:
        obj = report.object
        obj_id = obj.id if obj else None
        db.delete(report)
        db.commit()
        # Удаляем объект, только если на него больше нет отчётов
        if obj_id:
            remaining = db.query(Report).filter(Report.object_id == obj_id).count()
            if remaining == 0:
                obj = db.query(Object).filter(Object.id == obj_id).first()
                if obj:
                    db.delete(obj)
                    db.commit()
    return RedirectResponse(url="/", status_code=303)


@router.post("/delete_expert/{expert_id}")
async def delete_expert(request: Request, expert_id: str, db: Session = Depends(get_db)):
    if not check_auth(request):
        return RedirectResponse(url="/login", status_code=303)
    expert = db.query(Expert).filter(Expert.id == expert_id).first()
    if expert:
        db.delete(expert)
        db.commit()
    return RedirectResponse(url="/experts", status_code=303)


@router.post("/delete_element/{report_id}/{element_id}")
async def delete_element(request: Request, report_id: str, element_id: str, db: Session = Depends(get_db)):
    if not check_auth(request):
        return RedirectResponse(url="/login", status_code=303)
    el = db.query(ObjectElement).filter(ObjectElement.id == element_id).first()
    if el:
        db.delete(el)
        db.commit()
    return RedirectResponse(url=f"/report/{report_id}", status_code=303)


@router.post("/delete_schematic/{report_id}/{schematic_id}")
async def delete_schematic(request: Request, report_id: str, schematic_id: str, db: Session = Depends(get_db)):
    if not check_auth(request):
        return RedirectResponse(url="/login", status_code=303)
    s = db.query(Schematic).filter(Schematic.id == schematic_id).first()
    if s:
        db.delete(s)
        db.commit()
    return RedirectResponse(url=f"/report/{report_id}", status_code=303)

    report = db.query(Report).filter(Report.id == report_id).first()
    if report:
        report.working_environment = working_environment
        report.pressure = pressure
        report.temp_low = temp_low
        report.temp_high = temp_high
        report.object_purpose = object_purpose
        report.operation_mode = operation_mode
        db.commit()
    return {"status": "ok"}

@router.post("/update_measurement/{report_id}/{measurement_id}")
async def update_measurement(
    request: Request,
    report_id: str,
    measurement_id: str,
    node_name: str = Form(...),
    defect_description: str = Form(...),
    db: Session = Depends(get_db)
):
    if not check_auth(request):
        return RedirectResponse(url="/login", status_code=303)
    m = db.query(Measurement).filter(Measurement.id == measurement_id).first()
    if m:
        m.node_name = node_name
        m.defect_description = defect_description
        db.commit()
    return {"status": "ok"}

def save_image_as_png(upload_file, dest_dir) -> str:
    """Сохраняет загруженную картинку как настоящий PNG. Возвращает имя файла."""
    os.makedirs(dest_dir, exist_ok=True)
    filename = f"{uuid.uuid4().hex}.png"
    file_location = dest_dir / filename
    try:
        upload_file.file.seek(0)
        img = Image.open(upload_file.file)
        if img.mode in ("RGBA", "P"):
            img = img.convert("RGBA")
        else:
            img = img.convert("RGB")
        img.save(file_location, format="PNG")
    except Exception as e:
        print("IMAGE CONVERT ERROR:", e)
        # fallback: сохраняем как есть
        upload_file.file.seek(0)
        with open(file_location, "wb") as buffer:
            shutil.copyfileobj(upload_file.file, buffer)
    return filename