import os
import re
from datetime import date
from flask import Flask, render_template, request, send_file, redirect, url_for, flash

from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

import arabic_reshaper
from bidi.algorithm import get_display


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PDF_DIR = os.path.join(BASE_DIR, "pdf_files")
STATIC_DIR = os.path.join(BASE_DIR, "static")
LOGO_PATH = os.path.join(STATIC_DIR, "logo.png")

os.makedirs(PDF_DIR, exist_ok=True)

FONT_PATH = "C:/Windows/Fonts/arial.ttf"
if os.path.exists(FONT_PATH):
    pdfmetrics.registerFont(TTFont("Arabic", FONT_PATH))
    PDF_FONT = "Arabic"
else:
    PDF_FONT = "Helvetica"


app = Flask(__name__)
app.secret_key = "change-this-secret-key"


PROCEDURES = [
    "الادوية (العلاجات)",
    "والايكو والمفراس الرنين",
    "القلب تخطيط",
    "مختبرية تحاليل",
    "طبية نظارات",
    "وسونار اشعة",
    "الاسنان معالجة",
    "الكبرى فوق العمليات",
    "الكبرى العمليات",
    "الوسطى العمليات",
    "الصغرى العمليات",
    "مستعصية امراض",
]


def ar(text):
    text = "" if text is None else str(text)
    if not text:
        return ""
    return get_display(arabic_reshaper.reshape(text))


def safe_filename(name):
    name = re.sub(r'[\\/:*?"<>|]+', "_", name or "form")
    return name.strip() or "form"


def draw_ar(c, text, x, y, size=9, center=False):
    c.setFont(PDF_FONT, size)
    if center:
        c.drawCentredString(x, y, ar(text))
    else:
        c.drawRightString(x, y, ar(text))


