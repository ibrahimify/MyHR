"""Exports of synthetic review results, without querying personnel data."""
import csv
from io import BytesIO, StringIO
from xml.sax.saxutils import escape


def report_rows(result):
    scenario = result['scenario']
    yield ['MyHR synthetic anomaly-review report']
    yield ['Human review only; development demonstration, not locked-holdout evidence']
    for key in ('scenario_id', 'population', 'mechanism', 'rare_pattern', 'dataset_seed', 'split_seed', 'model_seed'):
        yield [key, scenario[key]]
    yield ['Model trees', result['model_estimators']]
    yield ['Nominal review capacity', result['review_budget_fraction']]
    yield []
    yield ['METHOD COMPARISON']
    keys = ['representation','evaluation_count','review_count','true_positives','false_positives','false_negatives','recall','precision','average_precision','rare_legitimate_flagged','rare_legitimate_count']
    yield keys
    for item in result['comparisons']: yield [item[key] for key in keys]
    yield []
    yield ['REVIEW QUEUE']
    keys = ['employee_id','source','employment_track','reason_code','anomaly_score','priority']
    yield keys
    for item in result['queue']: yield [item[key] for key in keys]
    yield []
    yield ['SYNTHETIC EVALUATION ONLY']
    yield ['employee_id','truth_category','generated_labels','policy_matched_flagged']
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
    output = BytesIO(); styles = getSampleStyleSheet(); story = []
    for row in report_rows(result):
        if not row:
            story.append(Spacer(1, 8)); continue
        line = '  |  '.join(escape(str(value if value is not None else '—')) for value in row)
        story.append(Paragraph(line, styles['BodyText']))
        story.append(Spacer(1, 3))
    SimpleDocTemplate(output, pagesize=landscape(A4), title='MyHR synthetic anomaly-review report').build(story)
    return output.getvalue()
