"""Map editing on the original PFZ raster, road identification and alignment engine."""
from pathlib import Path
from copy import deepcopy
import json
import numpy as np
from PySide6.QtCore import Qt,QTimer,QRectF,QPointF,QSignalBlocker
from PySide6.QtGui import QPainterPath,QColor,QPen,QBrush,QRegion
from PySide6.QtWidgets import (QListWidget,QListWidgetItem,QFileDialog,QMessageBox,QInputDialog,
                               QMenu,QSlider,QGraphicsItem,QGraphicsView,QFrame)
from mainapp.zujian import pathfinding_route_editor as native, draft_jslz
from mainapp.zujian.pathfinding_route_editor import TOOL_CROP, TOOL_ROAD, TOOL_PAN, TOOL_OBSTACLE, TOOL_POINT
from mainapp.script_engine.services.pathfinding import PARAM_KIND,CARD_KIND
from .fusion_node import Draft
from .fusion_kit import INK,ACCENT,MUTED,font,icon,guarded,ellipsis
from .fusion_actions import write_file,signature


def pin(scene,point,tint):
    path=QPainterPath(QPointF(0,0))
    path.cubicTo(-4,-8,-20,-17,-20,-31)
    path.cubicTo(-20,-57,20,-57,20,-31)
    path.cubicTo(20,-17,4,-8,0,0)
    path.addEllipse(QRectF(-6,-37,12,12))
    m=scene.addPath(path,QPen(Qt.white,3),QBrush(QColor(tint)))
    m.setZValue(7)
    m.setPos(*point)
    m.setFlag(QGraphicsItem.ItemIgnoresTransformations)
    return m


