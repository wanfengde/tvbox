# 牛牛短剧 FongMi 爬虫 v1.1.0（Rocky，2026-12-02）
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
import base64
import gzip
import hashlib
import hmac
import json
import re
import time
import uuid
import zlib
from urllib.parse import urlsplit

try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        pass

TIMEOUT_MS = 8000
PAGE_SIZE = 24
COUNT_COPY_RE = re.compile(r"共\s*\d+\s*(?:集|首|部|个|条|话|片段)")

_AES_SBOX = (
    0x63,0x7c,0x77,0x7b,0xf2,0x6b,0x6f,0xc5,0x30,0x01,0x67,0x2b,0xfe,0xd7,0xab,0x76,
    0xca,0x82,0xc9,0x7d,0xfa,0x59,0x47,0xf0,0xad,0xd4,0xa2,0xaf,0x9c,0xa4,0x72,0xc0,
    0xb7,0xfd,0x93,0x26,0x36,0x3f,0xf7,0xcc,0x34,0xa5,0xe5,0xf1,0x71,0xd8,0x31,0x15,
    0x04,0xc7,0x23,0xc3,0x18,0x96,0x05,0x9a,0x07,0x12,0x80,0xe2,0xeb,0x27,0xb2,0x75,
    0x09,0x83,0x2c,0x1a,0x1b,0x6e,0x5a,0xa0,0x52,0x3b,0xd6,0xb3,0x29,0xe3,0x2f,0x84,
    0x53,0xd1,0x00,0xed,0x20,0xfc,0xb1,0x5b,0x6a,0xcb,0xbe,0x39,0x4a,0x4c,0x58,0xcf,
    0xd0,0xef,0xaa,0xfb,0x43,0x4d,0x33,0x85,0x45,0xf9,0x02,0x7f,0x50,0x3c,0x9f,0xa8,
    0x51,0xa3,0x40,0x8f,0x92,0x9d,0x38,0xf5,0xbc,0xb6,0xda,0x21,0x10,0xff,0xf3,0xd2,
    0xcd,0x0c,0x13,0xec,0x5f,0x97,0x44,0x17,0xc4,0xa7,0x7e,0x3d,0x64,0x5d,0x19,0x73,
    0x60,0x81,0x4f,0xdc,0x22,0x2a,0x90,0x88,0x46,0xee,0xb8,0x14,0xde,0x5e,0x0b,0xdb,
    0xe0,0x32,0x3a,0x0a,0x49,0x06,0x24,0x5c,0xc2,0xd3,0xac,0x62,0x91,0x95,0xe4,0x79,
    0xe7,0xc8,0x37,0x6d,0x8d,0xd5,0x4e,0xa9,0x6c,0x56,0xf4,0xea,0x65,0x7a,0xae,0x08,
    0xba,0x78,0x25,0x2e,0x1c,0xa6,0xb4,0xc6,0xe8,0xdd,0x74,0x1f,0x4b,0xbd,0x8b,0x8a,
    0x70,0x3e,0xb5,0x66,0x48,0x03,0xf6,0x0e,0x61,0x35,0x57,0xb9,0x86,0xc1,0x1d,0x9e,
    0xe1,0xf8,0x98,0x11,0x69,0xd9,0x8e,0x94,0x9b,0x1e,0x87,0xe9,0xce,0x55,0x28,0xdf,
    0x8c,0xa1,0x89,0x0d,0xbf,0xe6,0x42,0x68,0x41,0x99,0x2d,0x0f,0xb0,0x54,0xbb,0x16
)
_AES_INV = [0] * 256
for _i, _v in enumerate(_AES_SBOX):
    _AES_INV[_v] = _i
_AES_INV = tuple(_AES_INV)
_AES_RCON = (0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x40, 0x80, 0x1b, 0x36)


def _aes_xtime(x):
    return ((x << 1) ^ (0x1b if x & 0x80 else 0)) & 0xff


def _aes_gmul(a, b):
    p = 0
    while b:
        if b & 1:
            p ^= a
        a = _aes_xtime(a)
        b >>= 1
    return p


_AES_M09 = tuple(_aes_gmul(i, 0x09) for i in range(256))
_AES_M0B = tuple(_aes_gmul(i, 0x0b) for i in range(256))
_AES_M0D = tuple(_aes_gmul(i, 0x0d) for i in range(256))
_AES_M0E = tuple(_aes_gmul(i, 0x0e) for i in range(256))


