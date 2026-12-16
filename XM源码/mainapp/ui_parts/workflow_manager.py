"""打开、导入、保存、编辑与重命名工作流。"""
import json
import os
import shutil
from PySide6.QtWidgets import QFileDialog, QMessageBox
from mainapp.zujian.lang_table import t as L
from .theme import _afd


class WorkflowManager:
    def _pick_unique_script_name(self, base: str) -> str:
        base = str(base or "").strip() or _afd('1WQzhqnWGzT3')
        existing = self._disk_script_names() | self._tree_script_names()
        if base not in existing:
            return base
        k = 2
        while True:
            cand = f"{base}{k}"
            if cand not in existing:
                return cand
            k += 1

    def on_new(self):
        name = self.script_list.add_new_workflow()
        if not name:
            return
        # 新建出来的是**新脚本**: 它还没有盘上文件, 按"未保存"对待 —— 这样切走/关软件
        # 时该提示保存, 也不会被"跟磁盘同步"当成旧脚本清掉。
        try:
            self.script_dirty.add(name)
            self.script_on_disk.discard(name)
        except Exception:
            pass
        self._update_new_btn_glow_state()

    def on_open(self):
        _afd('1loFh6jKFQXs9HkI+XWogvJj0Z1jOtdKEDsx5vPVVKmRnFVBhk/CLnmlQD9qINePv3lw/p2tTjqRqXpMnm/MFFSkahOmp2KJsF9w9JOsXCIqU6NMnV/PAlCmfSumrVKOjU9w15WpfQyflWlNh1fNEnyrdSelhluMuV5x+aCscySQm3ZBpnURgthj0Z1jOtdK2VMfh5z6GAnd90Eg/W+uYHzZFyHv/k/q1W0diqH632TZrgAhv9fICGyhcSlj8kj0Gvlw96CuRSueln9ChlnMHn+nSgumvk5AGjcu4vz/SmTSnwAsrB2VEx7eVF7DmBLnkTQf5fLfTWf7vO+EOtUKqNhj0ZWmgUmNuVRzz4yvfylWPcVBp2DPAE6mXCWmmF9DEDUOzfz9Ymbrkg0ggBO2JB7Vdln4rBLOiTsj0vPQea1W92oO/H+gqNYil52lkUCCj0hw/7GvciuSrn9BpGLPAEinST2nol2NmWlzwaepfQN8MsWEOtUKqNg=')
        path, _ = QFileDialog.getOpenFileName(
            self, _afd('1loFh6jKFQbc928M/3m8bU/mFQDf/ELr'), self.default_workflow_dir(),
            _afd('cZW2ipPgGAve92ky/0KPbEXfFwjCOt9AHrLwQj5kl/IZfMyfIbRsqB30VFn+hhHfsfO+SDorm6hNKa/3VbsKbU/mFQDf/ELrEPu8TH45ku9f'))
        if not path:
            return
        try:
            # ① 系统目录以外的脚本不直接打开: 先连整个脚本文件夹导入进来(重名时导入器已经
            #    换好名字了), 再按返回的新位置加载。导入器不复制成第二个脚本。
            if not self._is_inside_workflow_root(path):
                path, name = self._import_script_from_folder(path)
                if not path:
                    return
                if str(path).lower().endswith(_afd('HrLw')):
                    with open(path, _afd('QrE=')) as f:
                        data = self.decode_workflow(f.read())
                else:
                    with open(path, _afd('Qg=='), encoding=_afd('RafwTyw=')) as f:
                        data = json.load(f)
            # ② 系统目录里的 .af: 它**就是**那个脚本, 按文件名直接打开 —— 共享一种内容读出
            #    两份、列表里冒出"B 和 B2"两个脚本的事故。
            elif str(path).lower().endswith(_afd('HrLw')):
                name = os.path.splitext(os.path.basename(path))[0]
                if not name:
                    return
                self.edit_script(name)
                return
            # ③ 老版 .json: 读出来另起一个名字, 在系统目录里落成 .af(旧文件不动)。
            else:
                with open(path, _afd('Qg=='), encoding=_afd('RafwTyw=')) as f:
                    data = json.load(f)
                name = self._pick_unique_script_name(os.path.splitext(os.path.basename(path))[0])
                self._ensure_script_folder(name)
                try:
                    raw = self.encode_workflow(data, encrypt=True)
                    with open(self._workflow_file_path(name), _afd('R7E=')) as wf:
                        wf.write(raw)
                except Exception:
                    pass
            self.scripts[name] = data
            self.script_on_disk.add(name)
            self.script_dirty.discard(name)
            self.status.showMessage(L(_afd('RbrJEXc4lPECTYnLe5FP7A==')), 2000)
            try:
                self.script_list.add_workflow_with_name(name)
            except Exception:
                pass
            # 打开就是打开: 之前只把脚本挂进列表, 界面上还停在原来那个脚本上,
            # 用户看到的是"点了打开, 什么都没发生"。
            try:
                self.edit_script(name)
            except Exception:
                pass
            # 列表要**当场**重画: 只改数据的话 Qt 要等到下一次布局/重绘才显示出来,
            # 现场表现就是"新打开的脚本不在列表里, 得拖一下软件窗口才冒出来"。
            try:
                tr = self.script_list.tree
                for _i in range(tr.topLevelItemCount()):
                    _it = tr.topLevelItem(_i)
                    if _it is not None and str(_it.text(0) or "").strip() == name:
                        tr.blockSignals(True)
                        tr.setCurrentItem(_it)
                        tr.scrollToItem(_it)
                        tr.blockSignals(False)
                        break
                tr.viewport().update()
                tr.repaint()
            except Exception:
                pass
        except Exception as e:
            QMessageBox.critical(self, L(_afd('RbrJB2Y4kvM=')), str(e))

    def _import_script_from_folder(self, af_path):
        _afd('1lkchafxGjrp9X4K/0i/otKnSDamvmFAGjQM5vzOZ2fqvs1Cj0HOMFKrdSelhluMplRy2aKvWThf90oY/3CPb0v4Fgbc8nPw1k86hY/kGDzj8WUmEP8KqNhj0Z1jOh/VpDYN/DRiGC7K92AB/2WkqNYil52kgHOMpmN+1buvQwVaMgALphCvLR3Tf1rZnh/uqjUKzvHacKhNMgIwshOiPx3MZ1v1khHipjYy0/z+WGfhpA0bjhCxFthr059vOtVIGTAW4B5q3aFWMsWEOh2uEh7fXVjTl91A1WwTi7Xx16uTqkNBgWvPBkN50VXzmRD+mDUA2/LGdGnJhgA/hBKwDB7Vdln4rBL6vTYQ7/z/SmXOkgMIuxC6BdRjFA3y/kvw1U8+hafxGjrp9X4K/0i/YX/PFBnZ/3DQ1GsWhqzg96FWMsWEOtUKzMpjEz3X+Hf+EDUO7PLSc2T5uAALphCvLRz5d1n7mhHGkf+2h5zdFSDe+2Io/3iebX7RFDr5/k/O1Gs8ipDQGx3a8WUmENUKqNhj0Z1j83fj1VsmhY7OGxnZ9HAH8lavqNYil51r/GDr2G0vhKbrGx3/93Uo/2WnYHzZFyHv/GHt1Gggh7Dz1KGQhVNBlV/PJ0SmdBirpW6OiFNy2r6sawaSqVOE+HW+anjX0VX8gxDNvTUV5/HMSGXOme+EOtUKqNhj0VvxuxH2uTYbw/PDemfjogMptBClJx7TXZFj/Hj613csi5PGGD7z+0Qf8lqebkDGFxjZNtePuHh+zL2taSmQmlJAoVDOMEKlZA2ll1mOiUxy2pSiSDaQgklMpXLMFV2nSzugmnVgEPO2QjRq3aE=')
        try:
            af_path = os.path.abspath(str(af_path or ""))
            src_dir = os.path.dirname(af_path)
            base = os.path.splitext(os.path.basename(af_path))[0]
            src_base = os.path.basename(os.path.normpath(src_dir))
            same_folder = (os.path.normcase(src_base) == os.path.normcase(base))
            folder_file = self._find_script_file_in(src_dir) if same_folder else ""
            whole_folder = bool(folder_file) and os.path.normcase(folder_file) == os.path.normcase(af_path)
            name_hint = src_base if whole_folder else base
            new_name = self._pick_unique_script_name(name_hint)

            ask_key = _afd('RbrJEXEmmOICTZbHaJxa/KclmM8wbg==') if whole_folder else _afd('RbrJEXEmmOIUTZbddJZP7A==')
            ask = L(ask_key).format(path=af_path, name=new_name)
            btn = QMessageBox.question(
                self, L(_afd('RbrJEXEmmOIW')), ask,
                QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes)
            if btn != QMessageBox.Yes:
                return "", ""

            wf_root = self._workflow_root_norm()
            dest_dir = os.path.join(wf_root, new_name)
            if whole_folder:
                if not self._copy_script_folder_as(src_dir, dest_dir, new_name):
                    QMessageBox.critical(self, L(_afd('RbrJB2Y4kvM=')),
                                         L(_afd('RbrJEXEmmOIUTZbddJZP7A==')).format(path=src_dir))
                    return "", ""
                new_path = os.path.join(dest_dir, f"{new_name}{_afd('HrLw')}")
            else:
                self._ensure_script_folder(new_name)
                new_path = os.path.join(self._script_dir(new_name), f"{new_name}{_afd('HrLw')}")
                try:
                    shutil.copy2(af_path, new_path)
                except Exception:
                    QMessageBox.critical(self, L(_afd('RbrJB2Y4kvM=')),
                                         L(_afd('RbrJEXEmmOIUTZbddJZP7A==')).format(path=af_path))
                    return "", ""
            # 内存里那份缓存必须清掉: 导入的脚本内容以刚复制进来的文件为准。
            self.scripts.pop(new_name, None)
            self.script_on_disk.add(new_name)
            try:
                self.script_list.add_workflow_with_name(new_name)
            except Exception:
                pass
            try:
                self.view.show_toast(L(_afd('RbrJEXEmmOIW')).format(name=new_name))
            except Exception:
                pass
            return new_path, new_name
        except Exception as e:
            QMessageBox.critical(self, L(_afd('RbrJB2Y4kvM=')), str(e))
            return "", ""

    def on_save(self):
        shell=getattr(self,"fusion",None)
        if shell is not None and not shell.verify_editor():
            return
        name = str(self.active_script or "").strip()
        if not name:
            QMessageBox.warning(self, L(_afd('XaDxPWAjjQ==')), L(_afd('U6XJDHEvmd4FcZfNaoE=')))
            return
        self._do_save(name)

    def _do_save(self, name: str) -> bool:
        name = str(name or "").strip()
        if not name:
            return False
        try:
            self._ensure_script_folder(name)

            try:
                sc = getattr(self, _afd('Q7DzDHE='), None)
                if sc is not None and hasattr(sc, _afd('VavzAWE+mN4Gd4vAc5tN15sig9kcfpIGVaf/DXo5')):
                    if name == self.active_script:
                        sc.execute_pending_card_deletions()
            except Exception:
                pass
            data = self.scene.serialize(workflow_name=name) if name == self.active_script else self.scripts.get(name, {})

            try:
                if isinstance(data.get(_afd('Q7biFn0kmvI=')), dict):
                    for _k in (_afd('RLvzD3EVmeAEeQ=='), _afd('V6H/Bksvk+AUfoDA'), _afd('VbfxB0s5ifMXe4LMbg==')):
                        data[_afd('Q7biFn0kmvI=')].pop(_k, None)
            except Exception:
                pass
            raw = self.encode_workflow(data, encrypt=True)
            with open(self._workflow_file_path(name), _afd('R7E=')) as f:
                f.write(raw)
            self.scripts[name] = data
            self._mark_clean(name)
            try:
                self._remember_script_signature(name)
            except Exception:
                pass
            self.status.showMessage(L(_afd('RbrJEXU8mOUpdIjQ')).format(name=name), 2000)
            try:
                self.view.show_toast(L(_afd('RbrJEXU8mOUpfY4=')))
            except Exception:
                pass
            return True
        except Exception as e:
            QMessageBox.critical(self, L(_afd('RbrJB2Y4kvM=')), str(e))
            return False

    def on_save_as(self):
        shell=getattr(self,"fusion",None)
        if shell is not None and not shell.verify_editor():
            return
        old_name = str(self.active_script or "").strip()
        if not old_name:
            QMessageBox.warning(self, L(_afd('XaDxPWAjjQ==')), L(_afd('RbrJEXEmmOICTZbHaJxa/KclmM8wbg==')))
            return

        default_path = os.path.join(self.default_workflow_dir(), f"{old_name}.af")
        path, _ = QFileDialog.getSaveFileName(
            self, L(_afd('RbrJEXU8mN4XYbrQc4FG7Q==')), default_path,
            L(_afd('RbrJEXU8mN4XYbrCc5le7Yo=')))
        if not path:
            return

        src_dir = self._script_dir(old_name)
        base_name = os.path.splitext(os.path.basename(path))[0]
        target_dir = os.path.dirname(os.path.abspath(path))
        in_workflow = self._is_inside_workflow_root(target_dir)
        same_folder = False
        try:
            same_folder = (os.path.normcase(os.path.normpath(target_dir))
                           == os.path.normcase(os.path.normpath(src_dir)))
        except Exception:
            same_folder = False

        msg = ""
        try:
            if in_workflow and same_folder:
                name = old_name
            elif in_workflow:
                # 重名(哪怕是在别的子文件夹里)一律换名, 并落到系统目录的**根**下:
                # 脚本的"家"只有一个, 文件对话框里手滑选进子文件夹也不会造出第二份。
                name = self._pick_unique_script_name(base_name)
            else:
                name = str(base_name or "").strip()
            if not name:
                QMessageBox.warning(self, L(_afd('XaDxPWAjjQ==')), L(_afd('RbrJEXU8mN4XYbrQc4FG7Q==')))
                return

            # 先把还没落盘的删除动作做掉, 免得复制出来的文件夹里还留着已经删掉的卡片数据。
            try:
                sc = getattr(self, _afd('Q7DzDHE='), None)
                if sc is not None and hasattr(sc, _afd('VavzAWE+mN4Gd4vAc5tN15sig9kcfpIGVaf/DXo5')):
                    sc.execute_pending_card_deletions()
            except Exception:
                pass

            # 关键: 序列化新脚本的内容要"临时"把卡片/编组的归属改成新名字(否则编组会被
            # 筛掉), 但改完**必须还原** —— 现场事故: 另存为之后内存里的原脚本归属变成了
            # 新名字, 画布看起来被清空, 用户一保存就把原脚本写成了空的。
            snap = None
            try:
                snap = self.scene.workflow_ownership()
            except Exception:
                snap = None
            data = None
            try:
                self.scene.retarget_workflow(name)
                data = self.scene.serialize(workflow_name=name)
            finally:
                try:
                    self.scene.restore_workflow_ownership(snap)
                except Exception:
                    pass
            if data is None:
                data = {}

            was_dirty = False
            try:
                was_dirty = bool(self._script_needs_save(old_name))
            except Exception:
                was_dirty = old_name in self.script_dirty

            # 原脚本"未保存的那部分"得留在内存里: 待会儿要切到新脚本, 画布会被清掉,
            # 不先把当前画布(含没保存的改动)存回原脚本的内存拷贝, 用户切回去就丢了改动。
            # 注意存的是**原脚本自己的名字**, 和上面写出去的那份互不影响。
            if not same_folder:
                try:
                    self.scripts[old_name] = self.scene.serialize(workflow_name=old_name)
                except Exception:
                    pass

            if in_workflow:
                dest_dir = self._script_dir(name)
                if same_folder:
                    os.makedirs(dest_dir, exist_ok=True)
                elif not self._copy_script_folder_as(src_dir, dest_dir, name):
                    # 源文件夹不在(还没保存过 / 被人删了)就退化成"新建一个脚本文件夹" ——
                    # 编组/卡片数据本来也没落盘, 没有东西可复制。
                    os.makedirs(dest_dir, exist_ok=True)
                af_path = os.path.join(dest_dir, f"{name}{_afd('HrLw')}")
                with open(af_path, _afd('R7E=')) as f:
                    f.write(self.encode_workflow(data, encrypt=True))
                if same_folder:
                    self.scripts[old_name] = data
                    self._mark_clean(old_name)
                else:
                    # 另一份脚本: 当前画布存过去, **原脚本这边什么都不动**。
                    # 原脚本刚才是未保存的话, 现在还是未保存 —— 它磁盘上的内容一个字没变。
                    self.scripts[name] = data
                    self._mark_clean(name)
                    try:
                        self.script_list.add_workflow_with_name(name)
                    except Exception:
                        pass
                    if was_dirty:
                        try:
                            self.script_dirty.add(old_name)
                        except Exception:
                            pass
                    self.active_script = name
                    try:
                        self.edit_script(name)
                    except Exception:
                        pass
                af_show = os.path.join(dest_dir, f"{name}{_afd('HrLw')}")
                msg = (L(_afd('RbrJEXU8mOUpdIjQ')).format(name=name) if same_folder
                       else L(_afd('RbrJEXU8mN4XYbrQc4FG7Q==')).format(path=af_show))
            else:
                # 导出到系统目录之外: 整个脚本文件夹复制过去, 再把**当前(可能还没保存的)**
                # 内容写进导出的那份 .af。原脚本的文件夹和内存状态都不动。
                dest_dir = os.path.join(target_dir, name)
                try:
                    if os.path.exists(dest_dir) and not os.path.samefile(src_dir, dest_dir):
                        if QMessageBox.question(
                                self, L(_afd('RbrJB2w6kvMCTYrSf4dd+pE3lOI3c4MGVQ==')),   # ui_export_overwrite_title
                                L(_afd('RbrJB2w6kvMCTYrSf4dd+pE3lOIiaZw=')).format(path=dest_dir),
                                QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
                            return
                except Exception:
                    pass
                if not self._copy_script_folder_as(src_dir, dest_dir, name):
                    QMessageBox.critical(self, L(_afd('RbrJB2Y4kvM=')),
                                         L(_afd('RbrJB2w6kvMCTYrSf4dd+pE3lOIiaZw=')).format(path=dest_dir))
                    return
                af_show = os.path.join(dest_dir, f"{name}{_afd('HrLw')}")
                with open(af_show, _afd('R7E=')) as f:
                    f.write(self.encode_workflow(data, encrypt=True))
                msg = L(_afd('RbrJB2w6kvMCTYHLdJB17pU3')).format(path=dest_dir)   # ui_export_done_fmt
                try:
                    QMessageBox.information(
                        self, L(_afd('RbrJB2w6kvMCTZHNbplP')),   # ui_export_title
                        L(_afd('RbrJB2w6kvMCTYHLdJB17pU3')).format(path=dest_dir)   # ui_export_done_fmt
                        + "\n\n" + L(_afd('RbrJB2w6kvMCTZHNag==')))                # ui_export_tip
                except Exception:
                    pass

            self.status.showMessage(msg, 3000)
            try:
                self.view.show_toast(msg)
            except Exception:
                pass
        except Exception as e:
            QMessageBox.critical(self, L(_afd('RbrJB2Y4kvM=')), str(e))

    def _ensure_bound_window_running(self, name):

        return True

    def edit_script(self, name):
        name = str(name or "").strip()
        if not name:
            return

        self.view.set_empty_overlay_visible(False)

        if self.active_script and self.active_script != name:
            _current = self.scene.serialize(workflow_name=self.active_script)
            _saved_raw = self.scripts.get(self.active_script)

            if _saved_raw is not None:
                _saved = dict(_saved_raw)
                if isinstance(_saved.get(_afd('Q7biFn0kmvI=')), dict):
                    _saved[_afd('Q7biFn0kmvI=')] = {k: v for k, v in _saved[_afd('Q7biFn0kmvI=')].items() if k not in (_afd('RLvzD3EVmeAEeQ=='), _afd('V6H/Bksvk+AUfoDA'), _afd('VbfxB0s5ifMXe4LMbg=='))}
            else:
                _saved = None
            _is_empty = (not _current.get(_afd('XrzyB2c=')) and not _current.get(_afd('VbfxB2c=')))
            _need_save = False
            # 要不要提示保存, 判定以**盘上那份**为准(和退出提示同一把尺子): 只比内存拷贝
            # 会把"打开过、其实一模一样"的脚本也当成有未保存改动, 用户明明没动就被问。
            try:
                _need_save = bool(self._script_needs_save(self.active_script))
            except Exception:
                _need_save = False
            if not _need_save and _saved is None and not _is_empty:
                # 内存里没有它的底稿(通常是新建后还没保存过): 画布上有东西就得问。
                _need_save = True
            if _need_save:
                action = self._prompt_save_before_leave(self.active_script)
                if action == _afd('U7L4AXEm'):
                    return
                elif action == _afd('Q7LgBw=='):
                    if not self._do_save(self.active_script):
                        return
                elif action == _afd('VLrlAXU4mQ=='):
                    self._discard_script_changes(self.active_script)
            else:
                self.script_dirty.discard(self.active_script)
        try:
            self._cleanup_unsaved_card_folders()
        except Exception:
            pass
        self.active_script = name
        self.scene.active_workflow_name = name
        self.scene.clear_graph()
        try:
            self._ensure_script_folder(name)
        except Exception:
            pass
        try:
            self._load_workflow_from_disk_if_needed(name)
        except Exception:
            pass
        data = self.scripts.get(name)
        if data:
            self.scene.deserialize(data)
            # 编组跟着一起认到当前脚本名下: .af 里存的归属可能是别的名字(脚本目录是复制来的、
            # 或者文件是老版本写的), 只改卡片的话, 下次保存这句 serialize 就会漏掉编组。
            try:
                self.scene.retarget_workflow(name)
            except Exception:
                pass
            for node in self.scene.nodes.values():
                try:
                    node._refresh_info_rows()
                except Exception:
                    pass

            self.fit_graph_to_view()
            try:
                self.scene.snapshot_saved_card_folders()
            except Exception:
                pass
        try:
            self._refresh_status_text()
        except Exception:
            pass
        try:
            self._refresh_window_binding_status()
        except Exception:
            pass

        self.script_dirty.discard(name)
        self._update_new_btn_glow_state()
        try:
            self._refresh_run_buttons()
        except Exception:
            pass
        # 收尾再确认一次"这个脚本是干净的": 载入过程里画布会发一堆脏通知, 任何一个漏网
        # 都会让刚打开的脚本变成"未保存", 下一次切脚本就弹出莫名其妙的"要不要保存"。
        # 但**新建的脚本没有盘上文件**, 不能记成"已落盘"——否则同步列表时会把它当成
        # "盘上已经没有的旧脚本"删掉(现场就是"点了新建, 列表里马上又没了")。
        try:
            self.script_dirty.discard(name)
            try:
                has_file = bool(self._find_script_file_in(self._script_dir(name)))
            except Exception:
                has_file = False
            if has_file:
                self.script_on_disk.add(name)
            else:
                self.script_on_disk.discard(name)
        except Exception:
            pass

    def delete_script(self, name):
        try:
            manager = getattr(self, _afd('b7b4BX0kmN4bc4vFfZBY'), None)
            if manager is not None and name:
                try:
                    manager.stop_script(name)
                except Exception:
                    pass
        except Exception:
            pass
        for i in range(self.script_list.tree.topLevelItemCount()):
            it = self.script_list.tree.topLevelItem(i)
            if it.text(0) == name:
                self.script_list.tree.takeTopLevelItem(i)
                break
        if self.active_script == name:
            try:
                self._cleanup_unsaved_card_folders()
            except Exception:
                pass
            self.scene.clear_graph()
            self.active_script = None
            self.scene.active_workflow_name = None
            self.view.set_empty_overlay_visible(True)
            try:
                self._refresh_window_binding_status()
            except Exception:
                pass
        try:
            base_dir = str(self.default_workflow_dir() or "")
        except Exception:
            base_dir = ""
        if base_dir:
            try:
                folder = os.path.join(base_dir, str(name or "").strip())
                if os.path.isdir(folder):
                    shutil.rmtree(folder, ignore_errors=True)
            except Exception:
                pass
        if name in self.scripts:
            del self.scripts[name]
        self.script_dirty.discard(name)
        self.script_on_disk.discard(name)
        try:
            self._refresh_run_buttons()
        except Exception:
            pass

    def _maybe_save_current(self) -> bool:

        if not self.active_script:
            return True
        _current = self.scene.serialize(workflow_name=self.active_script)
        _saved_raw = self.scripts.get(self.active_script)
        if _saved_raw is not None:
            _saved = dict(_saved_raw)
            if isinstance(_saved.get(_afd('Q7biFn0kmvI=')), dict):
                _saved[_afd('Q7biFn0kmvI=')] = {k: v for k, v in _saved[_afd('Q7biFn0kmvI=')].items() if k not in (_afd('RLvzD3EVmeAEeQ=='),)}
        else:
            _saved = None
        _is_empty = (not _current.get(_afd('XrzyB2c=')) and not _current.get(_afd('VbfxB2c=')))
        _need_save = False
        if _saved is None:
            _need_save = not _is_empty
        else:
            _need_save = not self._data_equal(_current, _saved)
        if not _need_save:
            self.script_dirty.discard(self.active_script)
            return True
        action = self._prompt_save_before_leave(self.active_script)
        if action == _afd('U7L4AXEm'):
            return False
        elif action == _afd('Q7LgBw=='):
            return self._do_save(self.active_script)
        elif action == _afd('VLrlAXU4mQ=='):
            self._discard_script_changes(self.active_script)
            return True
        return True

    def clear_active_script(self):

        try:
            manager = getattr(self, _afd('b7b4BX0kmN4bc4vFfZBY'), None)
            active = getattr(self, _afd('UbDiC2IvovIVYIzUbg=='), None)
            if manager is not None and active:
                try:
                    manager.stop_script(active)
                except Exception:
                    pass
        except Exception:
            pass
        try:
            self._cleanup_unsaved_card_folders()
        except Exception:
            pass
        self.scene.clear_graph()
        self.active_script = None
        self.scene.active_workflow_name = None
        self.status.showMessage(self._ui_text(_afd('Q6f3FmE5ou8ZTZbHaJxa/A==')), 1500)
        self.view.set_empty_overlay_visible(True)
        try:
            self._refresh_window_binding_status()
        except Exception:
            pass
        try:
            self._refresh_run_buttons()
        except Exception:
            pass

    def rename_script(self, old, new):
        if old == new:
            return
        try:
            manager = getattr(self, _afd('b7b4BX0kmN4bc4vFfZBY'), None)
            if manager is not None and old:
                try:
                    manager.stop_script(old)
                except Exception:
                    pass
        except Exception:
            pass
        if old in self.scripts:
            self.scripts[new] = self.scripts.pop(old)

        if old in self.script_dirty and new not in self.script_dirty:
            self.script_dirty.discard(old)
            self.script_dirty.add(new)
        if old in self.script_on_disk and new not in self.script_on_disk:
            self.script_on_disk.discard(old)
            self.script_on_disk.add(new)

        self._suppress_fs_sync = True
        try:
            self._rename_workflow_folder(old, new)
        except Exception:
            pass
        finally:
            self._suppress_fs_sync = False
        if self.active_script == old:
            self.active_script = new
            self.scene.active_workflow_name = new
            for node in self.scene.nodes.values():
                node.workflow_name = new
            try:
                self._refresh_status_text()
            except Exception:
                pass
        try:
            self._refresh_run_buttons()
        except Exception:
            pass

    def _rename_workflow_folder(self, old: str, new: str):
        base_dir = ""
        try:
            base_dir = str(self.default_workflow_dir() or "")
        except Exception:
            base_dir = ""
        if not base_dir:
            return
        old_name = str(old or "").strip()
        new_name = str(new or "").strip()
        if not old_name or not new_name or old_name == new_name:
            return
        old_dir = os.path.join(base_dir, old_name)
        new_dir = os.path.join(base_dir, new_name)
        if not os.path.isdir(old_dir):
            return
        if os.path.abspath(old_dir) == os.path.abspath(new_dir):
            return
        if not os.path.exists(new_dir):
            try:
                os.rename(old_dir, new_dir)

                _af_old = os.path.join(new_dir, f"{old_name}.af")
                _af_new = os.path.join(new_dir, f"{new_name}.af")
                for _src, _dst in ((_af_old, _af_new),
                                   (os.path.join(new_dir, _afd('R7zkCXImkvZYc4M=')), _af_new)):
                    if os.path.isfile(_src) and not os.path.isfile(_dst):
                        try:
                            os.rename(_src, _dst)
                        except Exception:
                            pass
                        break
                try:
                    self.status.showMessage(L(_afd('RbrJBHsmmeQETZfBdJRH7Zw=')), 2000)
                except Exception:
                    pass
                return
            except Exception:
                pass
        os.makedirs(new_dir, exist_ok=True)

        def _pick_unique_dest(path: str) -> str:
            if not os.path.exists(path):
                return path
            base, ext = os.path.splitext(path)
            k = 2
            while True:
                cand = f"{base}_{k}{ext}"
                if not os.path.exists(cand):
                    return cand
                k += 1

        try:
            for name in os.listdir(old_dir):
                src = os.path.join(old_dir, name)
                dst = os.path.join(new_dir, name)
                dst = _pick_unique_dest(dst)
                try:
                    shutil.move(src, dst)
                except Exception:
                    pass
        except Exception:
            pass
        try:
            if not os.listdir(old_dir):
                os.rmdir(old_dir)
        except Exception:
            pass
        try:
            self.status.showMessage(L(_afd('RbrJBHsmmeQETZbddJZP7A==')), 2000)
        except Exception:
            pass