class Editor(native.RouteEditorPanel):
    def __init__(self,owner):
        self.owner=owner
        self.names={}
        self.erase=False
        self.inspect=True
        self.base_meta={}
        super().__init__(parent=owner,frame_provider=owner.minimap)
        self.hide()
        self.view.setParent(owner)
        self.view.setFrameShape(QFrame.NoFrame)
        self.view.setBackgroundBrush(QColor("#e8edf6"))
        self.view.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.view.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.zoom_box.hide()
        self.view.show()

    def _compose(self):
        if self._bgr is None:
            return None
        img=self._bgr.copy()
        if self._road_mask is not None:
            img=self._blend_mask(img,self._road_mask,np.array([255,94,78],np.float32),.78)
        if self._obstacle is not None:
            img=self._blend_mask(img,self._obstacle,np.array([80,80,250],np.float32),.49)
            if native.core.cv2 is not None:
                # Tile the hatch to avoid two full int64 coordinate arrays for large masks.
                height,width=self._obstacle.shape[:2]
                cols=np.arange(width,dtype=np.int32)%13
                for row in range(0,height,128):
                    strip=self._obstacle[row:row+128]
                    rows=np.arange(row,row+len(strip),dtype=np.int32)[:,None]%13
                    bands=((cols+rows)%13<2)&(strip>127)
                    img[row:row+128][bands]=[155,188,255]
                native.core.cv2.drawContours(img,native.core.cv2.findContours(
                    self._obstacle,native.core.cv2.RETR_EXTERNAL,native.core.cv2.CHAIN_APPROX_SIMPLE)[0],
                    -1,(93,90,250),2)
        return img

    def _refresh_point_items(self):
        for item in self._point_items:
            self.scene.removeItem(item)
        self._point_items=[]
        for i,(x,y) in enumerate(self._points):
            dot=self.scene.addEllipse(QRectF(-17,-17,34,34),QPen(QColor(INK),2),QBrush(Qt.white))
            dot.setPos(x,y)
            dot.setFlag(QGraphicsItem.ItemIgnoresTransformations)
            dot.setZValue(4)
            label=self.scene.addSimpleText(str(i+1),font(19,True))
            label.setParentItem(dot)
            label.setPos(-label.boundingRect().width()/2,-label.boundingRect().height()/2)
            self._point_items.append(dot)
        if self._points:
            terminal=pin(self.scene,self._points[-1],"#fa6363")
            terminal.setPos(self._points[-1][0],self._points[-1][1]-18/max(.1,self._view_zoom()))
            self._point_items.append(terminal)
        self._refresh_mode_note()

    def _draw_start_marker(self):
        if self._start_item is not None:
            self.scene.removeItem(self._start_item)
            self._start_item=None
        if self._start_hit:
            self._start_item=pin(self.scene,(self._start_hit["x"],self._start_hit["y"]),"#15bd69")

    def _push_undo(self,entry):
        if entry.get("kind")=="points":
            entry["names"]=dict(self.names)
        super()._push_undo(entry)
        self.owner.change()

    def _on_undo(self):
        if self._undo:
            if "names" in self._undo[-1]:
                self.names=self._undo[-1]["names"]
            super()._on_undo()
            self.owner.change()

    def on_canvas_press(self,p,erase=False):
        if self._bgr is None or not self.scene.sceneRect().contains(p):
            return
        if self.inspect and not erase:
            i=next((i for i,(x,y) in enumerate(self._points) if
                    ((x-p.x())**2+(y-p.y())**2)*self._view_zoom()**2<420),None)
            if i is not None:
                self.owner.points.setCurrentRow(i)
            return
        super().on_canvas_press(p,erase or self.erase)

    def wants_view_drag(self):
        return not self.inspect and super().wants_view_drag()

    def _apply_crop(self,x,y,w,h):
        old=self._bgr
        super()._apply_crop(x,y,w,h)
        if self._bgr is not old:
            self.names={(a-max(0,x),b-max(0,y)):s for (a,b),s in self.names.items()}
            self.owner.change()
            self._auto_fit=True
            self._fit_view()

    def set_image(self,*args,**kw):
        super().set_image(*args,**kw)
        self.names={}
        self.base_meta={}

    def load_state_from_recdata(self,rd):
        result=super().load_state_from_recdata(rd)
        if result:
            self.names={pt:str(m.get("label") or "")[:64] for pt,m in zip(self._points,rd.marks)}
            self.base_meta={k:deepcopy(getattr(rd,k)) for k in ("road_bgr","wall_bgr","road_tol","wall_tol") if hasattr(rd,k)}
        return result

    def _make_recdata(self):
        rd=super()._make_recdata()
        for mark,point in zip(rd.marks,self._points):
            if self.names.get(point):
                mark["label"]=self.names[point]
        for k,v in self.base_meta.items():
            setattr(rd,k,deepcopy(v))
        return rd

    def _persist_align(self,*args,**kwargs):
        # An alignment is a draft until the user saves this map.
        self.owner.change()
        return False


