"""Check the 18 real parameter forms and their normal read/write paths in probe's isolated process."""
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import shutil
import subprocess
import sys


BASE=Path(__file__).resolve().parents[1]


def worker(tmp,deep):
    sys.path.insert(0,str(BASE/"XM卡片知识库/tools"))
    import probe
    app,ui,classes=probe.isolate(tmp)
    from PySide6.QtGui import QFontDatabase,QFont
    from PySide6.QtWidgets import QWidget
    from mainapp.xm_control.fusion_dialogs import DialogTheme,style_dialog,fit_form
    for face in ("msyh.ttc","msyhbd.ttc","arial.ttf","arialbd.ttf","seguisym.ttf"):
        QFontDatabase.addApplicationFont("C:/Windows/Fonts/"+face)
    app.setFont(QFont("Microsoft YaHei",10))
    owner=QWidget()
    theme=DialogTheme(owner)
    create=probe.sample_panel
    seen=set()
    errors=[]
    def observe(exctype,value,tb):
        sys.__excepthook__(exctype,value,tb)
        errors.append(str(value))
    sys.excepthook=observe

    @contextmanager
    def panel(cls,spec,values,bound=False):
        with create(cls,spec,values,bound) as (dlg,node):
            dlg.ensurePolished()
            style_dialog(dlg)
            assert dlg.property("xmAux") and dlg.styleSheet().count("/* xm-aux */")==1,spec.name
            if spec.name not in seen:
                seen.add(spec.name)
                dlg.adjustSize()
                fit_form(dlg,(1560,960))
                dlg.resize(dlg.size().expandedTo(dlg.minimumSizeHint()))
                pic=dlg.grab()
                assert not pic.isNull() and pic.save(str(tmp/(spec.name+".png")))
                assert dlg.width()>100 and dlg.height()>60
                print(spec.name,dlg.size().toTuple(),flush=True)
                fit_form(dlg,(930,458))
                assert dlg.width()<=930 and dlg.height()<=458,(spec.name,dlg.size())
            yield dlg,node

    probe.sample_panel=panel
    fields=checks=0
    for name,cls in classes.items():
        spec=json.loads((BASE/"XM卡片知识库/cards"/(name+".json")).read_text("utf8"))
        fields+=len(spec["fields"])
        if name=="图片":
            assert "原图精确匹配" in spec["fields"]
        if deep:
            results=probe.probe(ui,name,cls)
            for check in results["checks"]:
                assert check["ok"],(name,check)
                checks+=1
        else:
            with panel(cls,ui.NODE_SPECS[name],{}) as (dialog,node):
                defaults=probe.save(dialog,node)
            with panel(cls,ui.NODE_SPECS[name],defaults) as (again,restored):
                assert probe.save(again,restored)==defaults,name
                checks+=1
    assert seen==set(ui.NODE_SPECS) and len(seen)==18 and fields==283,(seen,fields)
    assert not errors,errors[:3]
    theme.stop()
    print(f"PASS {len(seen)} panel types, {fields} catalog fields, {checks} checks")


def run(output,deep):
    with TemporaryDirectory(prefix="xm-fusion-dialogs-") as temp:
        subprocess.run([sys.executable,"-B","-X","utf8",str(Path(__file__).resolve()),"--worker",temp,
                        "deep" if deep else "default"],check=True)
        if output:
            output.mkdir(parents=True,exist_ok=True)
            for image in Path(temp).glob("*.png"):
                shutil.copyfile(image,output/("Card-"+image.name))


if __name__=="__main__":
    if sys.argv[1:2]==["--worker"]:
        worker(Path(sys.argv[2]).resolve(),sys.argv[3]=="deep")
    else:
        run(Path(sys.argv[1]) if sys.argv[1:] and sys.argv[1]!="-" else None,"--full" in sys.argv)
