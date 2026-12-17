# 围观短剧 FongMi 爬虫 v1.1.0（Rocky，2026-12-02）
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
import os
import re
import json
import gzip
import zlib
import time
import hmac
import base64
import hashlib
import urllib.parse
from urllib.parse import urlsplit

from base.spider import Spider as BaseSpider

TIMEOUT_MS = 8000
PAGE_SIZE = 20
SERIES_PAGE_SIZE = 10


def format_remarks(brand="蝴蝶影视", meta=""):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    if clean_meta:
        return "%s | %s" % (brand, clean_meta)
    return brand


_EC_P = 0xffffffff00000001000000000000000000000000ffffffffffffffffffffffff
_EC_A = _EC_P - 3
_EC_N = 0xffffffff00000000ffffffffffffffffbce6faada7179e84f3b9cac2fc632551
_EC_G = (
    0x6b17d1f2e12c4247f8bce6e563a440f277037d812deb33a0f4a13945d898c296,
    0x4fe342e2fe1a7f9b8ee7eb4a7c0f9e162bce33576b315ececbb6406837bf51f5
)
_EC_SPKI_PREFIX = bytes.fromhex(
    "3059301306072a8648ce3d020106082a8648ce3d030107034200"
)


def _ec_add(p1, p2):
    if p1 is None:
        return p2
    if p2 is None:
        return p1
    x1, y1 = p1
    x2, y2 = p2
    if x1 == x2 and (y1 + y2) % _EC_P == 0:
        return None
    if p1 == p2:
        m = (3 * x1 * x1 + _EC_A) * pow(2 * y1, _EC_P - 2, _EC_P) % _EC_P
    else:
        m = (y2 - y1) * pow((x2 - x1) % _EC_P, _EC_P - 2, _EC_P) % _EC_P
    x3 = (m * m - x1 - x2) % _EC_P
    return (x3, (m * (x1 - x3) - y1) % _EC_P)


def _ec_mul(k, pt):
    result = None
    addend = pt
    while k:
        if k & 1:
            result = _ec_add(result, addend)
        addend = _ec_add(addend, addend)
        k >>= 1
    return result


def _der_tlv(buf, off):
    b = buf[off + 1]
    if b < 0x80:
        return buf[off], off + 2, off + 2 + b
    n = b & 0x7f
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
    ln = 0
    for i in range(n):
        ln = (ln << 8) | buf[off + 2 + i]
    start = off + 2 + n
    return buf[off], start, start + ln


def _rsa_encrypt_b64(spki_der, msg):
    _t, s, _e = _der_tlv(spki_der, 0)
    _t2, _as, ae = _der_tlv(spki_der, s)
    _t3, bs, be = _der_tlv(spki_der, ae)
    pkcs1 = spki_der[bs + 1:be]
    _t4, s2, _e2 = _der_tlv(pkcs1, 0)
    _t5, ns, ne = _der_tlv(pkcs1, s2)
    _t6, es, ee = _der_tlv(pkcs1, ne)
    n_bytes = pkcs1[ns:ne].lstrip(b"\x00")
    e_bytes = pkcs1[es:ee].lstrip(b"\x00")
    n = int.from_bytes(n_bytes, "big")
    e = int.from_bytes(e_bytes, "big")
    k = len(n_bytes)
    if len(msg) > k - 11:
        raise ValueError("rsa message too long")
    ps_len = k - len(msg) - 3
    ps = bytearray()
    while len(ps) < ps_len:
        b = os.urandom(1)[0]
        if b != 0:
            ps.append(b)
    em = b"\x00\x02" + bytes(ps) + b"\x00" + msg
    c = pow(int.from_bytes(em, "big"), e, n)
    return base64.b64encode(c.to_bytes(k, "big")).decode("utf-8")


