from pathlib import Path
import argparse,shutil,datetime,sys
HERE=Path(__file__).resolve().parent
p=argparse.ArgumentParser()
p.add_argument("--root",default=r"D:\EduPath_AI")
p.add_argument("--dry-run",action="store_true")
a=p.parse_args()
root=Path(a.root)
front=root/"07_Frontend"
html=front/"eaut.html"
if not html.exists():
 print("STOP: missing 07_Frontend/eaut.html");sys.exit(2)
text=html.read_text(encoding="utf-8-sig")
if 'eaut_learning_analytics_v1.js' not in text:
 print("STOP: requires existing Learning Analytics");sys.exit(3)
links=[('css/eaut_skill_overview_v1.css','<link rel="stylesheet" href="css/eaut_skill_overview_v1.css">'),('js/eaut_skill_overview_v1.js','<script src="js/eaut_skill_overview_v1.js" defer></script>')]
changed=[]
for rel,tag in links:
 target=front/rel
 source=HERE/rel
 if target.exists() and target.read_bytes()!=source.read_bytes():
  print("STOP: existing file differs:",rel);sys.exit(4)
 if not target.exists():changed.append(rel)
 if tag not in text:
  if rel.startswith("css/"):text=text.replace("</head>",f"    {tag}\n</head>",1)
  else:text=text.replace("</body>",f"    {tag}\n</body>",1)
if a.dry_run:
 print("DRY RUN PASS; new files:",len(changed));sys.exit(0)
if text!=html.read_text(encoding="utf-8-sig"):
 backup=root/"99_Backups"/("EDUPATH_1I5_"+datetime.datetime.now().strftime("%Y%m%d_%H%M%S"))
 backup.mkdir(parents=True,exist_ok=True)
 shutil.copy2(html,backup/"eaut.html")
 print("BACKUP:",backup)
for rel in changed:
 target=front/rel;target.parent.mkdir(parents=True,exist_ok=True)
 shutil.copy2(HERE/rel,target)
html.write_text(text,encoding="utf-8")
print("INSTALL PASS; new files:",len(changed))
