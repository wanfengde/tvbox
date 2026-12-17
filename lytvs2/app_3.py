# 橘汁APP FongMi 爬虫 v1.0.0（Pax，2026-12-06）
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
import base64
import html
import json
import random
import re
import time
import urllib.parse
import uuid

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
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
    s = [a ^ b for a, b in zip(blk, rk[0])]
    for r in range(1, nr):
        s = [_AES_SBOX[b] for b in s]
        s = _aes_shift_rows(s)
        o = [0] * 16
        for c in range(4):
            a0, a1, a2, a3 = s[c * 4], s[c * 4 + 1], s[c * 4 + 2], s[c * 4 + 3]
            o[c * 4] = _AES_M02[a0] ^ _AES_M03[a1] ^ a2 ^ a3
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


def aes_ecb_encrypt(data, key):
    rk = _aes_expand_key(key)
    data = _pkcs7_pad(data)
    out = bytearray()
    for i in range(0, len(data), 16):
        out += _aes_encrypt_block(data[i:i + 16], rk)
    return bytes(out)


def aes_ecb_decrypt(data, key):
    rk = _aes_expand_key(key)
    out = bytearray()
    for i in range(0, len(data), 16):
        out += _aes_decrypt_block(data[i:i + 16], rk)
    return _pkcs7_unpad(bytes(out))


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


def _rsa_os2ip(b):
    return int.from_bytes(b, "big")


def _rsa_i2osp(n, size):
    return n.to_bytes(size, "big")


def rsa_pkcs1_v15_encrypt(msg, n, e, klen=None):
    k = klen or (n.bit_length() + 7) // 8
    mlen = len(msg)
    if mlen > k - 11:
        raise ValueError("message too long for RSA key")
    ps = bytes(random.randrange(1, 256) for _ in range(k - mlen - 3))
    em = b"\x00\x02" + ps + b"\x00" + msg
    return _rsa_i2osp(pow(_rsa_os2ip(em), e, n), k)


def _der_read(data, pos):
    tag = data[pos]
    pos += 1
    ln = data[pos]
    pos += 1
    if ln & 0x80:
        cnt = ln & 0x7f
        ln = int.from_bytes(data[pos:pos + cnt], "big")
        pos += cnt
    return tag, ln, pos


def _spki_to_ne(der):
    tag, ln, pos = _der_read(der, 0)
    if tag != 0x30:
        raise ValueError("not a SEQUENCE")
    tag, ln, pos = _der_read(der, pos)
    if tag != 0x30:
        raise ValueError("no algorithm identifier")
    pos += ln
    tag, ln, pos = _der_read(der, pos)
    if tag != 0x03:
        raise ValueError("no bit string")
    if der[pos] != 0:
        raise ValueError("unexpected unused bits")
    pos += 1
    tag, ln, pos = _der_read(der, pos)
    if tag != 0x30:
        raise ValueError("no RSAPublicKey")
    tag, ln, pos = _der_read(der, pos)
    if tag != 0x02:
        raise ValueError("no modulus")
    n = int.from_bytes(der[pos:pos + ln], "big")
    pos += ln
    tag, ln, pos = _der_read(der, pos)
    if tag != 0x02:
        raise ValueError("no exponent")
    e = int.from_bytes(der[pos:pos + ln], "big")
    return n, e


try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        pass
CONFIG = {
    "host": "http://202.189.6.51:18004",
    "fallbackHosts": [
        "http://103.36.167.27:18004",
    ],
    "site": "https://123-1349250429.cos.ap-shanghai.myqcloud.com/app.txt",
    "version": "3.0.2.3",
    "pkg": "com.mxj.wylcjbxyx",
    "publicKey": "MIGfMA0GCSqGSIb3DQEBAQUAA4GNADCBiQKBgQCr8SzZhjYy+rsya1K09t8d2K50pWFoBkgUqMpKOiW+3IEVKd4eTdvg9RSOjQ82kypL6R9BnsmrS1V8s4PVDwjQbUtYhTPPC9Hz16qY7rpD6m0d2vr09/UpWQ5uOy9PR0QTrsioveZ+DIe9jc3C+zBCu/kZSY/R8stwJoiitki3gwIDAQAB",
    "dataKey": "OW1WBLFZCLJ0WTNJCDMYEGXWYVP3PT0=",
    "dataIv": "OC1A06E197EF10CF3F6058CA7A803B5E",
    "decrypt": "1",
    "appName": "橘汁",
}

