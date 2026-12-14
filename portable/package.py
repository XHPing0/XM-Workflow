"""Wrap an existing ready-to-use XM runtime. Never modifies the installation."""
import argparse
from engine_icon import prepare_engine
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED

INTERNAL = 'XM启动器.exe'
ENTRY = 'XM工作流编辑器.exe'
NAME = 'XM工作流编辑器.zip'
HERE = Path(__file__).resolve().parent

def digest(f):
    with f.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()

def package(src, dest):
    product=HERE.parent/'XM工作流编辑器'
    extensions=product/'启动器'
    icon=product/'icons/软件图标.ico'
    engine=src/'XM引擎.exe'
    if not engine.exists():
        engine=src/(src.name+'.exe')
    required=[engine.name, 'python311.dll', 'mainapp_src.bin','mainapp/qml_canvas/Canvas.qml']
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
        if rel.parts[0] in ('yolo','.git','dist','.xm_analysis') or '__pycache__' in rel.parts:
            continue
        if len(rel.parts)==1 and (p.name.startswith('unins') or p.suffix.lower() not in ('.dll','.exe','.pyd','.bin')):
            continue
        if rel.parts[0].endswith('启动器') or (len(rel.parts)==1 and p.suffix.lower()=='.exe' and p!=engine):
            continue
        if p.suffix.lower() in {'.log','.af','.jslz','.pyc','.ini','.db','.env'}:
            continue
        if p==engine:
            continue
        if rel.as_posix().lower() != 'icons/软件图标.ico':
            files.append((p,rel))
    files.append((icon,Path('icons/软件图标.ico')))
    for p in sorted(extensions.glob('*.py')):
        if not p.name.startswith('test_'):
            files.append((p,Path('启动器')/p.name))
    if 'XM工作流编辑器' not in (extensions/'offline_start.py').read_text(encoding='utf-8-sig'):
        raise ValueError('窗口标题不匹配')
    compiler=Path(os.environ['WINDIR'])/'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
    with tempfile.TemporaryDirectory(dir=dest) as d:
        temp=Path(d)
        branded=temp/'XM引擎.exe'
        prepare_engine(engine,branded,icon)
        files.append((branded,Path(branded.name)))
        starter=temp/ENTRY
        subprocess.run([str(compiler),'/nologo','/target:winexe','/platform:x64','/optimize+','/codepage:65001',
                        '/reference:System.Windows.Forms.dll','/win32icon:'+str(icon),
                        '/out:'+str(starter),str(HERE/'Entry.cs')],check=True)
        launcher=temp/INTERNAL
        subprocess.run([str(compiler),'/nologo','/target:winexe','/platform:x64','/optimize+','/codepage:65001',
                        '/reference:System.Windows.Forms.dll','/win32icon:'+str(icon),
                        '/out:'+str(launcher),str(extensions/'Program.cs')],check=True)
        files.append((launcher,Path(INTERNAL)))
        packed=temp/NAME
        with ZipFile(packed,'x',ZIP_DEFLATED,compresslevel=1) as z:
            z.write(starter,'XM_Workflow/'+ENTRY)
            for p,rel in files:
                z.write(p,'XM_Workflow/runtime/'+rel.as_posix())
        target=temp/'解压 核对'
        with ZipFile(packed) as z:
            assert {k.split('/')[0] for k in z.namelist()} == {'XM_Workflow'}
            assert len(z.namelist())==len(set(k.lower() for k in z.namelist()))
            z.extractall(target)
        target = target/'XM_Workflow'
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

