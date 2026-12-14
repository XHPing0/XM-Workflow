"""Use a console parent to run every check in a fresh copy of XM's local Python."""
from pathlib import Path
import sys, subprocess, argparse, os

root=Path(__file__).resolve().parents[1]
exe=Path(os.environ.get('XM_PYTHON', root.parent/'yolo/compile_env/python/python.exe')).resolve()
parser=argparse.ArgumentParser()
operation=parser.add_mutually_exclusive_group(required=True)
operation.add_argument('--rebuild',action='store_true',help='重新提取、离屏验证、渲染并检查')
operation.add_argument('--check',action='store_true',help='只读检查知识库、来源和文档')
operation.add_argument('--verify',action='store_true',help='附加复验场景、片段与内存剪贴板')
args=parser.parse_args()

def run(name,*opts):
    print('→',name,flush=True)
    result=subprocess.run([str(exe),'-X','utf8','-B','-I',str(root/name),*opts],
        cwd=root,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
        encoding='utf-8',errors='replace',timeout=150)
    print(result.stdout.strip(),flush=True)
    if result.returncode:
        raise SystemExit(result.returncode)

if not exe.is_file():
    parser.error('未找到 XM 项目 Python '+str(exe))
if args.rebuild:
    for script in ['probe','rules','scenarios','check_snippets','roundtrip']:
        run('tools/'+script+'.py')
    # These use only the standard library.
    for script in ['build','manual']:
        subprocess.run([sys.executable,'-X','utf8','-B',str(root/'tools'/(script+'.py'))],cwd=root,check=True)
run('tests/test_knowledge.py')
if args.verify:
    for name in ['scenarios','check_snippets','roundtrip']:
        run('tools/'+name+'.py','--check')

