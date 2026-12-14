# -*- coding: utf-8 -*-
import base64 as _afb
_afk = b'\x96\xb5\xef\xc9=E0\xc2\xaeH\xa3\xbayG\xbc\xcbU<\xb9X\xa4?R\xc9'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv
































import json
import os
import secrets
import socket
import ssl
import struct
import time
import hashlib


_x633f = {_afd('+tqIoFM='), _afd('5NCIoE4xVbA='), _afd('4seGqFE='), _afd('/tCOu0knVaPa'), _afd('9dSdrWIpX6XHJg==')}


def _xce0f(ip):
    
    try:
        a, b = ip.split(_afd('uA=='))[:2]
        a, b = int(a), int(b)
    except (ValueError, IndexError):
        return False
    if a == 10:
        return True
    if a == 172 and 16 <= b <= 31:
        return True
    if a == 192 and b == 168:
        return True
    if a == 169 and b == 254:
        return True
    return False


def detect_local_ipv4():
    

    ips = []
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ip = info[4][0]
            if ip not in ips:
                ips.append(ip)
    except OSError:
        pass

    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect((_afd('rpvX5wVrCA=='), 80))
        ip = s.getsockname()[0]
        s.close()
        if ip not in ips:
            ips.append(ip)
    except OSError:
        pass
    for ip in ips:
        if not _xce0f(ip):
            return ip
    for ip in ips:
        if not ip.startswith(_afd('p4fY5w==')):
            return ip
    return ""


HKDF_INFO_K_INIT = b"k9Xp2mWqR7vLnJ4cYbA8dFe3H"
HKDF_INFO_K_SESSION = b"T5uZsG6wN1xKfQ9jMrC0hBv4P"
HKDF_SALT_TRANSPORT = b"aR3nV8kLpW5mX2qYjF7d"
HKDF_INFO_TRANSPORT = b"xQ4vN9bK2wRj"

MAX_FRAME_SIZE = 1024 * 1024

# 连接层瞬断（对方重置 10054 / 超时 / DNS 抖动）自动重试：
#   只作用于"建连+握手"这一步。握手失败 = 服务端什么都没执行，
#   重试不会重复扣分；协议类错误（指纹不匹配、1010 停止服务）不重试。
HANDSHAKE_RETRIES = 1
HANDSHAKE_RETRY_DELAY = 0.3


class AuthError(Exception):
    

    def __init__(self, code, msg):
        super().__init__(msg)
        self.code = code
        self.msg = msg


def _xca98():
    try:
        from cryptography.hazmat.primitives import hashes
        from cryptography.hazmat.primitives.asymmetric import ed25519, x25519
        from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305
        from cryptography.hazmat.primitives.kdf.hkdf import HKDF
        return hashes, ed25519, x25519, ChaCha20Poly1305, HKDF
    except ImportError as e:
        raise RuntimeError(_afd('cQlVLI3UEKHcMdPOFiDOqiVUwLcYs7pmIVNmbtXkvPiOOMrKWS7SuCFd1TSEXCCw5sGArk8kQKrX')) from e


