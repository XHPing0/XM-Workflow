"""Generate a tiny, local ONNX fixture without wheel downloads or trained assets.

A zero-weight head with deterministic bias produces one known detection in
[1, 5, 8]. This tests the actual runtime, not the accuracy of a trained model.
"""
import struct


def _varint(n):
    result = bytearray()
    while n>127:
        result.append((n&127)|128)
        n >>= 7
    return bytes(result)+bytes([n])


def _field(key,value):
    if isinstance(value,int):
        return _varint(key<<3)+_varint(value)
    if isinstance(value,str):
        value = value.encode()
    return _varint((key<<3)|2)+_varint(len(value))+value


def _tensor(name,dims,values,kind=1):
    raw = struct.pack("<"+("f" if kind==1 else "q")*len(values),*values)
    return b"".join(_field(1,d) for d in dims)+_field(2,kind)+_field(8,name)+_field(9,raw)


def _info(name,dims):
    shape = b"".join(_field(1,_field(1,d)) for d in dims)
    return _field(1,name)+_field(2,_field(1,_field(1,1)+_field(2,shape)))


def _op(kind,inputs,output):
    data = b"".join(_field(1,k) for k in inputs)+_field(2,output)+_field(3,output)+_field(4,kind)
    return _field(1,data)


def model_bytes():
    bias = [0.]*40
    bias[::8] = [320,320,128,64,.91]
    graph = (_op("GlobalAveragePool",["pixels"],"mean") + _op("Flatten",["mean"],"flat") +
             _op("MatMul",["flat","weights"],"zero") + _op("Add",["zero","bias"],"scores") +
             _op("Reshape",["scores","shape"],"output") + _field(2,"fixture") +
             _field(5,_tensor("weights",[3,40],[0.]*120)) + _field(5,_tensor("bias",[1,40],bias)) +
             _field(5,_tensor("shape",[3],[1,5,8],7)) +
             _field(11,_info("pixels",[1,3,640,640]))+_field(12,_info("output",[1,5,8])))
    return _field(1,7)+_field(7,graph)+_field(8,_field(2,11))
