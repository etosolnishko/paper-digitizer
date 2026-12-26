"""Source discovery and local panel triage. No model requests."""
from pathlib import Path
import json,sys
from controller import start,release,record
from sources import find

def route(source,plan,folder):
    folder.mkdir()
    p=json.loads(plan.read_text())
    if source.suffix.lower()=='.pdf' or p.get('doi'):
        try:
            info=find(p.get('doi') or str(source),folder/'sources')
            if any(f.get('sha256') for f in info['files']):
                if 'calculation' in p:
                    from aggregate import aggregate
                    return aggregate(folder/'sources',p,folder)
                from matching import export
                state=export(folder/'sources',p,folder)
                if state=='direct':return 'coordinates.csv'
                if state=='panel':return 'Panel matched. Check aggregation in match.json'
        except Exception as ex:
            (folder/'lookup_error.txt').write_text(str(ex))
            if 'calculation' in p:return 'Source review required'
    if "calculation" in p:return "Source review required"
    d=folder/'run'
    try:
        start(source,plan,d)
        release(source,d,Path('auto'))
        return 'run/coordinates.csv'
    except ValueError as ex:
        if d.exists():record(d,'review_requested',reason=str(ex))
        return 'Review required: '+str(ex)
if __name__=='__main__':print(route(*map(Path,sys.argv[1:])))