def _aes_expand_key(key):
    w = list(key)
    r = 0
    while len(w) < 176:
        t = w[-4:]
        if len(w) % 16 == 0:
            t = [
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                _AES_SBOX[t[1]] ^ _AES_RCON[r],
                _AES_SBOX[t[2]],
                _AES_SBOX[t[3]],
                _AES_SBOX[t[0]]
            ]
            r += 1
        for i in range(4):
            w.append(w[-16] ^ t[i])
    return [w[i:i + 16] for i in range(0, 176, 16)]


def _aes_encrypt_block(rk, block):
    s = [block[i] ^ rk[0][i] for i in range(16)]
    for rnd in range(1, 11):
        s = [_AES_SBOX[b] for b in s]
        t = [0] * 16
        for row in range(4):
            for col in range(4):
                t[col * 4 + row] = s[((col + row) % 4) * 4 + row]
        if rnd < 10:
            o = [0] * 16
            for col in range(4):
                a0 = t[col * 4]
                a1 = t[col * 4 + 1]
                a2 = t[col * 4 + 2]
                a3 = t[col * 4 + 3]
                o[col * 4] = _aes_xtime(a0) ^ (_aes_xtime(a1) ^ a1) ^ a2 ^ a3
                o[col * 4 + 1] = a0 ^ _aes_xtime(a1) ^ (_aes_xtime(a2) ^ a2) ^ a3
                o[col * 4 + 2] = a0 ^ a1 ^ _aes_xtime(a2) ^ (_aes_xtime(a3) ^ a3)
                o[col * 4 + 3] = (_aes_xtime(a0) ^ a0) ^ a1 ^ a2 ^ _aes_xtime(a3)
            s = o
        else:
            s = t
        s = [s[i] ^ rk[rnd][i] for i in range(16)]
    return bytes(s)


def _aes_decrypt_block(rk, block):
    s = [block[i] ^ rk[10][i] for i in range(16)]
    for rnd in range(9, 0, -1):
        s = [
            s[0], s[13], s[10], s[7],
            s[4], s[1], s[14], s[11],
            s[8], s[5], s[2], s[15],
            s[12], s[9], s[6], s[3]
        ]
        s = [_AES_INV[b] for b in s]
        s = [a ^ b for a, b in zip(s, rk[rnd])]
        o = [0] * 16
        for c in range(4):
            a0 = s[c * 4]
            a1 = s[c * 4 + 1]
            a2 = s[c * 4 + 2]
            a3 = s[c * 4 + 3]
            o[c * 4] = _AES_M0E[a0] ^ _AES_M0B[a1] ^ _AES_M0D[a2] ^ _AES_M09[a3]
            o[c * 4 + 1] = _AES_M09[a0] ^ _AES_M0E[a1] ^ _AES_M0B[a2] ^ _AES_M0D[a3]
            o[c * 4 + 2] = _AES_M0D[a0] ^ _AES_M09[a1] ^ _AES_M0E[a2] ^ _AES_M0B[a3]
            o[c * 4 + 3] = _AES_M0B[a0] ^ _AES_M0D[a1] ^ _AES_M09[a2] ^ _AES_M0E[a3]
        s = o
    s = [
        s[0], s[13], s[10], s[7],
        s[4], s[1], s[14], s[11],
        s[8], s[5], s[2], s[15],
        s[12], s[9], s[6], s[3]
    ]
    s = [_AES_INV[b] for b in s]
    return bytes(a ^ b for a, b in zip(s, rk[0]))


def _aes_ecb_encrypt_b64(key_str, plain):
    rk = _aes_expand_key(key_str.encode("utf-8"))
    data = plain.encode("utf-8") if isinstance(plain, str) else bytes(plain)
    pad = 16 - (len(data) % 16)
    data = data + bytes([pad]) * pad
    out = bytearray()
    for i in range(0, len(data), 16):
        out += _aes_encrypt_block(rk, data[i:i + 16])
    return base64.b64encode(bytes(out)).decode("utf-8")


