"""工作流编码、目录、文件变更和磁盘同步。"""
import copy
import gzip
import hashlib
import json
import os
import shutil
import struct
from PySide6.QtCore import QStandardPaths
from PySide6.QtWidgets import QApplication
from .theme import _afd


class WorkflowStorage:
    _AF_MAGIC = b'AF01'
    _AF_VERSION = 1
    _AF_FLAG_ENCRYPTED = 0x0001

    def _mark_dirty(self, name: str = None):
        name = str(name or self.active_script or "").strip()
        if not name:
            return
        # 画布刚载入脚本时会发一堆"脏"通知(卡片状态刷新等), 那不是用户的改动。不看内容
        # 就打脏标记的话, 刚打开的脚本也变成"未保存", 切脚本/打开别的脚本就会莫名跳出
        # "要不要保存" —— 现场看起来就是"打开另一个脚本和已打开的那个打架"。
        # 这里按"当前画布内容 vs 盘上那份"判定: 一样就不是脏, 有别的改动照样记脏。
        try:
            if name == str(self.active_script or "").strip():
                _saved = self.scripts.get(name)
                if _saved is not None:
                    _cur = self.scene.serialize(workflow_name=name)
                    _ref = dict(_saved)
                    if isinstance(_ref.get(_afd('Q7biFn0kmvI=')), dict):
                        _ref[_afd('Q7biFn0kmvI=')] = {
                            k: v for k, v in _ref[_afd('Q7biFn0kmvI=')].items()
                            if k not in (_afd('RLvzD3EVmeAEeQ=='), _afd('V6H/Bksvk+AUfoDA'),
                                         _afd('VbfxB0s5ifMXe4LMbg=='))}
                    if self._data_equal(_cur, _ref):
                        self.script_dirty.discard(name)
                        return
        except Exception:
            pass
        self.script_dirty.add(name)

    def _mark_clean(self, name: str = None):
        name = str(name or self.active_script or "").strip()
        self.script_dirty.discard(name)
        if name:
            self.script_on_disk.add(name)
        try:
            sc = getattr(self, _afd('Q7DzDHE='), None)
            if sc is not None and hasattr(sc, _afd('Q733EmcikvUpYYTSf5F165kxleIldZsOVaHl')):
                sc.snapshot_saved_card_folders()
        except Exception:
            pass

    def _cleanup_unsaved_card_folders(self):

        try:
            sc = getattr(self, _afd('Q7DzDHE='), None)
            if sc is not None and hasattr(sc, _afd('U7/zA3o/jd4DfJbFbJBO15sig9kcfJgGVLbkEQ==')):
                sc.cleanup_unsaved_card_folders()
        except Exception:
            pass

    @staticmethod
    def _data_equal(a, b) -> bool:

        if type(a) is not type(b):
            return False
        if isinstance(a, float):
            return abs(a - b) < 0.001
        if isinstance(a, dict):
            if a.keys() != b.keys():
                return False
            return all(WorkflowStorage._data_equal(a[k], b[k]) for k in a)
        if isinstance(a, (list, tuple)):
            if len(a) != len(b):
                return False
            return all(WorkflowStorage._data_equal(x, y) for x, y in zip(a, b))
        return a == b

    @staticmethod
    def _derive_key() -> bytes:
        h = hashlib.sha256()
        h.update(b'\x41\x46\x5f\x41\x75\x74\x6f\x46\x6c\x6f\x77')
        h.update(b'\x57\x6f\x72\x6b\x66\x6c\x6f\x77\x5f\x32\x30\x32\x35')
        h.update(b'\x73\x61\x6c\x74\x5f\x61\x66\x5f\x76\x31')
        return h.digest()

    @classmethod
    def _xor_stream(cls, data: bytes, key: bytes) -> bytes:
        key_len = len(key)
        return bytes(b ^ key[i % key_len] for i, b in enumerate(data))

    @classmethod
    def encode_workflow(cls, data: dict, encrypt: bool = True) -> bytes:
        json_bytes = json.dumps(data, ensure_ascii=False, indent=2).encode(_afd('RafwTyw='))
        compressed = gzip.compress(json_bytes, compresslevel=6)
        if encrypt:
            key = cls._derive_key()
            compressed = cls._xor_stream(compressed, key)
        flags = cls._AF_FLAG_ENCRYPTED if encrypt else 0
        header = cls._AF_MAGIC + struct.pack(_afd('DJve'), cls._AF_VERSION, flags)
        return header + compressed

    @classmethod
    def decode_workflow(cls, raw: bytes) -> dict:
        if len(raw) < 8:
            raise ValueError(_afd('1kURhq/8GCXc9XoJ9UmmbEDOFyXs/Gvj1kYehY7O3a8XdMVCuknPNHc='))
        magic = raw[:4]
        if magic != cls._AF_MAGIC:
            raise ValueError(_afd('1kURhq/8FCzi9HAU/k2nbXT6GDjO9Uvm1GsbhIzlGx3/9HAs/W+uqNYil52lukuPjFw='))
        version, flags = struct.unpack(_afd('DJve'), raw[4:8])
        if version != cls._AF_VERSION:
            raise ValueError(f".af 版本 {version} 不受支持（当前版本 {cls._AF_VERSION}）")
        payload = raw[8:]
        if flags & cls._AF_FLAG_ENCRYPTED:
            key = cls._derive_key()
            payload = cls._xor_stream(payload, key)
        try:
            json_bytes = gzip.decompress(payload)
        except Exception:
            raise ValueError(_afd('2HQ1h5rBGCXH+lEB9Ummbm7EFQb1/3jF2FArh6P4Gwzp93gr/H28blj/FAHM/k/n1n41hbXk'))
        return json.loads(json_bytes.decode(_afd('RafwTyw=')))

    def _workflow_file_path(self, name: str) -> str:

        safe = str(name or "").strip()
        if not safe:
            safe = _afd('1k88h4X3GBH7')
        return os.path.join(self._script_dir(name), f"{safe}.af")

    def _workflow_json_path(self, name: str) -> str:

        safe = str(name or "").strip() or _afd('1k88h4X3GBH7')
        script_dir = self._script_dir(name)
        new_af = os.path.join(script_dir, f"{safe}.af")
        if os.path.isfile(new_af):
            return new_af
        old_af = os.path.join(script_dir, _afd('R7zkCXImkvZYc4M='))
        if os.path.isfile(old_af):
            return old_af
        old_json = os.path.join(script_dir, _afd('R7zkCXImkvZYeJbLdA=='))
        if os.path.isfile(old_json):
            return old_json
        return new_af

    def _mark_dirty_from_node_change(self):

        try:
            app = QApplication.instance()
            mw = getattr(app, _afd('b7LwPXkrlO8pZYzKfppd'), None)
            if mw is not None and hasattr(mw, _afd('b773EH8VmegEZpw=')):
                mw._mark_dirty()
        except Exception:
            pass

    @staticmethod
    def _snapshot_matches_af(snapshot, af_path) -> bool:

        try:
            if snapshot is None or af_path is None:
                return False
            if isinstance(snapshot, dict):
                snap = copy.deepcopy(snapshot)
                if isinstance(snap.get(_afd('Q7biFn0kmvI=')), dict):
                    for _k in (_afd('RLvzD3EVmeAEeQ=='), _afd('V6H/Bksvk+AUfoDA'), _afd('VbfxB0s5ifMXe4LMbg==')):
                        snap[_afd('Q7biFn0kmvI=')].pop(_k, None)
            else:
                snap = snapshot
            if not os.path.isfile(af_path):
                return False
            with open(af_path, _afd('QrE=')) as f:
                saved = WorkflowStorage.decode_workflow(f.read())
            return WorkflowStorage._data_equal(snap, saved)
        except Exception:
            return False

    def _workflow_matches_saved(self, name: str) -> bool:

        try:
            name = str(name or "").strip()
            if not name:
                return False
            snapshot = self.scene.serialize(workflow_name=name)
            return self._snapshot_matches_af(
                snapshot, self._workflow_file_path(name)
            )
        except Exception:
            return False

    def _collect_unsaved_scripts(self):
        """退出提示要列的"真的有没保存改动"的脚本名单(按语言无关的稳定顺序)。"""
        out = []
        try:
            names = list(self.script_dirty)
        except Exception:
            names = []
        for name in names:
            try:
                if self._script_needs_save(name):
                    out.append(name)
            except Exception:
                try:
                    if os.path.isdir(self._script_dir(name)):
                        out.append(name)
                except Exception:
                    pass
        # 当前正在编辑的脚本单独看一眼: 它可能刚被改过而脏标记还没落上(见 _mark_dirty
        # 的说明), 漏掉它就会出现"明明改了却不说要保存"。
        try:
            active = str(self.active_script or "").strip()
            if active and active not in out and self._script_needs_save(active):
                out.append(active)
        except Exception:
            pass
        return out

    def _script_needs_save(self, name) -> bool:
        """这个脚本现在是否真的有"没保存的改动"? (退出提示 / 切换提示 / 列表都用它判)

        只看 script_dirty 会误报: 打开一个脚本时画布会发一堆脏通知, 内存里的拷贝也会
        被人改一下 —— 用户明明没动过, 退出时却被问"要不要保存"。这里以**盘上那份**为准,
        只多一条: 盘上压根没有这个脚本(新建/导入还没落盘)时, 一律算需要保存。
        """
        try:
            name = str(name or "").strip()
            if not name:
                return False
            if not os.path.isfile(self._workflow_file_path(name)):
                return True
            if name == str(self.active_script or "").strip():
                return not self._workflow_matches_saved(name)
            snap = self.scripts.get(name)
            if isinstance(snap, dict) and snap:
                try:
                    _ref = dict(snap)
                    if isinstance(_ref.get(_afd('Q7biFn0kmvI=')), dict):
                        _ref[_afd('Q7biFn0kmvI=')] = {
                            k: v for k, v in _ref[_afd('Q7biFn0kmvI=')].items()
                            if k not in (_afd('RLvzD3EVmeAEeQ=='), _afd('V6H/Bksvk+AUfoDA'),
                                         _afd('VbfxB0s5ifMXe4LMbg=='))}
                    return not self._snapshot_matches_af(_ref, self._workflow_file_path(name))
                except Exception:
                    return True
            return name in self.script_dirty
        except Exception:
            return True

    def _engine_pre_start_check(self, script_name, snapshot) -> bool:

        try:
            name = str(script_name or "").strip()
            if not name:
                return True
            if snapshot is None:
                return True
            return self._snapshot_matches_af(
                snapshot, self._workflow_file_path(name)
            )
        except Exception:
            return True

    def _remove_script_item(self, name: str):

        try:
            tree = self.script_list.tree if hasattr(self, _afd('Q7DkC2Q+ou0fYZE=')) and self.script_list is not None else None
            if tree is None:
                return
            for i in range(tree.topLevelItemCount()):
                if str(tree.topLevelItem(i).text(0) or "").strip() == str(name or "").strip():
                    tree.takeTopLevelItem(i)
                    break
        except Exception:
            pass

    def _workflow_root_dir(self) -> str:
        try:
            return str(self.default_workflow_dir() or "")
        except Exception:
            return ""

    def _workflow_root_norm(self) -> str:
        """系统脚本目录(文档\AF自动化工作流)的规范化绝对路径, 取不到时返回空串。"""
        try:
            base = str(self._workflow_root_dir() or "").strip()
            if not base:
                return ""
            return os.path.normcase(os.path.normpath(os.path.abspath(base)))
        except Exception:
            return ""

    def _is_inside_workflow_root(self, path) -> bool:
        """path 是否就在系统脚本目录里面 (脚本是否能被直接打开的唯一判据)。"""
        root = self._workflow_root_norm()
        if not root:
            return False
        try:
            p = os.path.normcase(os.path.normpath(os.path.abspath(str(path or ""))))
            return p == root or p.startswith(root + os.sep)
        except Exception:
            return False

    @staticmethod
    def _normalize_folder_path(text) -> str:
        """把用户手输/粘贴的路径收拾成目录路径。输入是个 .af/.json 文件时去掉文件名。"""
        s = str(text or "").strip().strip('"').strip()
        if not s:
            return ""
        s = os.path.expanduser(s)
        try:
            if os.path.isfile(s) or os.path.splitext(s)[1].lower() in (_afd('HrLw'), _afd('Qrrw')):
                s = os.path.dirname(os.path.abspath(s))
        except Exception:
            pass
        try:
            return os.path.normpath(os.path.abspath(s))
        except Exception:
            return s

    @staticmethod
    def _find_script_file_in(folder) -> str:
        """脚本文件夹里的脚本文件: 优先「文件夹名.af」, 再 workflog.af/.json, 最后任意 .af。"""
        try:
            folder = str(folder or "")
            if not folder or not os.path.isdir(folder):
                return ""
            base = os.path.basename(os.path.normpath(folder))
            candidates = [
                os.path.join(folder, f"{base}{_afd('HrLw')}"),
                os.path.join(folder, _afd('R7zkCXImkvZYc4M=')),
                os.path.join(folder, _afd('R7zkCXImkvZYeJbLdA==')),
            ]
            for p in candidates:
                if os.path.isfile(p):
                    return p
            for n in sorted(os.listdir(folder)):
                if n.lower().endswith((_afd('HrLw'), _afd('Qrrw'))):  # .af / .json
                    p = os.path.join(folder, n)
                    if os.path.isfile(p):
                        return p
        except Exception:
            pass
        return ""

    def _copy_script_folder_as(self, src_dir, dst_dir, target_name) -> bool:
        """把整个脚本文件夹复制成「名为 target_name 的脚本」, 返回是否成功。

        关键点(现场踩过的坑):
          * 复制的是**整个文件夹**(含 图片存储 / 录制存储 里的卡片数据), 不是单个 .af;
          * 复制过来的 .af 文件名必须是「文件夹名.af」—— _disk_script_names /
            _load_workflow_from_disk_if_needed 都按这个规矩认脚本, 名字对不上就认不出来;
          * 复制完要把旧名字的 .af 删掉, 否则一个文件夹里两份脚本文件, 认哪份看运气;
          * 源目录 == 目标目录时只改脚本文件名(卡片数据原地保留, 不做无谓搬运)。
        """
        try:
            src_dir = os.path.normpath(os.path.abspath(str(src_dir or "")))
            dst_dir = os.path.normpath(os.path.abspath(str(dst_dir or "")))
            target_name = str(target_name or "").strip()
            if not src_dir or not target_name or not os.path.isdir(src_dir):
                return False
            same_dir = (os.path.normcase(src_dir) == os.path.normcase(dst_dir))
            if not same_dir:
                try:
                    # 目标父目录可能是自动建出来的空壳(比如用户在对话框里手打了一个不存在的
                    # 子目录): 复制失败时把空壳清掉, 别在系统目录里留下一堆空文件夹。
                    parent = os.path.dirname(dst_dir)
                    if parent and not os.path.isdir(parent):
                        os.makedirs(parent, exist_ok=True)
                        self._copy_created_parent = parent
                except Exception:
                    pass
                try:
                    if os.path.isdir(dst_dir):
                        shutil.rmtree(dst_dir, ignore_errors=True)
                    elif os.path.exists(dst_dir):
                        os.remove(dst_dir)
                except Exception:
                    pass
                try:
                    shutil.copytree(src_dir, dst_dir)
                except Exception:
                    self._drop_empty_created_parent()
                    raise
            self._copy_created_parent = ""
            af_new = os.path.join(dst_dir, f"{target_name}{_afd('HrLw')}")
            found = self._find_script_file_in(dst_dir)
            if found and os.path.normcase(found) != os.path.normcase(af_new):
                shutil.copy2(found, af_new)
                # 旧名字的那份必须删掉: 一个文件夹里留两份脚本文件, 加载时认哪份看运气。
                try:
                    os.remove(found)
                except Exception:
                    pass
            return os.path.isfile(af_new)
        except Exception:
            self._drop_empty_created_parent()
            return False

    def _drop_empty_created_parent(self):
        """把 _copy_script_folder_as 临时建出来的空父目录收掉(只收自己建的、还是空的那个)。"""
        parent = str(getattr(self, _afd('b7D5Em0VnvMTc5HBfqpa6Yomn8k='), "") or "")
        self._copy_created_parent = ""
        if not parent:
            return
        try:
            if os.path.isdir(parent) and not os.listdir(parent):
                os.rmdir(parent)
        except Exception:
            pass

    def _script_dir(self, name: str) -> str:
        base = self._workflow_root_dir()
        return os.path.join(base, str(name or "").strip())

    def _ensure_script_folder(self, name: str):
        root = self._script_dir(name)
        if not root:
            return
        os.makedirs(os.path.join(root, _afd('1UgohZ3NGCzu92cM')), exist_ok=True)

        os.makedirs(os.path.join(root, _afd('1W4Dh5z8GCzu92cM')), exist_ok=True)

    def _disk_script_names(self):
        base = self._workflow_root_dir()
        if not base or not os.path.isdir(base):
            return set()
        names = set()
        try:
            for n in os.listdir(base):
                p = os.path.join(base, n)
                if not os.path.isdir(p):
                    continue
                nn = str(n or "").strip()
                if not nn:
                    continue

                has_new = os.path.isfile(os.path.join(p, f"{nn}.af"))
                has_old = os.path.isfile(os.path.join(p, _afd('R7zkCXImkvZYc4M='))) or os.path.isfile(os.path.join(p, _afd('R7zkCXImkvZYeJbLdA==')))
                if not has_new and not has_old:
                    try:
                        has_new = any(f.lower().endswith(_afd('HrLw')) for f in os.listdir(p))
                    except Exception:
                        has_new = False
                if has_new or has_old:
                    names.add(nn)
        except Exception:
            pass
        return names

    def _tree_script_names(self):
        names = set()
        try:
            n = int(self.script_list.tree.topLevelItemCount())
        except Exception:
            n = 0
        for i in range(n):
            try:
                it = self.script_list.tree.topLevelItem(i)
            except Exception:
                it = None
            if it is None:
                continue
            try:
                t = str(it.text(0) or "").strip()
            except Exception:
                t = ""
            if t:
                names.add(t)
        return names

    def _rename_script_in_ui(self, old: str, new: str):
        old = str(old or "").strip()
        new = str(new or "").strip()
        if not old or not new or old == new:
            return
        try:
            for i in range(self.script_list.tree.topLevelItemCount()):
                it = self.script_list.tree.topLevelItem(i)
                if it is not None and str(it.text(0) or "") == old:
                    it.setText(0, new)
                    break
        except Exception:
            pass
        if old in self.scripts and new not in self.scripts:
            try:
                self.scripts[new] = self.scripts.pop(old)
            except Exception:
                pass

        if old in self.script_dirty and new not in self.script_dirty:
            self.script_dirty.discard(old)
            self.script_dirty.add(new)
        if old in self.script_on_disk and new not in self.script_on_disk:
            self.script_on_disk.discard(old)
            self.script_on_disk.add(new)
        if self.active_script == old:
            try:
                self._cleanup_unsaved_card_folders()
            except Exception:
                pass
            self.active_script = new
            try:
                self.scene.active_workflow_name = new
            except Exception:
                pass
            try:
                for node in self.scene.nodes.values():
                    node.workflow_name = new
            except Exception:
                pass
            try:
                self._refresh_status_text()
            except Exception:
                pass

    def _sync_scripts_from_disk(self):
        disk = self._disk_script_names()
        tree = self._tree_script_names()
        # 当前正在编辑的脚本也要出现在列表里(用户可能是直接用「打开」进来的, 列表里
        # 一个都没选中): 不补进去的话, 运行中在资源管理器里把它改个名, 软件就认不出
        # 这是改名, 旧名字一直挂着 —— 再打开哪个脚本都像"和已经打开的那个打架"。
        active = str(self.active_script or "").strip()
        in_active_only = bool(active) and active not in tree
        if in_active_only:
            tree = set(tree) | {active}
            try:
                self.script_list.add_workflow_with_name(active)
            except Exception:
                pass
        removed = set(tree - disk)
        # 盘上连文件夹都没有的名字 = 新建后还没保存过的脚本, 绝不能被"同步"删掉。
        # 这里必须看**磁盘**, 不能只看 script_on_disk: 新建时它会被标成"已落盘"
        # (为了不弹未保存提示), 只看那个的话, 新建的脚本会在第一次同步时原地消失。
        def _never_saved(n):
            # "从没落到过盘上"= 目录里没有脚本文件, 而且内存里也没有它(打开/保存过就会有)。
            # 只看文件在不在是不够的: 用户把文件夹改名后, 旧名字的目录当然也不存在,
            # 那样会把它误保护起来, 改名就认不出来了。
            try:
                if self._find_script_file_in(self._script_dir(n)):
                    return False
            except Exception:
                pass
            try:
                if self.scripts.get(n):
                    return False
            except Exception:
                pass
            return True
        protected = {n for n in removed if n not in self.script_on_disk or _never_saved(n)}
        removed -= protected
        added = set(disk - tree)

        renamed = False
        if len(removed) == 1 and len(added) == 1:
            old = next(iter(removed))
            new = next(iter(added))
            # 只有"旧的真的从盘上消失了"才算改名。判断不能只看脚本名表: 运行中把一个
            # 脚本文件夹**复制**进目录时, 旧脚本明明还在, 只看名字表却也是"少一个多一个",
            # 于是软件会把原脚本当成改了名 —— 列表里旧名字消失、原脚本的数据被记到新名字
            # 头上, 再点开哪个脚本都像"和已打开的脚本打架"。这里用文件夹/脚本文件是否还在
            # 来兜底, 只有旧的确实没了才走改名。
            try:
                folder_gone = not os.path.isdir(self._script_dir(old))
            except Exception:
                folder_gone = False
            try:
                file_gone = self._find_script_file_in(self._script_dir(old)) == ""
            except Exception:
                file_gone = False
            if folder_gone or file_gone:
                self._rename_script_in_ui(old, new)
                try:
                    self._ensure_script_folder(new)
                except Exception:
                    pass
                if in_active_only and active == old:
                    # 界面上还是旧名字: 列表里没有它, 得自己把当前脚本指到新名字上。
                    self.active_script = new
                    try:
                        self.scene.active_workflow_name = new
                    except Exception:
                        pass
                    try:
                        self.scene.retarget_workflow(new)
                    except Exception:
                        pass
                    try:
                        self.scripts[new] = self.scripts.get(new) or self.scripts.get(old, {})
                    except Exception:
                        pass
                    try:
                        self.scripts[new] = self.scripts.get(new) or self.scripts.get(old, {})
                    except Exception:
                        pass
                    try:
                        self._refresh_status_text()
                    except Exception:
                        pass
                    try:
                        _tr = self.script_list.tree
                        for _i in range(_tr.topLevelItemCount()):
                            _it = _tr.topLevelItem(_i)
                            if _it is not None and str(_it.text(0) or "").strip() == new:
                                _tr.blockSignals(True)
                                _tr.setCurrentItem(_it)
                                _tr.blockSignals(False)
                                break
                    except Exception:
                        pass
                renamed = True
        if not renamed:
            for n in sorted(removed):
                try:
                    self.delete_script(n)
                except Exception:
                    pass
            for n in sorted(added):
                try:
                    self.script_list.add_workflow_with_name(n)
                except Exception:
                    pass
                try:
                    self._ensure_script_folder(n)
                except Exception:
                    pass
        # 脏标记只对"还存在的脚本"有意义, 否则脏集合会一直挂着早就没有了的名字。
        # 注意别把**新建后还没保存**的脚本也清掉: 它的文件夹在、脚本文件还没有, 名字不会
        # 出现在 disk 名单里 —— 它恰恰最需要保住"未保存"这个状态。
        try:
            for _n in list(self.script_dirty):
                if _n in disk:
                    continue
                try:
                    if os.path.isdir(self._script_dir(_n)):
                        continue
                except Exception:
                    pass
                self.script_dirty.discard(_n)
        except Exception:
            pass

    def _poll_workflow_dir(self):
        """定时兜底: 脚本目录的内容变了就同步一次列表(文件监视漏报时的保险)。"""
        try:
            if bool(getattr(self, _afd('b6DjEmQ4mPIFTYPXRYZT5ps='), False)):
                return
        except Exception:
            pass
        try:
            disk = set(self._disk_script_names() or set())
        except Exception:
            return
        if self._last_disk_scan == disk:
            return
        self._last_disk_scan = disk
        # 目录内容确实变了: 把被外面换过内容的脚本丢掉内存缓存, 再同步列表
        try:
            for _n in list(self.scripts.keys()):
                self._invalidate_script_if_disk_changed(_n)
        except Exception:
            pass
        try:
            self._sync_scripts_from_disk()
        except Exception:
            pass
        # 目录被整体替换过时, 监视器挂的路径可能已经失效 —— 顺手补挂一次(重复挂是无害的)
        try:
            self._workflow_fs_watcher.addPath(self.default_workflow_dir())
        except Exception:
            pass

    def _on_workflow_root_dir_changed(self, _path: str = ""):
        if bool(getattr(self, _afd('b6DjEmQ4mPIFTYPXRYZT5ps='), False)):
            return
        # 先认"哪些脚本文件被外面换掉了": 用户运行中把文件夹复制/覆盖进脚本目录时,
        # 列表里名字没变, 但内容已经不是内存里那份了 —— 不丢缓存就会"打开的和
        # 已经打开的那个打架"。有未保存改动的脚本不动。
        try:
            for _n in list(self.scripts.keys()):
                self._invalidate_script_if_disk_changed(_n)
        except Exception:
            pass
        try:
            self._sync_scripts_from_disk()
        except Exception:
            pass

    @staticmethod
    def _script_file_signature(path):
        """脚本文件的"指纹"(修改时间, 大小); 读不到返回 None。"""
        try:
            if not path or not os.path.isfile(path):
                return None
            return (round(float(os.path.getmtime(path)), 3), int(os.path.getsize(path)))
        except Exception:
            return None

    def _remember_script_signature(self, name, path=None):
        try:
            name = str(name or "").strip()
            if not name:
                return
            p = path or self._workflow_file_path(name)
            sig = self._script_file_signature(p)
            if sig is None:
                self._script_signatures.pop(name, None)
            else:
                self._script_signatures[name] = sig
        except Exception:
            pass

    def _invalidate_script_if_disk_changed(self, name) -> bool:
        """运行中脚本文件被别的程序换掉了(复制/覆盖/改名), 就把内存里那份丢缓存。

        不丢的话, 用户把文件夹复制进脚本目录再打开, 看到的还是内存里的旧内容 ——
        现场就是"打开的脚本和已经打开的那个打架"。返回 True 表示确实丢了缓存。
        """
        try:
            name = str(name or "").strip()
            if not name:
                return False
            if name not in self.scripts or not self.scripts.get(name):
                return False
            if name in self.script_dirty:
                return False          # 有没保存的改动: 谁也别覆盖用户手里的东西
            path = self._workflow_file_path(name)
            if not os.path.isfile(path):
                path = self._workflow_json_path(name)
            sig = self._script_file_signature(path)
            if sig is None:
                return False
            old_sig = self._script_signatures.get(name)
            if old_sig is None:
                self._script_signatures[name] = sig
                return False
            if tuple(old_sig) == tuple(sig):
                return False
            del self.scripts[name]
            self.script_on_disk.discard(name)
            self._script_signatures[name] = sig
            return True
        except Exception:
            return False

    def _load_workflow_from_disk_if_needed(self, name: str):
        name = str(name or "").strip()
        if not name:
            return
        if name in self.scripts and self.scripts.get(name):
            return

        script_dir = self._script_dir(name)
        safe_name = str(name or "").strip() or _afd('1k88h4X3GBH7')
        new_af = os.path.join(script_dir, f"{safe_name}.af")
        old_af = os.path.join(script_dir, _afd('R7zkCXImkvZYc4M='))
        json_path = os.path.join(script_dir, _afd('R7zkCXImkvZYeJbLdA=='))
        if os.path.isfile(new_af):
            path = new_af
        elif os.path.isfile(old_af):
            path = old_af
        elif os.path.isfile(json_path):
            path = json_path
        else:

            path = None
            if os.path.isdir(script_dir):
                try:
                    for f in os.listdir(script_dir):
                        if f.lower().endswith(_afd('HrLw')):
                            path = os.path.join(script_dir, f)
                            break
                except Exception:
                    pass
        if path is None:
            return
        try:
            if path.endswith(_afd('HrLw')):
                with open(path, _afd('QrE=')) as f:
                    data = self.decode_workflow(f.read())
            else:
                with open(path, _afd('Qg=='), encoding=_afd('RafwTyw=')) as f:
                    data = json.load(f)
            if isinstance(data, dict):
                self.scripts[name] = data
                self.script_on_disk.add(name)
                self.script_dirty.discard(name)
                self._remember_script_signature(name, path)
        except Exception:
            return

    def default_workflow_dir(self):
        docs = QStandardPaths.writableLocation(QStandardPaths.DocumentsLocation)
        return os.path.join(docs, _afd('cZV+5b6vdymTnnNBrVDONWSlRDw='))