CATEGORIES = [
    {"type_id": "20", "type_name": "电影"},
    {"type_id": "21", "type_name": "剧集"},
    {"type_id": "22", "type_name": "综艺"},
    {"type_id": "23", "type_name": "动漫"},
    {"type_id": "24", "type_name": "短剧"},
    {"type_id": "25", "type_name": "直播"},
    {"type_id": "26", "type_name": "漫剧"},
]

RECT_PORTRAIT = 0.71
RECT_LANDSCAPE = 1.78


_FILTERS_MOVIE = [
        {
            "key": "class",
            "name": "类型",
            "value": [
                {"n": "喜剧", "v": "喜剧"},
                {"n": "爱情", "v": "爱情"},
                {"n": "恐怖", "v": "恐怖"},
                {"n": "动作", "v": "动作"},
                {"n": "科幻", "v": "科幻"},
                {"n": "剧情", "v": "剧情"},
                {"n": "战争", "v": "战争"},
                {"n": "警匪", "v": "警匪"},
                {"n": "犯罪", "v": "犯罪"},
                {"n": "动画", "v": "动画"},
                {"n": "奇幻", "v": "奇幻"},
                {"n": "武侠", "v": "武侠"},
                {"n": "冒险", "v": "冒险"},
                {"n": "枪战", "v": "枪战"},
                {"n": "恐怖", "v": "恐怖"},
                {"n": "悬疑", "v": "悬疑"},
                {"n": "惊悚", "v": "惊悚"},
                {"n": "经典", "v": "经典"},
                {"n": "青春", "v": "青春"},
                {"n": "文艺", "v": "文艺"},
                {"n": "微电影", "v": "微电影"},
                {"n": "古装", "v": "古装"},
                {"n": "历史", "v": "历史"},
                {"n": "运动", "v": "运动"},
                {"n": "农村", "v": "农村"},
                {"n": "儿童", "v": "儿童"},
                {"n": "网络电影", "v": "网络电影"},
            ],
        },
        {
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            "key": "area",
            "name": "地区",
            "value": [
                {"n": "越南", "v": "越南"},
                {"n": "大陆", "v": "大陆"},
                {"n": "香港", "v": "香港"},
                {"n": "台湾", "v": "台湾"},
                {"n": "美国", "v": "美国"},
                {"n": "法国", "v": "法国"},
                {"n": "英国", "v": "英国"},
                {"n": "日本", "v": "日本"},
                {"n": "韩国", "v": "韩国"},
                {"n": "德国", "v": "德国"},
                {"n": "泰国", "v": "泰国"},
                {"n": "印度", "v": "印度"},
                {"n": "意大利", "v": "意大利"},
                {"n": "西班牙", "v": "西班牙"},
                {"n": "加拿大", "v": "加拿大"},
                {"n": "其他", "v": "其他"},
            ],
        },
        {
            "key": "lang",
            "name": "语言",
            "value": [
                {"n": "国语", "v": "国语"},
                {"n": "英语", "v": "英语"},
                {"n": "粤语", "v": "粤语"},
                {"n": "闽南语", "v": "闽南语"},
                {"n": "韩语", "v": "韩语"},
                {"n": "日语", "v": "日语"},
                {"n": "法语", "v": "法语"},
                {"n": "德语", "v": "德语"},
                {"n": "其它", "v": "其它"},
            ],
        },
        {
            "key": "year",
            "name": "年份",
            "value": [
                {"n": "2026", "v": "2026"},
                {"n": "2025", "v": "2025"},
                {"n": "2024", "v": "2024"},
                {"n": "2023", "v": "2023"},
                {"n": "2022", "v": "2022"},
                {"n": "2021", "v": "2021"},
                {"n": "2020", "v": "2020"},
                {"n": "2019", "v": "2019"},
                {"n": "2018", "v": "2018"},
                {"n": "2017", "v": "2017"},
                {"n": "2016", "v": "2016"},
                {"n": "2015", "v": "2015"},
                {"n": "2014", "v": "2014"},
                {"n": "2013", "v": "2013"},
                {"n": "2012", "v": "2012"},
                {"n": "2011", "v": "2011"},
                {"n": "2010", "v": "2010"},
            ],
        },
]