def _aes_ecb_decrypt_text(b64_text, key_str):
    try:
        rk = _aes_expand_key(key_str.encode("utf-8"))
        clean = "".join(ch for ch in str(b64_text) if ch.isalnum() or ch in "+/=")
        data = base64.b64decode(clean)
        if not data or len(data) % 16:
            return ""
        out = bytearray()
        for i in range(0, len(data), 16):
            out += _aes_decrypt_block(rk, data[i:i + 16])
        pad = out[-1]
        if 1 <= pad <= 16:
            del out[-pad:]
        return bytes(out).decode("utf-8", errors="ignore")
    except Exception:
        return ""


def format_remarks(brand, meta):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    if clean_meta:
        return "%s | %s" % (brand, clean_meta)
    return brand


class Spider(BaseSpider):
    def __init__(self):
        super(Spider, self).__init__()
        self.siteName = "牛牛短剧"
        self.siteUrl = "https://new.tianjinzhitongdaohe.com"
        self.brandName = "蝴蝶影视"
        self.brandActor = "🦋 TG群: @tvshare23"
        self.brandDirector = "🦋 蝴蝶影视"
        self.lineName = "🦋 蝴蝶牛牛专线"
        self.posterRatio = 0.56
        self.pageSize = PAGE_SIZE
        self.ua = "okhttp/4.12.0"
        self.userId = "546932"
        self.options = {}
        self.device_id = str(uuid.uuid4())
        self.token = ""
        self.token_exp = 0.0
        self.csj_token = ""
        self.csj_exp = 0.0
        self.cover_cache = {}
        self.csjBase = "https://csj-sp.csjdeveloper.com/csj_sp/api/v1"
        self.csjHmacKey = "aceaa47f96b4875d446b2e1d97e03bbb"
        self.csjLoginKey = "dafdb3d2a5c343d6"
        self.csjPostKey = "ce49b18dd4e0a4d8"
        self.csjLoginSalt = "786774955F"
        self.csjLoginNonce = "VX1KKGtoBDCi1fB1"
        self.csjPostSalt = "FD8188A8D5"
        self.csjPostNonce = "X9UknYKtLa3DmtjC"
        self.classify_values = [
            "", "现言", "古言", "历史", "都市", "逆袭", "豪门",
            "现代言情", "战神", "甜宠", "穿越", "古装", "虐心", "神医",
            "赘婿", "亲情", "复仇", "玄幻", "古代言情", "热血", "动作",
            "喜剧", "悬疑", "军事", "二次元", "未来", "快速穿越",
            "烧脑", "治愈", "其他剧情"
        ]
        self.classes = [
            {"type_id": "all", "type_name": "全部短剧"}
        ]

    def init(self, extend=""):
        options = {}
        if isinstance(extend, dict):
            options = extend
        elif isinstance(extend, str):
            text = extend.strip()
            if text.startswith("http"):
                options = {"host": text}
            elif text:
                try:
                    parsed = json.loads(text)
                except Exception:
                    parsed = {}
                options = parsed if isinstance(parsed, dict) else {}
        self.options = options
        host = str(options.get("host") or "").strip().rstrip("/")
        if host.startswith("http"):
            self.siteUrl = host
        return None

    def _decode(self, raw, headers):
        if isinstance(raw, str):
            return raw
        data = bytes(raw or b"")
        encoding = ""
        if isinstance(headers, dict):
            for key, value in headers.items():
                if str(key).lower() == "content-encoding":
                    encoding = str(value or "").lower()
                    break
        if data[:2] == b"\x1f\x8b" or "gzip" in encoding:
            try:
                data = gzip.decompress(data)
            except Exception:
                pass
        elif "deflate" in encoding:
            try:
                data = zlib.decompress(data)
            except Exception:
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                try:
                    data = zlib.decompress(data, -zlib.MAX_WBITS)
                except Exception:
                    pass
        return data.decode("utf-8", "ignore")

    def _request(self, url, headers=None, data=None):
        merged = {"Accept-Encoding": "gzip, deflate"}
        if headers:
            merged.update(headers)
        options = {
            "headers": merged,
            "timeout": TIMEOUT_MS,
            "buffer": 3
        }
        if data is not None:
            options["method"] = "POST"
            options["body"] = data
        try:
            resp = self.net.req(url, options)
        except Exception:
            return 0, ""
        if not isinstance(resp, dict) or resp.get("error"):
            return 0, ""
        code = int(resp.get("code") or 0)
        return code, self._decode(resp.get("content"), resp.get("headers"))

    def _clean(self, text):
        if not text:
            return ""
        value = str(text)
        value = re.sub(r"<[^>]+>", " ", value)
        value = value.replace("&nbsp;", " ")
        value = value.replace("&amp;", "&")
        value = value.replace("&quot;", '"')
        value = value.replace("&#39;", "'")
        value = value.replace("&lt;", "<")
        value = value.replace("&gt;", ">")
        return re.sub(r"\s+", " ", value).strip()

    def _count_copy(self, text):
        value = str(text or "")
        return "解析汇聚" in value or bool(COUNT_COPY_RE.search(value))

    def _banned(self, text):
        value = str(text or "")
        return "导演" in value or self._count_copy(value)

    def _clean_desc(self, raw):
        if not raw:
            return ""
        text = str(raw)
        text = re.sub(r"<br\s*/?>", "\n", text, flags=re.I)
        kept = []
        for line in text.splitlines():
            clean_line = self._clean(line)
            if not clean_line:
                continue
            if self._banned(clean_line):
                continue
            kept.append(clean_line)
        joined = re.sub(r"\s+", " ", " ".join(kept)).strip()
        if not joined or self._banned(joined):
            return ""
        if joined in ("暂无剧情简介", "暂无简介", "无简介", "暂无"):
            return ""
        return joined

    def _summary_field(self, value):
        field = self._clean(value)
        field = field.replace("导演", "导·演")
        return field

    def _structured_body(self, parts):
        cleaned = []
        for part in parts:
            field = self._summary_field(part)
            if not field:
                continue
            if self._count_copy(field):
                continue
            cleaned.append(field)
        while cleaned:
            line = " · ".join(cleaned)
            if not self._banned(line):
                return line
            cleaned.pop()
        return ""

    def _brand_block(self):
        rule = ""
        for _ in range(28):
            rule += "━"
        return [
            "🦋 蝴蝶影视交流群: @tvshare23",
            "当前主站: %s" % self.siteUrl,
            rule
        ]

    def _summary(self, desc, parts):
        lines = self._brand_block()
        body = self._clean_desc(desc)
        if not body:
            body = self._structured_body(parts)
        if body:
            lines.append(body)
        return "\n".join(lines)

    def _get_token(self, force=False):
        now = time.time()
        if not force and self.token and now < self.token_exp:
            return self.token
        code, text = self._request(self.siteUrl + "/api/v1/app/user/visitorInfo", {
            "deviceid": self.device_id,
            "token": "",
            "User-Agent": self.ua,
            "client": "app",
            "devicetype": "Android"
        })
        data = None
        try:
            data = json.loads(text)
        except Exception:
            data = None
        token = ""
        if isinstance(data, dict):
            token = str(((data.get("data") or {}).get("token") or ""))
        if not token:
            raise ValueError("niuniu visitor token failed")
        self.token = token
        self.token_exp = now + 50 * 60
        return token

    def _api_post(self, path, body, retry=False):
        token = self._get_token(False)
        payload = json.dumps(body, ensure_ascii=False, separators=(",", ":"))
        code, text = self._request(self.siteUrl + path, {
            "Cache-Control": "no-cache",
            "Content-Type": "application/json;charset=UTF-8",
            "User-Agent": self.ua,
            "token": token,
            "deviceid": self.device_id
        }, payload)
        data = None
        try:
            data = json.loads(text)
        except Exception:
            data = None
        if not isinstance(data, dict):
            raise ValueError("niuniu no response %s" % path)
        if data.get("code") != 200:
            if not retry and data.get("code") in (401, 403, 1011):
                self._get_token(True)
                return self._api_post(path, body, True)
            raise ValueError("niuniu api %s code %s" % (path, data.get("code")))
        out = data.get("data")
        return out if isinstance(out, dict) else {}

    def _csj_login_body(self, t):
        parts = [
            "ac=wifi&os=Android&vod_version=1.10.21.6-tob&os_version=9&type=1&clientVersion=v5.2.5",
            "&uuid=Y4WNZ3SAWK7MAJMH7CXCDHJ4VMPVFRZQTBSIA4XTYO4AWEUHIK6Q01&resolution=1280*2618&openudid=889edced38f1069b",
            "&dt=Pixel%204&sha1=46121F77CE2FCAD3DBC3B9EC8A24908C1A8AD6D9&os_api=28&install_id=1549688030634536",
            "&device_brand=google&sdk_version=1.1.3.0&package_name=com.niuniu.ztdh.app&siteid=5627189&dev_log_aid=667431&oaid=&timestamp=" + t
        ]
        return "".join(parts)

    def _csj_detail_body(self, tp, idx, t):
        parts = [
            "not_include=0&lock_free=1&type=1&clientVersion=v5.2.5&uuid=6IDYUSASPQY5BBVACWQW3LLTPV4V7DE26UOCX5TZTVUGX4VUJNXQ01",
            "&resolution=1080*2320&openudid=82f4175d577a2939&dt=22021211RC&os_api=31&install_id=1496879012031075&sdk_version=1.1.3.0",
            "&siteid=5627189&dev_log_aid=667431&oaid=abec0dfff623201b&timestamp=" + t + "&direction=0&ac=mobile&os=Android",
            "&vod_version=1.10.21.6-tob&os_version=12&count=1&index=" + idx + "&shortplay_id=" + tp,
            "&sha1=46121F77CE2FCAD3DBC3B9EC8A24908C1A8AD6D9&device_brand=Redmi&package_name=com.niuniu.ztdh.app"
        ]
        return "".join(parts)

    def _csj_unlock_body(self, tp, idx, t):
        parts = [
            "ac=mobile&os=Android&vod_version=1.10.21.6-tob&os_version=12&lock_ad=1&lock_free=1&type=1&clientVersion=v5.2.5",
            "&uuid=6IDYUSASPQY5BBVACWQW3LLTPV4V7DE26UOCX5TZTVUGX4VUJNXQ01&resolution=1080*2320&openudid=82f4175d577a2939",
            "&shortplay_id=" + tp + "&dt=22021211RC&sha1=46121F77CE2FCAD3DBC3B9EC8A24908C1A8AD6D9&lock_index=" + idx + "&os_api=31",
            "&install_id=1496879012031075&device_brand=Redmi&sdk_version=1.1.3.0&package_name=com.niuniu.ztdh.app",
            "&siteid=5627189&dev_log_aid=667431&oaid=abec0dfff623201b&timestamp=" + t
        ]
        return "".join(parts)

    def _csj_sign(self, t, nonce, body):
        return hmac.new(self.csjHmacKey.encode("utf-8"), (t + nonce + body).encode("utf-8"), hashlib.sha256).hexdigest()

    def _csj_token_get(self, force=False):
        now = time.time()
        if not force and self.csj_token and now < self.csj_exp:
            return self.csj_token
        t = str(int(now))
        body = self._csj_login_body(t)
        code, text = self._request(self.csjBase + "/user/login?siteid=5627189", {
            "X-Salt": self.csjLoginSalt,
            "X-Nonce": self.csjLoginNonce,
            "X-Timestamp": t,
            "X-Signature": self._csj_sign(t, self.csjLoginNonce, body),
            "Content-Type": "application/x-www-form-urlencoded"
        }, _aes_ecb_encrypt_b64(self.csjLoginKey, body))
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        dec = _aes_ecb_decrypt_text(str(text or "").strip(), self.csjLoginKey)
        parsed = None
        try:
            parsed = json.loads(dec)
        except Exception:
            parsed = None
        access_token = ""
        if isinstance(parsed, dict):
            access_token = str(((parsed.get("data") or {}).get("access_token") or ""))
        if not access_token:
            raise ValueError("csj login failed")
        self.csj_token = access_token
        self.csj_exp = now + 50 * 60
        return access_token

    def _csj_post(self, path, body, retry=False):
        access_token = self._csj_token_get(False)
        t = str(int(time.time()))
        code, text = self._request(self.csjBase + path + "?siteid=5627189", {
            "X-Salt": self.csjPostSalt,
            "X-Nonce": self.csjPostNonce,
            "X-Timestamp": t,
            "X-Access-Token": access_token,
            "X-Signature": self._csj_sign(t, self.csjPostNonce, body),
            "Content-Type": "application/x-www-form-urlencoded",
            "User-Agent": self.ua
        }, _aes_ecb_encrypt_b64(self.csjPostKey, body))
        dec = _aes_ecb_decrypt_text(str(text or "").strip(), self.csjPostKey)
        parsed = None
        try:
            parsed = json.loads(dec)
        except Exception:
            parsed = None
        if not isinstance(parsed, dict) or (parsed.get("ret") != 0 and parsed.get("msg") != "success"):
            if not retry:
                self._csj_token_get(True)
                return self._csj_post(path, body, True)
            raise ValueError("csj api failed %s" % path)
        out = parsed.get("data")
        return out if isinstance(out, dict) else {}

    def _csj_detail(self, tp, idx):
        t = str(int(time.time()))
        return self._csj_post("/shortplay/detail", self._csj_detail_body(tp, idx, t))

    def _csj_unlock(self, tp, idx):
        t = str(int(time.time()))
        return self._csj_post("/pay/ad_unlock", self._csj_unlock_body(tp, idx, t))

    def _csj_extract_url(self, data):
        lst = data.get("list") if isinstance(data.get("list"), list) else []
        if not lst or not isinstance(lst[0], dict):
            return ""
        video_model = lst[0].get("video_model")
        video_list = video_model.get("video_list") if isinstance(video_model, dict) else None
        if not isinstance(video_list, dict):
            return ""
        for key in sorted(video_list.keys()):
            entry = video_list[key] if isinstance(video_list[key], dict) else {}
            for field in ("main_url", "backup_url_1"):
                if entry.get(field):
                    try:
                        url = base64.b64decode(str(entry[field])).decode("utf-8", errors="ignore")
                    except Exception:
                        url = ""
                    if url.startswith("http://") or url.startswith("https://"):
                        return url
        return ""

    def _csj_fetch_url(self, tp, idx):
        url = self._csj_extract_url(self._csj_detail(tp, idx))
        if url:
            return url
        self._csj_unlock(tp, idx)
        url = self._csj_extract_url(self._csj_detail(tp, idx))
        if url:
            return url
        raise ValueError("csj fetch url failed")

    def _csj_cover_of(self, data):
        lst = data.get("list") if isinstance(data.get("list"), list) else []
        if not lst or not isinstance(lst[0], dict):
            return ""
        first = lst[0]
        if first.get("cover_image"):
            return str(first["cover_image"])
        v2 = first.get("cover_image_v2s") if isinstance(first.get("cover_image_v2s"), list) else []
        if v2 and isinstance(v2[0], dict) and v2[0].get("main_url"):
            return str(v2[0]["main_url"])
        return ""

    def _to_items(self, records):
        out = []
        seen = set()
        for item in (records if isinstance(records, list) else []):
            if not isinstance(item, dict) or item.get("id") is None or not item.get("name"):
                continue
            pid = str(item["id"])
            if pid in seen:
                continue
            seen.add(pid)
            meta = ("%s集" % item["totalEpisode"]) if item.get("totalEpisode") else ""
            out.append({
                "vod_id": pid,
                "vod_name": str(item["name"]),
                "vod_pic": str(item.get("cover") or ""),
                "vod_remarks": format_remarks(self.brandName, meta),
                "style": {"type": "rect", "ratio": self.posterRatio}
            })
        return out

    def _fill_covers(self, items):
        start = time.time()
        for idx, item in enumerate(items):
            poster = item.get("vod_pic") or ""
            if poster and "cattleduanju.oss-cn-beijing.aliyuncs.com" not in poster:
                continue
            cached = self.cover_cache.get(item["vod_id"])
            if cached:
                item["vod_pic"] = cached
                continue
            if idx > 0 and time.time() - start > 6:
                break
            try:
                det = self._api_post("/api/v1/app/play/movieDetails", {
                    "id": item["vod_id"],
                    "source": 0,
                    "typeId": "S1",
                    "userId": self.userId
                })
                tp = str(det.get("thirdPlayId") or "")
                if not tp:
                    continue
                if time.time() - start > 9:
                    continue
                url = self._csj_cover_of(self._csj_detail(tp, "1"))
                if url:
                    item["vod_pic"] = url
                    self.cover_cache[item["vod_id"]] = url
            except Exception:
                continue
        return items

    def _fetch_list(self, classify, page):
        condition = {"typeId": "S1"}
        if classify:
            condition["classify"] = classify
        data = self._api_post("/api/v1/app/screen/screenMovie", {
            "condition": condition,
            "pageNum": page,
            "pageSize": self.pageSize
        })
        items = self._fill_covers(self._to_items(data.get("records")))
        return items, data

    def _page_num(self, pg):
        try:
            page = int(pg)
        except Exception:
            page = 1
        return page if page >= 1 else 1

    def _page_result(self, items, page, data):
        if not items:
            return {
                "list": [],
                "page": page,
                "pagecount": 1,
                "limit": self.pageSize,
                "total": 0
            }
        try:
            total = int(data.get("total") or 0)
        except Exception:
            total = 0
        try:
            pages = int(data.get("pages") or 0)
        except Exception:
            pages = 0
        if pages > 0 and total > 0:
            pagecount = pages if pages >= page else page
            return {
                "list": items,
                "page": page,
                "pagecount": pagecount,
                "limit": self.pageSize,
                "total": total
            }
        pagecount = page + 1 if len(items) >= self.pageSize else page
        return {
            "list": items,
            "page": page,
            "pagecount": pagecount,
            "limit": self.pageSize,
            "total": 0
        }

    def homeContent(self, filter):
        result = {"class": [dict(item) for item in self.classes]}
        if filter:
            values = []
            for value in self.classify_values:
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                values.append({
                    "n": value if value else "全部",
                    "v": value
                })
            result["filters"] = {
                "all": [{
                    "key": "classify",
                    "name": "分类",
                    "init": "",
                    "value": values
                }]
            }
        return result

    def homeVideoContent(self):
        try:
            items, _data = self._fetch_list("", 1)
            return {"list": items}
        except Exception:
            return {"list": []}

    def categoryContent(self, tid, pg, filter, extend):
        page = self._page_num(pg)
        classify = ""
        if isinstance(extend, dict) and extend.get("classify"):
            classify = str(extend["classify"])
        try:
            items, data = self._fetch_list(classify, page)
        except Exception:
            return self._page_result([], page, {})
        return self._page_result(items, page, data)

    def searchContent(self, key, quick, pg="1"):
        page = self._page_num(pg)
        keyword = str(key or "").strip()
        if not keyword:
            return self._page_result([], page, {})
        try:
            data = self._api_post("/api/v1/app/search/searchMovie", {
                "condition": {
                    "typeId": "S1",
                    "value": keyword
                },
                "pageNum": page,
                "pageSize": self.pageSize
            })
            items = self._fill_covers(self._to_items(data.get("records")))
        except Exception:
            return self._page_result([], page, {})
        return self._page_result(items, page, data)

    def _digits_of(self, value):
        match = re.search(r"\d+", str(value if value is not None else ""))
        return match.group(0) if match else ""

    def _detail(self, video_id):
        mid = str(video_id or "")
        if not mid:
            raise ValueError("empty video id")
        desc = {}
        try:
            desc = self._api_post("/api/v1/app/play/movieDesc", {
                "id": mid,
                "typeId": "S1"
            })
        except Exception:
            desc = {}
        det = self._api_post("/api/v1/app/play/movieDetails", {
            "id": mid,
            "source": 0,
            "typeId": "S1",
            "userId": self.userId
        })
        parts = []
        ep_list = det.get("episodeList") if isinstance(det.get("episodeList"), list) else []
        for i, ep in enumerate(ep_list):
            if not isinstance(ep, dict):
                continue
            name = str(ep.get("episode") or "第%s集" % (i + 1))
            name = name.replace("$", "").replace("#", "")
            value = json.dumps({
                "m": mid,
                "eid": str(ep["id"]) if ep.get("id") is not None else "",
                "n": self._digits_of(ep.get("episode")) or str(i + 1),
                "u": str(ep.get("url") or "")
            }, separators=(",", ":"))
            parts.append("%s$%s" % (name, value))
        if not parts and det.get("url"):
            value = json.dumps({
                "m": mid,
                "eid": "",
                "n": "1",
                "u": str(det["url"])
            }, separators=(",", ":"))
            parts.append("第1集$%s" % value)
        csj_cover = ""
        if not parts and det.get("thirdPlayId"):
            tp = str(det["thirdPlayId"])
            try:
                cdata = self._csj_detail(tp, "1")
            except Exception:
                cdata = {}
            csj_cover = self._csj_cover_of(cdata)
            erl = cdata.get("episode_right_list") if isinstance(cdata.get("episode_right_list"), list) else []
            for entry in erl:
                if not isinstance(entry, dict) or entry.get("index") is None:
                    continue
                idx = str(entry["index"])
                value = json.dumps({
                    "csj": 1,
                    "tp": tp,
                    "idx": idx,
                    "lock": str(entry.get("lock_type") or "free")
                }, separators=(",", ":"))
                parts.append("第%s集$%s" % (idx, value))
        if not parts:
            raise ValueError("未找到该视频")
        name = str(desc.get("name") or det.get("name") or mid)
        total = desc.get("totalEpisode") or det.get("totalEpisode") or len(ep_list) or len(parts)
        intro = str(desc.get("introduce") or det.get("description") or "")
        classify = str(desc.get("classify") or det.get("classify") or "")
        summary_parts = ["标题：%s" % name]
        summary_parts.append("分类：%s" % (classify or "短剧"))
        summary_parts.append("片源：%s" % self.lineName)
        summary_parts.append("编号：%s" % mid)
        poster = str(desc.get("cover") or det.get("cover") or csj_cover or "")
        vod = {
            "vod_id": mid,
            "vod_name": name,
            "vod_pic": poster,
            "vod_bg": poster,
            "vod_background": poster,
            "vod_banner": poster,
            "vod_actor": self.brandActor,
            "vod_director": self.brandDirector,
            "vod_remarks": format_remarks(self.brandName, "共%s集" % total),
            "vod_content": self._summary(intro, summary_parts),
            "vod_play_from": self.lineName,
            "vod_play_url": "#".join(parts),
            "type_name": classify or "短剧",
            "style": {"type": "rect", "ratio": self.posterRatio}
        }
        return {"list": [vod]}

    def detailContent(self, ids):
        if not ids:
            return {"list": []}
        try:
            responses = [self._detail(video_id) for video_id in ids]
        except Exception as e:
            return {"list": [], "msg": str(e)}
        merged = []
        for response in responses:
            merged.extend(response.get("list", []))
        result = dict(responses[0])
        result["list"] = merged
        return result

    def _format_for(self, url):
        path = urlsplit(str(url or "")).path.lower()
        if path.endswith((".m3u8", ".mp4", ".flv", ".ts")):
            return ""
        return "hls"

    def _direct(self, url):
        result = {
            "parse": 0,
            "url": url,
            "header": {"User-Agent": self.ua}
        }
        media_format = self._format_for(url)
        if media_format:
            result["format"] = media_format
        return result

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        text = str(id or "")
        ref = {}
        if isinstance(id, dict):
            ref = id
        else:
            try:
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                parsed = json.loads(text)
                if isinstance(parsed, dict):
                    ref = parsed
            except Exception:
                ref = {}
        empty = {"parse": 0, "url": ""}
        if ref.get("csj"):
            tp = str(ref.get("tp") or "")
            if not tp:
                return empty
            try:
                url = self._csj_fetch_url(tp, str(ref.get("idx") or "1"))
            except Exception:
                return empty
            return self._direct(url)
        if ref.get("u"):
            return self._direct(str(ref["u"]))
        movie_id = str(ref.get("m") or "")
        eid = str(ref.get("eid") or "")
        number = str(ref.get("n") or "")
        if not movie_id:
            return empty
        tries = []
        if eid:
            tries.append({
                "id": movie_id,
                "episodeId": eid
            })
        tries.append({
            "id": movie_id,
            "episodeId": number
        })
        if eid:
            tries.append({
                "id": eid,
                "episodeId": self._digits_of(movie_id)
            })
        for attempt in tries:
            body = {
                "id": attempt["id"],
                "source": 0,
                "typeId": "S1",
                "userId": self.userId,
                "episodeId": attempt["episodeId"]
            }
            try:
                data = self._api_post("/api/v1/app/play/movieDetails", body, True)
            except Exception:
                continue
            if data.get("url"):
                return self._direct(str(data["url"]))
        return empty

    def isVideoFormat(self, url):
        path = urlsplit(str(url or "")).path.lower()
        return path.endswith((".m3u8", ".mpd", ".mp4", ".mkv", ".flv", ".mp3", ".m4a", ".aac"))

    def manualVideoCheck(self):
        return False

    def action(self, action):
        return {"msg": "ok"}

    def liveContent(self, url=""):
        return ""

    def proxy(self, params):
        return [404, "text/plain; charset=utf-8", "Proxy not configured"]

    def destroy(self):
        self.options = {}
        return None

# --- System Signature ---
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
