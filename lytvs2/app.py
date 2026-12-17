# 瓜子APP FongMi 爬虫 v1.0.1（Pax，2026-12-09）
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
import base64
import hashlib
import hmac
import json
import os
import random
import re
import struct
import time

try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        pass

TIMEOUT_MS = 8000

_AES_SBOX = (
    0x63, 0x7c, 0x77, 0x7b, 0xf2, 0x6b, 0x6f, 0xc5, 0x30, 0x01, 0x67, 0x2b, 0xfe, 0xd7, 0xab, 0x76,
    0xca, 0x82, 0xc9, 0x7d, 0xfa, 0x59, 0x47, 0xf0, 0xad, 0xd4, 0xa2, 0xaf, 0x9c, 0xa4, 0x72, 0xc0,
    0xb7, 0xfd, 0x93, 0x26, 0x36, 0x3f, 0xf7, 0xcc, 0x34, 0xa5, 0xe5, 0xf1, 0x71, 0xd8, 0x31, 0x15,
    0x04, 0xc7, 0x23, 0xc3, 0x18, 0x96, 0x05, 0x9a, 0x07, 0x12, 0x80, 0xe2, 0xeb, 0x27, 0xb2, 0x75,
    0x09, 0x83, 0x2c, 0x1a, 0x1b, 0x6e, 0x5a, 0xa0, 0x52, 0x3b, 0xd6, 0xb3, 0x29, 0xe3, 0x2f, 0x84,
    0x53, 0xd1, 0x00, 0xed, 0x20, 0xfc, 0xb1, 0x5b, 0x6a, 0xcb, 0xbe, 0x39, 0x4a, 0x4c, 0x58, 0xcf,
    0xd0, 0xef, 0xaa, 0xfb, 0x43, 0x4d, 0x33, 0x85, 0x45, 0xf9, 0x02, 0x7f, 0x50, 0x3c, 0x9f, 0xa8,
    0x51, 0xa3, 0x40, 0x8f, 0x92, 0x9d, 0x38, 0xf5, 0xbc, 0xb6, 0xda, 0x21, 0x10, 0xff, 0xf3, 0xd2,
    0xcd, 0x0c, 0x13, 0xec, 0x5f, 0x97, 0x44, 0x17, 0xc4, 0xa7, 0x7e, 0x3d, 0x64, 0x5d, 0x19, 0x73,
    0x60, 0x81, 0x4f, 0xdc, 0x22, 0x2a, 0x90, 0x88, 0x46, 0xee, 0xb8, 0x14, 0xde, 0x5e, 0x0b, 0xdb,
    0xe0, 0x32, 0x3a, 0x0a, 0x49, 0x06, 0x24, 0x5c, 0xc2, 0xd3, 0xac, 0x62, 0x91, 0x95, 0xe4, 0x79,
    0xe7, 0xc8, 0x37, 0x6d, 0x8d, 0xd5, 0x4e, 0xa9, 0x6c, 0x56, 0xf4, 0xea, 0x65, 0x7a, 0xae, 0x08,
    0xba, 0x78, 0x25, 0x2e, 0x1c, 0xa6, 0xb4, 0xc6, 0xe8, 0xdd, 0x74, 0x1f, 0x4b, 0xbd, 0x8b, 0x8a,
    0x70, 0x3e, 0xb5, 0x66, 0x48, 0x03, 0xf6, 0x0e, 0x61, 0x35, 0x57, 0xb9, 0x86, 0xc1, 0x1d, 0x9e,
    0xe1, 0xf8, 0x98, 0x11, 0x69, 0xd9, 0x8e, 0x94, 0x9b, 0x1e, 0x87, 0xe9, 0xce, 0x55, 0x28, 0xdf,
    0x8c, 0xa1, 0x89, 0x0d, 0xbf, 0xe6, 0x42, 0x68, 0x41, 0x99, 0x2d, 0x0f, 0xb0, 0x54, 0xbb, 0x16,
)
_AES_INV_SBOX = [0] * 256
for _i, _v in enumerate(_AES_SBOX):
    _AES_INV_SBOX[_v] = _i
_AES_INV_SBOX = tuple(_AES_INV_SBOX)
_AES_RCON = (0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x40, 0x80, 0x1b, 0x36, 0x6c, 0xd8, 0xab, 0x4d)


def _aes_xtime(a):
    return (((a << 1) ^ 0x1b) & 0xff) if (a & 0x80) else ((a << 1) & 0xff)


def _aes_gmul(a, b):
    p = 0
    while b:
        if b & 1:
            p ^= a
        a = _aes_xtime(a)
        b >>= 1
    return p


_AES_M02 = tuple(_aes_gmul(i, 0x02) for i in range(256))
_AES_M03 = tuple(_aes_gmul(i, 0x03) for i in range(256))
_AES_M09 = tuple(_aes_gmul(i, 0x09) for i in range(256))
_AES_M0B = tuple(_aes_gmul(i, 0x0b) for i in range(256))
_AES_M0D = tuple(_aes_gmul(i, 0x0d) for i in range(256))
_AES_M0E = tuple(_aes_gmul(i, 0x0e) for i in range(256))


