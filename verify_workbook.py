"""Read-only OOXML cached-value checks. Does not need Excel or any third party package."""
from pathlib import Path
from zipfile import ZipFile
import xml.etree.ElementTree as ET,json,math
ROOT=Path(__file__).resolve().parent
NS={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
def verify(root=ROOT):
    root=Path(root);expected=json.loads((root/'data/workbook_checks.json').read_text());path=root/'FIN360_Module6_Final_Master.xlsx'
    with ZipFile(path) as z:
        book=ET.fromstring(z.read('xl/workbook.xml'));sheets=book.findall('m:sheets/m:sheet',NS);rels=ET.fromstring(z.read('xl/_rels/workbook.xml.rels'));targets={r.attrib['Id']:r.attrib['Target'] for r in rels};mapping={}
        for sh in sheets:
            target=targets[sh.attrib['{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id']];target=target.lstrip('/') if target.startswith('/') else 'xl/'+target
            mapping[sh.attrib['name']]=ET.fromstring(z.read(target))
        formula_count=sum(len(sh.findall('.//m:f',NS)) for sh in mapping.values());errors=[(name,c.attrib.get('r')) for name,sh in mapping.items() for c in sh.findall('.//m:c',NS) if c.attrib.get('t')=='e'];assert not errors,errors
        cache={(name,c.attrib['r']):c.findtext('m:v',None,NS) for name,sh in mapping.items() for c in sh.findall('.//m:c',NS)}
        missing=[];fail=[]
        for name,cell,x in expected:
            v=cache.get((name,cell))
            if v is None or v=='':missing.append((name,cell));continue
            try:ok=math.isclose(float(v),x,abs_tol=1e-6,rel_tol=1e-9)
            except ValueError:ok=False
            if not ok:fail.append((name,cell,v,x))
        if fail:raise ValueError(f'Workbook cached mismatch: {fail[:10]}')
        if missing:raise ValueError(f'Missing workbook caches: {missing[:10]}')
    print(f'PASS: {len(sheets)} sheets | {formula_count} formulas | {len(expected)} cached comparisons | 0 stored formula errors')
    return len(sheets),formula_count,len(expected)
if __name__=='__main__':verify()
