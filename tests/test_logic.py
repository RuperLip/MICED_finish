# Юнит-тесты логики, которая используется в document_gen.py.
# Здесь мы не поднимаем сервер и не трогаем БД — проверяем «чистые» вычисления.


class FakeMeasurement:
    """Простой объект-заглушка с полями Measurement."""
    def __init__(self, control_type, node_name="", defect_description=""):
        self.control_type = control_type
        self.node_name = node_name
        self.defect_description = defect_description


def calc_min_thickness(measurements):
    """Повторяет логику из document_gen.py: минимум из 4 точек всех УЗТ-замеров."""
    uzt = [m for m in measurements if m.control_type == "УЗТ" and "|" in m.defect_description]
    min_thickness = float("inf")
    for m in uzt:
        parts = m.defect_description.split("|")
        if len(parts) == 6:
            _, _, t1, t2, t3, t4 = parts
            try:
                min_t = min(float(t1), float(t2), float(t3), float(t4))
                if min_t < min_thickness:
                    min_thickness = min_t
            except ValueError:
                pass
    return min_thickness


def test_min_thickness_from_uzt():
    measurements = [
        FakeMeasurement("УЗТ", "1", "Ст20|325x10|10.0|9.8|10.1|9.9"),
        FakeMeasurement("УЗТ", "2", "Ст20|219x8|8.0|7.5|8.2|7.9"),
        FakeMeasurement("ВИК", "Шов", "просто текст"),
    ]
    assert calc_min_thickness(measurements) == 7.5


def test_min_thickness_no_uzt():
    """Если замеров УЗТ нет — возвращается бесконечность (в отчёте -> «не определена»)."""
    measurements = [FakeMeasurement("ВИК", "Шов", "текст")]
    assert calc_min_thickness(measurements) == float("inf")


def test_min_thickness_broken_value():
    """Если в строке УЗТ есть не число — весь замер пропускается."""
    measurements = [FakeMeasurement("УЗТ", "1", "Ст20|325x10|abc|9.8|10.1|9.9")]
    assert calc_min_thickness(measurements) == float("inf")


def test_defects_list_numbering():
    vik = [
        FakeMeasurement("ВИК", "Шов 1", "трещина"),
        FakeMeasurement("ВИК", "Шов 2", "коррозия"),
    ]
    defects = [f"{i}. {m.node_name}: {m.defect_description}" for i, m in enumerate(vik, 1)]
    text = "\n".join(defects)
    assert text == "1. Шов 1: трещина\n2. Шов 2: коррозия"


def test_defects_list_empty():
    vik = []
    defects = [f"{i}. ..." for i, _ in enumerate(vik, 1)]
    text = "\n".join(defects) if defects else "Дефектов не выявлено."
    assert text == "Дефектов не выявлено."


def test_uzt_line_parsing():
    """Строка УЗТ должна разбиваться на 6 частей."""
    s = "Ст20|325x10|10.0|9.8|10.1|9.9"
    parts = s.split("|")
    assert len(parts) == 6
    steel, diameter, t1, t2, t3, t4 = parts
    assert steel == "Ст20"
    assert diameter == "325x10"
    assert [t1, t2, t3, t4] == ["10.0", "9.8", "10.1", "9.9"]


def test_tv_line_parsing():
    """Строка ТВ должна разбиваться на 4 части."""
    s = "Ст20|110|180|161"
    parts = s.split("|")
    assert len(parts) == 4
    steel, min_val, max_val, actual = parts
    assert (min_val, max_val, actual) == ("110", "180", "161")