class AuthClient:
    

    def __init__(self, host, port, app_id, x25519_pub, ed25519_pub,
                 fingerprint=None, timeout=10.0, algo_key="", build_id="",
                 session_timeout=0):
        self.host = host
        self.port = int(port)
        self.app_id = app_id
        self.x25519_pub = x25519_pub
        self.ed25519_pub = ed25519_pub
        self.fingerprint = (fingerprint or "").replace(_afd('rA=='), "").replace(_afd('tg=='), "").upper()
        self.timeout = timeout
        self.algo_key = algo_key
        self.build_id = build_id




        try:
            self.session_timeout = max(10, int(session_timeout or 0))
        except (TypeError, ValueError):
            self.session_timeout = 0

        self.local_ip = detect_local_ipv4()

        if not self.fingerprint:
            import os
            raise AuthError(2002, _afd('fhpuLYTj1k4prxkDn9sWItCxXuUKF7d2E1BOYhQ='))
        self._sock = None
        self._rid = 0
        self._session_id = None
        self._transport_key = None
        self._session_expires = 0
        self._crypto = None


    def _ensure_connected(self):
        if self._sock:
            return
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        raw = socket.create_connection((self.host, self.port), timeout=self.timeout)
        # ★ 不传 server_hostname ⇒ **握手不发 SNI**（配置里的地址本身已是 IP）。
        #   实测：链路中间设备按 ClientHello 里的**域名(SNI)** 匹配，命中就注入 RST，
        #   客户端表现为 ConnectionResetError(10054)/"网络连接失败（服务器不可达）"，
        #   与系统版本/端口/DNS 全无关；不带域名走同一个 IP 端口握手就正常通过。
        #   安全性不降：证书真实性由下面的 **SHA-256 指纹固定校验** 保证，与 SNI/域名无关；
        #   连到别的机器只会在指纹比对处被拒（AuthError 2002）。
        #   （check_hostname 已关闭，省略 server_hostname 是安全的。）
        sock = ctx.wrap_socket(raw)

        der = sock.getpeercert(binary_form=True)
        actual = hashlib.sha256(der).hexdigest().upper()
        if actual != self.fingerprint:
            sock.close()
            raise AuthError(2002, _afd('fhpuLYTj1mIPoQk2n9sWItWmUecjF7pmF1FWb9vJtyUU8UcC9KIwcry5NHE='))
        self._sock = sock

    def close(self):
        if self._sock:
            try:
                self._sock.close()
            except OSError:
                pass
            self._sock = None
        self._session_id = None
        self._transport_key = None

    def _send_frame(self, obj: dict):
        payload = json.dumps(obj, ensure_ascii=False, separators=(_afd('ug=='), _afd('rA=='))).encode(_afd('48GJ5AU='))
        if len(payload) > MAX_FRAME_SIZE:
            raise AuthError(1001, _afd('fhpYL4zH2H0prQcd'))
        self._sock.sendall(struct.pack(_afd('qPw='), len(payload)) + payload)

    def _recv_frame(self) -> dict:
        hdr = self._recv_exact(4)
        (length,) = struct.unpack(_afd('qPw='), hdr)
        if length <= 0 or length > MAX_FRAME_SIZE:
            raise AuthError(1001, _afd('cyZiLIfR1XoJoTYFnP0aIsiiX+sx'))
        body = self._recv_exact(length)
        return json.loads(body.decode(_afd('48GJ5AU=')))

    def _recv_exact(self, n):
        buf = b""
        while len(buf) < n:
            chunk = self._sock.recv(n - len(buf))
            if not chunk:
                raise AuthError(1009, _afd('fgpxL7Pg1XUcrjUXnPs8'))
            buf += chunk
        return buf

    def _request(self, obj: dict) -> dict:
        self._rid += 1
        obj[_afd('5NyL')] = self._rid
        obj[_afd('4sY=')] = time.time()
        self._send_frame(obj)
        resp = self._recv_frame()
        if resp.get(_afd('5NyL')) != self._rid:
            raise AuthError(1001, _afd('cyZiLIfRELDHLINewcpZR+zVPNU='))
        return resp


    def _hkdf(self, ikm, salt, info, length=32):
        _hashes, _ed, _x, _cc, HKDF = self._crypto
        return HKDF(algorithm=_hashes.SHA256(), length=length, salt=salt, info=info).derive(ikm)

    def _chacha_enc(self, key, plaintext: bytes) -> str:
        _h, _e, _x, ChaCha20Poly1305, _hk = self._crypto
        nonce = secrets.token_bytes(12)
        ct = ChaCha20Poly1305(key).encrypt(nonce, plaintext, None)
        return (nonce + ct).hex()

    def _chacha_dec(self, key, blob_hex: str) -> bytes:
        _h, _e, _x, ChaCha20Poly1305, _hk = self._crypto
        raw = bytes.fromhex(blob_hex)
        return ChaCha20Poly1305(key).decrypt(raw[:12], raw[12:], None)


    def handshake(self):
        last = None
        for attempt in range(HANDSHAKE_RETRIES + 1):
            try:
                return self._handshake_once()
            except AuthError:
                raise                      # 协议层错误（指纹/1010…）重试无意义
            except OSError as exc:         # ConnectionResetError(10054) / 超时 / 握手失败
                last = exc
                try:
                    self.close()
                except Exception:
                    pass
                if attempt >= HANDSHAKE_RETRIES:
                    raise
                time.sleep(HANDSHAKE_RETRY_DELAY)
        raise last

    def _handshake_once(self):
        
        _hashes, _ed25519, _x25519, _cc, _hk = self._crypto = _xca98()
        self._ensure_connected()


        client_priv = _x25519.X25519PrivateKey.generate()
        client_pub_hex = client_priv.public_key().public_bytes_raw().hex()
        server_static_pub = _x25519.X25519PublicKey.from_public_bytes(
            bytes.fromhex(self.x25519_pub)
        )


        shared = client_priv.exchange(server_static_pub)
        k_init = self._hkdf(shared, b"", HKDF_INFO_K_INIT)


        inner = json.dumps({
            _afd('+NqBqlg='): secrets.token_hex(16),
            _afd('4sY='): time.time(),
        }, separators=(_afd('ug=='), _afd('rA=='))).encode(_afd('48GJ5AU='))
        enc_inner = self._chacha_enc(k_init, inner)




        resp = self._request({
            _afd('4A=='): 2, _afd('9diL'): _afd('5dCculQqXp3dPMLIDQ=='),
            _afd('8tSbqA=='): {_afd('98WfllQh'): self.app_id, _afd('9dmGrFMxb6feIPzKDCU='): client_pub_hex,
                     _afd('89uMu0Q1RKfKF8fbDSY='): enc_inner, _afd('9MCGpVkaWaY='): self.build_id,
                     _afd('99mIpmIsXp3NLsQ='): 1 if self.algo_key else 0},
        })
        if resp.get(_afd('9dqLrA==')) != 0:
            raise AuthError(resp.get(_afd('9dqLrA=='), -1), resp.get(_afd('+8aI'), _afd('fgpxL7Pg1XkUrwgxnOMNI+GZ')))
        data = resp.get(_afd('8tSbqA==')) or {}
        enc_blob = str(data.get(_afd('89uMu0Q1RKfKF8fbDSY='), ""))


        sig_msg = json.dumps(
            {k: v for k, v in resp.items() if k != _afd('5dyIp1wxRbDL')},
            sort_keys=True, ensure_ascii=False, separators=(_afd('ug=='), _afd('rA==')),
        ).encode(_afd('48GJ5AU='))
        try:
            server_verify = _ed25519.Ed25519PublicKey.from_public_bytes(
                bytes.fromhex(self.ed25519_pub)
            )
            server_verify.verify(bytes.fromhex(str(resp.get(_afd('5dyIp1wxRbDL'), ""))), sig_msg)
        except Exception:
            raise AuthError(1002, _afd('cCliLLfk1VsGrTA3nP0oLfWdUPIo2vZ4fgFK'))


        inner_resp = json.loads(self._chacha_dec(k_init, enc_blob).decode(_afd('48GJ5AU=')))


        if inner_resp.get(_afd('89Hd/Ah0CZ3ePcE='), "").lower() != self.ed25519_pub.lower():
            raise AuthError(1002, _afd('cCliLLfk1VsGrTA3nP0oLfWdUPIo2vZ4fgFK4djAnCs87UcC9KIwcry5NHE='))


        eph_msg = (inner_resp[_afd('5dCdv1g3b6feIPzKDCU=')] + client_pub_hex).encode(_afd('98aMoFQ='))
        try:
            server_verify.verify(bytes.fromhex(inner_resp[_afd('88WHlk4sV6zPPNbIHA==')]), eph_msg)
        except Exception:
            raise AuthError(1002, _afd('cCliLLfk1VsGrTA3nP0oLfWdUPIo2vZ4fgFK4dvlkSsExEY6xaMERrCwALEhsns='))


        server_eph_pub = _x25519.X25519PublicKey.from_public_bytes(
            bytes.fromhex(inner_resp[_afd('5dCdv1g3b6feIPzKDCU=')])
        )
        shared2 = client_priv.exchange(server_eph_pub)
        k_session = self._hkdf(shared2, b"", HKDF_INFO_K_SESSION)

        algo_salt = b""
        if self.algo_key:
            algo_salt = hashlib.sha256(self.algo_key.encode(_afd('48GJ5AU='))).hexdigest()[:32].encode(_afd('98aMoFQ='))
        self._transport_key = self._hkdf(
            k_session + algo_salt, HKDF_SALT_TRANSPORT, HKDF_INFO_TRANSPORT
        )


        sess_info = json.loads(self._chacha_dec(self._transport_key,
                                                inner_resp[_afd('89uMu0Q1RKfKF9DfCjTVpDs=')]).decode(_afd('48GJ5AU=')))
        if sess_info.get(_afd('5dCculQqXp3HLA==')) != inner_resp.get(_afd('5dCculQqXp3HLA==')):
            raise AuthError(1002, _afd('cgl1IZLY1H0PriIVn+cdIv+wXPwV1+Zs'))

        self._session_id = inner_resp[_afd('5dCculQqXp3HLA==')]
        expires_in = int(inner_resp.get(_afd('882foE8gQ53HJg=='), 900))
        if self.session_timeout > 0:
            expires_in = min(expires_in, self.session_timeout)
        self._session_expires = time.time() + expires_in - 30

        return inner_resp

    @property
    def session_id(self):
        

        return self._session_id


    def call(self, cmd: str, data: dict):
        



        if cmd in _x633f and self.local_ip:
            data = dict(data or {})
            if not str(data.get(_afd('+tqMqFEaWbI='), "")).strip():
                data[_afd('+tqMqFEaWbI=')] = self.local_ip
        for attempt in (0, 1):
            if not self._session_id or time.time() >= self._session_expires:
                self.handshake()
            try:
                return self._call_encrypted(cmd, data)
            except AuthError as e:
                if e.code == 1009 and attempt == 0:

                    self.close()
                    continue
                raise

    def _call_encrypted(self, cmd: str, data: dict):
        nonce = secrets.token_hex(12)
        payload = json.dumps({_afd('9diL'): cmd, _afd('8tSbqA=='): data},
                             ensure_ascii=False, separators=(_afd('ug=='), _afd('rA=='))).encode(_afd('48GJ5AU='))
        enc = self._chacha_enc(self._transport_key, payload)
        resp = self._request({
            _afd('4A=='): 2, _afd('9diL'): _afd('yeqKp14abw=='),
            _afd('8tSbqA=='): {_afd('5dCculQqXp3HLA=='): self._session_id, _afd('+NqBqlg='): nonce, _afd('5tSWpVIkVA=='): enc},
        })
        if resp.get(_afd('9dqLrA==')) != 0:
            raise AuthError(resp.get(_afd('9dqLrA=='), -1), resp.get(_afd('+8aI'), _afd('fhpYL4zH1WYfoBcf')))

        enc_resp = (resp.get(_afd('8tSbqA==')) or {}).get(_afd('5tSWpVIkVA=='), "")
        try:
            inner = json.loads(self._chacha_dec(self._transport_key, enc_resp).decode(_afd('48GJ5AU=')))
        except Exception:
            raise AuthError(1006, _afd('cyZiLIfR1lceri4UnOM4LMW6XPwV1+Zs'))
        return inner.get(_afd('9dqLrA=='), -1), inner.get(_afd('+8aI'), ""), inner.get(_afd('8tSbqA==')) or {}


    def bind_push(self, token):
        


        code, msg, data = self.call(_afd('9NyBrWI1RbHG'), {_afd('4tqErFM='): token})
        if code != 0:
            raise AuthError(code, msg)
        return data

    def wait_push(self, timeout=30):
        




        try:
            self._sock.settimeout(timeout)
            resp = self._recv_frame()
        except Exception:
            return None
        if resp.get(_afd('5NyL')) != 0:
            return None
        enc = (resp.get(_afd('8tSbqA==')) or {}).get(_afd('5tSWpVIkVA=='), "")
        try:
            inner = json.loads(self._chacha_dec(self._transport_key, enc).decode(_afd('48GJ5AU=')))
        except Exception:
            return None
        return inner.get(_afd('9dqLrA=='), -1), inner.get(_afd('+8aI'), ""), inner.get(_afd('8tSbqA==')) or {}


    def login(self, account, password, mac=""):
        
        code, msg, data = self.call(_afd('+tqIoFM='), {
            _afd('98WfllQh'): self.app_id, _afd('99aMpkgrRA=='): account, _afd('5tScukoqQqY='): password, _afd('+9SM'): mac,
        })
        if code != 0:
            raise AuthError(code, msg)
        return data[_afd('4tqErFM=')], data

    def heartbeat(self, token, instance=""):
        


        return self.call(_afd('/tCOu0knVaPa'), {
            _afd('4tqErFM='): token, _afd('/9ucvVwrU6c='): instance, _afd('+9SM'): self._local_mac(),
        })

    def verify_session(self, token, instance=""):
        



        return self.call(_afd('/tCOu0knVaPa'), {
            _afd('4tqErFM='): token, _afd('/9ucvVwrU6c='): instance, _afd('+9SM'): self._local_mac(),
        })

    @staticmethod
    def _local_mac():
        
        try:
            from machine_code import get_machine_code_enc
            return get_machine_code_enc() or ""
        except Exception:
            return ""

    def device_probe(self, machine_code):
        


        return self.call(_afd('8tCZoF4gb7LcJ8Hf'), {
            _afd('98WfllQh'): self.app_id, _afd('+9SMoVQrVZ3NJ8ff'): machine_code,
        })

    def card_login(self, card_no, machine_code):
        

        code, msg, data = self.call(_afd('9dSdrWIpX6XHJg=='), {
            _afd('98WfllQh'): self.app_id, _afd('9dSdrWIrXw=='): card_no, _afd('+9SMoVQrVZ3NJ8ff'): machine_code,
        })
        if code != 0:
            raise AuthError(code, msg)
        return data[_afd('4tqErFM=')], data

    def query_time(self, token):
        


        return self.call(_afd('58CKu0QaRKvDLQ=='), {_afd('98WfllQh'): self.app_id, _afd('4tqErFM='): token})

    def consume_point(self, token, feature_id, request_id=None):
        

















        if not request_id:
            import uuid
            request_id = uuid.uuid4().hex
        return self.call(_afd('5tqGp0kaU63AO9bXHA=='), {
            _afd('98WfllQh'): self.app_id, _afd('4tqErFM='): token,
            _afd('8NCOvUg3VZ3HLA=='): feature_id, _afd('5NCevFg2RJ3HLA=='): request_id,
        })



if __name__ == _afd('yeqCqFQrb50='):
    import sys
    print(_afd('cDtnL6DG1WwMrisNnuwT6wZ48g=='))
    print(_afd('cRFVLYPOCg=='))
    print(_afd('tpWJu1IoEKPbPMvlGivVrjtImTHJTz274pWuvEktc67HLc3O'))
    print(_afd('tpWM6QBlcbfaIODWECLSv31U1ivQE3K5+ceb5R0kQLLxIceWWT+O/mANgAfUSjDlttCL+whwAfvxONbYVWfaojtb3CrUTTun4pw='))
    print(_afd('tpWMplkgHOLDO8SWWSPdvzQchHjHETGo+tnH7l4tVaHFF9bKHSbIrnIQmSODXiK5ydyL7gdlUbLeF8reBG4='))
