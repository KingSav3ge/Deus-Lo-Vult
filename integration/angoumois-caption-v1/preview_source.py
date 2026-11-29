"""Preview the exact two source mirrors and their overlay manifest, read-only."""
import argparse
import hashlib
import json
from pathlib import Path
import runpy


MAIN = "6e9a6746c31a2b1b10aa984fa0cb4ba28b7ed1a4"
SCOPE = {"key":"Angoumois_Province","before":"Angoumois_Province","after":"Angoumois",
         "line":3579,"value_offset":341338,"terminator":"0a00"}
CONTROLS = [{"key":key,"line":line,"value":key}
            for key,line in (("Angouleme",3580),("Perigord_Province",3587),("Perigueux",3588))]
BASE = "imperial_campaign_regions_and_settlement_names.txt"
PATHS = ("data/text/" + BASE, "data/text/english/" + BASE)
RECEIVER = {
    "before":{"bytes":488120,"sha256":"f4129d4b8a0b01ab1cac2ee5b4e3be327e794ac3241e5e99b9bac33cb6faec0e",
              "git_blob_sha1":"ea886bdc3f9837e3b1270b03487297abd0861807"},
    "after":{"bytes":488102,"sha256":"1cfe3475d36e34588208af50afe1fcb998acfe0454a224b35f7993ebabced013",
             "git_blob_sha1":"fe92a17fd75449fa24b72a3c6e022a8407a1d524"}
}
MANIFEST = {
    "before":"eac870213014f574743d275e1279eb8a3780e6c91de0ba3d2dfaa2bee9f938ca",
    "after":"a2907b412626edb6515da6c59c88737ca42554084285e84e834b62ca5d8f9c4c"
}


def read_exact(root, relative):
    path = root / relative
    if path.resolve(strict=True) != path or not path.is_file():
        raise ValueError(f"Expected ordinary source path: {path}")
    return path.read_bytes()


def manifest_edit(body, *, inverse=False):
    a, b = ("after", "before") if inverse else ("before", "after")
    if hashlib.sha256(body).hexdigest() != MANIFEST[a]:
        raise ValueError("Overlay manifest preimage differs")
    for size_at, sha_at in ((3785,3811),(4906,4932)):
        for offset,field in ((size_at,"bytes"),(sha_at,"sha256")):
            old = str(RECEIVER[a][field]).encode("ascii")
            new = str(RECEIVER[b][field]).encode("ascii")
            if len(old)!=len(new) or body[offset:offset+len(old)]!=old:
                raise ValueError("Manifest field preimage differs")
            body=body[:offset]+new+body[offset+len(old):]
    if hashlib.sha256(body).hexdigest()!=MANIFEST[b]:
        raise ValueError("Overlay manifest postimage differs")
    return body


def preview(root, helper, *, outputs=None):
    for name, expected in (("replay.py","4b2f3e4a7b52ba202ec590be4d176203cdf3f36c7cda62f66379c818665a4ba6"),
                           ("PINS.json","2e0dc2166a19fee175deaecd1b31dc1da7e326c8c8a54f1627b6a75d8b17676d")):
        if hashlib.sha256(read_exact(helper,name)).hexdigest()!=expected:
            raise ValueError(f"Reviewed Devon source helper differs: {name}")
    devon=runpy.run_path(str(helper/"replay.py"))
    mirrors={}
    for name in PATHS:
        relative="runtime-overlay/files/"+name
        before=read_exact(root,relative)
        after=devon["verify_receiver"](before,RECEIVER,SCOPE,CONTROLS)
        inverse=devon["verify_receiver"](after,RECEIVER,SCOPE,CONTROLS,inverse=True)
        a=before.decode("utf-16").splitlines(keepends=True)
        b=after.decode("utf-16").splitlines(keepends=True)
        differences=[line for line,(old,new) in enumerate(zip(a,b,strict=True),1) if old!=new]
        if inverse!=before or differences!=[SCOPE["line"]]:
            raise ValueError("Scope or inverse differs")
        if outputs is not None:
            outputs[relative] = after
        mirrors[relative] = {**RECEIVER,"changed_rows":differences,"inverse":devon["pin"](inverse)}
    source=read_exact(root,"runtime-overlay/OVERLAY.json")
    after=manifest_edit(source)
    if manifest_edit(after,inverse=True)!=source:
        raise ValueError("Manifest inverse differs")
    expected=json.loads(source)
    for name in PATHS:
        expected["files"][name]={key:RECEIVER["after"][key] for key in ("bytes","sha256")}
    if json.loads(after)!=expected:
        raise ValueError("Manifest changed outside the two mirror entries")
    if outputs is not None:
        outputs["runtime-overlay/OVERLAY.json"] = after
    return {"status":"PASS_SOURCE_ONLY","main":MAIN,"scope":SCOPE,"controls":CONTROLS,
            "mirrors":mirrors,"overlay_manifest":{**MANIFEST,"inverse":MANIFEST["before"]}}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source",type=Path)
    parser.add_argument("--helper",type=Path)
    args=parser.parse_args()
    root=args.source.resolve(strict=True)
    helper=args.helper.resolve(strict=True) if args.helper else root/"integration/devon-caption-v1"
    try:
        result=preview(root,helper)
    except (OSError,ValueError) as error:
        parser.exit(1,f"REFUSED: {error}\n")
    print(json.dumps(result,indent=2,sort_keys=True))

