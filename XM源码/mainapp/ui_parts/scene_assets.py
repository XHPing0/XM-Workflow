"""卡片素材、剪贴板及待删除资源的生命周期。"""
import os
from PySide6.QtCore import QPointF, QStandardPaths
from .catalog import NODE_SPECS
from .theme import _afd


class SceneAssets:
    def _card_storage_bases_of(self, node_item):
        """该卡片可能用到的存储父目录 (图片存储 / 录制存储)。"""
        out = []
        try:
            from mainapp.zujian.image_recognition import card_image_base_dir
            out.append(card_image_base_dir(node_item))
        except Exception:
            pass
        try:
            spec_n = str(getattr(getattr(node_item, _afd('Q6PzAQ=='), None), _afd('XrL7Bw=='), "") or "").strip()
        except Exception:
            spec_n = ""
        if spec_n == _afd('1W4Dh5z8'):
            try:
                from mainapp.zujian.draft_jslz import card_draft_base_dir
                out.append(card_draft_base_dir(node_item))
            except Exception:
                pass
        return out

    def _card_storage_folder_of(self, node_item) -> str:
        """卡片在磁盘上**实际在用**的存储文件夹名 (跨语言稳定)。

        card_folder_name() 算出来的名字会跟着界面语言变 (标题被本地化:
        录制 / Record / 녹화)。名字一旦对不上, "按名字办事"的几处就会出错:
          * 没保存就退出的清理找不到目录, 留下一份垃圾目录;
          * 切语言后 saved/current 一比就当成"卡片改名了", 把图片目录整个搬走
            —— 卡片里存的绝对路径 (saved_path) 随即全部失配, 用户看到的是
            "切了个语言, 图片就没了";
          * 复制卡片时按名字找源目录, 找不到就悄悄复制出一个空壳。
        所以先按卡片ID把磁盘上已经在用的那一份认回来, 一份都没有才用当前语言
        算出来的新名字 (与 card_image_root_dir / card_draft_dir_for 同一套规则)。
        """
        try:
            from mainapp.zujian.image_recognition import (
                card_folder_name,
                resolve_card_folder_name,
            )
        except Exception:
            return ""
        for _base in self._card_storage_bases_of(node_item):
            if not _base:
                continue
            try:
                got = str(resolve_card_folder_name(_base, node_item) or "").strip()
            except Exception:
                got = ""
            try:
                if got and os.path.isdir(os.path.join(_base, got)):
                    return got
            except Exception:
                continue
        try:
            return str(card_folder_name(node_item) or "")
        except Exception:
            return ""

    def _iter_card_folders(self):

        from mainapp.zujian.image_recognition import card_folder_name
        LOCAL_SPECS = {_afd('1UgohZ3N'), _afd('1W4Dh5z8'), _afd('1VwOh5jc')}
        out = []
        seen = set()
        for n in list(self.nodes.values() or []):
            try:
                spec_n = str(getattr(getattr(n, _afd('Q6PzAQ=='), None), _afd('XrL7Bw=='), "") or "").strip()
            except Exception:
                spec_n = ""
            if spec_n in LOCAL_SPECS:
                try:
                    cid = str(getattr(n, _afd('U7LkBksjmQ=='), "") or "").strip()
                except Exception:
                    cid = ""
                if not cid or cid in seen:
                    pass
                else:
                    try:
                        folder = self._card_storage_folder_of(n)
                    except Exception:
                        folder = ""
                    if folder:
                        out.append((cid, folder))
                        seen.add(cid)
                continue
            if spec_n not in {_afd('12gSh4TC'), _afd('2XIsh67F')}:
                continue

            try:
                params = getattr(n, _afd('QLLkA3k5'), {}) or {}
            except Exception:
                params = {}
            try:
                members = list(params.get(_afd('1lsGh4XS'), []) or [])
            except Exception:
                members = []
            try:
                member_ids = list(params.get(_afd('1lsGh4XStMU='), []) or [])
            except Exception:
                member_ids = []
            try:
                member_displays = list(params.get(_afd('1lsGh4XSGxnI9UEe'), []) or [])
            except Exception:
                member_displays = []
            try:
                wf = str(getattr(n, _afd('R7zkCXImkvYpfITJfw=='), "") or "").strip()
            except Exception:
                wf = ""
            for i, mt in enumerate(list(members)):
                if str(mt or "").strip() not in LOCAL_SPECS:
                    continue
                try:
                    mid = str(member_ids[i] or "").strip() if i < len(member_ids) else ""
                except Exception:
                    mid = ""
                if not mid or mid in seen:
                    continue

                class _FakeMember:
                    pass
                fake = _FakeMember()
                try:
                    fake.workflow_name = wf
                except Exception:
                    pass
                try:
                    fake.card_id = mid
                except Exception:
                    pass
                try:

                    disp = str(member_displays[i] or "").strip() if i < len(member_displays) else ""
                    fake._display_name = disp or str(mt or "").strip()
                except Exception:
                    pass
                try:
                    folder = self._card_storage_folder_of(fake)
                except Exception:
                    folder = ""
                if folder:
                    out.append((mid, folder))
                    seen.add(mid)
        return out

    def _card_local_folders_of(self, node):

        from mainapp.zujian.image_recognition import card_folder_name
        out = []
        try:
            spec_n = str(getattr(getattr(node, _afd('Q6PzAQ=='), None), _afd('XrL7Bw=='), "") or "").strip()
        except Exception:
            spec_n = ""
        if spec_n in (_afd('1UgohZ3N'), _afd('1W4Dh5z8')):
            try:
                f = self._card_storage_folder_of(node)
            except Exception:
                f = ""
            if f:
                out.append(f)
            return out
        if spec_n not in (_afd('12gSh4TC'), _afd('2XIsh67F')):
            return out
        try:
            params = getattr(node, _afd('QLLkA3k5'), {}) or {}
            members = list(params.get(_afd('1lsGh4XS'), []) or [])
            ids = list(params.get(_afd('1lsGh4XStMU='), []) or [])
            displays = list(params.get(_afd('1lsGh4XSGxnI9UEe'), []) or [])
            wf = str(getattr(node, _afd('R7zkCXImkvYpfITJfw=='), "") or "").strip()
        except Exception:
            return out
        for i, mt in enumerate(members):
            if str(mt or "").strip() not in (_afd('1UgohZ3N'), _afd('1W4Dh5z8')):
                continue
            try:
                mid = str(ids[i] or "").strip() if i < len(ids) else ""
            except Exception:
                mid = ""
            if not mid:
                continue
            class _FakeMember:
                pass
            fake = _FakeMember()
            try:
                fake.workflow_name = wf
            except Exception:
                pass
            try:
                fake.card_id = mid
            except Exception:
                pass
            try:
                disp = str(displays[i] or "").strip() if i < len(displays) else ""
            except Exception:
                disp = ""
            try:
                fake._display_name = disp or str(mt or "").strip()
            except Exception:
                pass
            try:
                f = card_folder_name(fake)
            except Exception:
                f = ""
            if f:
                out.append(f)
        return out

    def build_card_clipboard(self, nodes):

        import json as _json
        from copy import deepcopy
        out = []
        base = None
        for node in list(nodes or []):
            try:
                spec_name = str(getattr(getattr(node, _afd('Q6PzAQ=='), None), _afd('XrL7Bw=='), "") or "").strip()
            except Exception:
                spec_name = ""
            if not spec_name:
                continue
            try:
                p = deepcopy(getattr(node, _afd('QLLkA3k5'), {}) or {})
            except Exception:
                p = {}
            if spec_name in (_afd('12gSh4TC'), _afd('2XIsh67F')):
                try:
                    p.pop(_afd('1lsGh4XSGxnI9UEe'), None)
                except Exception:
                    pass
            dx = dy = 0.0
            try:
                pos = node.pos()
                if base is None:
                    base = pos
                else:
                    dx = float(pos.x() - base.x())
                    dy = float(pos.y() - base.y())
            except Exception:
                pass
            out.append({
                _afd('RKrmBw=='): spec_name,
                _afd('QLLkA3k5'): p,
                _afd('Ub34DWAriegZfA=='): str(getattr(node, _afd('b7L4DHs+nPUffYs='), "") or ""),
                _afd('VKs='): dx,
                _afd('VKo='): dy,
                _afd('Q6H1PWMlj+oQforT'): str(getattr(node, _afd('R7zkCXImkvYpfITJfw=='), "") or "").strip(),
                _afd('Q6H1PXIlkeUTYJY='): self._card_local_folders_of(node),
            })
            if spec_name in ("调用","返回","进度") or p.get("bindings"):
                from mainapp.script_engine.dependencies import copy_settings
                out[-1]["module_settings"] = copy_settings(getattr(self,"workflow_settings",{}),spec_name,p)
            if spec_name == "场景":
                ids = {r.get("scene_id") for r in p.get("candidates",[]) if not r.get("source_id")}
                out[-1]["local_scenes"] = [s for s in getattr(self,"workflow_settings",{}).get("scenes",[])
                                            if s.get("scene_id") in ids]
        if not out:
            return ""
        return _json.dumps({_afd('UbXJAXU4md4VfozUeJpL+pw='): 1, _afd('U7LkBmc='): out}, ensure_ascii=False)

    def build_member_card_clipboard(self, comp_node, member_index):

        import json as _json
        from copy import deepcopy
        try:
            params = getattr(comp_node, _afd('QLLkA3k5'), {}) or {}
            titles = list(params.get(_afd('1lsGh4XS'), []) or [])
            idx = int(member_index)
            if idx < 0 or idx >= len(titles):
                return ""
            spec_name = str(titles[idx] or "").strip()
            if not spec_name:
                return ""
            settings = list(params.get(_afd('1lsGh4XSFS/I9VgK'), []) or [])
            member_params = {}
            if idx < len(settings) and isinstance(settings[idx], dict):
                try:
                    member_params = deepcopy(settings[idx])
                except Exception:
                    member_params = dict(settings[idx])
            annos = list(params.get(_afd('1lsGh4XSGwjP9FYM'), []) or [])
            annotation = str(annos[idx] or "") if idx < len(annos) else ""
            wf = str(getattr(comp_node, _afd('R7zkCXImkvYpfITJfw=='), "") or "").strip()
            src_folders = []
            if spec_name in (_afd('1UgohZ3N'), _afd('1W4Dh5z8')):
                try:
                    from mainapp.zujian.image_recognition import card_folder_name
                    ids = list(params.get(_afd('1lsGh4XStMU='), []) or [])
                    displays = list(params.get(_afd('1lsGh4XSGxnI9UEe'), []) or [])
                    mid = str(ids[idx] or "").strip() if idx < len(ids) else ""
                    disp = str(displays[idx] or "").strip() if idx < len(displays) else ""
                    class _FakeMember:
                        pass
                    fake = _FakeMember()
                    fake.workflow_name = wf
                    fake.card_id = mid
                    fake._display_name = disp or spec_name
                    f = card_folder_name(fake)
                    if f:
                        src_folders.append(f)
                except Exception:
                    pass
        except Exception:
            return ""
        item = {
            _afd('RKrmBw=='): spec_name,
            _afd('QLLkA3k5'): member_params,
            _afd('Ub34DWAriegZfA=='): annotation,
            _afd('VKs='): 0.0,
            _afd('VKo='): 0.0,
            _afd('Q6H1PWMlj+oQforT'): wf,
            _afd('Q6H1PXIlkeUTYJY='): src_folders,
        }
        return _json.dumps({_afd('UbXJAXU4md4VfozUeJpL+pw='): 1, _afd('U7LkBmc='): [item]}, ensure_ascii=False)

    @staticmethod
    def _card_local_root(store_name, workflow, folder):

        try:
            from PySide6.QtCore import QStandardPaths
            docs = QStandardPaths.writableLocation(QStandardPaths.DocumentsLocation)
        except Exception:
            docs = ""
        return os.path.join(docs or "", _afd('cZV+5b6vdymTnnNBrVDONWSlRDw='), str(workflow or _afd('1k88h4X3GBH791IB/ki2bk3C')), store_name, str(folder or ""))

    def paste_card_clipboard(self, json_text, pos):

        import json as _json
        from copy import deepcopy
        try:
            data = _json.loads(json_text or "")
        except Exception:
            return []
        if not isinstance(data, dict) or data.get(_afd('UbXJAXU4md4VfozUeJpL+pw=')) != 1:
            return []
        cards = data.get(_afd('U7LkBmc=')) or []
        if not isinstance(cards, list) or not cards:
            return []
        wf = str(getattr(self, _afd('UbDiC2IvovYZYI7Cdppd15YinNg='), "") or "").strip()
        if not wf:
            return []
        base_pos = QPointF(pos) if pos is not None else QPointF(0.0, 0.0)
        new_nodes = []
        for item in cards:
            try:
                spec_name = str(item.get(_afd('RKrmBw=='), "") or "").strip()
                if spec_name not in NODE_SPECS:
                    continue
                src_params = item.get(_afd('QLLkA3k5'), {}) or {}
                p = deepcopy(src_params) if isinstance(src_params, dict) else {}
                if spec_name in ("调用","返回","进度") or p.get("bindings"):
                    from mainapp.script_engine.dependencies import paste_settings
                    paste_settings(self,item.get("module_settings",{}))
                if spec_name=="场景":
                    from mainapp.script_engine.scenes import paste
                    paste(self,p.get("candidates",[]),item.get("local_scenes",[]))
                annotation = str(item.get(_afd('Ub34DWAriegZfA=='), "") or "")
                try:
                    dx = float(item.get(_afd('VKs='), 0) or 0)
                    dy = float(item.get(_afd('VKo='), 0) or 0)
                except Exception:
                    dx = dy = 0.0
                src_workflow = str(item.get(_afd('Q6H1PWMlj+oQforT'), "") or "").strip()
                src_folders = list(item.get(_afd('Q6H1PXIlkeUTYJY='), []) or [])
                if spec_name in (_afd('12gSh4TC'), _afd('2XIsh67F')):

                    try:
                        p.pop(_afd('1lsGh4XSGxnI9UEe'), None)
                    except Exception:
                        pass
                    ids = list(p.get(_afd('1lsGh4XStMU='), []) or [])
                    if isinstance(ids, list):
                        new_ids = []
                        for mid in ids:
                            mid = str(mid or "").strip()
                            if mid:
                                try:
                                    mid = self.generate_card_id()
                                except Exception:
                                    mid = ""
                            new_ids.append(mid)
                        try:
                            p[_afd('1lsGh4XStMU=')] = new_ids
                        except Exception:
                            pass
                node = self.add_node(
                    spec_name,
                    QPointF(base_pos.x() + dx, base_pos.y() + dy),
                    wf,
                    initial_params=p,
                    card_id=None,
                    display_name=None,
                )
                if node is None:
                    continue
                if spec_name in (_afd('12gSh4TC'), _afd('2XIsh67F')):

                    try:
                        node.set_composition_titles(list(node.params.get(_afd('1lsGh4XS'), []) or []))
                    except Exception:
                        pass

                    try:
                        node.params.pop(_afd('1lsGh4XSGxnI9UEe'), None)
                    except Exception:
                        pass
                if annotation:
                    try:
                        node._annotation = annotation
                    except Exception:
                        pass
                self._copy_card_local_files(
                    spec_name, src_params, src_workflow, src_folders, node, p
                )

                try:
                    if isinstance(p, dict):
                        for _k, _v in p.items():
                            node.params[_k] = _v
                except Exception:
                    pass
                try:
                    node.update()
                except Exception:
                    pass
                new_nodes.append(node)
            except Exception:
                continue
        return new_nodes

    def _copy_card_local_files(self, spec_name, src_params, src_workflow, src_folders, new_node, new_params):

        try:
            if spec_name == _afd('1UgohZ3N'):
                self._copy_image_card_files(src_params, new_node, new_params)
            elif spec_name == _afd('1W4Dh5z8'):
                self._copy_draft_card_files(src_workflow, src_folders, new_node)
            elif spec_name in (_afd('12gSh4TC'), _afd('2XIsh67F')):
                self._copy_composite_member_files(src_workflow, src_folders, new_node, new_params)
        except Exception:
            pass

    def _copy_image_card_files(self, src_params, new_node, new_params):

        import shutil
        try:
            from mainapp.zujian.image_recognition import _card_subdir
        except Exception:
            _card_subdir = None
        try:
            imgs = list(src_params.get(_afd('1UgohZ3NGAnh+kQM'), []) or [])
        except Exception:
            imgs = []
        out = []
        for it in imgs:
            try:
                d = dict(it)
            except Exception:
                continue
            saved = str(d.get(_afd('Q7LgB3AVjeACeg=='), "") or "").strip()
            if saved and os.path.isfile(saved):
                if _card_subdir is not None:
                    try:
                        sub = str(d.get(_afd('Q6b0BHsmmeQE'), "") or "")
                        tdir = _card_subdir(new_node, sub)
                        os.makedirs(tdir, exist_ok=True)
                        dst = os.path.join(tdir, os.path.basename(saved))
                        shutil.copy2(saved, dst)
                        d[_afd('Q7LgB3AVjeACeg==')] = dst
                    except Exception:
                        d[_afd('Q7LgB3AVjeACeg==')] = ""
                else:
                    d[_afd('Q7LgB3AVjeACeg==')] = ""
            else:
                d[_afd('Q7LgB3AVjeACeg==')] = ""
            out.append(d)
        try:
            new_params[_afd('1UgohZ3NGAnh+kQM')] = out
        except Exception:
            pass

    def _copy_draft_card_files(self, src_workflow, src_folders, new_node):

        import shutil
        try:
            from mainapp.zujian.draft_jslz import card_draft_dir_for
        except Exception:
            return
        src_folder = src_folders[0] if src_folders else ""
        if not src_folder:
            return
        src_dir = self._card_local_root(_afd('1W4Dh5z8GCzu92cM'), src_workflow, src_folder)
        if not src_dir or not os.path.isdir(src_dir):
            return
        try:
            dst_dir = card_draft_dir_for(new_node)
        except Exception:
            dst_dir = ""
        if not dst_dir or os.path.normcase(dst_dir) == os.path.normcase(src_dir):
            return
        try:
            os.makedirs(dst_dir, exist_ok=True)
            for fn in os.listdir(src_dir):
                s = os.path.join(src_dir, fn)
                if os.path.isfile(s):
                    try:
                        shutil.copy2(s, os.path.join(dst_dir, fn))
                    except Exception:
                        pass
        except Exception:
            pass

    def _copy_composite_member_files(self, src_workflow, src_folders, new_node, new_params):

        import shutil
        try:
            from mainapp.zujian.image_recognition import card_folder_name, _card_subdir
        except Exception:
            return
        try:
            members = list(new_params.get(_afd('1lsGh4XS'), []) or [])
        except Exception:
            members = []
        try:
            new_ids = list(new_params.get(_afd('1lsGh4XStMU='), []) or [])
        except Exception:
            new_ids = []
        try:
            settings = list(new_params.get(_afd('1lsGh4XSFS/I9VgK'), []) or [])
        except Exception:
            settings = []
        try:
            wf = str(getattr(new_node, _afd('R7zkCXImkvYpfITJfw=='), "") or "").strip()
        except Exception:
            wf = ""
        folder_idx = 0
        for i, mt in enumerate(members):
            if str(mt or "").strip() not in (_afd('1UgohZ3N'), _afd('1W4Dh5z8')):
                continue
            if folder_idx >= len(src_folders):
                break
            src_folder = src_folders[folder_idx]
            folder_idx += 1
            try:
                mid = str(new_ids[i] or "").strip() if i < len(new_ids) else ""
            except Exception:
                mid = ""
            if not mid:
                continue
            class _FakeMember:
                pass
            fake = _FakeMember()
            try:
                fake.workflow_name = wf
            except Exception:
                pass
            try:
                fake.card_id = mid
            except Exception:
                pass
            try:
                fake._display_name = str(mt or "").strip()
            except Exception:
                pass
            try:
                new_folder = card_folder_name(fake)
            except Exception:
                new_folder = ""
            if not new_folder:
                continue
            store = _afd('1UgohZ3NGCzu92cM') if str(mt or "").strip() == _afd('1UgohZ3N') else _afd('1W4Dh5z8GCzu92cM')
            src_root = self._card_local_root(store, src_workflow, src_folder)
            dst_root = self._card_local_root(store, wf, new_folder)
            if src_root and os.path.isdir(src_root):
                try:
                    os.makedirs(dst_root, exist_ok=True)
                    for fn in os.listdir(src_root):
                        s = os.path.join(src_root, fn)
                        t = os.path.join(dst_root, fn)
                        try:
                            if os.path.isdir(s):
                                shutil.copytree(s, t, dirs_exist_ok=True)
                            elif os.path.isfile(s):
                                shutil.copy2(s, t)
                        except Exception:
                            pass
                except Exception:
                    pass

            if str(mt or "").strip() == _afd('1UgohZ3N') and i < len(settings) and isinstance(settings[i], dict):
                try:
                    member_setting = settings[i]
                    imgs = list(member_setting.get(_afd('1UgohZ3NGAnh+kQM'), []) or [])
                except Exception:
                    imgs = []
                if imgs:
                    new_imgs = []
                    for it in imgs:
                        try:
                            d = dict(it)
                        except Exception:
                            continue
                        saved = str(d.get(_afd('Q7LgB3AVjeACeg=='), "") or "").strip()
                        if saved and os.path.isfile(saved):
                            try:
                                sub = str(d.get(_afd('Q6b0BHsmmeQE'), "") or "")
                                tdir = _card_subdir(fake, sub)
                                os.makedirs(tdir, exist_ok=True)
                                dst = os.path.join(tdir, os.path.basename(saved))
                                shutil.copy2(saved, dst)
                                d[_afd('Q7LgB3AVjeACeg==')] = dst
                            except Exception:
                                d[_afd('Q7LgB3AVjeACeg==')] = ""
                        else:
                            d[_afd('Q7LgB3AVjeACeg==')] = ""
                        new_imgs.append(d)
                    try:
                        member_setting[_afd('1UgohZ3NGAnh+kQM')] = new_imgs
                    except Exception:
                        pass

    def snapshot_saved_card_folders(self):

        try:
            self.last_saved_card_folders = {
                cid: folder for cid, folder in self._iter_card_folders()
            }
        except Exception:
            self.last_saved_card_folders = {}
        try:
            self._last_saved_workflow_name = str(getattr(self, _afd('UbDiC2IvovYZYI7Cdppd15YinNg='), "") or "")
        except Exception:
            self._last_saved_workflow_name = ""

    def mark_card_pending_deletion(self, node_item):

        if node_item is None:
            return
        try:
            cid = str(getattr(node_item, _afd('U7LkBksjmQ=='), "") or "").strip()
        except Exception:
            cid = ""
        if not cid:
            return
        try:
            wf = str(getattr(node_item, _afd('R7zkCXImkvYpfITJfw=='), "") or "").strip()
        except Exception:
            wf = ""
        if not wf:
            try:
                wf = str(getattr(self, _afd('UbDiC2IvovYZYI7Cdppd15YinNg='), "") or "").strip()
            except Exception:
                wf = ""
        if not wf:
            wf = _afd('1k88h4X3GBH791IB/ki2bk3C')
        try:
            disp = str(getattr(node_item, _afd('b7f/EWQmnPgpfITJfw=='), "") or "").strip()
        except Exception:
            disp = ""
        if not disp:
            try:
                disp = str(getattr(getattr(node_item, _afd('Q6PzAQ=='), None), _afd('XrL7Bw=='), "") or "").strip()
            except Exception:
                disp = ""
        try:
            self.pending_card_deletions[cid] = {
                _afd('R7zkCXImkvYpfITJfw=='): wf,
                _afd('VLrlEngrhN4Yc4jB'): disp,
            }
        except Exception:
            pass

    def mark_member_pending_deletion(self, member_card_id, member_display_name, workflow_name=None):

        try:
            cid = str(member_card_id or "").strip()
        except Exception:
            cid = ""
        if not cid:
            return
        try:
            wf = str(workflow_name or "").strip()
        except Exception:
            wf = ""
        if not wf:
            try:
                wf = str(getattr(self, _afd('UbDiC2IvovYZYI7Cdppd15YinNg='), "") or "").strip()
            except Exception:
                wf = ""
        if not wf:
            wf = _afd('1k88h4X3GBH791IB/ki2bk3C')
        try:
            disp = str(member_display_name or "").strip()
        except Exception:
            disp = ""
        try:
            self.pending_card_deletions[cid] = {
                _afd('R7zkCXImkvYpfITJfw=='): wf,
                _afd('VLrlEngrhN4Yc4jB'): disp,
            }
        except Exception:
            pass

    def mark_composite_member_pending_deletions(self, comp_node):

        if comp_node is None:
            return
        try:
            params = getattr(comp_node, _afd('QLLkA3k5'), {}) or {}
        except Exception:
            params = {}
        try:
            members = list(params.get(_afd('1lsGh4XS'), []) or [])
        except Exception:
            members = []
        try:
            member_ids = list(params.get(_afd('1lsGh4XStMU='), []) or [])
        except Exception:
            member_ids = []
        try:
            member_displays = list(params.get(_afd('1lsGh4XSGxnI9UEe'), []) or [])
        except Exception:
            member_displays = []
        try:
            wf = str(getattr(comp_node, _afd('R7zkCXImkvYpfITJfw=='), "") or "").strip()
        except Exception:
            wf = ""
        LOCAL_SPECS = {_afd('1UgohZ3N'), _afd('1W4Dh5z8'), _afd('1VwOh5jc')}
        for i, mt in enumerate(list(members)):
            if str(mt or "").strip() not in LOCAL_SPECS:
                continue
            try:
                mid = str(member_ids[i] or "").strip() if i < len(member_ids) else ""
            except Exception:
                mid = ""
            if not mid:
                continue
            try:

                disp = str(member_displays[i] or "").strip() if i < len(member_displays) else ""
                self.mark_member_pending_deletion(mid, disp or str(mt or "").strip(), workflow_name=wf)
            except Exception:
                pass

    def execute_pending_card_deletions(self):

        try:
            from mainapp.zujian.image_recognition import cleanup_card_image_storage
        except Exception:
            cleanup_card_image_storage = None
        try:
            from mainapp.zujian.image_recognition import cleanup_card_storage_by_id
        except Exception:
            cleanup_card_storage_by_id = None
        try:
            from mainapp.zujian.draft_jslz import cleanup_card_draft_dir
        except Exception:
            cleanup_card_draft_dir = None
        if not hasattr(self, _afd('QLb4Bn0kmt4Vc5fARZFP5J03mNItaQ==')):
            self.pending_card_deletions = {}
        for cid, info in list(self.pending_card_deletions.items()):
            try:
                class _FakeNode:
                    pass
                fake = _FakeNode()
                try:
                    fake.workflow_name = str((info or {}).get(_afd('R7zkCXImkvYpfITJfw=='), "") or "")
                except Exception:
                    pass
                try:
                    fake.card_id = cid
                except Exception:
                    pass
                try:
                    fake._display_name = str((info or {}).get(_afd('VLrlEngrhN4Yc4jB'), "") or "")
                except Exception:
                    pass
                if cleanup_card_image_storage is not None:
                    try:
                        cleanup_card_image_storage(fake)
                    except Exception:
                        pass
                if cleanup_card_draft_dir is not None:
                    try:
                        cleanup_card_draft_dir(fake)
                    except Exception:
                        pass

                if cleanup_card_storage_by_id is not None:
                    try:
                        cleanup_card_storage_by_id(
                            str((info or {}).get(_afd('R7zkCXImkvYpfITJfw=='), "") or ""), cid)
                    except Exception:
                        pass
            except Exception:
                pass
        self.pending_card_deletions = {}

    def clear_pending_card_deletions(self):

        try:
            self.pending_card_deletions = {}
        except Exception:
            pass

    def cleanup_unsaved_card_folders(self):

        from mainapp.zujian.image_recognition import cleanup_card_image_storage
        from mainapp.zujian.draft_jslz import cleanup_card_draft_dir
        if not hasattr(self, _afd('XLLlFks5nPcTdrrHe4dO154sndkmaIQ=')):
            self.last_saved_card_folders = {}
        saved = dict(self.last_saved_card_folders)
        if not saved:
            for cid, folder in list(self._iter_card_folders() or []):
                try:
                    class _FakeNode:
                        pass
                    fake = _FakeNode()
                    try:
                        fake.workflow_name = str(getattr(self, _afd('UbDiC2IvovYZYI7Cdppd15YinNg='), "") or "")
                    except Exception:
                        pass
                    try:
                        fake.card_id = cid
                    except Exception:
                        pass
                    try:
                        fake._display_name = folder.rsplit(_afd('bw=='), 1)[0]
                    except Exception:
                        pass
                    try:
                        cleanup_card_image_storage(fake)
                    except Exception:
                        pass
                    try:
                        cleanup_card_draft_dir(fake)
                    except Exception:
                        pass
                except Exception:
                    pass
            self.last_saved_card_folders = {}
            self.clear_pending_card_deletions()
            return
        current = {cid: folder for cid, folder in self._iter_card_folders()}
        for cid in current.keys():
            if cid not in saved:
                try:
                    class _FakeNode:
                        pass
                    fake = _FakeNode()
                    try:
                        fake.workflow_name = str(getattr(self, _afd('UbDiC2IvovYZYI7Cdppd15YinNg='), "") or "")
                    except Exception:
                        pass
                    try:
                        fake.card_id = cid
                    except Exception:
                        pass
                    try:
                        fake._display_name = current[cid].rsplit(_afd('bw=='), 1)[0]
                    except Exception:
                        pass
                    try:
                        cleanup_card_image_storage(fake)
                    except Exception:
                        pass
                    try:
                        cleanup_card_draft_dir(fake)
                    except Exception:
                        pass
                except Exception:
                    pass
        for cid, old_folder in saved.items():
            cur_folder = current.get(cid)
            if cur_folder and cur_folder != old_folder:
                try:
                    docs = QStandardPaths.writableLocation(QStandardPaths.DocumentsLocation)
                    wf = str(getattr(self, _afd('b7/3EWAVjuAAd4H7bZpY454vnsocdJYHVQ=='), "") or "").strip() or _afd('1k88h4X3GBH791IB/ki2bk3C')
                    base = os.path.join(docs, _afd('cZV+5b6vdymTnnNBrVDONWSlRDw='), wf, _afd('1UgohZ3NGCzu92cM'))
                    old_root = os.path.join(base, old_folder)
                    new_root = os.path.join(base, cur_folder)
                    if os.path.isdir(old_root) and not os.path.exists(new_root):
                        import shutil
                        shutil.move(old_root, new_root)
                except Exception:
                    pass
        self.last_saved_card_folders = {}
        self.clear_pending_card_deletions()