class RoutePage(Draft):
    def __init__(self,shell,node):
        super().__init__(shell,node)
        self.action(self,"返回画布",shell.back,14,16,147,49,"left","plain",21)
        self.divider(self,173,28,1,29)
        self.title(self,"寻路地图",206,15,203,51,25)
        self.note=self.title(self,"",416,17,530,47,17,False,MUTED)
        self.action(self,"载入地图",self.open_file,1094,20,165,46,"upload",px=20)
        self.action(self,"获取小地图",self.get_mini,1286,20,181,46,"map",px=20)
        self.action(self,"保存地图",lambda:guarded(self,self.save),1494,20,164,46,"save","primary",20)
        self.editor=e=Editor(self)
        self.area(e.view,12,85,1284,771)
        self.empty=self.action(self,"选择地图图片或 .pfz",self.open_file,490,437,340,61,"folder",px=21)
        self.mode=TOOL_ROAD
        self.tool=0
        self.frame=None
        self.source=None
        self.fingerprint=None
        self.last_points=None
        self.last_status=""
        self.stroke=self.surface(493,102,364,56,True)
        self.tools=[]
        for i,(glyph,title) in enumerate((("cursor","选择目标点"),("hand","平移"),("pen","绘制当前图层"),
                                          ("eraser","擦除当前图层"),("scan","适应窗口"))):
            b=self.action(self.stroke,"",lambda j=i:self.choose(j),16+i*71,6,48,44,glyph,"plain",tip=title,size=26)
            b.setCheckable(i!=4)
            self.tools.append(b)
            if i<4:
                self.divider(self.stroke,74+i*71,13,1,29)
        zoom=self.surface(34,789,162,48,True)
        self.action(zoom,"",lambda:e._nudge_zoom(-1),3,3,44,42,"minus","plain",tip="缩小")
        self.zoom=self.action(zoom,"100%",self.fit,44,3,74,42,kind="plain",px=18,tip="适应窗口")
        self.action(zoom,"",lambda:e._nudge_zoom(1),117,3,42,42,"plus","plain",tip="放大")
        side=self.surface(1310,85,352,771)
        self.title(side,"地图编辑",23,12,185,49,24)
        self.undo=self.action(side,"",self.revert,225,12,47,46,"undo","plain",tip="撤销")
        self.more=self.action(side,"",self.menu,282,12,47,46,"more","plain",tip="定位、录制与回放设置")
        self.modes={}
        for i,(key,label,glyph) in enumerate(((TOOL_ROAD,"道路编辑","road"),(TOOL_POINT,"目标点编辑","map-pin"),
                                               (TOOL_OBSTACLE,"障碍物编辑","wall"))):
            b=self.action(side,"  "+label,lambda k=key:self.layer(k),22,69+i*51,308,44,glyph,"nav",20,size=28)
            b.setCheckable(True)
            self.modes[key]=b
        self.divider(side,22,229,311)
        self.title(side,"笔刷",23,240,99,43,19,False)
        self.brush_text=self.title(side,"",195,240,137,43,19,False)
        self.brush_text.setAlignment(Qt.AlignRight|Qt.AlignVCenter)
        self.brush=self.area(QSlider(Qt.Horizontal,side),23,271,311,47)
        self.brush.setRange(1,80)
        self.brush.setAccessibleName("笔刷直径")
        self.brush.valueChanged.connect(self.brush_size)
        self.brush.setValue(12)
        self.crop=self.action(side,"地图裁剪",lambda:self.layer(TOOL_CROP),22,327,311,44,"crop",px=20)
        self.crop.setCheckable(True)
        self.divider(side,22,399,311)
        self.title(side,"目标点",23,408,204,51,22)
        self.points=self.area(QListWidget(side),22,465,312,193,20)
        self.points.itemDoubleClicked.connect(lambda *_:self.rename())
        self.points.itemClicked.connect(lambda *_:self.locate())
        self.points.setContextMenuPolicy(Qt.CustomContextMenu)
        self.points.customContextMenuRequested.connect(self.point_menu)
        self.action(side,"添加目标点",self.add,22,684,313,46,"plus",px=20)
        self.tick=QTimer(self,interval=160)
        self.tick.timeout.connect(self.sync)
        self.choose(0)
        self.refresh_modes()
        path=node.params.get("寻路录制路径") or node.params.get("寻路大地图路径")
        if path:
            try:
                self.load(path,dirty=False)
            except (ValueError,OSError):
                self.note.setText("找不到原地图，请重新载入")
        self.sync()

    def resized(self):
        if hasattr(self,"editor"):
            view=self.editor.view
            clip=QPainterPath()
            clip.addRoundedRect(QRectF(view.rect()),16*self.scale,16*self.scale)
            view.setMask(QRegion(clip.toFillPolygon().toPolygon()))
            self.editor._fit_view()
            self.points.setStyleSheet("QListWidget::item{height:%dpx;border:1px solid #dce1ec;"
                                      "border-radius:10px;margin:3px 0}"%round(41*self.scale))

    def activate(self,visible):
        if visible:
            self.tick.start()
            self.editor._timer.start()
            self.sync()
        else:
            self.tick.stop()
            self.editor._timer.stop()

    def sync(self):
        e=self.editor
        self.empty.setVisible(e._bgr is None)
        self.undo.setEnabled(bool(e._undo))
        self.zoom.setText(f"{round(e._view_zoom()*100)}%")
        self.stroke.setVisible(e._mm_frame is None)
        data=tuple((pt,e.names.get(pt,"")) for pt in e._points)
        if self.last_points!=data:
            current=self.points.currentRow()
            self.last_points=data
            self.points.clear()
            for i,((x,y),title) in enumerate(data):
                badge=chr(0x2460+i) if i<20 else str(i+1)
                item=QListWidgetItem(f"{badge}   "+(title or f"目标点 {i+1}"))
                item.setToolTip(f"{x:.0f}, {y:.0f}   ·   右键管理，双击重命名")
                self.points.addItem(item)
            if current>=0:
                self.points.setCurrentRow(min(current,len(data)-1))
        status=e.lbl_status.text()
        if status!=self.last_status:
            self.last_status=status
            ellipsis(self.note,status)

    def fit(self):
        self.editor._auto_fit=True
        self.editor._fit_view(True)
        self.sync()

    def brush_size(self,value):
        self.editor.slider_brush.setValue(value)
        self.brush_text.setText(str(value)+" px")

    def layer(self,mode):
        self.mode=mode
        self.refresh_modes()
        self.choose(2)

    def refresh_modes(self):
        for key,b in self.modes.items():
            b.setChecked(self.mode==key)
        self.crop.setChecked(self.mode==TOOL_CROP)
        self.brush.setEnabled(self.mode in (TOOL_ROAD,TOOL_OBSTACLE))

    def choose(self,tool):
        if tool==4:
            self.fit()
            return
        if self.mode==TOOL_CROP and tool==3:
            self.mode=TOOL_ROAD
            self.refresh_modes()
        self.tool=tool
        for i,b in enumerate(self.tools):
            b.setChecked(i==tool)
        e=self.editor
        e.inspect=tool==0
        e.erase=tool==3
        e.set_tool(TOOL_PAN if tool in (0,1) else self.mode)
        if e.inspect:
            e.view.setDragMode(QGraphicsView.NoDrag)
            e.view.viewport().setCursor(Qt.ArrowCursor)

    def open_file(self):
        path,_=QFileDialog.getOpenFileName(self,"载入地图","","地图文件 (*.pfz *.png *.jpg *.jpeg *.bmp *.webp)")
        if path and self.leave():
            guarded(self,lambda:self.load(path))

    def load(self,path,dirty=True):
        e=self.editor
        if not e.set_image_path(str(path)):
            raise ValueError("地图文件不可用")
        self.frame=None
        self.source=Path(path)
        self.fingerprint=signature(self.source)
        e._flush()
        self.fit()
        self.dirty=dirty
        self.note.setText(self.source.name)

    def minimap(self):
        return self.frame

    def get_mini(self):
        if self.editor._bgr is None:
            self.info("请先载入地图")
            return
        self.shell.open("window",receiver=self.receive_mini)

    def receive_mini(self,frame,source):
        rect=source.region or frame.rect
        image=frame.crop(rect)
        bgr=native.core.qimage_to_bgr(image)
        if bgr is None:
            raise ValueError("小地图图像不可用")
        self.frame={"frame":bgr,"icon_png":self.editor._icon_png}
        self.choose(1)
        self.editor._on_mm_grab()

    def add(self):
        if self.editor._bgr is None:
            self.info("请先载入地图")
            return
        self.layer(TOOL_POINT)
        self.info("在地图上点击放置目标点，右键可移除")

    def revert(self):
        self.editor._on_undo()
        self.sync()

    def locate(self):
        i=self.points.currentRow()
        if 0<=i<len(self.editor._points):
            self.editor.view.centerOn(*self.editor._points[i])

    def rename(self):
        i=self.points.currentRow()
        e=self.editor
        if 0<=i<len(e._points):
            pt=e._points[i]
            value,ok=QInputDialog.getText(self,"重命名目标点","名称",text=e.names.get(pt,""))
            if ok:
                e._push_undo(dict(kind="points",points=list(e._points)))
                e.names[pt]=value.strip()[:64]
                self.sync()

    def move(self,i,j):
        e=self.editor
        if i not in range(len(e._points)) or j is not None and j not in range(len(e._points)):
            return
        e._push_undo(dict(kind="points",points=list(e._points)))
        pt=e._points.pop(i)
        if j is not None:
            e._points.insert(j,pt)
        e._refresh_point_items()
        self.sync()
        if j is not None:
            self.points.setCurrentRow(j)

    def point_menu(self,pos):
        index=self.points.indexAt(pos).row()
        if index<0:
            return
        self.points.setCurrentRow(index)
        m=QMenu(self)
        m.addAction("重命名",self.rename)
        m.addAction("上移",lambda:self.move(index,index-1))
        m.addAction("下移",lambda:self.move(index,index+1))
        m.addAction("删除",lambda:self.move(index,None))
        m.exec(self.points.viewport().mapToGlobal(pos))
        m.deleteLater()

    def menu(self):
        menu=QMenu(self)
        e=self.editor
        menu.addAction("按坐标添加目标点",e._on_add_point_xy)
        menu.addAction("定位当前位置",e._on_locate_player)
        menu.addAction("将当前位置设为目标点",e._on_use_player_as_point)
        menu.addAction("选择本地小地图图片",self.open_mini)
        menu.addAction("捕捉器、录制与回放设置",self.advanced_settings)
        menu.exec(self.more.mapToGlobal(self.more.rect().bottomLeft()))
        menu.deleteLater()

    def open_mini(self):
        if self.editor._bgr is None:
            self.info("请先载入地图")
            return
        path,_=QFileDialog.getOpenFileName(self,"载入小地图","","图片 (*.png *.jpg *.bmp)")
        if path:
            from .fusion_capture import read_frame
            def use(sample,rect):
                image=native.core.qimage_to_bgr(sample.crop(rect))
                if image is None:
                    raise ValueError("无法读取图片")
                self.frame={"frame":image,"icon_png":self.editor._icon_png}
                self.choose(1)
                self.editor._on_mm_grab()
            guarded(self,lambda:self.shell.open("pixels",frame=read_frame(path),accept=use,title="选取小地图"))

    def advanced_settings(self):
        if not self.leave():
            return
        self.cancel()
        from mainapp.zujian.pathfinding_recording import show_pathfinding_recording_editor
        show_pathfinding_recording_editor(self.host.view,self.node)

    def save(self):
        self.controls.canvas.require_idle()
        e=self.editor
        if not self.workflow or self.workflow!=self.host.active_script or self.node.params!=self.original or (
                self.host.scene.nodes.get(self.node.node_id) is not self.node):
            raise ValueError("原卡片已变化，请重新打开")
        if e._bgr is None:
            raise ValueError("请先载入地图")
        if e._mm_frame is not None:
            raise ValueError("请先确认小地图对齐，或取消叠加")
        name,ok=QInputDialog.getText(self,"保存地图","地图名称",text=self.original.get("录制数据名") or "寻路地图")
        if not ok:
            return
        name=draft_jslz.sanitize_draft_name(name,fallback="").rstrip(" .")
        folder=draft_jslz.card_draft_dir_for(self.node)
        if not name or not folder:
            raise ValueError("请检查文件名和录制目录")
        dst=Path(folder)/(name+".pfz")
        bmp=dst.with_suffix(".bmp")
        if dst==self.source and signature(dst)!=self.fingerprint:
            raise ValueError("原地图已更改，请另存为其他名称")
        if (dst.exists() or bmp.exists()) and QMessageBox.question(self,"保存地图",
               f"覆盖 {name} 的地图文件和预览图片？",QMessageBox.Yes|QMessageBox.No,QMessageBox.No)!=QMessageBox.Yes:
            return
        self.controls.canvas.require_idle()
        rd=e._make_recdata()
        if not rd.map_png or not rd.block_png or (e._road_mask is not None and not rd.road_png):
            raise ValueError("地图图层编码失败")
        raw=json.dumps(rd.to_dict(),ensure_ascii=False,allow_nan=False).encode("utf-8")
        ok,preview=native.core.cv2.imencode(".bmp",e._baked_image())
        if not ok:
            raise ValueError("无法生成地图预览")
        write_file(dst,raw)
        params=dict(self.original,录制数据名=name,寻路录制路径=str(dst))
        params[PARAM_KIND]=CARD_KIND
        self.commit(params)
        self.shell.back()
        try:
            write_file(bmp,preview.tobytes())
            self.info("已保存地图 "+name)
        except OSError:
            self.info("地图已保存，未能写入预览 BMP")
