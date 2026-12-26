"""Find supplements via DOI or PDF. Download only explicitly linked tabular files."""
import csv,hashlib,json,re,sys,urllib.parse as url,urllib.request as http
import xml.etree.ElementTree as ET
from pathlib import Path

def read(link):
    with http.urlopen(link,timeout=25) as r:
        b=r.read(40000001)
        if len(b)>40000000:raise ValueError('File over 40MB')
        return b

def identify(arg):
    if arg.lower().endswith('.pdf'):
        import pymupdf
        with pymupdf.open(arg) as d:
            text=d[0].get_text()
        ids=re.findall(r'10\.\d{4,9}/[-._;()/:a-zA-Z0-9]+',text)
        if not ids:raise ValueError('Supply DOI')
        arg=re.sub(r'(?i)^(10\.7554/elife\.\d+)\.\d+.*',r'\1',ids[0])
    doi=re.sub('^https?://(dx\\.)?doi.org/','',arg).rstrip('.,;)')
    if not re.fullmatch(r'10\.\d{4,9}/[-._;()/:a-zA-Z0-9]+',doi):raise ValueError('Invalid DOI')
    return doi

def find(arg,out):
    doi=identify(arg)
    out.mkdir(exist_ok=False)
    m=re.fullmatch(r'10.7554/elife\.(\d+)',doi,re.I)
    if m:
        n=m[1]
        base='https://cdn.elifesciences.org/articles/'+n+'/'
        link='https://raw.githubusercontent.com/elifesciences/elife-article-xml/master/articles/elife-'+n+'-v1.xml'
    else:
        api='https://www.ebi.ac.uk/europepmc/webservices/rest/'
        search=json.loads(read(api+'search?format=json&query='+url.quote('DOI:"'+doi+'"')))
        pmc=next(r['pmcid'] for r in search['resultList']['result'] if r.get('doi','').lower()==doi.lower() and 'pmcid' in r)
        link=api+pmc+'/fullTextXML'
        base='https://pmc.ncbi.nlm.nih.gov/articles/'+pmc+'/bin/'
    xml=read(link)
    root=ET.fromstring(xml)
    if doi.lower() not in [(e.text or '').lower() for e in root.iter('article-id')]:raise ValueError('DOI mismatch')
    log=dict(doi=doi,metadata=link,files=[],repositories=[])
    seen=set()
    for e in root.iter():
        ref=e.get('{http://www.w3.org/1999/xlink}href','')
        if not ref or ref in seen:continue
        seen.add(ref)
        if re.search(r'zenodo.org/|figshare.com/|osf.io/|datadryad.org/|10\.(5281|5061|6084)/',ref):
            log['repositories'].append(ref)
        if not re.fullmatch(r'[A-Za-z0-9_.-]+\.(csv|xlsx|tsv)',ref,re.I):continue
        item=dict(file=ref,url=base+ref)
        try:
            b=read(base+ref)
            if not b or b.lstrip().startswith(b'<'):raise ValueError('Not tabular')
            if ref.lower().endswith('.xlsx'):
                import openpyxl,io
                wb=openpyxl.load_workbook(io.BytesIO(b),read_only=True,data_only=True)
                item['sheets']=wb.sheetnames;wb.close()
            else:
                item['columns']=next(csv.reader(b.decode('utf-8-sig').splitlines(),delimiter='\t' if ref.endswith('.tsv') else ','))
            (out/ref).write_bytes(b)
            item['sha256']=hashlib.sha256(b).hexdigest()
        except Exception as ex:item['error']=str(ex)
        log['files'].append(item)
    (out/'manifest.json').write_text(json.dumps(log,indent=2))
    return log
if __name__=='__main__':print(json.dumps(find(sys.argv[1],Path(sys.argv[2])),indent=2))