def generate_pdf(data):
    safe_name = safe_filename(data.get("name"))
    path = os.path.join(PDF_DIR, f"{safe_name}_استمارة_الضمان_الصحي.pdf")

    c = canvas.Canvas(path, pagesize=landscape(A4))
    w, h = landscape(A4)
    c.setLineWidth(0.8)

    def t_right(text, x, y, size=10):
        draw_ar(c, text, x, y, size)

    def t_center(text, x, y, size=10):
        draw_ar(c, text, x, y, size, center=True)

    def rect(x, y, ww, hh):
        c.rect(x, y, ww, hh)

    def lines_center(text, x, y, size=7, gap=13):
        parts = str(text).split("\n")
        yy = y
        for part in parts:
            t_center(part, x, yy, size)
            yy -= gap

    # ================= أعلى الصفحة =================

    rect(w / 2 - 90, h - 46, 180, 24)
    t_center("لجنة الضمان الصحي المركزية", w / 2, h - 38, 12)

    c.roundRect(w / 2 - 110, h - 88, 220, 34, 6)
    t_center("استمارة طلب التعويض للموظفين", w / 2, h - 76, 13)

    # يمين الصفحة
    right_x = w - 235
    right_y = h - 50
    right_w = 220
    field_h = 24
    gap_y = 32

    right_fields = [
        ("اسم الموظف :", data.get("name", "")),
        ("الرقم الوظيفي :", data.get("emp", "")),
        ("توقيع الموظف :", ""),
        ("الحالة الزوجية :", data.get("marital", "")),
    ]

    y = right_y
    for label, value in right_fields:
        rect(right_x, y - 12, right_w, field_h)
        t_right(f"{label} {value}", right_x + right_w - 8, y - 4, 10)
        y -= gap_y

    # يسار الصفحة
    left_x = 30
    left_y = h - 50
    left_w = 220

    left_fields = [
        ("الهيأة/القسم :", data.get("section", "")),
        ("رقم الهاتف :", data.get("phone", "")),
        ("عدد المراجعات :", data.get("review_count", "")),
        ("تاريخ تقديم الطلب :", data.get("date", "")),
    ]

    y = left_y
    for label, value in left_fields:
        rect(left_x, y - 12, left_w, field_h)
        t_right(f"{label} {value}", left_x + left_w - 8, y - 4, 10)
        y -= gap_y

    # الشهر / رقم الظرف / التسلسل
    month_x = w / 2 - 105
    month_y = h - 150
    rect(month_x, month_y, 210, 52)
    c.line(month_x, month_y + 26, month_x + 210, month_y + 26)
    c.line(month_x + 105, month_y, month_x + 105, month_y + 26)

    t_right(f"الشهــــــــــــــر: {data.get('month', '')}", month_x + 200, month_y + 34, 9)
    t_right(f"رقم الظرف: {data.get('envelope', '')}", month_x + 200, month_y + 9, 8)
    t_right(f"التسلسل: {data.get('serial', '')}", month_x + 95, month_y + 9, 8)

    # ================= الجدول الرئيسي =================

    table_x = 15
    table_y = 118
    row_h = 36
    data_rows = 4
    sub_h = 105
    group_h = 48

    columns = [
        ("ت", "no", 18),
        ("اسم المنتفع", "ben", 125),
        ("تاريخ المراجعة", "date", 82),

        ("أجور طبيب", "doctor", 56),
        ("العلاجات\n(الأدوية)", "meds", 58),
        ("الرنين\nالمفراس\nالايكو\nتخطيط\nالقلب", "mri", 55),
        ("تحاليل\nمختبريه", "lab", 56),
        ("نظارات\nطبية", "glasses", 40),
        ("أشعة\nوسونار", "xray", 40),
        ("معالجة\nالأسنان", "dental", 40),

        ("العمليات فوق الكبرى", "op_super", 68),
        ("العمليات\nالكبرى", "op_big", 44),
        ("العمليات\nالوسطى", "op_mid", 44),
        ("العمليات\nالصغرى", "op_small", 44),
        ("أمراض\nمستعصية", "chronic", 42),
    ]

    table_w = sum(col[2] for col in columns)
    table_top = table_y + row_h * data_rows + sub_h + group_h

    # مواقع الأعمدة من اليمين إلى اليسار
    col_pos = {}
    x_right = table_x + table_w

    for title, key, cw in columns:
        x_right -= cw
        col_pos[key] = (x_right, cw)

    # إطار الجدول
    rect(table_x, table_y, table_w, table_top - table_y)

    # رؤوس المجموعات العليا
    y_group = table_y + row_h * data_rows + sub_h

    # خلايا مفردة في اليمين
    for key in ["no", "ben", "date"]:
        x, cw = col_pos[key]
        rect(x, y_group, cw, group_h)
        rect(x, table_y + row_h * data_rows, cw, sub_h)

    # عنوان نوع الإجراء الطبي
    med_keys = ["doctor", "meds", "mri", "lab", "glasses", "xray", "dental"]
    med_x = min(col_pos[k][0] for k in med_keys)
    med_w = sum(col_pos[k][1] for k in med_keys)
    rect(med_x, y_group, med_w, group_h)
    t_center("نوع الإجراء الطبي", med_x + med_w / 2, y_group + 18, 12)

    # عنوان نوع العملية
    op_keys = ["op_super", "op_big", "op_mid", "op_small", "chronic"]
    op_x = min(col_pos[k][0] for k in op_keys)
    op_w = sum(col_pos[k][1] for k in op_keys)
    rect(op_x, y_group, op_w, group_h)
    t_center("نوع العملية", op_x + op_w / 2, y_group + 18, 12)

    # عناوين الأعمدة التفصيلية
    y_sub = table_y + row_h * data_rows

    for title, key, cw in columns:
        x, cw = col_pos[key]
        rect(x, y_sub, cw, sub_h)

        if key == "no":
            t_center("ت", x + cw / 2, y_sub + sub_h - 28, 12)
        elif key == "ben":
            t_center("اسم المنتفع", x + cw / 2, y_sub + 55, 12)
        elif key == "date":
            t_center("تاريخ المراجعة", x + cw / 2, y_sub + 55, 11)
        else:
            lines_center(title, x + cw / 2, y_sub + sub_h - 25, 7, 14)

    # صفوف البيانات
    for i in range(data_rows):
        yrow = table_y + row_h * (data_rows - 1 - i)

        for title, key, cw in columns:
            x, cw = col_pos[key]
            rect(x, yrow, cw, row_h)

        t_center(str(i + 1), col_pos["no"][0] + col_pos["no"][1] / 2, yrow + 13, 8)

    # خريطة الإجراءات إلى أعمدة PDF
    proc_map = {
        "أجور طبيب": "doctor",

        "الادوية (العلاجات)": "meds",
        "العلاجات الأدوية": "meds",
        "الأدوية": "meds",

        "والايكو والمفراس الرنين": "mri",
        "الرنين والمفراس": "mri",
        "الإيكو": "mri",
        "الايكو": "mri",
        "القلب تخطيط": "mri",
        "تخطيط القلب": "mri",

        "مختبرية تحاليل": "lab",
        "تحاليل مختبرية": "lab",

        "طبية نظارات": "glasses",
        "نظارات طبية": "glasses",

        "وسونار اشعة": "xray",
        "أشعة وسونار": "xray",
        "اشعة وسونار": "xray",

        "الاسنان معالجة": "dental",
        "معالجة الأسنان": "dental",

        "الكبرى فوق العمليات": "op_super",
        "العمليات فوق الكبرى": "op_super",

        "الكبرى العمليات": "op_big",
        "العمليات الكبرى": "op_big",

        "الوسطى العمليات": "op_mid",
        "العمليات الوسطى": "op_mid",

        "الصغرى العمليات": "op_small",
        "العمليات الصغرى": "op_small",

        "مستعصية امراض": "chronic",
        "أمراض مستعصية": "chronic",
    }

    # تعبئة بيانات المراجعات
    for i in range(min(4, len(data.get("reviews", [])))):
        r = data["reviews"][i]
        yrow = table_y + row_h * (data_rows - 1 - i)

        # اسم المنتفع
        x, cw = col_pos["ben"]
        t_right(r.get("ben", ""), x + cw - 5, yrow + 13, 8)

        # تاريخ المراجعة
        x, cw = col_pos["date"]
        t_center(r.get("date", ""), x + cw / 2, yrow + 13, 8)

        # أجور الطبيب من الحقل المستقل
        if r.get("doctor_fee", ""):
            x, cw = col_pos["doctor"]
            t_center(r.get("doctor_fee", ""), x + cw / 2, yrow + 13, 8)

        # الإجراءات الأربعة + المبالغ
        for proc, amount in zip(r.get("procedures", []), r.get("amounts", [])):
            key = proc_map.get(proc)
            if not key:
                continue

            x, cw = col_pos[key]
            if amount:
                t_center(amount, x + cw / 2, yrow + 13, 8)

    # اسم وتوقيع المخول
    rect(w - 250, 82, 235, 26)
    t_right("اسم وتوقيع المخول :", w - 25, 91, 9)

    # التواقيع
    t_center("العضو", w - 130, 35, 8)
    t_center("العضو", w - 315, 35, 8)
    t_center("العضو", w - 500, 35, 8)
    t_center("رئيس اللجنة", w - 690, 35, 8)

    c.save()
    return path


