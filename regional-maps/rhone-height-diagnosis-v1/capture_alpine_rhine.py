"""Read a complete bounded Swiss upper-Rhine reference into a NEW directory."""
import argparse
import datetime
import hashlib
import json
from pathlib import Path
import urllib.parse
import urllib.request


def capture(output):
    if output.exists():raise ValueError('Existing acquisition/evidence must be preserved')
    output.mkdir(parents=True)
    bbox=[8.6,46.5,9.8,47.55];features={};receipts=[]
    for page in range(40):
        params={'geometry':','.join(map(str,bbox)),'layers':'all:ch.swisstopo.vec200-hydrography',
                'geometryType':'esriGeometryEnvelope','tolerance':'0','returnGeometry':'true',
                'geometryFormat':'geojson','sr':'4326','limit':'200','lang':'en','offset':str(page*200)}
        url='https://api3.geo.admin.ch/rest/services/ech/MapServer/identify?'+urllib.parse.urlencode(params)
        request=urllib.request.Request(url,headers={'User-Agent':'DLVA-bounded-readonly-geography/1.0'})
        with urllib.request.urlopen(request,timeout=25) as response:
            raw=response.read();status=response.status
            headers={k:response.headers[k] for k in ['content-type','date','last-modified','etag'] if k in response.headers}
        if status!=200:raise ValueError('Unexpected reference response status')
        rows=json.loads(raw)['results']
        name=f'page-{page:02d}.json';(output/name).write_bytes(raw)
        receipt={'page':page,'path':name,'url':url,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'rows':len(rows),'headers':headers}
        (output/f'page-{page:02d}.receipt.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8',newline='\n')
        receipts.append(receipt)
        for row in rows:
            key=(row['layerBodId'],str(row['featureId']))
            if key in features and features[key]!=row:raise ValueError('Feature changed during pagination')
            features[key]=row
        if len(rows)<200:break
    else:raise ValueError('Acquisition cap reached without exhausted page; NOT COMPLETE')
    selected=[row for row in features.values() if row.get('properties',{}).get('name','').strip() in ['Rhein','Vorderrhein']
              and row['properties'].get('hoc')=='Natural' and row['geometry']['type']=='LineString']
    if not selected:raise ValueError('Named natural Rhine selection empty; preserve pages and investigate')
    result={'source':'Swiss federal swissTLMRegio hydrography','description_url':'https://www.swisstopo.admin.ch/en/landscape-model-swisstlmregio',
            'API_documentation':'https://docs.geo.admin.ch/access-data/identify-features.html','attribution':'©swisstopo',
            'captured_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'bbox':bbox,'acquisition_complete':True,
            'receipt_paths':[f'page-{i:02d}.receipt.json' for i in range(len(receipts))],
            'selected_names':['Rhein','Vorderrhein'],'selected_features':len(selected),'raw_unique_features':len(features),
            'name_counts':{name:sum(row['properties']['name'].strip()==name for row in selected) for name in ['Rhein','Vorderrhein']},
            'geometry_limit':'Complete bounded named-natural selection; do not connect separate lines or infer medieval channels or ownership.',
            'features':selected}
    (output/'SELECTED.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    return {'pages':len(receipts),'unique_features':len(features),'selected':len(selected),'name_counts':result['name_counts'],'complete':True}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True,type=Path)
    a=p.parse_args();print(json.dumps(capture(a.output.resolve()),indent=2))