_FILTERS_SERIES = [
        {
            "key": "class",
            "name": "类型",
            "value": [
                {"n": "古装", "v": "古装"},
                {"n": "战争", "v": "战争"},
                {"n": "青春偶像", "v": "青春偶像"},
                {"n": "喜剧", "v": "喜剧"},
                {"n": "家庭", "v": "家庭"},
                {"n": "犯罪", "v": "犯罪"},
                {"n": "动作", "v": "动作"},
                {"n": "奇幻", "v": "奇幻"},
                {"n": "剧情", "v": "剧情"},
                {"n": "历史", "v": "历史"},
                {"n": "经典", "v": "经典"},
                {"n": "乡村", "v": "乡村"},
                {"n": "情景", "v": "情景"},
                {"n": "商战", "v": "商战"},
                {"n": "网剧", "v": "网剧"},
                {"n": "其他", "v": "其他"},
            ],
        },
        {
            "key": "area",
            "name": "地区",
            "value": [
                {"n": "越南", "v": "越南"},
                {"n": "内地", "v": "内地"},
                {"n": "韩国", "v": "韩国"},
                {"n": "香港", "v": "香港"},
                {"n": "台湾", "v": "台湾"},
                {"n": "日本", "v": "日本"},
                {"n": "美国", "v": "美国"},
                {"n": "泰国", "v": "泰国"},
                {"n": "英国", "v": "英国"},
                {"n": "新加坡", "v": "新加坡"},
                {"n": "其他", "v": "其他"},
            ],
        },
        {
            "key": "lang",
            "name": "语言",
            "value": [
                {"n": "国语", "v": "国语"},
                {"n": "英语", "v": "英语"},
                {"n": "粤语", "v": "粤语"},
                {"n": "闽南语", "v": "闽南语"},
                {"n": "韩语", "v": "韩语"},
                {"n": "日语", "v": "日语"},
                {"n": "其它", "v": "其它"},
            ],
        },
        {
            "key": "year",
            "name": "年份",
            "value": [
                {"n": "2026", "v": "2026"},
                {"n": "2025", "v": "2025"},
                {"n": "2024", "v": "2024"},
                {"n": "2023", "v": "2023"},
                {"n": "2022", "v": "2022"},
                {"n": "2021", "v": "2021"},
                {"n": "2020", "v": "2020"},
                {"n": "2019", "v": "2019"},
                {"n": "2018", "v": "2018"},
                {"n": "2017", "v": "2017"},
                {"n": "2016", "v": "2016"},
                {"n": "2015", "v": "2015"},
                {"n": "2014", "v": "2014"},
                {"n": "2013", "v": "2013"},
                {"n": "2012", "v": "2012"},
                {"n": "2011", "v": "2011"},
                {"n": "2010", "v": "2010"},
            ],
        },
]