@app.route("/")
def index():
    return render_template(
        "index.html",
        today=str(date.today()),
        procedures=PROCEDURES
    )


@app.route("/generate", methods=["POST"])
def generate():
    name = request.form.get("name", "").strip()
    if not name:
        flash("يرجى كتابة اسم الموظف أولاً")
        return redirect(url_for("index"))

    reviews = []
    for i in range(1, 5):
        procedures = []
        amounts = []
        for j in range(1, 5):
            procedures.append(request.form.get(f"proc_{i}_{j}", "").strip())
            amounts.append(request.form.get(f"amount_{i}_{j}", "").strip())

        reviews.append({
            "ben": request.form.get(f"ben_{i}", "").strip(),
            "date": request.form.get(f"date_{i}", "").strip(),
            "doctor_fee": request.form.get(f"doctor_fee_{i}", "").strip(),
            "procedures": procedures,
            "amounts": amounts,
        })

    data = {
        "name": name,
        "emp": request.form.get("emp", "").strip(),
        "phone": request.form.get("phone", "").strip(),
        "section": request.form.get("section", "").strip(),
        "date": request.form.get("date", "").strip(),
        "marital": request.form.get("marital", "").strip(),
        "month": request.form.get("month", "").strip(),
        "envelope": request.form.get("envelope", "").strip(),
        "serial": request.form.get("serial", "").strip(),
        "review_count": request.form.get("review_count", "").strip(),
        "reviews": reviews,
    }

    pdf_path = generate_pdf(data)
    return send_file(pdf_path, as_attachment=True)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
