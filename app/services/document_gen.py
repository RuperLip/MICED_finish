import os
from docxtpl import DocxTemplate
from docx.shared import Cm, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from app.models.company import CompanySettings
from datetime import datetime

def set_cell_background(cell, color_hex):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), color_hex)
    tcPr.append(shd)

def generate_expertise_word(report, measurements, db) -> str:
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    template_path = os.path.join(os.path.dirname(__file__), "template.docx")
    
    doc = DocxTemplate(template_path)
    
    # 1. Считаем минимальную толщину УЗТ
    uzt_measurements = [m for m in measurements if m.control_type == "УЗТ" and "|" in m.defect_description]
    min_thickness = float('inf')
    for m in uzt_measurements:
        parts = m.defect_description.split("|")
        if len(parts) == 6:
            _, _, t1, t2, t3, t4 = parts
            try:
                min_t = min(float(t1), float(t2), float(t3), float(t4))
                if min_t < min_thickness:
                    min_thickness = min_t
            except: pass
                
    min_thickness_str = f"{min_thickness:.1f}" if min_thickness != float('inf') else "не определена"

    # 2. Собираем список дефектов ВИК
    vik_measurements = [m for m in measurements if m.control_type == "ВИК"]
    defects = []
    for i, m in enumerate(vik_measurements, 1):
        defects.append(f"{i}. {m.node_name}: {m.defect_description}")
    defects_text = "\n".join(defects) if defects else "Дефектов не выявлено."

    # 3. Получаем настройки и фильтруем экспертов
    settings = db.query(CompanySettings).first()
    # Дата отчёта: берём из created_at, если есть, иначе текущая
    created = report.created_at or datetime.now()
    epb_experts = [e for e in [report.expert_1, report.expert_2, report.expert_3] if e and e.expert_type == "EPB"]
    nk_experts = [e for e in [report.expert_1, report.expert_2, report.expert_3] if e and e.expert_type == "NK"]

    # 4. Формируем контекст
    context = {
        "report_number": report.report_number,
        "object_name": report.object.name,
        "customer": report.object.customer,
        "customer_address": report.object.customer_address or "",
        "object_address": report.object.object_address or "",
        "object_location": report.object.workshop or "",
        "norm_doc_title": report.norm_doc.title if report.norm_doc else "",
        "defects_list": defects_text,
        "conclusion_text": report.conclusion_text or "Вывод не сформулирован.",
        "tv_conclusion": report.tv_conclusion_text or "Вывод по твердометрии не сформулирован.",
        "main_expert": settings.main_expert if settings else "В.И. Сафонов",
        "dat": created.strftime("%d"),
        "month": created.strftime("%m"),
        "year": created.strftime("%Y"),
        "city_year": "г. Липецк",
        "min_thickness": min_thickness_str or "",
        "pressure_name": " МПа",
        "control_data": created.strftime("%d.%m.%Y"),
        "control_number": "1",
        "main_document_data": "от 16.01.2024 № 8",
        "main_document_title": "«Методические рекомендации о порядке проведения визуального и измерительного контроля»",
        "working_environment": report.working_environment or "",
        "pressure": report.pressure or "",
        "temp_low": report.temp_low or "",
        "temp_high": report.temp_high or "",
        "object_purpose": report.object_purpose or "",
        "operation_mode": report.operation_mode or "",
        "expert_1": report.expert_1.full_name if report.expert_1 else "—",
        "expert_2": report.expert_2.full_name if report.expert_2 else "—",
        "expert_3": report.expert_3.full_name if report.expert_3 else "—",
        "contract_number": report.contract_number or "",
        "contract_date": report.contract_date or "",
        "license_number": settings.license_number if settings else "—",
        "license_org": settings.license_org if settings else "—",
        "license_date": settings.license_date if settings else "—",
        "lab_cert_number": settings.lab_cert_number if settings else "—",
        "lab_cert_org": settings.lab_cert_org if settings else "—",
        "lab_cert_date": settings.lab_cert_date if settings else "—",
        "control_number_vik": report.control_number_vik or "",
        "control_number_uzt": report.control_number_uzt or "",
        "control_number_tv": report.control_number_tv or "",
    }

    # 5. Рендерим шаблон (подставляем все текстовые метки)
    doc.render(context)

    # --- ТАБЛИЦА 1: ВИК ---
    table_vik = doc.add_table(rows=1, cols=3)
    table_vik.style = 'Table Grid'
    table_vik.autofit = False
    table_vik.columns[0].width = Cm(1.5)
    table_vik.columns[1].width = Cm(5.0)
    table_vik.columns[2].width = Cm(9.5)
    hdr_cells = table_vik.rows[0].cells
    hdr_cells[0].text = '№'
    hdr_cells[1].text = 'Узел / Элемент'
    hdr_cells[2].text = 'Описание дефекта'
    for i, m in enumerate(vik_measurements, 1):
        row_cells = table_vik.add_row().cells
        row_cells[0].text = str(i)
        row_cells[1].text = m.node_name or ""
        row_cells[2].text = (m.defect_description or "").replace("\r\n", " ").replace("\n", " ").replace("\r", " ")

    # --- ТАБЛИЦА 2: ЭЛЕМЕНТЫ ---
    table_elements = doc.add_table(rows=1, cols=3)
    table_elements.style = 'Table Grid'
    table_elements.autofit = False
    table_elements.columns[0].width = Cm(1.5)
    table_elements.columns[1].width = Cm(7.0)
    table_elements.columns[2].width = Cm(7.5)
    hdr_cells_el = table_elements.rows[0].cells
    hdr_cells_el[0].text = '№ п/п'
    hdr_cells_el[1].text = 'Наименование элемента'
    hdr_cells_el[2].text = 'Характеристика'
    for i, el in enumerate(report.elements, 1):
        row_cells = table_elements.add_row().cells
        row_cells[0].text = str(i)
        row_cells[1].text = el.title or ""
        row_cells[2].text = el.characteristic or ""

    # --- ТАБЛИЦА 3 (Таблица 4 в Word): Эксперты ПБ ---
    table_epb = doc.add_table(rows=1, cols=4)
    table_epb.style = 'Table Grid'
    table_epb.autofit = False
    table_epb.columns[0].width = Cm(1.0)
    table_epb.columns[1].width = Cm(4.5)
    table_epb.columns[2].width = Cm(5.0)
    table_epb.columns[3].width = Cm(4.0)
    hdr_epb = table_epb.rows[0].cells
    hdr_epb[0].text = '№ п/п'
    hdr_epb[1].text = 'Ф.И.О.'
    hdr_epb[2].text = 'Рег. номер удостоверения'
    hdr_epb[3].text = 'Область аттестации'
    for i, expert in enumerate(epb_experts, 1):
        row_cells = table_epb.add_row().cells
        row_cells[0].text = str(i)
        row_cells[1].text = expert.full_name or ""
        row_cells[2].text = expert.certificate or ""
        row_cells[3].text = expert.area or "—"

    # --- ТАБЛИЦА 4 (Таблица 5 в Word): Специалисты НК ---
    table_nk = doc.add_table(rows=1, cols=5)
    table_nk.style = 'Table Grid'
    table_nk.autofit = False
    table_nk.columns[0].width = Cm(4.0)
    table_nk.columns[1].width = Cm(3.5)
    table_nk.columns[2].width = Cm(3.5)
    table_nk.columns[3].width = Cm(3.5)
    table_nk.columns[4].width = Cm(3.0)
    hdr_nk = table_nk.rows[0].cells
    hdr_nk[0].text = 'Ф.И.О.'
    hdr_nk[1].text = '№ удостоверения'
    hdr_nk[2].text = 'Выдано'
    hdr_nk[3].text = 'Область аттестации'
    hdr_nk[4].text = 'Срок действия'
    for i, expert in enumerate(nk_experts, 1):
        row_cells = table_nk.add_row().cells
        row_cells[0].text = expert.full_name or ""
        row_cells[1].text = expert.certificate or ""
        row_cells[2].text = expert.issued_by or "—"
        row_cells[3].text = expert.area or "—"
        row_cells[4].text = expert.certificate_until or "—"

    # --- ТАБЛИЦА 5: УЗТ ---
    table_uzt = doc.add_table(rows=1, cols=6)
    table_uzt.style = 'Table Grid'
    table_uzt.autofit = False
    table_uzt.columns[0].width = Cm(1.5)
    table_uzt.columns[1].width = Cm(2.5)
    table_uzt.columns[2].width = Cm(3.0)
    table_uzt.columns[3].width = Cm(3.5)
    table_uzt.columns[4].width = Cm(3.0)
    table_uzt.columns[5].width = Cm(2.0)
    hdr_cells_uzt = table_uzt.rows[0].cells
    hdr_cells_uzt[0].text = '№ сечения'
    hdr_cells_uzt[1].text = 'Марка стали'
    hdr_cells_uzt[2].text = 'Диаметр и толщина'
    hdr_cells_uzt[3].text = 'Толщина по точкам (1-4)'
    hdr_cells_uzt[4].text = 'Среднее значение'
    hdr_cells_uzt[5].text = 'Примечание'
    for m in uzt_measurements:
        row_cells = table_uzt.add_row().cells
        parts = m.defect_description.split("|")
        if len(parts) == 6:
            steel, diameter, t1, t2, t3, t4 = parts
            try:
                avg = (float(t1) + float(t2) + float(t3) + float(t4)) / 4
                avg_str = f"{avg:.1f}"
            except: avg_str = "—"
            row_cells[0].text = m.node_name or ""
            row_cells[1].text = steel
            row_cells[2].text = diameter
            row_cells[3].text = f"{t1} / {t2} / {t3} / {t4}"
            row_cells[4].text = avg_str
            row_cells[5].text = ""

    # --- ТАБЛИЦА 6: ТВ ---
    table_tv = doc.add_table(rows=1, cols=6)
    table_tv.style = 'Table Grid'
    table_tv.autofit = False
    table_tv.columns[0].width = Cm(1.5)
    table_tv.columns[1].width = Cm(3.0)
    table_tv.columns[2].width = Cm(2.5)
    table_tv.columns[3].width = Cm(2.5)
    table_tv.columns[4].width = Cm(3.0)
    table_tv.columns[5].width = Cm(2.5)
    hdr_cells_tv = table_tv.rows[0].cells
    hdr_cells_tv[0].text = '№ зоны'
    hdr_cells_tv[1].text = 'Сталь'
    hdr_cells_tv[2].text = 'Минимум (HB)'
    hdr_cells_tv[3].text = 'Максимум (HB)'
    hdr_cells_tv[4].text = 'Фактическое значение'
    hdr_cells_tv[5].text = 'Примечание'
    tv_measurements = [m for m in measurements if m.control_type == "ТВ" and "|" in m.defect_description]
    for m in tv_measurements:
        row_cells = table_tv.add_row().cells
        parts = m.defect_description.split("|")
        if len(parts) == 4:
            steel, min_val, max_val, actual_val = parts
            row_cells[0].text = m.node_name or ""
            row_cells[1].text = steel
            row_cells[2].text = min_val
            row_cells[3].text = max_val
            row_cells[4].text = actual_val
            row_cells[5].text = ""

    # 6. ВСТАВКА ТАБЛИЦ (Поиск меток)
    target_vik = None
    target_elements = None
    target_uzt = None
    target_tv = None
    target_graphics = None
    target_photos = None
    target_epb = None
    target_nk = None
    
    for p in doc.paragraphs:
        if "TABLE_HERE" in p.text and "ELEMENTS" not in p.text and "EXPERTS" not in p.text and "vik_table" not in p.text and "UZT" not in p.text and "TV" not in p.text and "NK" not in p.text:
            target_vik = p
        if "ELEMENTS_TABLE_HERE" in p.text:
            target_elements = p
        if "UZT_TABLE_HERE" in p.text:
            target_uzt = p
        if "TV_TABLE_HERE" in p.text:
            target_tv = p
        if "ГРАФИЧЕСКАЯ ЧАСТЬ" in p.text.upper():
            target_graphics = p
        if "ФОТОМАТЕРИАЛЫ" in p.text.upper():
            target_photos = p
        if "EXPERTS_TABLE_HERE" in p.text:
            target_epb = p
        if "NK_TABLE_HERE" in p.text:
            target_nk = p
            
    # Безопасная вставка (проверка на None, чтобы не падало)
    if target_vik:
        target_vik._p.addprevious(table_vik._tbl)
        if target_vik._element.getparent() is not None:
            target_vik._element.getparent().remove(target_vik._element)
            
    if target_elements:
        target_elements._p.addprevious(table_elements._tbl)
        if target_elements._element.getparent() is not None:
            target_elements._element.getparent().remove(target_elements._element)

    if target_uzt:
        target_uzt._p.addprevious(table_uzt._tbl)
        if target_uzt._element.getparent() is not None:
            target_uzt._element.getparent().remove(target_uzt._element)

    if target_tv:
        target_tv._p.addprevious(table_tv._tbl)
        if target_tv._element.getparent() is not None:
            target_tv._element.getparent().remove(target_tv._element)

    if target_epb:
        target_epb._p.addprevious(table_epb._tbl)
        if target_epb._element.getparent() is not None:
            target_epb._element.getparent().remove(target_epb._element)
        
    if target_nk:
        target_nk._p.addprevious(table_nk._tbl)
        if target_nk._element.getparent() is not None:
            target_nk._element.getparent().remove(target_nk._element)

    # 7. ГРАФИЧЕСКАЯ ЧАСТЬ
    if target_graphics:
        if report.schematics:
            current_p = target_graphics
            for s in report.schematics:
                if s.photo_path:
                    clean_path = s.photo_path.lstrip("/")
                    path_opt1 = os.path.join(base_dir, clean_path)
                    path_opt2 = os.path.join(base_dir, "app", clean_path)
                    found_path = path_opt1 if os.path.exists(path_opt1) else (path_opt2 if os.path.exists(path_opt2) else None)
                    if found_path:
                        p_img = doc.add_paragraph()
                        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
                        try:
                            p_img.add_run().add_picture(found_path, width=Cm(16.5))
                        except Exception as e:
                            print("SCHEMA ERROR:", found_path, repr(e))
                            p_img.text = "[Ошибка загрузки схемы]"
                        current_p._p.addnext(p_img._p)
                        current_p = p_img
                        p_caption = doc.add_paragraph()
                        p_caption.alignment = WD_ALIGN_PARAGRAPH.CENTER
                        p_caption.add_run(f"{s.title}").font.size = Pt(10)
                        current_p._p.addnext(p_caption._p)
                        current_p = p_caption

    # 8. ФОТО
    if target_photos:
        photos_to_insert = []
        for m in measurements:
            if m.photo_path and (m.is_included_in_photos or "true").lower() == "true":
                clean_path = m.photo_path.lstrip("/")
                path_opt1 = os.path.join(base_dir, clean_path)
                path_opt2 = os.path.join(base_dir, "app", clean_path)
                if os.path.exists(path_opt1):
                    photos_to_insert.append((m, path_opt1))
                elif os.path.exists(path_opt2):
                    photos_to_insert.append((m, path_opt2))
        if photos_to_insert:
            current_p = target_photos
            for m, full_path in photos_to_insert:
                p_photo = doc.add_paragraph()
                p_photo.alignment = WD_ALIGN_PARAGRAPH.CENTER
                run = p_photo.add_run()
                try:
                    run.add_picture(full_path, width=Cm(12))
                except Exception:
                    p_photo.text = "[Ошибка загрузки фото]"
                current_p._p.addnext(p_photo._p)
                current_p = p_photo
                p_caption = doc.add_paragraph()
                p_caption.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p_caption.add_run(f"Рисунок. {m.node_name}. {m.defect_description}").font.size = Pt(10)
                current_p._p.addnext(p_caption._p)
                current_p = p_caption

    # 9. СТИЛЬ ТАБЛИЦ
    for tbl in doc.tables:
        tbl.autofit = True

        is_protocol_table = False
        try:
            if len(tbl.rows) > 0 and len(tbl.rows[0].cells) >= 2:
                first_text = tbl.rows[0].cells[0].text.strip().lower()
                if "дата контроля" in first_text:
                    is_protocol_table = True
        except Exception:
            pass

        for row_idx, row in enumerate(tbl.rows):
            for col_idx, cell in enumerate(row.cells):
                if row_idx == 0 and not is_protocol_table:
                    set_cell_background(cell, "D9E2F3")
                for paragraph in cell.paragraphs:
                    if is_protocol_table:
                        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
                        paragraph.paragraph_format.left_indent = Cm(0)
                        paragraph.paragraph_format.right_indent = Cm(0)
                        paragraph.paragraph_format.first_line_indent = Cm(0)
                    else:
                        if col_idx == 0:
                            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
                        else:
                            paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
                    for run in paragraph.runs:
                        run.font.name = 'Times New Roman'
                        run.font.size = Pt(11)
                        if row_idx == 0 and not is_protocol_table:
                            run.bold = True

    # 9.5. Сброс «Все прописные» (All Caps) у абзаца с описанием дефектов (раздел 6)
    for paragraph in doc.paragraphs:
        txt = paragraph.text.strip()
        if txt.startswith("1.") or "Дефектов не выявлено" in txt:
            for run in paragraph.runs:
                run.font.all_caps = False
            try:
                if paragraph.style and paragraph.style.font:
                    paragraph.style.font.all_caps = False
            except Exception:
                pass

    # 9.6. Точечно: убрать пустые интервалы в столбце «Описание дефекта» таблицы ВИК
    for tbl in doc.tables:
        try:
            if len(tbl.rows) > 0 and len(tbl.rows[0].cells) >= 3:
                if "описание дефекта" in tbl.rows[0].cells[2].text.strip().lower():
                    for row in tbl.rows[1:]:  # пропускаем шапку
                        cell = row.cells[2]
                        for paragraph in cell.paragraphs:
                            paragraph.paragraph_format.space_before = Pt(0)
                            paragraph.paragraph_format.space_after = Pt(0)
                            paragraph.paragraph_format.line_spacing = 1.0
        except Exception:
            pass

    os.makedirs("app/static/uploads/generated", exist_ok=True)
    file_path = f"app/static/uploads/generated/Отчет_{report.report_number}.docx"
    
    # 10. АВТООБНОВЛЕНИЕ ОГЛАВЛЕНИЯ
    settings_elem = doc.settings.element
    # Если updateFields уже там (например, шаблон сохранён с этой настройкой) —
    # просто ставим ему val='true', не создавая дубликат
    existing = settings_elem.find(qn('w:updateFields'))
    if existing is not None:
        existing.set(qn('w:val'), 'true')
    else:
        update_fields = OxmlElement('w:updateFields')
        update_fields.set(qn('w:val'), 'true')
        # Вставляем в самое начало, чтобы порядок элементов соответствовал схеме
        settings_elem.insert(0, update_fields)
    
    doc.save(file_path)
    return file_path