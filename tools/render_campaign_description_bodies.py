"""Merge authored bodies into a selected UTF-16 source, preserving every other byte."""
import argparse,hashlib,json,re
from pathlib import Path

def render(input_path,packet_path,output):
    input_path,packet_path,output=map(lambda p:Path(p).resolve(),[input_path,packet_path,output])
    if output in {input_path,packet_path} or output.exists():raise ValueError('new output path required')
    raw=input_path.read_bytes()
    if not raw.startswith(b'\xff\xfe'):raise ValueError('expected existing UTF-16LE source')
    original=raw[2:].decode('utf-16-le');text=original
    packet=json.loads(packet_path.read_text(encoding='utf-8'));seen=set();preimages={}
    for row in packet['descriptions']:
        key=row['localization_key'];body=row['body']
        if key in seen or not key.startswith('IMPERIAL_CAMPAIGN_') or not key.endswith('_DESCR'):raise ValueError('unique description keys required')
        if not body.strip() or any(c in body for c in '{}\x00\r'):raise ValueError('invalid body text')
        seen.add(key)
        pattern=re.compile(r'(?m)(^\{'+re.escape(key)+r'\}[ \t]*)([^\r\n]*)')
        matches=list(pattern.finditer(text))
        if len(matches)!=1:raise ValueError('missing/duplicate target: '+key)
        preimages[key]=matches[0].group(2)
        text=pattern.sub(lambda m:m.group(1)+body.replace('\n',r'\n'),text)
    restored=text
    for key,value in preimages.items():
        pattern=re.compile(r'(?m)(^\{'+re.escape(key)+r'\}[ \t]*)([^\r\n]*)')
        restored=pattern.sub(lambda m:m.group(1)+value,restored)
    if restored!=original:raise ValueError('unrelated localization changed')
    result=b'\xff\xfe'+text.encode('utf-16-le')
    output.parent.mkdir(parents=True,exist_ok=True)
    with output.open('xb') as f:f.write(result)
    return {'descriptions':len(seen),'input_sha256':hashlib.sha256(raw).hexdigest(),
        'output_sha256':hashlib.sha256(result).hexdigest(),'all_other_bytes_preserved':True,
        'input_overwritten':False,'strings_bin_compiled':False,'native_activated':False}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',type=Path,required=True);p.add_argument('--packet',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    print(json.dumps(render(a.input,a.packet,a.output)))