def _aes_expand_key(key):
    nk = len(key) // 4
    nr = nk + 6
    ek = list(key)
    for i in range(nk, 4 * (nr + 1)):
        t = ek[-4:]
        if i % nk == 0:
            t = t[1:] + t[:1]
            t = [_AES_SBOX[b] for b in t]
            t[0] ^= _AES_RCON[i // nk - 1]
        elif nk > 6 and i % nk == 4:
            t = [_AES_SBOX[b] for b in t]
        ek += [t[j] ^ ek[(i - nk) * 4 + j] for j in range(4)]
    return [ek[i * 16:(i + 1) * 16] for i in range(nr + 1)]


def _aes_shift_rows(s):
    return [s[0], s[5], s[10], s[15], s[4], s[9], s[14], s[3],
            s[8], s[13], s[2], s[7], s[12], s[1], s[6], s[11]]


def _aes_inv_shift_rows(s):
    return [s[0], s[13], s[10], s[7], s[4], s[1], s[14], s[11],
            s[8], s[5], s[2], s[15], s[12], s[9], s[6], s[3]]


def _aes_encrypt_block(blk, rk):
    nr = len(rk) - 1
    s = [a ^ b for a, b in zip(blk, rk[0])]
    for r in range(1, nr):
        s = [_AES_SBOX[b] for b in s]
        s = _aes_shift_rows(s)
        o = [0] * 16
        for c in range(4):
            a0, a1, a2, a3 = s[c * 4], s[c * 4 + 1], s[c * 4 + 2], s[c * 4 + 3]
            o[c * 4] = _AES_M02[a0] ^ _AES_M03[a1] ^ a2 ^ a3
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            o[c * 4 + 1] = a0 ^ _AES_M02[a1] ^ _AES_M03[a2] ^ a3
            o[c * 4 + 2] = a0 ^ a1 ^ _AES_M02[a2] ^ _AES_M03[a3]
            o[c * 4 + 3] = _AES_M03[a0] ^ a1 ^ a2 ^ _AES_M02[a3]
        s = o
        s = [a ^ b for a, b in zip(s, rk[r])]
    s = [_AES_SBOX[b] for b in s]
    s = _aes_shift_rows(s)
    return bytes(a ^ b for a, b in zip(s, rk[nr]))


def _aes_decrypt_block(blk, rk):
    nr = len(rk) - 1
    s = [a ^ b for a, b in zip(blk, rk[nr])]
    for r in range(nr - 1, 0, -1):
        s = _aes_inv_shift_rows(s)
        s = [_AES_INV_SBOX[b] for b in s]
        s = [a ^ b for a, b in zip(s, rk[r])]
        o = [0] * 16
        for c in range(4):
            a0, a1, a2, a3 = s[c * 4], s[c * 4 + 1], s[c * 4 + 2], s[c * 4 + 3]
            o[c * 4] = _AES_M0E[a0] ^ _AES_M0B[a1] ^ _AES_M0D[a2] ^ _AES_M09[a3]
            o[c * 4 + 1] = _AES_M09[a0] ^ _AES_M0E[a1] ^ _AES_M0B[a2] ^ _AES_M0D[a3]
            o[c * 4 + 2] = _AES_M0D[a0] ^ _AES_M09[a1] ^ _AES_M0E[a2] ^ _AES_M0B[a3]
            o[c * 4 + 3] = _AES_M0B[a0] ^ _AES_M0D[a1] ^ _AES_M09[a2] ^ _AES_M0E[a3]
        s = o
    s = _aes_inv_shift_rows(s)
    s = [_AES_INV_SBOX[b] for b in s]
    return bytes(a ^ b for a, b in zip(s, rk[0]))


def _pkcs7_pad(data):
    pad = 16 - (len(data) % 16)
    return data + bytes([pad]) * pad


def _pkcs7_unpad(data):
    if not data:
        return b""
    pad = data[-1]
    if 1 <= pad <= 16 and data[-pad:] == bytes([pad]) * pad:
        return data[:-pad]
    return data


def aes_cbc_encrypt(data, key, iv):
    rk = _aes_expand_key(key)
    data = _pkcs7_pad(data)
    out = bytearray()
    prev = bytes(iv)
    for i in range(0, len(data), 16):
        blk = bytes(a ^ b for a, b in zip(data[i:i + 16], prev))
        enc = _aes_encrypt_block(blk, rk)
        out += enc
        prev = enc
    return bytes(out)


def aes_cbc_decrypt(data, key, iv):
    rk = _aes_expand_key(key)
    out = bytearray()
    prev = bytes(iv)
    for i in range(0, len(data), 16):
        blk = _aes_decrypt_block(data[i:i + 16], rk)
        out += bytes(a ^ b for a, b in zip(blk, prev))
        prev = data[i:i + 16]
    return _pkcs7_unpad(bytes(out))


def _rsa_os2ip(b):
    return int.from_bytes(b, "big")


def _rsa_i2osp(n, size):
    return n.to_bytes(size, "big")


def rsa_pkcs1_v15_encrypt(msg, n, e, klen=None, ps=None):
    k = klen or (n.bit_length() + 7) // 8
    mlen = len(msg)
    assert mlen <= k - 11, "message too long for RSA key"
    if ps is None:
        ps = os.urandom(k - mlen - 3)
        ps = bytes((b if b != 0 else 1) for b in ps)
    assert len(ps) == k - mlen - 3, "bad PS length"
    em = b"\x00\x02" + ps + b"\x00" + msg
    return _rsa_i2osp(pow(_rsa_os2ip(em), e, n), k)


def rsa_pkcs1_v15_decrypt(cipher, n, d, klen=None):
    k = klen or (n.bit_length() + 7) // 8
    em = _rsa_i2osp(pow(_rsa_os2ip(cipher), d, n), k)
    if len(em) < 11 or em[0:2] != b"\x00\x02":
        return b""
    try:
        sep = em.index(b"\x00", 2)
    except ValueError:
        return b""
    return em[sep + 1:]


def format_remarks(brand, meta):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    if clean_meta:
        return "%s | %s" % (brand, clean_meta)
    return brand


class Spider(BaseSpider):
    HOSTS = [
        "https://apinew.uozvr.com",
        "https://api.h27sq4f.com",
        "https://api.wbhxjjv.com",
        "https://sdapi.e2wu4ht.com",
        "https://sdapi.7wstgq6.com",
        "https://api.w32z7vtd.com",
        "https://api.6a7nnf7.com",
        "https://api.umygrx3.com",
        "https://api.rmedphk.com",
        "https://apinew.qksov.com",
        "https://apinew.qwepe.com",
        "https://gzapi.45366fut.com",
        "https://gzapi.n55zw7th.com",
        "https://gzapi.tt9butrf.com",
        "https://gzapi.unggfd5u.com",
        "https://api.27yyukw.com",
        "https://api.2xvd33x.com",
        "https://api.wsz9yan.com",
    ]

    AES_KEY = "OITxa5OqAYjhswxx"
    AES_IV = "rCMNwZASNBKZ8mXV"
    SIGN_SALT = "*&zvdvdvddbfikkkumtmdwqppp?|4Y!s!2br"
    PLAY_UA = "Lavf/57.83.100"
    API_UA = "okhttp/3.12.0"
    PHONE_MODEL = "hry-al00a"
    IDENTITY_PAIRS = [
        ("GZ0002", "3.0.6.4"),
        ("GZ0313", "3.0.6.4"),
        ("GZ0313", "3.0.5.2"),
        ("GZ0007", "3.0.6.4"),
        ("GZ0055", "3.0.6.4"),
        ("GZ0007", "3.0.5.2"),
        ("GZ0055", "3.0.5.2"),
    ]
    APP_VERSION = "2610029"
    APP_PACKAGE = "com.k3167e0237.v4fabfaac9.r78b58fb0620261207"
    CONFIG_URL = "https://raw.githubusercontent.com/tdopops/jiafeimao/main/0103/jfm-android-prod.json"
    CONFIG_AES_KEY = "8jhM5h6dezq4QifP"
    CONFIG_AES_IV = "tho3aAHJyZCWAfTG"
    PLAY_REF_FALLBACK = "http://WJiZxLXA2.com/"
    PAGE_SIZE = 30
    RECT_PORTRAIT = 0.75
    RECT_LANDSCAPE = 1.78
    LOCAL_KEY = "guazi_auth"

    RSA_E = 65537
    RSA_N_A = int((
        "d4339fbfcbcb0fb1691dd7f4504bae17db9f44530c455c51391e503ae4caabc6"
        "73ecd09aa8491a23483cb9421c2f44e95a0fa4f04501ca318d8e019e929d0794"
        "26c0a14c414847da94930aecdff31550cc63b2fe894ba39efe3b9c9722464e05"
        "660e1079e4469f5ec0f44906158ff4175ecc51e9ec11e44da42f9db20000f8c9"
    ), 16)
    RSA_N_B = int((
        "7ba84aad62e2d734268d34f5a336c4e1074578918dc6e6f195de86ac51b18a6c"
        "5f32c301e81a49869713a2e02acb0005a6988a7ad50105b5f062c614d7036beb"
        "8f175663e608c0b2e2b63cbdd9621676cc523d3ce8353a67efe85c1756537fdb"
        "d46d0337713dc142d14b070a653df08ff702235bec0a6de08f64794aa900f58d"
    ), 16)
    RSA_D_B = int((
        "247fb80b1574ff305570b881087bd200d9b497b1deb726d387f8f6a74635b135"
        "eba3800bc006824d47aa7418d688b4a8f653700c7172abccd7f74fa03716bb73"
        "912a71657d1669555ebf1585f073719a359d778d757153eed436c9a87fa1db5d"
        "731faf44c48625dd6dff99396c377dc00bd87480db94c020fb088a299e4a71d"
    ), 16)

    CLASSES = [
        {"type_name": "电影", "type_id": "1"},
        {"type_name": "电视剧", "type_id": "2"},
        {"type_name": "综艺", "type_id": "3"},
        {"type_name": "动漫", "type_id": "4"},
        {"type_name": "海外剧", "type_id": "5"},
        {"type_name": "短剧", "type_id": "64"},
    ]

    def __init__(self):
        try:
            super(Spider, self).__init__()
        except Exception:
            pass
        self.hosts = list(self.HOSTS)
        self.host_index = 0
        self.host = self.hosts[0]
        self.deviceId = ""
        self.deviceKey = ""
        self.oldKey = ""
        self.androidId = ""
        self.token = ""
        self.token_id = ""
        self.registered = False
        self.pair_idx = 0
        self.header = {}
        self._play_ref = ""
        self._play_ref_at = 0

    def init(self, extend=""):
        self._restore_state()
        try:
            self._load_config_hosts()
        except Exception:
            pass
        self.header = self._build_header()
        return None

    def _java_hash(self, s):
        h = 0
        for ch in str(s):
            h = (31 * h + ord(ch)) & 0xFFFFFFFF
        if h >= 0x80000000:
            h -= 0x100000000
        return h

    def _gen_utdid(self, android_id):
        buf = bytearray()
        buf += struct.pack(">i", int(time.time()))
        buf += struct.pack(">i", random.randint(-2147483648, 2147483647))
        buf += bytes([3, 0])
        buf += struct.pack(">i", self._java_hash(android_id))
        mac = hmac.new(b"d6fc3a4a06adbde89223bvefedc24fecde188aaa9161",
                       bytes(buf[:14]), hashlib.sha1).digest()
        buf += struct.pack(">i", self._java_hash(base64.b64encode(mac).decode()))
        return base64.b64encode(bytes(buf)).decode()

    def _gen_device_identity(self):
        self.androidId = "".join(random.choices("0123456789abcdef", k=16))
        seed = self.androidId + "|" + "".join(
            random.choices("0123456789abcdef", k=16)) + "|" + str(time.time())
        self.deviceKey = hashlib.sha1(seed.encode()).hexdigest()
        self.oldKey = self._gen_utdid(self.androidId)
        self.deviceId = str(864150060000000 + random.randint(0, 9999999))
        self.token = ""
        self.token_id = ""
        self.registered = False

    def _load_config_hosts(self):
        now = int(time.time())
        fetched = None
        try:
            saved = self.local.get("guazi_hosts", {})
            if isinstance(saved, dict):
                if now - int(saved.get("ts") or 0) < 24 * 3600 and saved.get("hosts"):
                    fetched = saved["hosts"]
                elif now - int(saved.get("try") or 0) < 3600:
                    return
        except Exception:
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            pass
        if fetched is None:
            try:
                resp = self.net.req(self.CONFIG_URL, {
                    "method": "GET",
                    "headers": {"User-Agent": self.API_UA},
                    "timeout": 5000,
                })
                content = resp.get("content", "")
                if isinstance(content, bytes):
                    content = content.decode("utf-8", "replace")
                rk = json.loads(content)["data"]["response_key"]
                plain = self.aes_decrypt(rk, self.CONFIG_AES_KEY, self.CONFIG_AES_IV)
                lst = json.loads(plain).get("list") or []
                fetched = [x.strip() for x in lst
                           if isinstance(x, str) and x.strip().startswith("http")]
                if not fetched:
                    fetched = None
            except Exception:
                fetched = None
            try:
                self.local.set("guazi_hosts", {
                    "ts": now if fetched else 0, "try": now, "hosts": fetched or [],
                })
            except Exception:
                pass
        if fetched:
            merged = list(self.hosts)
            for h in fetched:
                if h not in merged:
                    merged.append(h)
            self.hosts = merged
            self.host = self.hosts[self.host_index % len(self.hosts)]

    def destroy(self):
        self.header = {}
        return None

    def _restore_state(self):
        st = {}
        try:
            saved = self.local.get(self.LOCAL_KEY, {})
            if isinstance(saved, dict):
                st = saved
        except Exception:
            st = {}
        if st.get("device_id") and st.get("device_key") and st.get("old_key"):
            self.deviceId = str(st["device_id"])
            self.deviceKey = str(st["device_key"])
            self.oldKey = str(st["old_key"])
            self.androidId = str(st.get("android_id") or "")
            self.token = str(st.get("token") or "")
            self.token_id = str(st.get("token_id") or "")
            self.registered = bool(st.get("registered"))
            try:
                self.host_index = int(st.get("host_index") or 0) % len(self.hosts)
            except Exception:
                self.host_index = 0
            try:
                self.pair_idx = int(st.get("pair_idx") or 0) % len(self.IDENTITY_PAIRS)
            except Exception:
                self.pair_idx = 0
        else:
            self._gen_device_identity()
            self.host_index = 0
            self.pair_idx = 0
            self._save_state()
        self.host = self.hosts[self.host_index]

    def _save_state(self):
        try:
            self.local.set(self.LOCAL_KEY, {
                "device_id": self.deviceId,
                "device_key": self.deviceKey,
                "old_key": self.oldKey,
                "android_id": self.androidId,
                "token": self.token,
                "token_id": self.token_id,
                "registered": self.registered,
                "host_index": self.host_index,
                "pair_idx": self.pair_idx,
            })
        except Exception:
            pass

    def _build_header(self):
        code, ver = self.IDENTITY_PAIRS[self.pair_idx % len(self.IDENTITY_PAIRS)]
        return {
            "User-Agent": self.API_UA,
            "code": code,
            "lang": "zh_cn",
            "Cache-Control": "no-cache",
            "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
            "Version": self.APP_VERSION,
            "PackageName": self.APP_PACKAGE,
            "Ver": ver,
            "api-ver": ver,
            "Referer": self.host,
        }

    def _rotate_pair(self):
        self.pair_idx = (self.pair_idx + 1) % len(self.IDENTITY_PAIRS)
        self.header = self._build_header()
        self._save_state()

    def _rotate_host(self):
        self.host_index = (self.host_index + 1) % len(self.hosts)
        self.host = self.hosts[self.host_index]
        self.header = self._build_header()
        self._save_state()

    def aes_encrypt(self, text, key=None, iv=None):
        raw = aes_cbc_encrypt(
            text.encode("utf-8"),
            (key or self.AES_KEY).encode("utf-8"),
            (iv or self.AES_IV).encode("utf-8"),
        )
        return raw.hex().upper()

    def aes_decrypt(self, hex_text, key, iv):
        try:
            raw = aes_cbc_decrypt(
                bytes.fromhex(hex_text),
                key.encode("utf-8"),
                iv.encode("utf-8"),
            )
            return raw.decode("utf-8", errors="ignore")
        except Exception:
            return ""

    def rsa_encrypt(self, text):
        raw = rsa_pkcs1_v15_encrypt(text.encode("utf-8"), self.RSA_N_A, self.RSA_E)
        return base64.b64encode(raw).decode("utf-8")

    def rsa_decrypt(self, encrypted_b64):
        try:
            raw = rsa_pkcs1_v15_decrypt(
                base64.b64decode(encrypted_b64),
                self.RSA_N_B,
                self.RSA_D_B,
            )
            if not raw:
                return ""
            return raw.decode("utf-8", errors="ignore")
        except Exception:
            return ""

    def _sign(self, token, token_id, request_key, t, keys):
        sign_str = (
            "token_id=" + token_id + ",token=" + token
            + ",phone_type=1,request_key=" + request_key
            + ",app_id=1,time=" + t + ",keys=" + keys + self.SIGN_SALT
        )
        return hashlib.md5(sign_str.encode("utf-8")).hexdigest().upper()

    def _envelope(self, path, payload, token=""):
        alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
        rk = "".join(random.choices(alphabet, k=16))
        ri = "".join(random.choices(alphabet, k=16))
        req_key = self.aes_encrypt(json.dumps(payload, separators=(",", ":")), rk, ri)
        if not req_key:
            return False, "request_key 生成失败", False
        keys = self.rsa_encrypt(
            json.dumps({"iv": ri, "key": rk}, separators=(",", ":"))
        )
        if not keys:
            return False, "keys 生成失败", False
        t = str(int(time.time()))
        token_id = self.token_id if token else ""
        body = {
            "token": token,
            "token_id": token_id,
            "phone_type": "1",
            "time": t,
            "phone_model": self.PHONE_MODEL,
            "keys": keys,
            "request_key": req_key,
            "signature": self._sign(token, token_id, req_key, t, keys),
            "app_id": "1",
            "ad_version": "1",
        }
        if not self.header:
            self.header = self._build_header()
        url = self.host + path
        try:
            resp = self.net.req(url, {
                "method": "POST",
                "postType": "form",
                "data": body,
                "headers": self.header,
                "timeout": TIMEOUT_MS,
            })
        except Exception as e:
            return False, "network: " + str(e), True
        if resp.get("error"):
            return False, "network: " + str(resp.get("error")), True
        try:
            status = int(resp.get("code", 0))
        except Exception:
            status = 0
        if not 200 <= status < 300:
            return False, "HTTP " + str(status), False
        content = resp.get("content", "")
        if isinstance(content, bytes):
            content = content.decode("utf-8", "replace")
        try:
            root = json.loads(content)
        except Exception:
            return False, "bad json", False
        code = root.get("code")
        if code is not None and str(code) != "200":
            return False, "code=" + str(code) + " msg=" + str(root.get("msg")), False
        data = root.get("data") or {}
        if not isinstance(data, dict):
            return False, "bad data", False
        enc_key_info = data.get("keys") or ""
        enc_body = data.get("response_key") or ""
        if not enc_key_info or not enc_body:
            return True, data, False
        key_plain = self.rsa_decrypt(enc_key_info)
        if not key_plain:
            return False, "response keys decrypt fail", False
        try:
            info = json.loads(key_plain)
        except Exception:
            return False, "response keys bad json", False
        resp_key = info.get("key") or ""
        resp_iv = info.get("iv") or ""
        if not resp_key or not resp_iv:
            return False, "response keys missing key/iv", False
        plain = self.aes_decrypt(enc_body, resp_key, resp_iv)
        if not plain:
            return False, "response body decrypt fail", False
        try:
            return True, json.loads(plain), False
        except Exception:
            return False, "response body bad json", False

    def _apply_auth(self, data):
        token = str((data or {}).get("token") or "")
        if not token:
            return False
        self.token = token
        uid = str((data or {}).get("app_user_id") or "")
        if uid:
            self.token_id = uid
        self._save_state()
        return True

    def _sign_up(self):
        payload = {
            "new_key": self.deviceKey,
            "old_key": self.oldKey,
            "phone_type": 1,
            "code": "",
        }
        ok, data, net_err = self._envelope(
            "/App/Authentication/Device/signUp", payload, token=""
        )
        if not ok:
            return False, net_err
        if not self._apply_auth(data):
            return False, False
        self.registered = True
        self._save_state()
        self._refresh_token()
        return True, False

    def _sign_in(self):
        payload = {"new_key": self.deviceKey, "old_key": self.oldKey}
        ok, data, net_err = self._envelope(
            "/App/Authentication/Device/signIn", payload, token=""
        )
        if not ok:
            return False, net_err
        applied = self._apply_auth(data)
        if applied:
            self._refresh_token()
        return applied, False
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍

    def _refresh_token(self):
        if not self.token:
            return False
        ok, data, _net_err = self._envelope(
            "/App/Authentication/Authenticator/refresh", {}, token=self.token
        )
        if ok:
            return self._apply_auth(data)
        return False

    def ensure_token(self):
        if self.token and self.token_id:
            return True
        tried_hosts = 0
        total_hosts = len(self.hosts)
        while tried_hosts < total_hosts:
            if self.registered:
                ok, net_err = self._sign_in()
                if not ok and net_err:
                    self._rotate_host()
                    tried_hosts += 1
                    continue
                if ok:
                    break
            ok, net_err = self._sign_up()
            if ok:
                break
            if not net_err:
                return False
            self._rotate_host()
            tried_hosts += 1
        self.header = self._build_header()
        return bool(self.token)

    def _invalidate_token(self):
        self.token = ""
        self.token_id = ""
        self._save_state()

    def api_request(self, path, payload, need_token=True):
        if need_token and not self.ensure_token():
            raise RuntimeError("token 不可用：设备认证失败")
        tried_hosts = 0
        total_hosts = len(self.hosts)
        last_net_err = ""
        while tried_hosts < total_hosts:
            ok, data, net_err = self._envelope(path, payload, token=self.token)
            if ok:
                return data
            if not net_err:
                if need_token and (
                    "301" in str(data)
                    or "token" in str(data).lower()
                    or "签名" in str(data)
                ):
                    self._invalidate_token()
                    if self.ensure_token():
                        ok2, data2, net_err2 = self._envelope(
                            path, payload, token=self.token
                        )
                        if ok2:
                            return data2
                        if net_err2:
                            last_net_err = str(data2)
                            self._rotate_host()
                            tried_hosts += 1
                            continue
                        return None
                    raise RuntimeError("token 不可用：设备认证失败")
                return None
            last_net_err = str(data)
            self._rotate_host()
            tried_hosts += 1
        raise RuntimeError("网络请求失败（全部域名无响应）: " + last_net_err)

    @staticmethod
    def _quality_value(quality):
        if not quality:
            return 0
        q = str(quality).upper()
        if "4K" in q or "2160" in q:
            return 2160
        if "1080" in q:
            return 1080
        if "720" in q:
            return 720
        if "480" in q:
            return 480
        if "360" in q:
            return 360
        digits = "".join(ch for ch in q if ch.isdigit())
        return int(digits) if digits else 0

    @staticmethod
    def _extend_dict(extend):
        if not extend:
            return {}
        if isinstance(extend, dict):
            return extend
        try:
            parsed = json.loads(str(extend))
            return parsed if isinstance(parsed, dict) else {}
        except Exception:
            return {}

    @staticmethod
    def _year_of(raw):
        s = str(raw or "").strip()
        if s.startswith("1970"):
            return ""
        return s[:4] if len(s) >= 4 and s[:4].isdigit() else s

    @staticmethod
    def _clean_ep_name(name, fallback):
        s = re.sub(r"[$#@\r\n\t]+", "", str(name or "").strip())
        return s if s else str(fallback)

    def _remark(self, item):
        nc = str(item.get("new_continue") or "").strip()
        if nc:
            return nc
        continu = str(item.get("vod_continu") or "0").strip()
        total = str(item.get("d_total") or "0").strip()
        if continu and continu != "0":
            if total and total != "0" and continu == total:
                return "全" + total + "集"
            return "更新至" + continu + "集"
        return ""

    def _card(self, vid, name, pic, remark, ratio):
        return {
            "vod_id": vid,
            "vod_name": name,
            "vod_pic": pic,
            "vod_remarks": format_remarks("蝴蝶影视", remark),
            "style": {"type": "rect", "ratio": ratio},
        }

    def _parse_vod_list(self, data):
        videos = []
        if not isinstance(data, dict):
            return videos
        items = data.get("list") or []
        if not isinstance(items, list):
            return videos
        for item in items:
            if not isinstance(item, dict):
                continue
            vid = str(item.get("vod_id") or "").strip()
            name = str(item.get("vod_name") or "").strip()
            if not vid or not name:
                continue
            videos.append(self._card(
                vid,
                name,
                str(item.get("vod_pic") or ""),
                self._remark(item),
                self.RECT_PORTRAIT,
            ))
        return videos

    def homeContent(self, filter):
        result = {"class": self.CLASSES}
        if not filter:
            return result
        areas = ["大陆", "香港", "台湾", "美国", "韩国", "日本", "英国", "法国",
                 "泰国", "印度", "德国", "意大利", "西班牙", "其他"]
        years = ["2026", "2025", "2024", "2023", "2022", "2021", "2020", "2019",
                 "2018", "2017", "2016", "2015", "2014", "2013", "2012", "2011",
                 "2010", "2009", "2008", "2007", "2006", "2005"]
        sorts = [
            {"n": "最新", "v": "d_id"},
            {"n": "最热", "v": "d_hits"},
            {"n": "推荐", "v": "d_score"},
        ]
        filters = {}
        for cate in self.CLASSES:
            tid = cate["type_id"]
            area_values = [{"n": "全部", "v": "0"}]
            area_values += [{"n": a, "v": a} for a in areas]
            year_values = [{"n": "全部", "v": "0"}]
            year_values += [{"n": y, "v": y} for y in years]
            year_values.append({"n": "更早", "v": "2004"})
            filters[tid] = [
                {"key": "area", "name": "地区", "value": area_values},
                {"key": "year", "name": "年份", "value": year_values},
                {"key": "sort", "name": "排序", "value": sorts},
            ]
        result["filters"] = filters
        return result

    def homeVideoContent(self):
        videos = []
        seen = set()
        data = self.api_request("/App/IndexList/index", {"pid": "1"}, need_token=False)
        groups = (data or {}).get("list") or []
        if not isinstance(groups, list):
            return {"list": videos}
        for grp in groups:
            if not isinstance(grp, dict):
                continue
            items = grp.get("list") or []
            if not isinstance(items, list):
                continue
            for it in items:
                if not isinstance(it, dict):
                    continue
                vid = str(it.get("vod_id") or "").strip()
                name = str(it.get("c_name") or it.get("vod_name") or "").strip()
                if not vid or not name or vid in seen:
                    continue
                seen.add(vid)
                pic = str(it.get("c_pic") or it.get("vod_pic") or "")
                ratio = self.RECT_LANDSCAPE if "images.jjawa.com" in pic else self.RECT_PORTRAIT
                remark = str(it.get("new_continue") or it.get("cf_name") or "").strip()
                videos.append(self._card(vid, name, pic, remark, ratio))
        return {"list": videos}

    def categoryContent(self, tid, pg, filter, extend):
        videos = []
        total = 0
        try:
            page = int(pg)
        except Exception:
            page = 1
        if page < 1:
            page = 1
        ext = self._extend_dict(extend)
        payload = {
            "tid": str(tid),
            "page": str(page),
            "pageSize": str(self.PAGE_SIZE),
            "area": str(ext.get("area") or "0"),
            "year": str(ext.get("year") or "0"),
            "sort": str(ext.get("sort") or "d_id"),
        }
        data = self.api_request("/App/IndexList/indexList", payload)
        videos = self._parse_vod_list(data)
        if isinstance(data, dict):
            t = data.get("total")
            if isinstance(t, int):
                total = t
            elif isinstance(t, str) and t.isdigit():
                total = int(t)
        pagecount = 1
        if total > 0:
            pagecount = max(1, (total + self.PAGE_SIZE - 1) // self.PAGE_SIZE)
        elif videos:
            pagecount = 9999
        return {
            "list": videos,
            "page": page,
            "pagecount": pagecount,
            "limit": self.PAGE_SIZE,
            "total": total if total > 0 else len(videos),
        }

    def searchContent(self, key, quick, pg="1"):
        try:
            page = int(pg)
        except Exception:
            page = 1
        if page < 1:
            page = 1
        if page > 1:
            return {
                "list": [],
                "page": page,
                "pagecount": 1,
                "limit": self.PAGE_SIZE,
                "total": 0,
            }
        payload = {"keywords": str(key), "order_val": "1", "page": "1"}
        data = self.api_request("/App/Index/findMoreVod", payload)
        videos = self._parse_vod_list(data)
        return {
            "list": videos,
            "page": 1,
            "pagecount": 1,
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            "limit": len(videos) if videos else self.PAGE_SIZE,
            "total": len(videos),
        }

    def _detail(self, video_id):
        vod_id = str(video_id).split("/")[0].strip()
        if not vod_id:
            raise RuntimeError("vod_id 为空")
        if not self.ensure_token():
            raise RuntimeError("token 不可用")
        play_info = self.api_request("/App/IndexPlay/playInfo", {
            "token_id": self.token_id,
            "vod_id": vod_id,
            "mobile_time": str(int(time.time())),
            "token": self.token,
        })
        vod = (play_info or {}).get("vodInfo") or {}
        if not isinstance(vod, dict) or not vod:
            raise RuntimeError("未找到该影片")
        vurl_info = self.api_request("/App/Resource/Vurl/show", {
            "vurl_cloud_id": "2",
            "vod_d_id": vod_id,
        })
        episodes = []
        vlist = (vurl_info or {}).get("list") or []
        if not isinstance(vlist, list):
            vlist = []
        for item in vlist:
            if not isinstance(item, dict):
                continue
            play = item.get("play") or {}
            if not isinstance(play, dict):
                continue
            candidates = []
            for q, det in play.items():
                if not isinstance(det, dict):
                    continue
                param = str(det.get("param") or "").strip()
                if not param:
                    continue
                candidates.append((self._quality_value(q), str(q), param))
            if not candidates:
                continue
            candidates.sort(key=lambda x: x[0], reverse=True)
            best_param = candidates[0][2]
            qualities = [q for _, q, _ in candidates]
            ep_name = self._clean_ep_name(
                item.get("title"), str(len(episodes) + 1)
            )
            episodes.append(ep_name + "$" + best_param + "||" + "@".join(qualities))
        if not episodes:
            raise RuntimeError("无可用剧集")
        related = []
        recs = (play_info or {}).get("recommendVod") or []
        if isinstance(recs, list):
            for rec in recs:
                if not isinstance(rec, dict):
                    continue
                rid = str(rec.get("vod_id") or "").strip()
                rname = str(rec.get("vod_name") or "").strip()
                if not rid or not rname:
                    continue
                clean = self._clean_ep_name(rname, rid)
                related.append(clean + "$rel:" + rid + "@@@" + clean)
        if len(episodes) == 1:
            play_from = "蝴蝶专线"
            play_url = "#".join(episodes + related)
        else:
            if related:
                play_from = "蝴蝶专线$$$相关推荐"
                play_url = "#".join(episodes) + "$$$" + "#".join(related)
            else:
                play_from = "蝴蝶专线"
                play_url = "#".join(episodes)
        pic = str(vod.get("vod_pic") or "")
        actor = str(vod.get("vod_actor") or "").strip()
        if actor:
            actor = actor + " | " + "🦋 TG群: @tvshare23"
        else:
            actor = "🦋 TG群: @tvshare23"
        video = {
            "vod_id": vod_id,
            "vod_name": str(vod.get("vod_name") or ""),
            "vod_pic": pic,
            "vod_bg": pic,
            "vod_background": pic,
            "vod_banner": pic,
            "vod_year": self._year_of(vod.get("vod_year")),
            "vod_area": str(vod.get("vod_area") or ""),
            "vod_actor": actor,
            "vod_director": "🦋 蝴蝶影视",
            "vod_content": self._build_content(vod, play_info, vod_id),
            "vod_play_from": play_from,
            "vod_play_url": play_url,
            "style": {"type": "rect", "ratio": self.RECT_PORTRAIT},
        }
        remarks = str(vod.get("new_continue") or "").strip()
        if remarks:
            video["vod_remarks"] = format_remarks("蝴蝶影视", remarks)
        score = str(vod.get("vod_scroe") or "").strip()
        if score and score not in ("0", "0.0"):
            video["vod_score"] = score
        return {"list": [video]}

    def _build_content(self, vod, play_info, vod_id):
        brand = [
            "🦋 蝴蝶影视交流群: @tvshare23",
            "当前主站: " + self.host,
            chr(0x2501) * 28,
        ]
        body = str(vod.get("vod_use_content") or "").strip()
        if body and "导演" not in body:
            return "\n".join(brand) + "\n" + body
        tname = ""
        for cate in self.CLASSES:
            if cate["type_id"] == str(vod.get("vod_category") or vod.get("t_id") or ""):
                tname = cate["type_name"]
                break
        lines = list(brand)
        lines.append("标题：" + str(vod.get("vod_name") or ""))
        lines.append("分类：" + tname)
        lines.append("片源：" + self.host)
        lines.append("编号：" + vod_id)
        recs = (play_info or {}).get("recommendVod") or []
        titles = []
        if isinstance(recs, list):
            for rec in recs[:6]:
                if isinstance(rec, dict):
                    nm = str(rec.get("vod_name") or "").strip()
                    if nm:
                        titles.append(nm)
        if titles:
            lines.append("相关推荐：" + "、".join(titles))
        return "\n".join(lines)

    def detailContent(self, ids):
        if not ids:
            return {"list": []}
        try:
            responses = [self._detail(video_id) for video_id in ids]
        except Exception as e:
            return {"list": [], "msg": str(e)}
        return {
            "list": [item for response in responses for item in response["list"]]
        }

    def _play_ref_value(self):
        now = int(time.time())
        if self._play_ref and now - self._play_ref_at < 300:
            return self._play_ref
        ref = self.PLAY_REF_FALLBACK
        try:
            ui = self.api_request("/App/UserInfo/getUserInfo", {})
            if isinstance(ui, dict) and ui.get("playRef"):
                ref = str(ui["playRef"]).strip() or ref
        except Exception:
            pass
        self._play_ref = ref
        self._play_ref_at = now
        return ref

    def _play_headers(self):
        pref = self._play_ref_value()
        return {
            "User-Agent": self.PLAY_UA,
            "Referer": pref,
            "Origin": pref.rstrip("/"),
        }

    def _url_status(self, url):
        try:
            headers = self._play_headers()
            headers["Range"] = "bytes=0-4095"
            resp = self.net.req(url, {
                "method": "GET",
                "headers": headers,
                "timeout": TIMEOUT_MS,
            })
            if resp.get("error"):
                return 0
            return int(resp.get("code") or 0)
        except Exception:
            return 0

    def _play_url(self, base, qualities):
        url = self._show_one(base, qualities)
        if not url:
            return ""
        if self._url_status(url) != 403:
            return url
        self._rotate_pair()
        self._invalidate_token()
        if self.ensure_token():
            url = self._show_one(base, qualities)
            if url and self._url_status(url) != 403:
                return url
        self._gen_device_identity()
        self._save_state()
        self.header = self._build_header()
        if self.ensure_token():
            url = self._show_one(base, qualities)
            if url and self._url_status(url) != 403:
                return url
        return ""

    def _show_one(self, base, qualities):
        for q in (qualities or ["1080"]):
            payload = dict(base)
            payload["resolution"] = q
            if base.get("vod_d_id"):
                payload["vod_id"] = base["vod_d_id"]
            data = self.api_request("/App/Resource/VurlDetail/showOne", payload)
            url = ""
            if isinstance(data, dict):
                url = str(data.get("url") or "").strip()
            if url:
                return url
        return ""

    def _resolve_vod(self, vod_id):
        if not self.ensure_token():
            return ""
        play_info = self.api_request("/App/IndexPlay/playInfo", {
            "token_id": self.token_id,
            "vod_id": vod_id,
            "mobile_time": str(int(time.time())),
            "token": self.token,
        })
        vod = (play_info or {}).get("vodInfo") or {}
        if not isinstance(vod, dict) or not vod:
            return ""
        vurl_info = self.api_request("/App/Resource/Vurl/show", {
            "vurl_cloud_id": "2",
            "vod_d_id": vod_id,
        })
        vlist = (vurl_info or {}).get("list") or []
        if not isinstance(vlist, list):
            return ""
        for item in vlist:
            if not isinstance(item, dict):
                continue
            play = item.get("play") or {}
            if not isinstance(play, dict):
                continue
            candidates = []
            for q, det in play.items():
                if not isinstance(det, dict):
                    continue
                param = str(det.get("param") or "").strip()
                if not param:
                    continue
                candidates.append((self._quality_value(q), str(q), param))
            if not candidates:
                continue
            candidates.sort(key=lambda x: x[0], reverse=True)
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            base = {}
            for pair in candidates[0][2].split("&"):
                if "=" not in pair:
                    continue
                k, v = pair.split("=", 1)
                if k:
                    base[k] = v
            if not base:
                continue
            qualities = [q for _, q, _ in candidates]
            url = self._play_url(base, qualities)
            if url:
                return url
        return ""

    def playerContent(self, flag, id, vipFlags):
        empty = {"parse": 0, "playUrl": "", "url": ""}
        if not id:
            return empty
        raw = str(id).strip()
        if raw.startswith("rel:"):
            rest = raw[4:]
            rel_id = rest.split("@@@")[0].strip()
            if not rel_id:
                return empty
            if not self.ensure_token():
                return {
                    "parse": 0,
                    "playUrl": "",
                    "url": "",
                    "msg": "token 不可用",
                }
            url = self._resolve_vod(rel_id)
            if not url:
                return {
                    "parse": 0,
                    "playUrl": "",
                    "url": "",
                    "msg": "相关视频播放地址获取失败",
                }
            result = {
                "parse": 0,
                "playUrl": "",
                "url": url,
                "header": self._play_headers(),
            }
            if ".m3u8" not in url.lower():
                result["format"] = "hls"
            return result
        parts = raw.split("||")
        param_str = parts[0].strip()
        qualities = []
        if len(parts) > 1:
            qualities = [q for q in parts[1].split("@") if q]
        qualities.sort(key=self._quality_value, reverse=True)
        base = {}
        for pair in param_str.split("&"):
            if "=" not in pair:
                continue
            k, v = pair.split("=", 1)
            if k:
                base[k] = v
        if not base:
            return empty
        if not self.ensure_token():
            return {
                "parse": 0,
                "playUrl": "",
                "url": "",
                "msg": "token 不可用",
            }
        url = self._play_url(base, qualities)
        if not url:
            return {
                "parse": 0,
                "playUrl": "",
                "url": "",
                "msg": "播放失败：画质均无直链",
            }
        result = {
            "parse": 0,
            "playUrl": "",
            "url": url,
            "header": self._play_headers(),
        }
        if ".m3u8" not in url.lower():
            result["format"] = "hls"
        return result

    def isVideoFormat(self, url):
        if not url:
            return False
        path = str(url).lower().split("?")[0]
        return any(
            path.endswith(ext)
            for ext in (".m3u8", ".mp4", ".avi", ".mkv", ".flv", ".ts")
        )

    def manualVideoCheck(self):
        return False

# --- System Signature ---
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍

# ===== 兼容垫片（2026-12-18）：壳不提供 self.net/proxyUrl/lxml 时用 requests 兜底，内容逻辑不动 =====
try:
    import time as _compat_time
    import json as _compat_json
    import re as _compat_re
    from concurrent.futures import ThreadPoolExecutor as _CompatPool

    class _CompatSession(object):
        def __init__(self, net):
            self._net = net
            self._cookies = {}

        def req(self, url, options=None):
            opts = dict(options or {})
            opts["_session_cookies"] = self._cookies
            resp = self._net.req(url, opts)
            try:
                for k, v in (resp.get("_cookies") or {}).items():
                    self._cookies[k] = v
            except Exception:
                pass
            return resp

        def close(self):
            self._cookies = {}

    class _CompatNet(object):
        _cache = {}

        def __init__(self):
            self._session = None
            self._cookies = {}

        def _do(self, url, options):
            import requests as _rq
            opts = dict(options or {})
            headers = dict(opts.get("headers") or {})
            timeout_ms = opts.get("timeout") or 8000
            try:
                timeout = max(1.0, float(timeout_ms) / 1000.0)
            except Exception:
                timeout = 8.0
            method = str(opts.get("method") or "GET").upper()
            data = opts.get("data", opts.get("body"))
            if data is None and method != "GET":
                data = opts.get("json")
            params = opts.get("params")
            cookies = dict(self._cookies)
            cookies.update(opts.get("_session_cookies") or {})
            if isinstance(opts.get("cookie"), dict):
                cookies.update(opts["cookie"])
            kwargs = {"headers": headers, "timeout": (3, timeout),
                      "verify": False, "allow_redirects": opts.get("redirect", True) is not False}
            if params:
                kwargs["params"] = params
            if cookies:
                kwargs["cookies"] = cookies
            if data is not None:
                if opts.get("postType") == "json" or isinstance(data, (dict, list)):
                    kwargs["json"] = data
                else:
                    kwargs["data"] = data
            sess = _rq.Session()
            try:
                sess.proxies = {}
            except Exception:
                pass
            r = sess.request(method, url, **kwargs)
            try:
                for c in r.cookies:
                    self._cookies[c.name] = c.value
            except Exception:
                pass
            hdrs = dict(r.headers)
            raw = r.content or b""
            if opts.get("buffer"):
                content = raw
            else:
                enc = opts.get("charset") or opts.get("encoding") or r.encoding or "utf-8"
                try:
                    content = raw.decode(enc, "replace")
                except Exception:
                    content = raw.decode("utf-8", "replace")
            return {"code": r.status_code, "content": content, "error": "",
                    "headers": hdrs, "url": r.url,
                    "_cookies": dict(self._cookies)}

        def req(self, url, options=None):
            try:
                return self._do(url, options)
            except Exception as e:
                return {"code": 0, "content": b"" if (options or {}).get("buffer") else "",
                        "error": str(e), "headers": {}, "url": url, "_cookies": {}}

        def json(self, url, options=None):
            resp = self.req(url, options)
            content = resp.get("content")
            if isinstance(content, bytes):
                content = content.decode("utf-8", "replace")
            return _compat_json.loads(content)

        def cached(self, key, options, fn):
            ttl_ms = (options or {}).get("ttl") or 300000
            now = _compat_time.time()
            hit = _CompatNet._cache.get(key)
            if hit and now - hit[0] < float(ttl_ms) / 1000.0:
                return hit[1]
            val = fn()
            _CompatNet._cache[key] = (now, val)
            return val

        def peek(self, key):
            hit = _CompatNet._cache.get(key)
            return hit[1] if hit else None

        def clearCache(self, key=None):
            if key is None:
                _CompatNet._cache.clear()
            else:
                _CompatNet._cache.pop(key, None)

        def sleep(self, ms):
            try:
                _compat_time.sleep(max(0.0, float(ms) / 1000.0))
            except Exception:
                pass

        def batch(self, reqs, concurrency=4):
            reqs = list(reqs or [])
            def one(item):
                if isinstance(item, dict):
                    return self.req(item.get("url", ""), item.get("options"))
                return self.req(str(item), None)
            if not reqs:
                return []
            with _CompatPool(max_workers=max(1, min(int(concurrency or 4), 8))) as pool:
                return list(pool.map(one, reqs))

        def map(self, items, fn, concurrency=4):
            items = list(items or [])
            if not items:
                return []
            def one(pair):
                i, it = pair
                try:
                    return fn(it, i)
                except Exception:
                    return None
            with _CompatPool(max_workers=max(1, min(int(concurrency or 4), 8))) as pool:
                return list(pool.map(one, list(enumerate(items))))

        def getCookie(self, url):
            return "; ".join("%s=%s" % kv for kv in self._cookies.items())

        def session(self):
            return _CompatSession(self)

    # ---- lxml etree 兜底：html.parser 建树 + 常用 xpath 子集 ----
    from html.parser import HTMLParser as _CompatHTMLParser

    class _CompatNode(object):
        _VOID = {"img", "br", "hr", "input", "meta", "link", "source", "area", "base", "col", "embed", "track", "wbr"}

        def __init__(self, tag, attrs=None, parent=None):
            self.tag = tag
            self.attrib = dict(attrs or [])
            self.parent = parent
            self.children = []
            self._texts = []
            self.tail = ""

        @property
        def text(self):
            return "".join(self._texts) if self._texts else None

        def get(self, name, default=None):
            return self.attrib.get(name, default)

        def itertext(self):
            if self._texts:
                yield "".join(self._texts)
            for c in self.children:
                for t in c.itertext():
                    yield t
                if c.tail:
                    yield c.tail

        def _descendants(self):
            for c in self.children:
                yield c
                for d in c._descendants():
                    yield d

        def xpath(self, expr):
            return _compat_xpath(self, expr)

    class _CompatTreeBuilder(_CompatHTMLParser):
        def __init__(self):
            _CompatHTMLParser.__init__(self, convert_charrefs=True)
            self.root = _CompatNode("html")
            self.stack = [self.root]

        def handle_starttag(self, tag, attrs):
            node = _CompatNode(tag, attrs, self.stack[-1])
            self.stack[-1].children.append(node)
            if tag not in _CompatNode._VOID:
                self.stack.append(node)

        def handle_startendtag(self, tag, attrs):
            self.stack[-1].children.append(_CompatNode(tag, attrs, self.stack[-1]))

        def handle_endtag(self, tag):
            for i in range(len(self.stack) - 1, 0, -1):
                if self.stack[i].tag == tag:
                    del self.stack[i:]
                    break

        def handle_data(self, data):
            if not data:
                return
            cur = self.stack[-1]
            if cur.children:
                cur.children[-1].tail += data
            else:
                cur._texts.append(data)

    def _compat_pred(node, pred):
        pred = pred.strip()
        # or / and（顶层拆分）
        for op in (" or ", " and "):
            parts, depth, last = [], 0, 0
            i = 0
            while i < len(pred):
                if pred[i] in "([":
                    depth += 1
                elif pred[i] in ")]":
                    depth -= 1
                elif depth == 0 and pred.startswith(op, i):
                    parts.append(pred[last:i]); last = i + len(op); i = last; continue
                i += 1
            if parts:
                parts.append(pred[last:])
                vals = [_compat_pred(node, p) for p in parts]
                return any(vals) if op == " or " else all(vals)
        m = _compat_re.match(r"contains\(@([\w-]+),\s*['\"](.*?)['\"]\)$", pred)
        if m:
            return m.group(2) in (node.attrib.get(m.group(1)) or "")
        m = _compat_re.match(r"starts-with\(@([\w-]+),\s*['\"](.*?)['\"]\)$", pred)
        if m:
            return (node.attrib.get(m.group(1)) or "").startswith(m.group(2))
        m = _compat_re.match(r"contains\(text\(\),\s*['\"](.*?)['\"]\)$", pred)
        if m:
            return m.group(1) in "".join(node.itertext())
        m = _compat_re.match(r"@([\w-]+)\s*=\s*['\"](.*?)['\"]$", pred)
        if m:
            return node.attrib.get(m.group(1)) == m.group(2)
        m = _compat_re.match(r"@([\w-]+)$", pred)
        if m:
            return m.group(1) in node.attrib
        if pred.startswith(".//"):
            return len(_compat_xpath(node, pred)) > 0
        if _compat_re.match(r"^[\w-]+$", pred):
            return any(c.tag == pred for c in node.children)
        return True

    def _compat_xpath(context, expr):
        expr = (expr or "").strip()
        # following::tag[n]
        m = _compat_re.match(r"following::([\w-]+)(?:\[(\d+)\])?$", expr)
        if m:
            root = context
            while root.parent is not None:
                root = root.parent
            all_nodes = list(root._descendants())
            try:
                idx = all_nodes.index(context)
            except ValueError:
                idx = -1
            found = [n for n in all_nodes[idx + 1:] if m.group(1) == "*" or n.tag == m.group(1)]
            if m.group(2):
                n = int(m.group(2)) - 1
                return found[n:n + 1]
            return found
        # 拆步骤：// 与 /
        steps = []
        i = 0
        axis = "child"
        if expr.startswith(".//"):
            axis = "desc"; i = 3
        elif expr.startswith("//"):
            axis = "desc"; i = 2
        elif expr.startswith("./"):
            i = 2
        elif expr.startswith("/"):
            i = 1
        buf, depth = "", 0
        while i < len(expr):
            ch = expr[i]
            if ch == "[":
                depth += 1
            elif ch == "]":
                depth -= 1
            if ch == "/" and depth == 0:
                steps.append((axis, buf)); buf = ""
                if expr.startswith("//", i):
                    axis = "desc"; i += 2
                else:
                    axis = "child"; i += 1
                continue
            buf += ch; i += 1
        if buf:
            steps.append((axis, buf))
        current = [context]
        for axis, step in steps:
            step = step.strip()
            if not step:
                continue
            m = _compat_re.match(r"^([\w*-]+)((?:\[.*\])?)$", step, _compat_re.S)
            if not m:
                return []
            tag, preds_raw = m.group(1), m.group(2)
            preds = _compat_re.findall(r"\[([^\]]*)\]", preds_raw)
            nxt = []
            for node in current:
                cands = list(node._descendants()) if axis == "desc" else list(node.children)
                for c in cands:
                    if tag != "*" and c.tag != tag:
                        continue
                    if all(_compat_pred(c, p) for p in preds if not p.strip().isdigit()):
                        nxt.append(c)
            # 位置谓词 [n]
            for p in preds:
                if p.strip().isdigit():
                    n = int(p.strip()) - 1
                    nxt = nxt[n:n + 1]
            current = nxt
        return current

    class _CompatEtree(object):
        @staticmethod
        def HTML(text):
            if isinstance(text, bytes):
                text = text.decode("utf-8", "replace")
            parser = _CompatTreeBuilder()
            try:
                parser.feed(text or "")
                parser.close()
            except Exception:
                pass
            return parser.root

    def _compat_install(spider):
        try:
            if getattr(spider, "net", None) is None:
                spider.net = _CompatNet()
        except Exception:
            pass
        try:
            if not callable(getattr(spider, "proxyUrl", None)):
                def _proxy_url(param, _s=spider):
                    try:
                        url = param.get("url", "") if isinstance(param, dict) else str(param)
                        typ = param.get("type", "img") if isinstance(param, dict) else "img"
                        getter = getattr(_s, "getProxyUrl", None)
                        if callable(getter):
                            base = getter()
                            if base:
                                from urllib.parse import quote as _q
                                sep = "&" if "?" in base else "?"
                                return base + sep + "type=" + str(typ) + "&url=" + _q(str(url), safe="")
                        return url
                    except Exception:
                        return param.get("url", "") if isinstance(param, dict) else str(param)
                spider.proxyUrl = _proxy_url
        except Exception:
            pass

    if globals().get("etree", True) is None:
        etree = _CompatEtree

    _compat_orig_init = Spider.__init__ if "__init__" in Spider.__dict__ else None
    _compat_orig_spider_init = Spider.init if "init" in Spider.__dict__ else None

    def _compat_wrapped_init(self, *args, **kwargs):
        _compat_install(self)
        if _compat_orig_init is not None:
            _compat_orig_init(self, *args, **kwargs)
        _compat_install(self)

    def _compat_wrapped_spider_init(self, *args, **kwargs):
        _compat_install(self)
        result = None
        if _compat_orig_spider_init is not None:
            result = _compat_orig_spider_init(self, *args, **kwargs)
        _compat_install(self)
        return result

    Spider.__init__ = _compat_wrapped_init
    Spider.init = _compat_wrapped_spider_init
except Exception:
    pass
# ===== 兼容垫片结束 =====

# -*- coding: utf-8 -*-
# 羊壳运行时兼容垫片：规范六接口签名/返回/入参容忍，内容逻辑不动
try:
    _YK_ORIG = {}
    for _n in ('init','homeContent','homeVideoContent','categoryContent','detailContent','searchContent','playerContent'):
        if hasattr(Spider, _n):
            _YK_ORIG[_n] = getattr(Spider, _n)
    def _yk_pg(pg):
        try: return max(1, int(pg))
        except Exception: return 1
    def _yk_items(v):
        out=[]
        if isinstance(v, list):
            for it in v:
                if isinstance(it, dict):
                    it=dict(it)
                    for k in ('vod_id','vod_name','vod_pic','vod_remarks'):
                        if k in it and it[k] is not None: it[k]=str(it[k])
                    out.append(it)
        return out
    def _yk_call(fn, *argsets):
        last=None
        for a in argsets:
            try: return fn(*a)
            except TypeError as e: last=e; continue
        if last: raise last
    def _yk_init(self, extend=''):
        if isinstance(extend, dict):
            try: extend=json.dumps(extend, ensure_ascii=False)
            except Exception: extend=''
        if extend is None: extend=''
        fn=_YK_ORIG.get('init')
        if fn:
            try: return _yk_call(lambda *a: fn(self,*a), (extend,), ())
            except Exception: pass
    def _yk_home_video(self):
        fn=_YK_ORIG.get('homeVideoContent')
        if fn:
            try:
                r=_yk_call(lambda *a: fn(self,*a), (), (False,))
                if isinstance(r, dict) and r.get('list'): return {'list':_yk_items(r['list'])}
            except Exception: pass
        # 兜底：首分类
        try:
            h=_yk_home(self, False); cls=h.get('class') or []
            if h.get('list'): return {'list':h['list']}
            if cls:
                c=_yk_category(self, cls[0]['type_id'], 1, False, {})
                return {'list':c.get('list') or []}
        except Exception: pass
        return {'list': []}
    def _yk_home(self, filter=False):
        fn=_YK_ORIG.get('homeContent'); r=None
        if fn:
            try: r=_yk_call(lambda *a: fn(self,*a), (filter,), (False,), ())
            except Exception: r=None
        if not isinstance(r, dict): r={}
        cls=[]
        for c in (r.get('class') or []):
            if isinstance(c, dict) and c.get('type_name') is not None:
                cls.append({'type_id':str(c.get('type_id', c.get('type_name'))), 'type_name':str(c['type_name'])})
            elif isinstance(c, (str,int)):
                cls.append({'type_id':str(c), 'type_name':str(c)})
        filters=r.get('filters') if isinstance(r.get('filters'), dict) else {}
        items=_yk_items(r.get('list'))
        if not items:
            fn2=_YK_ORIG.get('homeVideoContent')
            if fn2:
                try:
                    r2=_yk_call(lambda *a: fn2(self,*a), (), (False,))
                    if isinstance(r2, dict): items=_yk_items(r2.get('list'))
                except Exception: pass
        return {'class':cls, 'filters':filters, 'list':items}
    def _yk_category(self, tid, pg=1, filter=False, extend=None):
        pg=_yk_pg(pg); tid=str(tid)
        if extend is None: extend={}
        fn=_YK_ORIG.get('categoryContent'); r=None
        if fn:
            r=_yk_call(lambda *a: fn(self,*a), (tid,pg,filter,extend),(tid,str(pg),filter,extend),(tid,pg,False,{}),(tid,pg))
        if not isinstance(r, dict): r={}
        items=_yk_items(r.get('list'))
        return {'page':pg,'pagecount':int(r.get('pagecount') or pg),'limit':int(r.get('limit') or len(items) or 20),'total':int(r.get('total') or len(items)),'list':items}
    def _yk_search(self, key, quick=False, pg=1):
        pg=_yk_pg(pg); fn=_YK_ORIG.get('searchContent'); r=None
        if fn:
            try: r=_yk_call(lambda *a: fn(self,*a),(key,quick,pg),(key,quick,str(pg)),(key,quick))
            except Exception: r=None
        if not isinstance(r, dict): r={}
        items=_yk_items(r.get('list'))
        return {'page':pg,'pagecount':int(r.get('pagecount') or pg),'limit':int(r.get('limit') or len(items) or 20),'total':int(r.get('total') or len(items)),'list':items}
    def _yk_detail(self, ids):
        if not isinstance(ids, (list,tuple)): ids=[ids]
        ids=[str(i) for i in ids]
        fn=_YK_ORIG.get('detailContent'); r=None
        if fn:
            try: r=_yk_call(lambda *a: fn(self,*a),(ids,),(ids[0] if ids else '',))
            except Exception: r=None
        if not isinstance(r, dict): r={}
        items=[]
        for it in (r.get('list') or []):
            if isinstance(it, dict):
                it=dict(it)
                it.setdefault('vod_play_from','播放'); it.setdefault('vod_play_url','')
                items.append(it)
        return {'list':items}
    def _yk_player(self, flag, id, vipFlags=None):
        fn=_YK_ORIG.get('playerContent'); r=None
        if fn:
            try: r=_yk_call(lambda *a: fn(self,*a),(flag,id,vipFlags or []),(flag,id))
            except Exception: r=None
        if not isinstance(r, dict): r={'parse':1,'playUrl':'','url':str(id)}
        r.setdefault('parse',1); r.setdefault('playUrl',''); r.setdefault('url',str(id))
        return r
    Spider.init=_yk_init; Spider.homeContent=_yk_home; Spider.homeVideoContent=_yk_home_video
    Spider.categoryContent=_yk_category; Spider.searchContent=_yk_search
    Spider.detailContent=_yk_detail; Spider.playerContent=_yk_player
except Exception:
    pass
