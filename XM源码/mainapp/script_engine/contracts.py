"""Typed inputs, outputs and data-only bindings for synchronous native workflows."""
from __future__ import annotations

from copy import deepcopy
from math import isfinite
import json
import re
from typing import Mapping

from .scenes import bounded, identifier, strict

TYPES = ("string","integer","float","boolean","point","rect","value","reference")
CALL_RANGES = {"timeout_ms":(1,86400000,30000),"retries":(0,10,0),"retry_delay_ms":(0,60000,250)}
BINDABLE = {"延迟":{"时长":"integer"},"鼠标":{"移动坐标":"point"},"键盘":{"文本":"string"},
            "OCR":{"识别文本":"string","识别范围":"rect"},"图片":{"识别范围":"rect"},
            "颜色":{"坐标":"point","识别范围":"rect"}}
COMMON = {"调试断点","循环设置"}
WRITES = {"键盘","鼠标","录制","系统"}


def json_value(value, depth=0):
    if depth>8:
        return False
    if value is None or type(value) in (bool,int,str):
        return True
    if type(value) is float:
        return isfinite(value)
    if type(value) is list and len(value)<=256:
        return all(json_value(x,depth+1) for x in value)
    if type(value) is dict and len(value)<=128:
        return all(isinstance(k,str) and k.casefold() not in ("hwnd","handle","pid","目标窗口")
                   and json_value(v,depth+1) for k,v in value.items())
    return False


def validate_type(kind,value,where):
    if kind in ("point","rect"):
        ok = (isinstance(value,list) and len(value)==(2 if kind=="point" else 4)
              and all(type(i) is int and abs(i)<=1000000 for i in value)
              and (kind=="point" or min(value[2:])>0))
    elif kind=="float":
        ok = type(value) in (int,float) and abs(value)<=1.0e100 and isfinite(value)
    elif kind=="integer":
        ok = type(value) is int and -(2**63)<=value<2**63
    elif kind=="string":
        ok = isinstance(value,str) and len(value)<=16384
    elif kind=="boolean":
        ok = type(value) is bool
    elif kind=="reference":
        ok = isinstance(value,str) and bool(re.fullmatch(r"ref:[A-Za-z0-9_.\-\u4e00-\u9fff]{1,128}",value))
    else:
        ok = kind=="value" and json_value(value) and len(json.dumps(value,ensure_ascii=False))<=16384
    if not ok:
        raise ValueError(f"{where} 需要 {kind} 类型的有效值")
    return float(value) if kind=="float" else deepcopy(value)


def schema(contract,field):
    items = contract.get(field,[])
    if not isinstance(items,list) or len(items)>64:
        raise ValueError(f"contract.{field} 应为最多 64 项的数组")
    result = {}
    for index,item in enumerate(items):
        where = f"contract.{field}[{index}]"
        strict(item,{"name","type","default","required","description","sensitive"},where)
        name = identifier(item.get("name"),where+".name")
        if name in result or name.casefold() in ("hwnd","handle","pid","目标窗口"):
            raise ValueError(f"{where} 名称重复或保留 {name}")
        kind = item.get("type")
        if kind not in TYPES:
            raise ValueError(f"{where}.type 不受支持")
        if item.get("sensitive") and kind!="reference":
            raise ValueError(f"{where} 敏感字段只允许 reference 引用")
        if type(item.get("required",True)) is not bool or type(item.get("sensitive",False)) is not bool:
            raise ValueError(f"{where} required 和 sensitive 需要布尔值")
        if not isinstance(item.get("description",""),str) or len(item.get("description",""))>500:
            raise ValueError(f"{where}.description 应为最多 500 字符")
        if "default" in item:
            validate_type(kind,item["default"],where+".default")
        result[name] = item
    return result


def names(values,where):
    if not isinstance(values,list) or len(values)>32:
        raise ValueError(f"{where} 应为最多 32 个稳定结果编号")
    labels = [identifier(k,where) for k in values]
    if len(labels)!=len(set(labels)):
        raise ValueError(f"{where} 结果编号重复")
    return labels


def contract(settings):
    data = settings.get("contract",{})
    strict(data,{"inputs","outputs","results"},"settings.contract")
    schema(data,"inputs")
    schema(data,"outputs")
    names(data.get("results",[]),"contract.results")
    bounded(settings,"timeout_ms",(0,86400000,0))
    return data


def result_ports(params):
    values = params.get("results",[])
    dynamic = ["结果·"+name for name in values[:32] if isinstance(name,str)] if isinstance(values,list) else []
    return tuple(dict.fromkeys(["出口",*dynamic,"失败","超时"]))


def compatible(actual,expected):
    return actual==expected or actual=="integer" and expected=="float" or expected=="value" and actual!="reference"


