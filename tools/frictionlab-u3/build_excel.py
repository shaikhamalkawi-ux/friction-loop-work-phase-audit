"""Create the two official U3 intake workbooks with artifact_tool."""
from pathlib import Path
import csv
from artifact_tool import Workbook, SpreadsheetFile
ROOT=Path(__file__).resolve().parent
out=ROOT/'templates';out.mkdir(exist_ok=True)
rows=list(csv.reader((ROOT/'training_example_600.csv').open(newline='')))
assert rows[0]==['x','f'] and len(rows)==601
for demo,name in [(False,'FrictionLab_Blank_Template.xlsx'),(True,'FrictionLab_Training_Example_600.xlsx')]:
    wb=Workbook.create();s=wb.worksheets.add('Data');g=wb.worksheets.add('Instructions')
    s.get_range('A:B').format.column_width=26
    s.get_range('A1:B1').values=[['x','f']]
    s.get_range('A1:B1').format={'fill':'#135B60','font':{'bold':True,'color':'#FFFFFF','size':12},'row_height':26,'horizontal_alignment':'center'}
    n=601 if demo else 21
    # Store example decimal tokens as text so an Excel round-trip need not truncate 17-digit source tokens.
    s.get_range(f'A2:B{n}').set_number_format('@')
    s.get_range(f'A2:B{n}').format.font.color='#145B87'
    s.get_range(f'A2:B{n}').format.row_height=19
    if demo:s.get_range('A2:B601').values=rows[1:]
    s.freeze_panes.freeze_rows(1)
    g.get_range('A:A').format.column_width=24;g.get_range('B:B').format.column_width=80
    g.get_range('A1:B1').merge();g.get_range('A1').values=[['FRICTIONLAB EASY | EXCEL INTAKE']];g.get_range('A1:B1').format={'fill':'#135B60','font':{'bold':True,'color':'#FFFFFF','size':14},'row_height':31}
    info=[['Workbook type','SYNTHETIC TRAINING EXAMPLE — 600 native pairs' if demo else 'BLANK INPUT TEMPLATE — enter your own complete record'],['1 | Enter values','Use the Data sheet. x = displacement; f = force. Keep these two headers in row 1.'],['2 | Keep native order','One record per workbook. Paste the original pairs as stored, from row 2 onward. No inserted points, hidden rows, blank gaps, or added closing row.'],['3 | Use values only','Finite decimal numbers or decimal text. Do not use formulas, merged cells, dates, units in cells, or extra data columns.'],['4 | Upload','Open FrictionLab Easy U3, select the XLSX, enter record ID and actual units, then preview.'],['5 | Confirm','Confirm native order, units and the intended numerical last-to-first closing edge. Verify access copy and download the result ZIP.'],['Training units','x: mm; f: N. Synthetic teaching units, not new measured data.' if demo else 'Enter your actual displacement and force units in the app; no automatic conversion.'],['Expected decision','600 → 4 native pairs for the supplied unchanged example. 1% terminal/cumulative work and 5% coordinate range checks.' if demo else 'No result is promised; the app may select fewer points, retain all, or stop without a certificate.'],['Precision','Example coordinates are decimal text to preserve source tokens. Excel numeric entries may have been rounded by Excel before import; checks refer to stored binary64 values.'],['Scope','Complete-record numerical polygon verification, not physical energy or calibration certification, not reduced acquisition. Keep the original workbook.'],['Arabic | التعليمات','ضع الإزاحة في x والقوة في f بالترتيب الأصلي دون فراغات. ارفع الملف في التطبيق وأدخل الوحدات. لا تحذف الأصل.']]
    g.get_range(f'A3:B{2+len(info)}').values=info;g.get_range(f'A3:B{2+len(info)}').format.wrap_text=True;g.get_range(f'A3:A{2+len(info)}').format.font.bold=True;g.get_range(f'A3:A{2+len(info)}').format.fill='#E7F0F1';g.get_range(f'A3:B{2+len(info)}').format.row_height=46
    print(name,wb.inspect({'kind':'table','range':'Data!A1:B6','include':'values,formulas','table_max_rows':6,'table_max_cols':2}).ndjson)
    print(wb.inspect({'kind':'match','search_term':'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A','options':{'use_regex':True,'max_results':20}}).ndjson)
    if demo:wb.render({'sheet_name':'Instructions','range':'A1:B13','scale':1}).save(str(ROOT/'evidence/excel_instructions_preview.png'));wb.render({'sheet_name':'Data','range':'A1:B12','scale':1}).save(str(ROOT/'evidence/excel_data_preview.png'))
    SpreadsheetFile.export_xlsx(wb).save(str(out/name))
