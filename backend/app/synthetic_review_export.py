"""Exports of synthetic review results, without querying personnel data."""
import csv
from io import BytesIO, StringIO
from xml.sax.saxutils import escape
from src.core.i18n import get_language, is_rtl

LABELS = {
    'MyHR synthetic anomaly-review report': ('MyHR szintetikus anomáliajelentés', 'تقرير MyHR الاصطناعي لمراجعة الشذوذ'),
    'Human review only; development demonstration, not locked-holdout evidence': ('Kizárólag emberi ellenőrzésre; fejlesztési bemutató, nem a zárolt teszthalmaz bizonyítéka', 'للمراجعة البشرية فقط؛ عرض تطويري وليس دليلاً من مجموعة الاختبار المحجوزة والمقفلة'),
    'Model trees': ('Modellfák', 'أشجار النموذج'),
    'Nominal review capacity': ('Névleges ellenőrzési kapacitás', 'سعة المراجعة الاسمية'),
    'METHOD COMPARISON': ('MÓDSZEREK ÖSSZEHASONLÍTÁSA', 'مقارنة الطرق'),
    'REVIEW QUEUE': ('ELLENŐRZÉSI SOR', 'قائمة المراجعة'),
    'SYNTHETIC EVALUATION ONLY': ('KIZÁRÓLAG SZINTETIKUS ÉRTÉKELÉS', 'تقييم اصطناعي فقط'),
    'scenario_id': ('Forgatókönyv-azonosító', 'معرف السيناريو'),
    'population': ('Populáció', 'المجتمع'), 'mechanism': ('Mechanizmus', 'الآلية'),
    'rare_pattern': ('Ritka minta', 'النمط النادر'),
    'dataset_seed': ('Adathalmaz kezdőértéke', 'بذرة مجموعة البيانات'),
    'split_seed': ('Felosztás kezdőértéke', 'بذرة التقسيم'),
    'model_seed': ('Modell kezdőértéke', 'بذرة النموذج'),
    'representation': ('Adatjellemzők', 'التمثيل'),
    'evaluation_count': ('Értékelt rekordok', 'السجلات المقيمة'),
    'review_count': ('Ellenőrzött rekordok', 'السجلات المراجعة'),
    'true_positives': ('Valós pozitívak', 'الإيجابيات الصحيحة'),
    'false_positives': ('Téves pozitívak', 'الإيجابيات الخاطئة'),
    'false_negatives': ('Téves negatívak', 'السلبيات الخاطئة'),
    'recall': ('Recall', 'الاستدعاء'), 'precision': ('Precizitás', 'الدقة'),
    'average_precision': ('Átlagos precizitás', 'متوسط الدقة'),
    'rare_legitimate_flagged': ('Megjelölt ritka, szabályos esetek', 'الحالات النادرة المشروعة المميزة'),
    'rare_legitimate_count': ('Ritka, szabályos esetek száma', 'عدد الحالات النادرة المشروعة'),
    'employee_id': ('Munkavállalói azonosító', 'معرف الموظف'),
    'source': ('Forrás', 'المصدر'), 'employment_track': ('Foglalkoztatási pálya', 'مسار التوظيف'),
    'reason_code': ('Indokkód', 'رمز السبب'), 'anomaly_score': ('Anomáliaérték', 'درجة الشذوذ'),
    'priority': ('Prioritás', 'الأولوية'), 'truth_category': ('Szintetikus kategória', 'الفئة الاصطناعية'),
    'generated_labels': ('Generált címkék', 'التسميات المولدة'),
    'policy_matched_flagged': ('Szabályhoz illesztett jelzés', 'العلامة المطابقة للسياسة'),
}


def label(value):
    language = get_language()
    if language == 'en' or value not in LABELS:
        return value
    return LABELS[value][0 if language == 'hu' else 1]


def report_rows(result):
    scenario = result['scenario']
    yield [label('MyHR synthetic anomaly-review report')]
    yield [label('Human review only; development demonstration, not locked-holdout evidence')]
    for key in ('scenario_id', 'population', 'mechanism', 'rare_pattern', 'dataset_seed', 'split_seed', 'model_seed'):
        yield [label(key), scenario[key]]
    yield [label('Model trees'), result['model_estimators']]
    yield [label('Nominal review capacity'), result['review_budget_fraction']]
    yield []
    yield [label('METHOD COMPARISON')]
    keys = ['representation','evaluation_count','review_count','true_positives','false_positives','false_negatives','recall','precision','average_precision','rare_legitimate_flagged','rare_legitimate_count']
    yield [label(key) for key in keys]
    for item in result['comparisons']: yield [item[key] for key in keys]
    yield []
    yield [label('REVIEW QUEUE')]
    keys = ['employee_id','source','employment_track','reason_code','anomaly_score','priority']
    yield [label(key) for key in keys]
    for item in result['queue']: yield [item[key] for key in keys]
    yield []
    yield [label('SYNTHETIC EVALUATION ONLY')]
    yield [label(key) for key in ['employee_id','truth_category','generated_labels','policy_matched_flagged']]
    for item in result['truth_cases']:
        yield [item['employee_id'],item['category'],'|'.join(item['labels']),item['policy_matched_flagged']]


def csv_report(result):
    output = StringIO(newline=''); writer = csv.writer(output)
    def safe(value):
        if value is None: return ''
        text = str(value)
        return "'" + text if text.lstrip().startswith(('=', '+', '-', '@')) or text.startswith(('\t','\r','\n')) else text
    for row in report_rows(result): writer.writerow([safe(value) for value in row])
    return '\ufeff' + output.getvalue()


def pdf_report(result):
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
    from src.services.audit_pdf import fonts, visible_text, visual_line, runs
    from src.services.web_reporting_service import RTLText
    output = BytesIO(); styles = getSampleStyleSheet(); story = []
    fonts()
    styles['BodyText'].fontName = 'AuditLatin'
    styles['BodyText'].wordWrap = 'CJK'
    for row in report_rows(result):
        if not row:
            story.append(Spacer(1, 8)); continue
        line = '  |  '.join(str(value if value is not None else '-') for value in row)
        if is_rtl():
            story.append(RTLText(line, styles['BodyText']))
        else:
            markup = ''.join(f'<font name="{name}">{escape(text)}</font>' for name, text in runs(visible_text(visual_line(visible_text(line)))))
            story.append(Paragraph(markup, styles['BodyText']))
        story.append(Spacer(1, 3))
    SimpleDocTemplate(output, pagesize=landscape(A4), title=label('MyHR synthetic anomaly-review report')).build(story)
    return output.getvalue()
