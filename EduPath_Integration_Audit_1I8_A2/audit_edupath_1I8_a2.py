#!/usr/bin/env python3
"""EduPath 1I8: non-destructive frontend integration audit."""
import argparse,json,re,subprocess,datetime,sys,shutil
from pathlib import Path
from html.parser import HTMLParser
REQUIRED=[
 ("Learning Analytics","js/eaut_learning_analytics_v1.js"),
 ("Skill Overview","js/eaut_skill_overview_v1.js"),
 ("Skill Gap","js/eaut_skill_gap_v1.js"),
 ("Recommendations","js/eaut_learning_recommendations_v1.js"),
]
class Assets(HTMLParser):
 def __init__(self):super().__init__();self.refs=[]
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if tag=="script" and a.get("src"):self.refs.append(("js",a["src"]))
  if tag=="link" and a.get("rel","").lower()=="stylesheet" and a.get("href"):self.refs.append(("css",a["href"]))
def main():
 p=argparse.ArgumentParser()
 p.add_argument("--root",default=r"D:\EduPath_AI")
 p.add_argument("--output",default=None)
 a=p.parse_args()
 root=Path(a.root);front=root/"07_Frontend";html=front/"eaut.html"
 checks=[]
 def check(name,ok,details):checks.append(dict(name=name,status="PASS" if ok else "FAIL",details=details))
 def skip(name,details):checks.append(dict(name=name,status="SKIP",details=details))
 if not html.is_file():
  print("FAIL: eaut.html not found:",html);return 2
 source=html.read_text(encoding="utf-8-sig")
 parser=Assets();parser.feed(source)
 local=[]
 for kind,ref in parser.refs:
  clean=ref.split("?")[0].split("#")[0].strip()
  if not clean or clean.startswith(("http:","https:","//","data:","/")):continue
  local.append((kind,clean))
 from collections import Counter
 counts=Counter(ref for _,ref in local)
 duplicates=[name for name,count in counts.items() if count>1]
 check("No duplicated asset references",not duplicates,duplicates or "No duplicates")
 missing=[ref for _,ref in local if not (front/ref).is_file()]
 check("All local assets exist",not missing,missing or f"{len(local)} local asset references found")
 for title,asset in REQUIRED:
  matches=[i for i,(_,ref) in enumerate(local) if ref==asset]
  check(title+" installed",len(matches)==1 and (front/asset).is_file(),f"references={len(matches)}, file_exists={(front/asset).is_file()}")
 js_order=[ref for kind,ref in local if kind=="js"]
 required_order=[asset for _,asset in REQUIRED]
 present=[x for x in js_order if x in required_order]
 check("Module loading order",present==required_order,f"Found order: {present}")
 css_required=["css/eaut_skill_overview_v1.css","css/eaut_skill_gap_v1.css","css/eaut_learning_recommendations_v1.css"]
 for asset in css_required:
  check(asset,len([1 for kind,ref in local if kind=="css" and ref==asset])==1 and (front/asset).is_file(),"CSS reference and file")
 node=shutil.which("node")
 if node:
  for asset in required_order:
   f=front/asset
   if f.is_file():
    result=subprocess.run([node,"--check",str(f)],capture_output=True,text=True)
    check("JavaScript syntax: "+asset,result.returncode==0,(result.stderr or "node --check PASS").strip()[:400])
 else:skip("JavaScript syntax validation","Node.js unavailable; syntax NOT verified. Install Node.js later for full audit.")
 report={"tool":"EDUPATH_1I8_INTEGRATION_AUDIT","timestamp":datetime.datetime.now().astimezone().isoformat(),"root":str(root),"summary":{"passed":sum(c["status"]=="PASS" for c in checks),"failed":sum(c["status"]=="FAIL" for c in checks),"skipped":sum(c["status"]=="SKIP" for c in checks)},"checks":checks,"note":"Static audit only. Browser interaction, theme, roadmap syncing and responsiveness require separate manual verification. No project files were modified."}
 dest=Path(a.output) if a.output else Path.cwd()/"edupath_1i8_audit_report.json"
 dest.parent.mkdir(parents=True,exist_ok=True);dest.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
 for c in checks:print(f'[{c["status"]}] {c["name"]}: {c["details"]}')
 print("REPORT:",dest)
 print("RESULT:","AUDIT FAIL" if report["summary"]["failed"] else "AUDIT PARTIAL PASS (syntax not checked)" if report["summary"]["skipped"] else "AUDIT PASS")
 return 0 if report["summary"]["failed"]==0 else 1
if __name__=="__main__":sys.exit(main())