class Spider(BaseSpider):
    UA_APP = "okhttp/4.12.0"
    UA_PLAY = (
        "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126.0 Mobile Safari/537.36"
    )
    RSA_PUB_B64 = "MIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8AMIIBCgKCAQEArzgQcG8qE8izInIKx1lia2Qmx1tzzsdAB49oPtar2DXg8MHO/qC8vyx26JQgBHTEY2FS1FbAOd+yZpo0qq2CFqxE5Vqsj2yq/6iouDxnmMuFoaiZkyeyobeXn8nCVyqMnztSotF248lEHgaJh0q2EHZIPxHBp1uCXEoLe7qTTs4eUpJD7K0z492SNzQjsNdoZOlCkKfusRf3iXP1tn0yP8j3fkLd8hjI2ZeUA33/MgyI4qDcpUil+4q2aUxcZWEcxm16SS9A5DWmp6XociqRHikCDBaF45zpfDz3ry1/6k7ntYHRMq3YmWxsIoat0HxW0S89JAJYSuBcCoNI7uIkRwIDAQAB"
    STATIC_TAGS = [
        "逆袭",
        "都市",
        "家庭",
        "古装",
        "复仇",
        "正能量",
        "爱情",
        "穿越",
        "重生",
        "甜宠",
        "奇幻",
        "虐恋",
        "乡村",
        "职场",
        "悬疑",
        "年代",
        "异能",
        "总裁",
        "修仙",
        "战神",
        "萌宝",
        "神豪",
        "宫廷",
        "喜剧",
        "青春",
        "科幻",
        "神医",
        "武侠",
        "赘婿"
    ]
    STATIC_AUDIENCES = [
        "男频",
        "女频"
    ]

    def __init__(self):
        super(Spider, self).__init__()
        self.siteName = "围观短剧"
        self.siteUrl = "https://api.drama.9ddm.com"
        self.brandName = "蝴蝶影视"
        self.brandActor = "🦋 TG群: @tvshare23"
        self.brandDirector = "🦋 蝴蝶影视"
        self.lineName = "🦋 蝴蝶专线"
        self.ua = self.UA_APP
        self.options = {}
        self.device_id = os.urandom(8).hex()
        self.rsa_b64 = self.RSA_PUB_B64
        self.rsa_refreshed = False
        self.sess = None

    def init(self, extend=""):
        if isinstance(extend, dict):
            self.options = extend
        elif extend:
            text = str(extend).strip()
            if text.startswith("http"):
                self.options = {"host": text}
            else:
                try:
                    parsed = json.loads(text)
                    self.options = parsed if isinstance(parsed, dict) else {}
                except Exception:
                    self.options = {}
        host = str(self.options.get("host") or "").strip()
        if host.startswith("http"):
            self.siteUrl = host.rstrip("/")
        return None

    def isVideoFormat(self, url):
        path = urlsplit(str(url or "")).path.lower()
        return path.endswith(
            (".m3u8", ".mpd", ".mp4", ".mkv", ".flv", ".mp3", ".m4a", ".aac")
        )

    def manualVideoCheck(self):
        return False

    def destroy(self):
        self.options = {}
        self.sess = None
        return None

    def _url(self, path):
        return self.siteUrl + "/" + str(path).lstrip("/")

    def _raw(self, method, url, headers, data_bytes):
        h = {"Accept-Encoding": "gzip, deflate"}
        h.update(headers)
        options = {
            "headers": h,
            "timeout": TIMEOUT_MS,
            "buffer": 3,
            "cookie": True
        }
        if method != "GET":
            options["method"] = method
            options["body"] = list(data_bytes) if data_bytes else ""
        try:
            resp = self.net.req(url, options)
        except Exception:
            return 0, ""
        if resp.get("error"):
            return 0, ""
        code = resp.get("code", 0)
        if not 200 <= code < 300:
            return code, ""
        raw = resp.get("content") or b""
        if isinstance(raw, str):
            raw = raw.encode("utf-8", "ignore")
        resp_headers = resp.get("headers") or {}
        enc = ""
        if isinstance(resp_headers, dict):
            enc = resp_headers.get("Content-Encoding") or ""
            if not enc:
                enc = resp_headers.get("content-encoding") or ""
        if raw.startswith(b"\x1f\x8b") or enc == "gzip":
            try:
                raw = gzip.decompress(raw)
            except Exception:
                pass
        elif enc == "deflate":
            try:
                raw = zlib.decompress(raw)
            except Exception:
                try:
                    raw = zlib.decompress(raw, -zlib.MAX_WBITS)
                except Exception:
                    pass
        return code, raw.decode("utf-8", errors="ignore")

    def _refresh_rsa(self):
        if self.rsa_refreshed:
            return
        self.rsa_refreshed = True
        code, text = self._raw(
            "POST",
            self._url("drama/config/indexV2"),
            {
                "User-Agent": self.UA_APP,
                "Content-Type": "application/json; charset=utf-8",
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                "X-Requested-With": "XMLHttpRequest"
            },
            b"{}"
        )
        if code != 200:
            return
        try:
            j = json.loads(text)
        except Exception:
            return
        cs = ((j.get("data") or {}).get("cs")) if isinstance(j, dict) else None
        if isinstance(cs, str) and len(cs) > 100 and cs != self.RSA_PUB_B64:
            self.rsa_b64 = cs

    def _create_session_once(self, rsa_b64):
        d = int.from_bytes(os.urandom(32), "big")
        if d == 0:
            d = 1
        if d >= _EC_N:
            d -= _EC_N
        x, y = _ec_mul(d, _EC_G)
        spki = _EC_SPKI_PREFIX + b"\x04" + x.to_bytes(32, "big") + y.to_bytes(32, "big")
        pub_b64 = base64.b64encode(spki).decode("utf-8")
        enc = _rsa_encrypt_b64(
            base64.b64decode(rsa_b64),
            pub_b64.encode("utf-8")
        )
        qs = urllib.parse.urlencode({
            "encryptedClientPublicKey": enc,
            "nonce": os.urandom(16).hex(),
            "timestamp": str(int(time.time() * 1000)),
            "deviceId": self.device_id,
            "deviceName": "Pixel 8",
            "osType": "1"
        })
        code, text = self._raw(
            "POST",
            self._url("drama/session/create") + "?" + qs,
            {
                "User-Agent": self.UA_APP,
                "Content-Type": "application/json; charset=utf-8",
                "X-Requested-With": "XMLHttpRequest"
            },
            b""
        )
        if code < 200 or code >= 300:
            raise ValueError("weiguan session http %s" % code)
        try:
            j = json.loads(text)
        except Exception:
            raise ValueError("weiguan session bad json")
        data = (j.get("data") or {}) if isinstance(j, dict) else {}
        sid = data.get("sessionId")
        srv = data.get("serverEphemeralPublicKey")
        if not sid or not srv:
            raise ValueError(
                "weiguan session rejected %s"
                % (j.get("code") if isinstance(j, dict) else None)
            )
        der = base64.b64decode(str(srv))
        tail = der[-65:]
        if len(tail) < 65 or tail[0] != 4:
            raise ValueError("weiguan server key invalid")
        sx = int.from_bytes(tail[1:33], "big")
        sy = int.from_bytes(tail[33:65], "big")
        shared = _ec_mul(d, (sx, sy))
        if shared is None:
            raise ValueError("weiguan ecdh failed")
        key_b64 = base64.b64encode(shared[0].to_bytes(32, "big")).decode("utf-8")
        return {
            "sid": str(sid),
            "key": key_b64,
            "exp": time.time() + 20 * 60
        }

    def _create_session(self):
        self._refresh_rsa()
        try:
            self.sess = self._create_session_once(self.rsa_b64)
        except Exception:
            if self.rsa_b64 != self.RSA_PUB_B64:
                self.rsa_b64 = self.RSA_PUB_B64
                self.sess = self._create_session_once(self.rsa_b64)
            else:
                raise
        return self.sess

    def _session(self, force):
        if not force and self.sess and self.sess.get("exp", 0) > time.time():
            return self.sess
        return self._create_session()

    def _api(self, method, path, query=None, body_obj=None):
        for attempt in range(2):
            sess = self._session(attempt > 0)
            params = {}
            if query:
                for k, v in query.items():
                    if v is not None:
                        params[k] = str(v)
            if body_obj:
                for k, v in body_obj.items():
                    if v is not None:
                        params[k] = str(v)
            ts = str(int(time.time() * 1000))
            nonce = os.urandom(16).hex()
            pstr = "".join(k + params[k] for k in sorted(params))
            sign = hmac.new(
                sess["key"].encode("utf-8"),
                (pstr + ts + nonce).encode("utf-8"),
                hashlib.sha256
            ).hexdigest()
            headers = {
                "X-Session-Id": sess["sid"],
                "X-Sign": sign,
                "X-Timestamp": ts,
                "X-Nonce": nonce,
                "User-Agent": self.UA_APP,
                "X-Requested-With": "XMLHttpRequest"
            }
            url = self._url(path)
            if query:
                url += "?" + urllib.parse.urlencode(query)
            data_bytes = None
            if method == "POST":
                headers["Content-Type"] = "application/json; charset=utf-8"
                if body_obj is not None:
                    data_bytes = json.dumps(
                        body_obj,
                        ensure_ascii=False,
                        separators=(",", ":")
                    ).encode("utf-8")
                else:
                    data_bytes = b""
            code, text = self._raw(method, url, headers, data_bytes)
            if code == 403 and attempt == 0:
                self.sess = None
                continue
            if code < 200 or code >= 300:
                raise ValueError("weiguan http %s" % code)
            if not text.strip():
                raise ValueError("weiguan empty response")
            try:
                parsed = json.loads(text)
            except Exception:
                raise ValueError("weiguan bad json")
            return parsed if isinstance(parsed, dict) else {}
        raise ValueError("weiguan request failed")

    def _clean(self, value):
        text = str(value if value is not None else "")
        text = re.sub(r"<[^>]+>", "", text)
        text = text.replace("&nbsp;", " ")
        text = text.replace("&#39;", "'")
        text = text.replace("&amp;", "&")
        text = text.replace("&quot;", '"')
        text = text.replace("&lt;", "<")
        text = text.replace("&gt;", ">")
        return re.sub(r"\s+", " ", text).strip()

    def _banned(self, text):
        if "导演" in text:
            return True
        if "解析汇聚" in text:
            return True
        if re.search(r"共\s*\d+\s*(集|首|部|个|条|话|片段)", text):
            return True
        return False

    def _clean_desc(self, value):
        raw = str(value if value is not None else "")
        kept = []
        for line in re.split(r"[\r\n]+", raw):
            text = self._clean(line)
            if text and not self._banned(text):
                kept.append(text)
        text = re.sub(r"\s+", " ", " ".join(kept)).strip()
        if text in ("暂无剧情简介", "暂无简介，敬请期待", "暂无简介"):
            return ""
        if self._banned(text):
            return ""
        return text

    def _summary_field(self, value):
        text = self._clean(value)
        text = text.replace("导演", "导·演")
        return re.sub(r"\s+", " ", text).strip()

    def _structured_body(self, parts):
        clean_parts = []
        for part in parts:
            text = self._summary_field(part)
            if text:
                clean_parts.append(text)
        while clean_parts:
            body = " · ".join(clean_parts)
            if not self._banned(body):
                return body
            kept = [p for p in clean_parts if not self._banned(p)]
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            if len(kept) == len(clean_parts):
                kept = clean_parts[:-1]
            clean_parts = kept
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

    def _vo_item(self, vo):
        if not isinstance(vo, dict):
            return None
        one_id = str(vo.get("oneId") or "")
        if not one_id:
            return None
        parts = []
        if vo.get("channelName"):
            parts.append(str(vo["channelName"]))
        try:
            n = int(vo.get("episodeCount") or 0)
        except Exception:
            n = 0
        if n > 0:
            parts.append("全%s集" % n)
        return {
            "vod_id": one_id,
            "vod_name": str(vo.get("title") or one_id),
            "vod_pic": str(vo.get("vertPoster") or vo.get("horzPoster") or ""),
            "vod_remarks": format_remarks(self.brandName, " · ".join(parts)),
            "style": {"type": "rect", "ratio": 0.56}
        }

    def _vo_items(self, lst):
        out = []
        seen = set()
        for vo in (lst if isinstance(lst, list) else []):
            item = self._vo_item(vo)
            if item and item["vod_id"] not in seen:
                seen.add(item["vod_id"])
                out.append(item)
        return out

    def homeContent(self, filter):
        classes = [
            {"type_id": "rec", "type_name": "推荐"},
            {"type_id": "lib", "type_name": "片库"},
            {"type_id": "type0", "type_name": "真人剧"},
            {"type_id": "type1", "type_name": "AI剧"},
            {"type_id": "rank1", "type_name": "热播榜"},
            {"type_id": "rank2", "type_name": "飙升榜"},
            {"type_id": "rank3", "type_name": "新剧榜"},
            {"type_id": "rank4", "type_name": "好剧榜"},
            {"type_id": "rank5", "type_name": "好看榜"},
            {"type_id": "new", "type_name": "新剧"},
            {"type_id": "series", "type_name": "系列剧"}
        ]
        result = {"class": classes}
        if filter:
            aud = [{"n": "全部", "v": ""}]
            for a in self.STATIC_AUDIENCES:
                aud.append({"n": a, "v": a})
            sub = [{"n": "全部", "v": ""}]
            for t in self.STATIC_TAGS:
                if len(sub) >= 30:
                    break
                sub.append({"n": t, "v": t})
            result["filters"] = {
                "lib": [
                    {
                        "key": "audience",
                        "name": "频道",
                        "init": "",
                        "value": aud
                    },
                    {
                        "key": "subject",
                        "name": "题材",
                        "init": "",
                        "value": sub
                    }
                ]
            }
        return result

    def homeVideoContent(self):
        try:
            r = self._api(
                "POST",
                "drama/home/tab",
                body_obj={"page": 1, "pageSize": PAGE_SIZE}
            )
            return {"list": self._vo_items(r.get("recommendDramaList"))}
        except Exception:
            return {"list": []}

    def _page_num(self, pg):
        try:
            page = int(pg)
        except Exception:
            page = 1
        return page if page >= 1 else 1

    def _empty(self, page):
        return {
            "list": [],
            "page": page,
            "pagecount": 1,
            "limit": PAGE_SIZE,
            "total": 0
        }

    def _result(self, items, page, total=0, pagecount=None):
        if not items:
            return self._empty(page)
        if pagecount is None:
            pagecount = page + 1
        if pagecount < page:
            pagecount = page
        return {
            "list": items,
            "page": page,
            "pagecount": pagecount,
            "limit": PAGE_SIZE,
            "total": total
        }

    def categoryContent(self, tid, pg, filter, extend):
        page = self._page_num(pg)
        cid = str(tid or "rec")
        ext = extend if isinstance(extend, dict) else {}
        total = 0
        pagecount = None
        try:
            if cid == "lib":
                r = self._api(
                    "POST",
                    "drama/home/searchV2",
                    body_obj={
                        "searchWord": "",
                        "audience": str(ext.get("audience") or ""),
                        "subject": str(ext.get("subject") or ""),
                        "shortPlayType": "",
                        "order": "",
                        "episodeCount": "",
                        "page": page,
                        "pageSize": PAGE_SIZE,
                        "userId": ""
                    }
                )
                items = self._vo_items(r.get("data"))
            elif cid in ("type0", "type1"):
                r = self._api(
                    "POST",
                    "drama/home/recommend/category",
                    query={"clientInfo": self.device_id},
                    body_obj={
                        "page": page,
                        "pageSize": PAGE_SIZE,
                        "deviceId": self.device_id,
                        "userId": "",
                        "categoryType": 0 if cid == "type0" else 1
                    }
                )
                if r.get("code") != 200:
                    raise ValueError("weiguan rejected %s" % r.get("code"))
                items = self._vo_items(r.get("recommendDramaList"))
            elif cid.startswith("rank"):
                try:
                    rt = int(cid[4:])
                except Exception:
                    rt = 1
                r = self._api(
                    "GET",
                    "drama/rank/list",
                    query={
                        "rankType": rt,
                        "page": page,
                        "pageSize": PAGE_SIZE
                    }
                )
                items = self._vo_items(r.get("data"))
            elif cid == "new":
                r = self._api(
                    "POST",
                    "drama/pl/new/recommend/list",
                    body_obj={"page": page, "pageSize": PAGE_SIZE}
                )
                data = r.get("data") if isinstance(r.get("data"), dict) else {}
                items = self._vo_items(data.get("newRecommendList"))
                try:
                    count = int(data.get("count") or 0)
                except Exception:
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                    count = 0
                if count > 0:
                    total = count
                    pagecount = -(-count // PAGE_SIZE)
                elif data.get("hasMore"):
                    pagecount = page + 1
                else:
                    pagecount = page
            elif cid == "series":
                r = self._api(
                    "POST",
                    "drama/seriesDramaPage",
                    body_obj={
                        "deviceId": self.device_id,
                        "userId": "",
                        "page": page,
                        "pageSize": SERIES_PAGE_SIZE
                    }
                )
                data = r.get("data") if isinstance(r.get("data"), dict) else {}
                flat = []
                for s in (data.get("list") or []):
                    if isinstance(s, dict):
                        seasons = s.get("seasons")
                        for season in (seasons if isinstance(seasons, list) else []):
                            flat.append(season)
                items = self._vo_items(flat)
                try:
                    stotal = int(data.get("total") or 0)
                except Exception:
                    stotal = 0
                if stotal > 0:
                    total = stotal
                    pagecount = -(-stotal // SERIES_PAGE_SIZE)
            else:
                r = self._api(
                    "POST",
                    "drama/home/tab",
                    body_obj={"page": page, "pageSize": PAGE_SIZE}
                )
                items = self._vo_items(r.get("recommendDramaList"))
        except Exception:
            return self._empty(page)
        return self._result(items, page, total, pagecount)

    def searchContent(self, key, quick, pg="1"):
        page = self._page_num(pg)
        keyword = str(key or "").strip()
        if not keyword:
            return self._empty(page)
        try:
            r = self._api(
                "POST",
                "drama/home/searchV2",
                body_obj={
                    "searchWord": keyword,
                    "page": page,
                    "pageSize": PAGE_SIZE
                }
            )
        except Exception:
            return self._empty(page)
        items = self._vo_items(r.get("data"))
        return self._result(items, page)

    def _fetch_episodes(self, one_id, page, page_size):
        r = self._api(
            "GET",
            "drama/home/shortVideoDetail",
            query={
                "oneId": one_id,
                "page": page,
                "pageSize": page_size,
                "userId": 0
            }
        )
        if r.get("code") != 200:
            raise ValueError("weiguan rejected %s" % r.get("code"))
        return r

    def _episode_url(self, ep):
        if not isinstance(ep, dict):
            return ""
        try:
            if int(ep.get("payStatus") or 0) != 0:
                return ""
        except Exception:
            return ""
        raw = ep.get("playSetting")
        if not isinstance(raw, str) or not raw:
            return ""
        try:
            ps = json.loads(raw)
        except Exception:
            return ""
        if not isinstance(ps, dict):
            return ""
        return str(ps.get("super") or ps.get("high") or ps.get("normal") or "")

    def _detail(self, video_id):
        one_id = str(video_id or "")
        if not one_id:
            raise ValueError("empty video id")
        first = self._fetch_episodes(one_id, 1, 100)
        try:
            total = int(first.get("totalEpisodeCount") or 0)
        except Exception:
            total = 0
        raw_eps = list(first.get("data") or [])
        page = 1
        while total > 0 and len(raw_eps) < total and page < 30:
            page += 1
            try:
                r = self._fetch_episodes(one_id, page, 100)
            except Exception:
                break
            lst = r.get("data") if isinstance(r.get("data"), list) else []
            if not lst:
                break
            raw_eps.extend(lst)

        def order_of(ep):
            try:
                return int((ep or {}).get("playOrder") or 0)
            except Exception:
                return 0

        raw_eps.sort(key=order_of)
        parts = []
        for ep in raw_eps:
            if not isinstance(ep, dict):
                continue
            order = order_of(ep)
            if not order:
                continue
            if not self._episode_url(ep):
                continue
            value = json.dumps(
                {"oneId": one_id, "ep": order},
                separators=(",", ":")
            )
            parts.append("第%s集$%s" % (order, value))
        if not parts:
            raise ValueError("未找到该视频或暂无可播放线路")
        if total > 0 and len(parts) >= total:
            meta = "全%s集" % total
        elif total > 0:
            meta = "更新至%s集" % len(parts)
        else:
            meta = ""
        title = str(first.get("title") or one_id)
        poster = str(first.get("vertPoster") or "")
        lines = self._brand_block()
        desc = self._clean_desc(first.get("description") or "")
        if desc:
            lines.append(desc)
        else:
            body = self._structured_body([
                "标题：%s" % title,
                "分类：短剧",
                "片源：%s" % self.lineName,
                "编号：%s" % one_id
            ])
            if body:
                lines.append(body)
        vod = {
            "vod_id": one_id,
            "vod_name": title,
            "vod_pic": poster,
            "vod_bg": poster,
            "vod_background": poster,
            "vod_banner": poster,
            "vod_actor": self.brandActor,
            "vod_director": self.brandDirector,
            "vod_remarks": format_remarks(self.brandName, meta),
            "vod_content": "\n".join(lines),
            "vod_play_from": self.lineName,
            "vod_play_url": "#".join(parts),
            "type_name": "短剧"
        }
        year_match = re.search(r"\d{4}", str(first.get("publishDate") or ""))
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        if year_match:
            vod["vod_year"] = year_match.group(0)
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

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        text = str(id or "")
        one_id = ""
        ep_order = 0
        try:
            parsed = json.loads(text)
            if isinstance(parsed, dict):
                one_id = str(parsed.get("oneId") or "")
                ep_order = int(parsed.get("ep") or 0)
        except Exception:
            pass
        if not one_id or not ep_order:
            return {"parse": 0, "url": "", "msg": "播放参数无效"}
        page_size = 50
        page = max(1, -(-ep_order // page_size))
        try:
            r = self._fetch_episodes(one_id, page, page_size)
        except Exception:
            return {"parse": 0, "url": "", "msg": "播放请求失败，请稍后重试"}
        target = None
        for ep in (r.get("data") if isinstance(r.get("data"), list) else []):
            if isinstance(ep, dict):
                try:
                    if int(ep.get("playOrder") or 0) == ep_order:
                        target = ep
                        break
                except Exception:
                    continue
        if target is None:
            return {"parse": 0, "url": "", "msg": "未找到该集播放地址"}
        url = self._episode_url(target)
        if not url:
            return {"parse": 0, "url": "", "msg": "该集暂无可播放地址"}
        result = {
            "parse": 0,
            "url": url,
            "header": {"User-Agent": self.UA_PLAY}
        }
        path = urlsplit(url).path.lower()
        if not path.endswith((".m3u8", ".mp4", ".flv", ".ts")):
            result["format"] = "hls"
        return result

    def action(self, action):
        return {"msg": "ok"}

    def liveContent(self, url=""):
        return ""

    def proxy(self, params):
        return [404, "text/plain; charset=utf-8", "Proxy not configured"]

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