def resolve(values,fields,where,*,symbols=None,context=None,progress=None):
    """Mappings may only read a named local value, a progress counter or a literal."""
    strict(values,fields.keys(),where)
    bound = {}
    for key,item in fields.items():
        loc = where+"."+key
        if key not in values:
            if "default" in item:
                bound[key] = deepcopy(item["default"])
            elif item.get("required",True):
                raise ValueError(f"{loc} 缺少必填字段")
            continue
        value = values[key]
        kind = item["type"]
        if (context is not None or symbols is not None) and isinstance(value,dict):
            if set(value)=={"var"}:
                name = identifier(value["var"],loc+".var")
                if symbols is not None:
                    if name not in symbols or not compatible(symbols[name],kind):
                        raise ValueError(f"{loc} 找不到类型匹配的变量 {name}")
                    continue
                if name not in context:
                    raise ValueError(f"{loc} 的变量 {name} 还未赋值")
                value = context[name]
            elif set(value)=={"progress"}:
                name = identifier(value["progress"],loc+".progress")
                if not compatible("integer",kind):
                    raise ValueError(f"{loc} 进度计数需要数值类型")
                if symbols is not None:
                    continue
                value = progress.get(name,0)
            elif set(value)=={"literal"}:
                value = value["literal"]
        bound[key] = validate_type(kind,value,loc)
    return bound


def safe_values(values,fields):
    visible = {}
    for k,v in values.items():
        if fields.get(k,{}).get("sensitive") or fields.get(k,{}).get("type")=="reference":
            visible[k] = "已隐藏"
        elif len(json.dumps(v,ensure_ascii=False))>256:
            visible[k] = "内容较长，摘要已省略"
        else:
            visible[k] = deepcopy(v)
    return visible


def metadata(data):
    return {field:[{k:v for k,v in row.items() if k!="default" or row["type"]!="reference"}
                   for row in data.get(field,[])] for field in ("inputs","outputs")} | {"results":data.get("results",[])}


def call_options(params):
    strict(params,{"workflow_id","revision","inputs","outputs","results",*COMMON,*CALL_RANGES},"调用参数")
    identifier(params.get("workflow_id"),"workflow_id")
    if "revision" in params and (not isinstance(params["revision"],str) or
                                 not re.fullmatch("[0-9a-f]{64}",params["revision"])):
        raise ValueError("revision 需要完整版本摘要")
    for key,limits in CALL_RANGES.items():
        bounded(params,key,limits)
    names(params.get("results",[]),"results")
    for field in ("inputs","outputs"):
        if not isinstance(params.get(field,{}),dict):
            raise ValueError(f"{field} 应为对象")
    for key,alias in params.get("outputs",{}).items():
        identifier(key,"outputs")
        identifier(alias,"outputs."+key)
    if len(set(params.get("outputs",{}).values()))!=len(params.get("outputs",{})):
        raise ValueError("同一次调用的输出不能写入相同的变量")


def validate_return(params,signature=None,symbols=None):
    strict(params,{"result","values","调试断点"},"返回参数")
    result = params.get("result","")
    if result:
        identifier(result,"result")
    if not isinstance(params.get("values",{}),dict):
        raise ValueError("values 应为对象")
    if signature is not None:
        if result not in (signature.get("results") or [""]):
            raise ValueError("result 未在入口的业务结果中声明")
        resolve(params.get("values",{}),schema(signature,"outputs"),"values",symbols=symbols)


def progress_options(params):
    strict(params,{"key","operation","amount","require_scene","checkpoint_id",*COMMON},"任务进度")
    identifier(params.get("key"),"key")
    op = params.get("operation","increment")
    if op not in ("set","increment","checkpoint"):
        raise ValueError("operation 应为 increment、set 或 checkpoint")
    bounded(params,"amount",(0,2147483647,1))
    if op=="increment" and params.get("amount",1)==0:
        raise ValueError("增加量必须为正整数")
    for field in ("require_scene","checkpoint_id"):
        if field in params:
            identifier(params[field],field)
    if op=="checkpoint" and not params.get("checkpoint_id"):
        raise ValueError("checkpoint 模式需要 checkpoint_id")


def bind(node,values,symbols=None):
    bindings = node.params.get("bindings",{})
    if not bindings:
        return node
    from dataclasses import replace
    fields = BINDABLE.get(node.node_type,{})
    strict(bindings,fields.keys(),"bindings")
    params = dict(node.params)
    for key,name in bindings.items():
        where = f"节点 {node.node_id}.bindings.{key}"
        name = identifier(name,where)
        kind = fields[key]
        if symbols is not None:
            if symbols.get(name)!=kind:
                raise ValueError(f"{where} 需要已声明的 {kind} 变量 {name}")
            continue
        if name not in values:
            raise ValueError(f"{where} 的变量 {name} 未赋值")
        value = validate_type(kind,values[name],where)
        if key=="时长" and not 0<=value<=86400000:
            raise ValueError(f"{where} 需要 0 至 86400000 毫秒")
        params[key] = ",".join(map(str,value)) if kind in ("rect","point") else value
    return replace(node,params=params)
