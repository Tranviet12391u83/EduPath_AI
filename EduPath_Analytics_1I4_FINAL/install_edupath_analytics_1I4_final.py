from pathlib import Path
import argparse, shutil, datetime, sys

p=argparse.ArgumentParser(description='EduPath Learning Analytics 1I4 final - safe installer')
p.add_argument('--root',default=r'D:\EduPath_AI')
p.add_argument('--dry-run',action='store_true')
a=p.parse_args()
base=Path(__file__).resolve().parent
root=Path(a.root)
front=root/'07_Frontend'
files=[('js','eaut_learning_analytics_v1.js'),('css','eaut_learning_analytics_v1.css')]
html=front/'eaut.html'
if not html.is_file():
    print('RESULT: FAIL - missing 07_Frontend/eaut.html');sys.exit(2)
page=html.read_text(encoding='utf-8')
for sub,name in files:
    if not (front/sub/name).is_file() or not (base/sub/name).is_file():
        print('RESULT: FAIL - missing source or target',sub,name);sys.exit(2)
    if f'{sub}/{name}' not in page:
        print('RESULT: FAIL - HTML does not reference',sub,name);sys.exit(2)
changed=[(front/sub/name,base/sub/name) for sub,name in files if (front/sub/name).read_bytes() != (base/sub/name).read_bytes()]
print('FILES TO UPDATE:',len(changed))
if a.dry_run:
    print('RESULT: DRY-RUN PASS');sys.exit(0)
if not changed:
    print('RESULT: INSTALL PASS (already installed)');sys.exit(0)
backup=root/'99_Backups'/('EDUPATH_ANALYTICS_1I4_FINAL_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'))
backup.mkdir(parents=True,exist_ok=False)
for dst,src in changed:
    shutil.copy2(dst,backup/dst.name)
for dst,src in changed:
    shutil.copy2(src,dst)
print('BACKUP:',backup)
print('RESULT: INSTALL PASS')
