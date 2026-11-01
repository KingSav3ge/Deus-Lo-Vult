"""Capture the predeclared GLO90 tile set; preserve prior files and exact receipts."""
import concurrent.futures
import datetime
import hashlib
import json
from pathlib import Path
import urllib.request

HERE=Path(__file__).resolve().parent


def capture():
    folder=HERE/'inputs/cog';folder.mkdir(exist_ok=True)
    def one(key):
        lat,lon=key;name=f'N{lat:02d}-E{lon:03d}';file=folder/(name+'.tif');receipt=folder/(name+'.receipt.json')
        if file.exists():
            r=json.loads(receipt.read_text(encoding='utf-8'));raw=file.read_bytes()
            if hashlib.sha256(raw).hexdigest()!=r['sha256']:raise ValueError('Preserve mismatched existing reference '+name)
            return name,len(raw),'preserved'
        stem=f'Copernicus_DSM_COG_30_N{lat:02d}_00_E{lon:03d}_00_DEM'
        url=f'https://copernicus-dem-90m.s3.amazonaws.com/{stem}/{stem}.tif'
        with urllib.request.urlopen(url,timeout=45) as response:
            raw=response.read();status=response.status
            headers={k:response.headers[k] for k in ['etag','last-modified','content-type','content-length'] if k in response.headers}
        if status!=200 or raw[:2] not in [b'II',b'MM']:raise ValueError('Not the exact requested TIFF '+name)
        file.write_bytes(raw)
        receipt.write_text(json.dumps({'url':url,'status':status,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
                                       'headers':headers,'captured_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()},indent=2)+'\n',encoding='utf-8',newline='\n')
        return name,len(raw),'captured'
    keys=[(lat,lon) for lat in range(32,38) for lon in range(42,46)]
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        results=list(pool.map(one,keys))
    return {'tiles':len(results),'bytes':sum(r[1] for r in results),'results':results}


if __name__=='__main__':print(json.dumps(capture(),indent=2))
