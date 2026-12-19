#!/usr/bin/env python3
"""EduPath 1I8.D: read-only verified frontend release snapshot."""
import argparse,datetime,hashlib,json,sys,zipfile
from pathlib import Path
def sha(data):return hashlib.sha256(data).hexdigest()
def main():
 p=argparse.ArgumentParser()
 p.add_argument("--root",default=r"D:\EduPath_AI")
 p.add_argument("--output",default=None)
 a=p.parse_args()
 root=Path(a.root);front=root/"07_Frontend"
 if not (front/"eaut.html").is_file():
  print("FAIL: 07_Frontend/eaut.html not found");return 2
 files=sorted((x for x in front.rglob("*") if x.is_file()),key=lambda x:x.relative_to(root).as_posix())
 if not files:print("FAIL: empty frontend");return 2
 dest=Path(a.output) if a.output else root/"99_Backups"/("EDUPATH_1I8D_"+datetime.datetime.now().strftime("%Y%m%d_%H%M%S")+".zip")
 dest.parent.mkdir(parents=True,exist_ok=True)
 if dest.exists():print("STOP: backup already exists, choose another --output");return 2
 if dest.is_relative_to(front):
  print("STOP: backup destination cannot be inside 07_Frontend");return 2
 manifest={"checkpoint":"EDUPATH_1I8D_RELEASE","created_at":datetime.datetime.now().astimezone().isoformat(),"source_root":str(root),"files":[]}
 try:
  with zipfile.ZipFile(dest,"x",zipfile.ZIP_DEFLATED,compresslevel=6,allowZip64=True) as z:
   for f in files:
    name=f.relative_to(root).as_posix()
    data=f.read_bytes()
    z.writestr(name,data)
    manifest["files"].append({"path":name,"size":len(data),"sha256":sha(data)})
   z.writestr("EDUPATH_CHECKPOINT_MANIFEST.json",json.dumps(manifest,ensure_ascii=False,indent=2))
  with zipfile.ZipFile(dest,"r") as z:
   bad=z.testzip()
   if bad:raise RuntimeError("ZIP CRC failed: "+bad)
   for item in manifest["files"]:
    if sha(z.read(item["path"]))!=item["sha256"]:raise RuntimeError("SHA256 mismatch: "+item["path"])
 except Exception as e:
  print("FAIL:",e)
  if dest.exists():dest.unlink()
  return 1
 print("CHECKPOINT PASS")
 print("FILES:",len(files))
 print("BYTES:",sum(x["size"] for x in manifest["files"]))
 print("ARCHIVE:",dest)
 print("INTEGRITY: ZIP CRC + SHA256 PASS")
 print("SOURCE MODIFIED: NO")
 return 0
if __name__=="__main__":sys.exit(main())
