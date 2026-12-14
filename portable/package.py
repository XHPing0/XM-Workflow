"""Wrap an existing ready-to-use AF installation. Never modifies the installation."""
import argparse
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED

INTERNAL = 'AF工作流编辑器_免登录.exe'
ENTRY = 'XM工作流编辑器.exe'
NAME = 'XM工作流编辑器.zip'
HERE = Path(__file__).resolve().parent

def digest(f):
    with f.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()

def package(src, dest):
    required=[INTERNAL, 'AF工作流编辑器.exe', 'python311.dll', 'mainapp_src.bin', '免登录启动器/offline_start.py',
              '免登录启动器/canvas_undo.py','免登录启动器/breakpoint_debug.py','免登录启动器/number_parameters.py',
              '免登录启动器/runtime_debug.py','icons/软件图标.ico','mainapp/qml_canvas/Canvas.qml']
    for name in required:
        if not (src/name).is_file():
            raise FileNotFoundError(src/name)
    if dest.is_relative_to(src):
        raise ValueError('请把输出目录放在程序目录之外')
    dest.mkdir(exist_ok=True,parents=True)
    out=dest/NAME
    if out.exists():
        raise FileExistsError(out)
    files=[]
    for p in sorted(src.rglob('*')):
        if not p.is_file():
            continue
        rel=p.relative_to(src)
        if not p.resolve().is_relative_to(src):
            raise ValueError(rel)
        if rel.parts[0] in ('yolo','.git','dist','.af_analysis') or '__pycache__' in rel.parts:
            continue
        if len(rel.parts)==1 and (p.name.startswith('unins') or p.suffix.lower() not in ('.dll','.exe','.pyd','.bin')):
            continue
        if rel.parts[0]=='免登录启动器' and (len(rel.parts)!=2 or p.suffix!='.py' or p.name.startswith('test_')):
            continue
        if p.suffix.lower() in {'.log','.af','.jslz','.pyc','.ini','.db','.env'}:
            continue
        if rel.as_posix()=='免登录启动器/offline_start.py':
            p=HERE.parent/'AF工作流编辑器'/rel
            if 'XM工作流编辑器' not in p.read_text(encoding='utf-8-sig'):
                raise ValueError('窗口标题不匹配')
        files.append((p,rel))
    compiler=Path(os.environ['WINDIR'])/'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
    with tempfile.TemporaryDirectory(dir=dest) as d:
        temp=Path(d)
        starter=temp/ENTRY
        subprocess.run([str(compiler),'/nologo','/target:winexe','/platform:x64','/optimize+','/codepage:65001',
                        '/reference:System.Windows.Forms.dll','/win32icon:'+str(src/'icons/软件图标.ico'),
                        '/out:'+str(starter),str(HERE/'Entry.cs')],check=True)
        packed=temp/NAME
        with ZipFile(packed,'x',ZIP_DEFLATED,compresslevel=1) as z:
            z.write(starter,ENTRY)
            for p,rel in files:
                z.write(p,'runtime/'+rel.as_posix())
        target=temp/'解压 核对'
        with ZipFile(packed) as z:
            assert [k for k in z.namelist() if '/' not in k]==[ENTRY]
            assert len(z.namelist())==len(set(k.lower() for k in z.namelist()))
            z.extractall(target)
        assert digest(target/ENTRY)==digest(starter)
        for p,rel in files:
            assert digest(p)==digest(target/'runtime'/rel),rel
        subprocess.run([str(target/ENTRY),'--self-test'],cwd=temp,check=True,timeout=45)
        print('Self-test passed. Verified runtime files:',len(files),flush=True)
        packed.rename(out)
    print(NAME,out.stat().st_size,digest(out),flush=True)

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('source',type=Path)
    ap.add_argument('output',type=Path)
    args=ap.parse_args()
    package(args.source.resolve(),args.output.resolve())