FILTERS = {
    "20": _FILTERS_MOVIE,
    "21": _FILTERS_SERIES,
    "22": _FILTERS_SERIES,
    "23": _FILTERS_SERIES,
    "24": _FILTERS_SERIES,
    "25": _FILTERS_SERIES,
    "26": _FILTERS_SERIES,
}
class Spider(BaseSpider):
    def __init__(self):
        try:
            super().__init__()
        except Exception:
            pass
        self.cfg = dict(CONFIG)
        self.host = ""
        self.public_key = str(CONFIG.get("publicKey", ""))
        self.dynamic_key = ""
        self.data_key = str(CONFIG.get("dataKey", ""))
        self.data_iv = str(CONFIG.get("dataIv", ""))
        self.common_key = "ed5fdsgucxumegqa"
        self._rsa_n = 0
        self._rsa_e = 65537
        self._dyn_n = 0
        self._dyn_e = 65537
        self._search_main_dead = 0

    def init(self, extend=""):
        self.cfg = dict(CONFIG)
        if isinstance(extend, dict):
            self.cfg.update(extend)
        elif isinstance(extend, str) and extend.strip():
            try:
                self.cfg.update(json.loads(extend))
            except Exception:
                pass
        self.host = ""
        self.public_key = str(self.cfg.get("publicKey", ""))
        self.dynamic_key = ""
        self.data_key = str(self.cfg.get("dataKey", ""))
        self.data_iv = str(self.cfg.get("dataIv", ""))
        self.common_key = "ed5fdsgucxumegqa"
        self._rsa_n = 0
        self._rsa_e = 65537
        self._dyn_n = 0
        self._dyn_e = 65537
        self._search_main_dead = 0
        try:
            n, e = _spki_to_ne(base64.b64decode(self.public_key))
            self._rsa_n = n
            self._rsa_e = e
        except Exception:
            pass
        net = getattr(self, "net", None)
        if net is None:
            self.host = str(self.cfg.get("host", "")).strip().rstrip("/")
            return
        candidates = []
        h = str(self.cfg.get("host", "")).strip().rstrip("/")
        if h:
            candidates.append(h)
        for x in self.cfg.get("fallbackHosts", []) or []:
            x = str(x).strip().rstrip("/")
            if x and x not in candidates:
                candidates.append(x)
        site = str(self.cfg.get("site", ""))
        if site:
            try:
                obj = self.net.json(site, {"timeout": 8000})
                domain = str(obj.get("domain", "")).strip().rstrip("/")
                if domain and domain not in candidates:
                    candidates.append(domain)
            except Exception:
                pass
        for cand in candidates:
            self.host = cand
            try:
                self._load_dynamic_key()
            except Exception:
                self.dynamic_key = ""
                self._dyn_n = 0
                self._dyn_e = 65537
            if self.dynamic_key:
                return
        for cand in candidates:
            try:
                resp = self.net.req(cand + "/api/v3/drama/getCategory?orderBy=type_id", {"timeout": 8000})
                if resp.get("error"):
                    continue
                code = resp.get("code", 0)
                text = resp.get("content", "")
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                if isinstance(text, bytes):
                    text = text.decode("utf-8", "ignore")
                if 200 <= code < 300 and text.replace(" ", "").startswith('{"code":200'):
                    self.host = cand
                    return
            except Exception:
                continue
        if candidates:
            self.host = candidates[0]

    def isVideoFormat(self, url):
        return bool(re.search(r"(?i)\.(?:mp4|m3u8|flv|mkv|avi|ts|mov|mpd|m4a|wmv)(?:\?.*)?$", str(url)))

    def manualVideoCheck(self):
        return False

    @staticmethod
    def _varint(value):
        value = int(value)
        out = bytearray()
        while value > 0x7f:
            out.append((value & 0x7f) | 0x80)
            value >>= 7
        out.append(value)
        return bytes(out)

    @classmethod
    def _pb_int(cls, field, value):
        return cls._varint(field << 3) + cls._varint(value)

    @classmethod
    def _pb_bytes(cls, field, value):
        if isinstance(value, str):
            value = value.encode("utf-8")
        return cls._varint((field << 3) | 2) + cls._varint(len(value)) + value

    @staticmethod
    def _read_varint(data, pos):
        value = 0
        shift = 0
        while pos < len(data):
            b = data[pos]
            pos += 1
            value |= (b & 0x7f) << shift
            if not b & 0x80:
                return value, pos
            shift += 7
            if shift > 70:
                raise ValueError("bad protobuf varint")
        raise ValueError("truncated protobuf varint")

    @classmethod
    def _pb_parse(cls, data):
        fields = {}
        pos = 0
        while pos < len(data):
            key, pos = cls._read_varint(data, pos)
            field, wire = key >> 3, key & 7
            if wire == 0:
                value, pos = cls._read_varint(data, pos)
            elif wire == 1:
                value = data[pos:pos + 8]
                pos += 8
            elif wire == 2:
                size, pos = cls._read_varint(data, pos)
                value = data[pos:pos + size]
                pos += size
            elif wire == 5:
                value = data[pos:pos + 4]
                pos += 4
            else:
                raise ValueError("unsupported protobuf wire type: %s" % wire)
            fields.setdefault(field, []).append(value)
        return fields

    @staticmethod
    def _first(fields, number, default=b""):
        values = fields.get(number)
        return values[0] if values else default

    @staticmethod
    def _text(value):
        if isinstance(value, bytes):
            return value.decode("utf-8", "ignore")
        return str(value or "")

    @staticmethod
    def _random(length):
        chars = "1234567890ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
        return "".join(random.choice(chars) for _ in range(max(0, length - 1))) + "="

    @staticmethod
    def _aes_encrypt_ecb(text, key):
        raw = aes_ecb_encrypt(text.encode("utf-8"), key.encode("utf-8"))
        return base64.b64encode(raw).decode("utf-8")

    @staticmethod
    def _aes_decrypt_ecb(text, key):
        raw = base64.b64decode(text)
        return aes_ecb_decrypt(raw, key.encode("utf-8")).decode("utf-8", "ignore")

    @staticmethod
    def _aes_encrypt_cbc_hex(text, key):
        key_b = key.encode("utf-8")
        return aes_cbc_encrypt(text.encode("utf-8"), key_b, key_b).hex()

    @staticmethod
    def _rsa_encrypt(text, n, e):
        raw = rsa_pkcs1_v15_encrypt(text.encode("utf-8"), n, e)
        return base64.b64encode(raw).decode("utf-8")

    def _rsa_key(self):
        if self.dynamic_key and self._dyn_n:
            return self._dyn_n, self._dyn_e
        return self._rsa_n, self._rsa_e

    def _device(self):
        uid = uuid.uuid4().hex.upper()
        version = str(self.cfg.get("version", ""))
        return {
            "country": "CN", "vName": version, "cpuId": "MT6893Z%2FCZA", "young": 0,
            "facturer": "Xiaomi", "pkg": self.cfg.get("pkg", ""), "uuid": uid,
            "resolution": "1080x2272", "mac": "02%3A00%3A00%3A00%3A00%3A00", "abid": "397",
            "model": "M2012K11AC", "plat": "android", "udid": uid, "dpi": "440", "net": "1",
            "lang": "zh", "brand": "Xiaomi", "density": "2.75", "appName": self.cfg.get("appName", "橘汁"),
            "cpu": "arm64-v8a", "chid": "10000", "carrier": "%E8%81%94%E9%80%9A",
            "_vOsCode": 30, "vOs": "11", "v": 1, "tenantId": "",
            "vApp": version.replace(".", ""), "device": 0, "androidID": uid.lower()[:16]
        }

    def _public_headers(self, protobuf=True):
        n, e = self._rsa_key()
        device = self._device()
        timestamp = int(time.time() * 1000)
        random_str = self._random(16)
        vapp = device.get("vApp") or "3019"
        device["sig"] = self._rsa_encrypt(str(timestamp) + random_str + vapp, n, e)
        device["random_str"] = random_str
        device["timestamp"] = timestamp
        sig23 = self._aes_encrypt_ecb(str(timestamp) + random_str, self.data_iv)
        device["sig2"] = sig23[:8]
        device["sig3"] = sig23[8:]
        params = self._aes_encrypt_cbc_hex(json.dumps(device, ensure_ascii=False, separators=(",", ":")), self.common_key)
        ctype = "application/x-protobuf" if protobuf else "application/json; charset=utf-8"
        accept = "application/x-protobuf" if protobuf else "application/json"
        return {
            "User-Agent": "okhttp/3.12.1", "Accept": accept, "Content-Type": ctype,
            "publicParams": json.dumps({"paramsData": params}, ensure_ascii=False, separators=(",", ":"))
        }

    def _secure_body(self, params):
        timestamp = int(time.time() * 1000)
        random8 = self._random(8)
        fake20 = self._random(20)
        query = "&".join("%s=%s" % (k, v) for k, v in params.items() if v is not None and str(v) != "")
        encrypted = random8 + self._aes_encrypt_ecb(query + str(timestamp), self.data_key)
        return b"".join([
            self._pb_bytes(1, encrypted[:20]), self._pb_bytes(2, encrypted[20:]),
            self._pb_bytes(3, fake20), self._pb_int(4, timestamp), self._pb_bytes(5, random8)
        ])

    def _post(self, path, body):
        if not self.host:
            raise RuntimeError("no host")
        url = self.host + path
        headers = self._public_headers(True)
        options = {
            "method": "POST",
            "headers": headers,
            "body": list(body),
            "buffer": 3,
            "timeout": 8000,
        }
        last_err = ""
        for attempt in range(2):
            try:
                resp = self.net.req(url, options)
            except Exception as ex:
                last_err = str(ex)
                if attempt == 0:
                    continue
                raise RuntimeError(last_err)
            if resp.get("error"):
                last_err = str(resp.get("error"))
                if attempt == 0:
                    continue
                raise RuntimeError(last_err)
            code = resp.get("code", 0)
            if not 200 <= code < 300:
                raise RuntimeError("HTTP %s" % code)
            content = resp.get("content", b"")
            if isinstance(content, str):
                content = content.encode("utf-8")
            return bytes(content)
        raise RuntimeError(last_err or "post failed")

    def _get_json(self, path):
        if not self.host:
            raise RuntimeError("no host")
        url = self.host + path
        headers = self._public_headers(False)
        last_err = ""
        for attempt in range(2):
            try:
                return self.net.json(url, {"headers": headers, "timeout": 8000})
            except Exception as ex:
                last_err = str(ex)
                if attempt == 0:
                    continue
                raise RuntimeError(last_err)
        raise RuntimeError(last_err or "get json failed")

    def _api_data(self, raw):
        return self._first(self._pb_parse(raw), 3, b"")

    def _load_dynamic_key(self):
        timestamp = int(time.time() * 1000)
        random_str = self._random(16)
        sign = self._rsa_encrypt(str(timestamp) + random_str, self._rsa_n, self._rsa_e)
        body = b"".join([
            self._pb_int(1, timestamp), self._pb_bytes(2, sign), self._pb_bytes(3, self._random(16)),
            self._pb_bytes(4, random_str), self._pb_bytes(5, self._random(16))
        ])
        data = self._api_data(self._post("/api/v5/find/app/zone", body))
        f = self._pb_parse(data)
        key = "".join(self._text(self._first(f, n)) for n in (2, 3, 4, 5))
        self.dynamic_key = key
        self._dyn_n = 0
        self._dyn_e = 65537
        if key:
            n, e = _spki_to_ne(base64.b64decode(key))
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            self._dyn_n = n
            self._dyn_e = e

    def _parse_cover(self, raw):
        f = self._pb_parse(raw)
        return {"path": self._text(self._first(f, 1)), "thumb": self._text(self._first(f, 2))}

    def _parse_drama(self, raw):
        f = self._pb_parse(raw)
        vid = str(self._first(f, 3, 0))
        name = self._text(self._first(f, 5))
        if not vid and not name:
            return None
        cover_raw = self._first(f, 2, b"")
        cover = self._parse_cover(cover_raw) if cover_raw else {}
        thumb = html.unescape(cover.get("thumb") or "")
        path = html.unescape(cover.get("path") or "")
        pic = thumb or path
        ratio = RECT_PORTRAIT
        if thumb and path and thumb != path:
            ratio = RECT_LANDSCAPE
        return {
            "vod_id": vid, "vod_name": name,
            "vod_pic": pic, "vod_remarks": self._text(self._first(f, 13)),
            "vod_year": str(self._first(f, 14, "")), "vod_area": self._text(self._first(f, 1)),
            "style": {"type": "rect", "ratio": ratio},
        }

    def _parse_drama_page(self, raw):
        page = self._pb_parse(self._api_data(raw))
        out = []
        for m in page.get(1, []):
            vod = self._parse_drama(m)
            if vod:
                out.append(vod)
        return out

    def _parse_video(self, raw):
        f = self._pb_parse(raw)
        return {
            "title": self._text(self._first(f, 2)), "path": self._text(self._first(f, 4)),
            "source": self._text(self._first(f, 9)), "source_cn": self._text(self._first(f, 10))
        }

    def homeContent(self, filter):
        classes = [{"type_id": c["type_id"], "type_name": c["type_name"]} for c in CATEGORIES]
        if filter:
            return {"class": classes, "filters": FILTERS}
        return {"class": classes}

    def homeVideoContent(self):
        videos = []
        err_msg = ""
        try:
            obj = self._get_json("/api/ex/v3/security/tag/list")
            raw_data = obj.get("data", "")
            if isinstance(raw_data, (list, dict)):
                arr = [raw_data] if isinstance(raw_data, dict) else raw_data
            else:
                data_str = str(raw_data) if raw_data else ""
                arr = None
                if data_str:
                    try:
                        arr = json.loads(data_str)
                    except Exception:
                        pass
                if arr is None and str(self.cfg.get("decrypt", "1")) != "0" and data_str:
                    try:
                        decrypted = self._aes_decrypt_ecb(data_str, self.data_key)
                        arr = json.loads(decrypted)
                    except Exception:
                        pass
                if arr is None and str(self.cfg.get("decrypt", "1")) != "0" and data_str:
                    try:
                        decrypted1 = self._aes_decrypt_ecb(data_str, self.data_key)
                        decrypted2 = self._aes_decrypt_ecb(decrypted1, self.data_iv)
                        arr = json.loads(decrypted2)
                    except Exception as e2:
                        err_msg = "双层解密失败: " + str(e2)
            if arr is None:
                arr = []
            for block in arr or []:
                if not isinstance(block, dict):
                    continue
                if "vodList" in block:
                    for vod in block.get("vodList") or []:
                        self._append_vod(videos, vod)
                    continue
                for section in block.get("sections") or []:
                    if not isinstance(section, dict):
                        continue
                    for vod in section.get("vodList") or []:
                        self._append_vod(videos, vod)
            if videos:
                return {"list": videos}
        except Exception as e:
            err_msg = "推荐接口异常: " + str(e)
        try:
            home = self.homeContent(False)
            classes = home.get("class", [])
            if classes:
                first_tid = classes[0].get("type_id", "")
                if first_tid:
                    cat = self.categoryContent(first_tid, "1", False, {})
                    fallback = cat.get("list", [])
                    if fallback:
                        return {"list": fallback, "note": "首页推荐降级至分类内容"}
        except Exception as e2:
            err_msg += " | 降级也失败: " + str(e2)
        return {"list": videos, "error": err_msg}

    def _append_vod(self, videos, vod):
        if not isinstance(vod, dict):
            return
        pic = ""
        cover = vod.get("coverImage") or vod.get("cover") or {}
        if isinstance(cover, dict):
            pic = html.unescape(cover.get("path") or cover.get("thumb") or cover.get("url") or "")
        videos.append({
            "vod_id": str(vod.get("id") or vod.get("vod_id") or ""),
            "vod_name": str(vod.get("name") or vod.get("vod_name") or ""),
            "vod_pic": pic,
            "vod_remarks": str(vod.get("remark") or vod.get("vod_remarks") or ""),
            "style": {"type": "rect", "ratio": RECT_PORTRAIT},
        })

    def categoryContent(self, tid, pg, filter, extend):
        params = {
            "pagesize": "21", "typeId1": str(tid), "page": str(pg),
            "vodOrderBy": (extend or {}).get("extend_sort", "最新"),
            "vodArea": (extend or {}).get("area", ""), "vodLang": (extend or {}).get("lang", ""),
            "vodClass": (extend or {}).get("class", ""), "vodYear": (extend or {}).get("year", "")
        }
        try:
            raw = self._post("/api/proto/v5/drama/list", self._secure_body(params))
            videos = self._parse_drama_page(raw)
            page = int(pg)
            return {"list": videos, "page": page, "pagecount": page + (1 if len(videos) >= 21 else 0), "limit": 21, "total": 0}
        except Exception as e:
            return {"list": [], "page": int(pg or 1), "pagecount": 1, "limit": 21, "total": 0, "error": str(e)}

    def _clean_synopsis(self, text):
        if not text:
            return ""
        s = re.sub(r"<[^>]*>", "", text)
        s = html.unescape(s)
        lines = [ln.strip() for ln in s.splitlines() if ln.strip()]
        kept = [ln for ln in lines if "导演" not in ln]
        s = "\n".join(kept).strip()
        if "导演" in s:
            s = "\n".join(ln for ln in s.splitlines() if "导演" not in ln).strip()
        return s

    def _brand_block(self):
        return "🦋 蝴蝶影视交流群: @tvshare23\n当前主站: " + self.host + "\n" + "━" * 28

    def _detail(self, vid):
        raw = self._post("/api/proto/v5/drama/getDetail", self._secure_body({"id": vid}))
        f = self._pb_parse(self._api_data(raw))
        name = self._text(self._first(f, 9))
        cover_raw = self._first(f, 2, b"")
        cover = self._parse_cover(cover_raw) if cover_raw else {}
        pic = html.unescape(cover.get("path") or cover.get("thumb") or "")
        sources = {}
        for item in f.get(29, []):
            video = self._parse_video(item)
            source = video["source_cn"] or "橘汁"
            path = video["path"]
            if not self.isVideoFormat(path):
                payload = json.dumps(
                    {"vodPlayFrom": video["source"], "playUrl": path},
                    ensure_ascii=False, separators=(",", ":"))
                token = base64.b64encode(payload.encode()).decode()
            else:
                token = path
            sources.setdefault(source, []).append((video["title"] or "播放") + "$" + token)
        if not name and not sources:
            raise RuntimeError("详情为空")
        synopsis = self._clean_synopsis(self._text(self._first(f, 6)))
        actors = self._text(self._first(f, 25))
        remarks = self._text(self._first(f, 26))
        type_id = str(self._first(f, 15, ""))
        type_name = ""
        for c in CATEGORIES:
            if c["type_id"] == type_id:
                type_name = c["type_name"]
                break
        if synopsis:
            content = self._brand_block() + "\n" + synopsis
        else:
            lines = "、".join(sources.keys())
            content = self._brand_block() + "\n标题：" + name + "\n分类：" + type_name + "\n片源：" + lines + "\n编号：" + vid
        vod = {
            "vod_id": vid, "vod_name": name,
            "vod_pic": pic, "vod_bg": pic, "vod_background": pic, "vod_banner": pic,
            "vod_actor": actors + "，🦋 TG群: @tvshare23" if actors else "🦋 TG群: @tvshare23",
            "vod_director": "🦋 蝴蝶影视",
            "vod_area": self._text(self._first(f, 1)), "vod_year": str(self._first(f, 18, "")),
            "vod_remarks": "蝴蝶影视 | " + remarks if remarks else "蝴蝶影视",
            "vod_content": content,
            "vod_play_from": "$$$".join(sources.keys()),
            "vod_play_url": "$$$".join("#".join(v) for v in sources.values()),
            "style": {"type": "rect", "ratio": RECT_PORTRAIT},
        }
        return vod

    def detailContent(self, ids):
        vods = []
        for vid in (ids or []):
            try:
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                vod = self._detail(str(vid))
            except Exception as ex:
                return {"list": [], "msg": str(ex)}
            vods.append(vod)
        return {"list": vods}

    def _search_via_debug(self, key, pg="1"):
        url = self.host + "/api/v3/debug/drama/search?searchKeys=%s&page=%s&pagesize=21" % (
            urllib.parse.quote(str(key)), str(pg or "1"))
        resp = self.net.req(url, {"headers": self._public_headers(False), "timeout": 8000})
        if resp.get("error"):
            raise RuntimeError(str(resp.get("error")))
        code = resp.get("code", 0)
        if not 200 <= code < 300:
            raise RuntimeError("HTTP %s" % code)
        content = resp.get("content", "")
        if isinstance(content, bytes):
            content = content.decode("utf-8", "ignore")
        data = (json.loads(content) or {}).get("data") or {}
        items = data.get("list") or []
        out = []
        for it in items:
            if not isinstance(it, dict):
                continue
            vid, name = it.get("id"), it.get("name")
            if vid is None or not name:
                continue
            cover = it.get("coverImage") or {}
            thumb = html.unescape(cover.get("thumbnailPath") or "")
            path = html.unescape(cover.get("path") or "")
            pic = thumb or path
            ratio = RECT_PORTRAIT
            if thumb and path and thumb != path:
                ratio = RECT_LANDSCAPE
            out.append({
                "vod_id": str(vid),
                "vod_name": str(name),
                "vod_pic": pic,
                "vod_remarks": str(it.get("remark") or ""),
                "vod_area": str(it.get("area") or ""),
                "vod_year": str(it.get("year") or ""),
                "style": {"type": "rect", "ratio": ratio},
            })
        return out

    def searchContent(self, key, quick, pg="1"):
        page = int(pg or 1)
        dead = getattr(self, "_search_main_dead", 0)
        if time.time() - dead > 600:
            try:
                raw = self._post("/api/proto/v5/drama/search", self._secure_body(
                    {"searchKeys": key, "page": str(pg), "pagesize": "21"}))
                lst = self._parse_drama_page(raw)
                if lst:
                    return {"list": lst, "page": page, "pagecount": page + (1 if len(lst) >= 21 else 0), "limit": 21, "total": 0}
                self._search_main_dead = time.time()
            except Exception:
                self._search_main_dead = time.time()
        try:
            lst = self._search_via_debug(key, pg)
            return {"list": lst, "page": page, "pagecount": page + (1 if len(lst) >= 21 else 0), "limit": 21, "total": 0}
        except Exception as e:
            return {"list": [], "page": page, "pagecount": 1, "limit": 21, "total": 0, "error": str(e)}

    def playerContent(self, flag, id, vipFlags):
        try:
            if self.isVideoFormat(id):
                return {"parse": 0, "url": id, "header": {}}
            params = json.loads(base64.b64decode(id).decode("utf-8"))
            raw = self._post("/api/proto/v5/videoUsableUrl", self._secure_body(params))
            f = self._pb_parse(self._api_data(raw))
            headers = {}
            for entry in f.get(6, []):
                ef = self._pb_parse(entry)
                k, v = self._text(self._first(ef, 1)), self._text(self._first(ef, 2))
                if k:
                    headers[k] = v
            url = self._text(self._first(f, 1))
            if not url.startswith("http"):
                return {"parse": 0, "url": "", "header": {}, "msg": "该线路为源站内部 ID，无法直接播放，请切换其他线路"}
            return {"parse": 0, "url": url, "header": headers}
        except Exception as e:
            return {"parse": 1, "url": id, "header": {}, "error": str(e)}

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
