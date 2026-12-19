import uuid
from app.models.report import Report
from app.models.object import Object
from app.models.norm_doc import NormativeDocument
from app.models.measurement import Measurement


def login(client):
    return client.post("/login", data={"username": "admin", "password": "admin"})


def make_report(db_session):
    """Хелпер: создаёт объект, НПА и отчёт в тестовой БД."""
    obj = Object(
        id=str(uuid.uuid4()),
        customer="Тестовый заказчик",
        customer_address="г. Тест",
        name="Тестовый объект",
        object_address="ул. Тестовая",
        workshop="Цех 1",
    )
    nd = NormativeDocument(id=str(uuid.uuid4()), title="ФНП № 536")
    db_session.add_all([obj, nd])
    db_session.commit()

    report = Report(
        id=str(uuid.uuid4()),
        report_number="ТО-2026-9999",
        object_id=obj.id,
        norm_doc_id=nd.id,
    )
    db_session.add(report)
    db_session.commit()
    db_session.refresh(report)
    return report


def test_create_report(client, db_session):
    login(client)
    resp = client.post(
        "/create_report",
        data={
            "customer": "ПАО Тест",
            "customer_address": "г. Тест",
            "object_name": "Трубопровод",
            "object_address": "ул. Тест",
            "workshop": "Цех 1",
            "contract_number": "ДГ-1",
            "contract_date": "01.01.2026",
            "object_type": "Трубопровод",
            "norm_doc_id": "1",
        },
        follow_redirects=False,
    )
    assert resp.status_code == 303
    assert "/report/" in resp.headers["location"]


def test_save_params_persists(client, db_session):
    """Сохранение параметров должно реально писать в БД."""
    report = make_report(db_session)
    login(client)

    resp = client.post(
        f"/save_params/{report.id}",
        data={
            "working_environment": "вода",
            "pressure": "1 МПа",
            "temp_low": "+5",
            "temp_high": "+50",
            "object_purpose": "тест",
            "operation_mode": "постоянный",
        },
    )
    assert resp.status_code == 200

    db_session.refresh(report)
    assert report.working_environment == "вода"
    assert report.pressure == "1 МПа"
    assert report.temp_low == "+5"
    assert report.temp_high == "+50"
    assert report.object_purpose == "тест"
    assert report.operation_mode == "постоянный"


def test_add_uzt(client, db_session):
    report = make_report(db_session)
    login(client)

    resp = client.post(
        f"/add_uzt/{report.id}",
        data={
            "node_name": "1",
            "steel": "Ст20",
            "diameter": "325x10",
            "t1": "10.0",
            "t2": "9.8",
            "t3": "10.1",
            "t4": "9.9",
        },
    )
    assert resp.status_code == 200

    m = db_session.query(Measurement).filter_by(report_id=report.id).first()
    assert m is not None
    assert m.control_type == "УЗТ"
    assert m.defect_description == "Ст20|325x10|10.0|9.8|10.1|9.9"


def test_add_tv(client, db_session):
    report = make_report(db_session)
    login(client)

    resp = client.post(
        f"/add_tv/{report.id}",
        data={
            "zone": "1",
            "steel": "Ст20",
            "actual_val": "161",
            "min_val": "110",
            "max_val": "180",
        },
    )
    assert resp.status_code == 200

    m = db_session.query(Measurement).filter_by(report_id=report.id).first()
    assert m is not None
    assert m.control_type == "ТВ"
    assert m.defect_description == "Ст20|110|180|161"


def test_delete_report_cascades(client, db_session):
    """Удаление отчёта должно удалять его замеры и объект (если нет других отчётов)."""
    report = make_report(db_session)
    # Добавим замер
    m = Measurement(
        id=str(uuid.uuid4()),
        report_id=report.id,
        control_type="ВИК",
        node_name="Шов 1",
        defect_description="трещина",
        is_included_in_photos="true",
    )
    db_session.add(m)
    db_session.commit()

    login(client)
    resp = client.post(f"/delete_report/{report.id}", follow_redirects=False)
    assert resp.status_code == 303

    assert db_session.query(Report).filter_by(id=report.id).first() is None
    assert db_session.query(Measurement).filter_by(id=m.id).first() is None
    # Объект тоже должен удалиться, т.к. других отчётов на него нет
    assert db_session.query(Object).filter_by(id=report.object_id).first() is None


def test_download_report_creates_docx(client, db_session):
    """Скачивание отчёта должно вернуть .docx (не 500)."""
    report = make_report(db_session)
    login(client)

    resp = client.get(f"/download_report/{report.id}")
    assert resp.status_code == 200
    assert "wordprocessingml" in resp.headers["content-type"]