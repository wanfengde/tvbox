# 星芽短剧 FongMi 爬虫 v1.1.0（Rocky，2026-12-02）
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
import os
import re
import json
import time
import gzip
import zlib
import urllib.parse
from urllib.parse import quote, urlsplit

from base.spider import Spider as BaseSpider

TIMEOUT_MS = 8000
PAGE_SIZE = 24


def format_remarks(brand="蝴蝶影视", meta=""):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    if clean_meta:
        return "%s | %s" % (brand, clean_meta)
    return brand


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
_AES_RCON = (0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x40, 0x80, 0x1b, 0x36)


def _aes_xtime(x):
    return ((x << 1) ^ (0x1b if x & 0x80 else 0)) & 0xff
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍


def _aes_expand_key(key):
    w = list(key)
    r = 0
    while len(w) < 176:
        t = w[-4:]
        if len(w) % 16 == 0:
            t = [_AES_SBOX[t[1]] ^ _AES_RCON[r], _AES_SBOX[t[2]], _AES_SBOX[t[3]], _AES_SBOX[t[0]]]
            r += 1
        for i in range(4):
            w.append(w[-16] ^ t[i])
    return w


def _aes_encrypt_block(w, block):
    s = [block[i] ^ w[i] for i in range(16)]
    for rnd in range(1, 11):
        s = [_AES_SBOX[b] for b in s]
        t = [0] * 16
        for row in range(4):
            for col in range(4):
                t[col * 4 + row] = s[((col + row) % 4) * 4 + row]
        if rnd < 10:
            o = [0] * 16
            for col in range(4):
                a0, a1, a2, a3 = t[col * 4], t[col * 4 + 1], t[col * 4 + 2], t[col * 4 + 3]
                o[col * 4] = _aes_xtime(a0) ^ (_aes_xtime(a1) ^ a1) ^ a2 ^ a3
                o[col * 4 + 1] = a0 ^ _aes_xtime(a1) ^ (_aes_xtime(a2) ^ a2) ^ a3
                o[col * 4 + 2] = a0 ^ a1 ^ _aes_xtime(a2) ^ (_aes_xtime(a3) ^ a3)
                o[col * 4 + 3] = (_aes_xtime(a0) ^ a0) ^ a1 ^ a2 ^ _aes_xtime(a3)
            s = o
        else:
            s = t
        s = [s[i] ^ w[rnd * 16 + i] for i in range(16)]
    return bytes(s)


def _aes_ecb_encrypt_b64(key_str, plain_str):
    import base64 as _b64
    key = key_str.encode("utf-8")
    data = plain_str.encode("utf-8")
    pad = 16 - (len(data) % 16)
    data = data + bytes([pad]) * pad
    w = _aes_expand_key(key)
    out = bytearray()
    for i in range(0, len(data), 16):
        out += _aes_encrypt_block(w, data[i:i + 16])
    return _b64.b64encode(bytes(out)).decode("utf-8")


class Spider(BaseSpider):
    LOGIN_URL = "https://u.shytkjgs.com/user/v3/account/login"
    LOGIN_KEY = "B@ecf920Od8A4df7"
    PKG = "com.jz.xydj"
    UA_LOGIN = "Mozilla/5.0 (Linux; Android 9; V1938T Build/PQ3A.190705.08211809; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/91.0.4472.114 Safari/537.36"
    UA_PLAY = "Mozilla/5.0 (Linux; Android 12; Pixel 3 XL) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/98.0.4758.101 Mobile Safari/537.36"
    CATS = [("1", "剧场"), ("3", "新剧"), ("2", "热播剧"), ("7", "星选好剧"), ("5", "阳光剧场")]
    STATIC_TAGS = [(4, "都市"), (7, "逆袭"), (5, "古装"), (41, "亲情"), (15, "现代言情"), (6, "重生"),
                   (8, "虐恋"), (35, "玄幻"), (17, "穿越"), (32, "脑洞"), (33, "甜宠"), (37, "古代言情"),
                   (24, "战神"), (40, "历史"), (26, "赘婿"), (9, "萌宝"), (25, "神医")]

    def __init__(self):
        super(Spider, self).__init__()
        self.siteName = "星芽短剧"
        self.siteUrl = "https://app.whjzjx.cn"
        self.brandName = "蝴蝶影视"
        self.brandActor = "🦋 TG群: @tvshare23"
        self.brandDirector = "🦋 蝴蝶影视"
        self.lineName = "🦋 蝴蝶星芽专线"
        self.ua = self.UA_PLAY
        self.options = {}
        self.device = os.urandom(16).hex()
        self.android_id = os.urandom(8).hex()
        self.fit = int(time.time() * 1000) - 86400000
        self.token = ""
        self.seen_map = {}

    def init(self, extend=""):
        text = str(extend or "").strip()
        if text.startswith("http"):
            self.siteUrl = text.rstrip("/")
        return None

    def isVideoFormat(self, url):
        path = urlsplit(str(url or "")).path.lower()
        return path.endswith((".m3u8", ".mpd", ".mp4", ".mkv", ".flv", ".mp3", ".m4a", ".aac"))

    def manualVideoCheck(self):
        return False

    def destroy(self):
        self.options = {}
        return None

    def _decode_body(self, resp):
        raw = resp.get("content") or b""
        if isinstance(raw, str):
            raw = raw.encode("utf-8", "ignore")
        resp_headers = resp.get("headers") or {}
        enc = ""
        if isinstance(resp_headers, dict):
            enc = resp_headers.get("Content-Encoding") or resp_headers.get("content-encoding") or ""
            if isinstance(enc, list):
                enc = enc[0] if enc else ""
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
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                except Exception:
                    pass
        return raw.decode("utf-8", errors="ignore")

    def _request(self, url, headers=None, data=None, post_type=None):
        h = {"Accept-Encoding": "gzip, deflate"}
        if headers:
            h.update(headers)
        options = {"headers": h, "timeout": TIMEOUT_MS, "buffer": 3, "cookie": True}
        if data is not None:
            options["method"] = "POST"
            if post_type == "json":
                options["postType"] = "json"
                options["data"] = data
            else:
                options["body"] = list(data)
        try:
            resp = self.net.req(url, options)
        except Exception:
            return 0, ""
        if resp.get("error"):
            return 0, ""
        code = resp.get("code", 0)
        if code < 200 or code >= 300:
            return code, ""
        return code, self._decode_body(resp)

    def _login(self):
        body_obj = {
            "device": self.device,
            "package_name": self.PKG,
            "android_id": self.android_id,
            "install_first_open": True,
            "first_install_time": self.fit,
            "last_update_time": self.fit,
            "report_link_url": "",
            "authorization": "",
            "timestamp": int(time.time() * 1000)
        }
        cipher = _aes_ecb_encrypt_b64(self.LOGIN_KEY, json.dumps(body_obj, ensure_ascii=False, separators=(",", ":")))
        code, text = self._request(self.LOGIN_URL,
                                   {"platform": "1", "user_agent": self.UA_LOGIN,
                                    "Content-Type": "application/json; charset=utf-8"},
                                   cipher.encode("utf-8"))
        if code < 200 or code >= 300:
            raise ValueError("xingya login http %s" % code)
        try:
            v = json.loads(text)
        except Exception:
            raise ValueError("xingya login bad json")
        token = str(((v.get("data") or {}).get("token")) or "") if isinstance(v, dict) else ""
        if not token:
            raise ValueError("xingya login rejected")
        self.token = token
        return token

    def _ensure_token(self, force):
        if not force and self.token:
            return self.token
        return self._login()

    def _api(self, path, body_obj=None):
        for attempt in range(2):
            token = self._ensure_token(attempt > 0)
            headers = {"authorization": token, "platform": "1", "version_name": "3.8.3.1"}
            if body_obj is not None:
                headers["Content-Type"] = "application/json"
                code, text = self._request(self.siteUrl + path, headers, body_obj, post_type="json")
            else:
                code, text = self._request(self.siteUrl + path, headers)
            if code < 200 or code >= 300:
                raise ValueError("xingya http %s" % code)
            if not text.strip():
                raise ValueError("xingya empty response")
            try:
                v = json.loads(text)
            except Exception:
                raise ValueError("xingya bad json")
            if isinstance(v, dict) and v.get("code") == "ok":
                data_out = v.get("data")
                return data_out if isinstance(data_out, dict) else {}
            if attempt == 0:
                continue
            raise ValueError("xingya rejected %s" % ((v.get("msg") or v.get("code")) if isinstance(v, dict) else "unknown"))
        raise ValueError("xingya request failed")

    def _eps_text(self, t):
        try:
            total = int(t.get("total") or 0)
        except Exception:
            total = 0
        try:
            cur = int(t.get("current_num") or 0)
        except Exception:
            cur = 0
        if total > 0 and cur >= total:
            return "全%s集" % total
        if cur > 0:
            return "更新至%s集" % cur
        if total > 0:
            return "全%s集" % total
        return ""

    def _theater_item(self, t):
        if not isinstance(t, dict) or t.get("id") is None or t.get("id") == "":
            return None
        pid = str(t["id"])
        parts = []
        if t.get("theme"):
            parts.append(str(t["theme"]))
        e = self._eps_text(t)
        if e:
            parts.append(e)
        if t.get("play_amount_str"):
            parts.append("%s播放" % t["play_amount_str"])
        return {
            "vod_id": pid,
            "vod_name": str(t.get("title") or pid),
            "vod_pic": str(t.get("cover_url") or ""),
            "vod_remarks": format_remarks(self.brandName, " · ".join(parts)),
            "style": {"type": "rect", "ratio": 0.63}
        }

    def _list_items(self, data):
        out = []
        lst = data.get("list") if isinstance(data.get("list"), list) else []
        for entry in lst:
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            if not isinstance(entry, dict):
                continue
            t = entry.get("theater") if isinstance(entry.get("theater"), dict) else entry
            item = self._theater_item(t)
            if item:
                out.append(item)
        return out

    def _list_page(self, cid, c2, page):
        path = ("/v1/theater/home_page?theater_class_id=" + quote(str(cid), safe="") +
                "&page_num=" + str(page) + "&page_size=24")
        if c2:
            path += "&class2_id=" + quote(str(c2), safe="")
        return self._list_items(self._api(path))

    def homeContent(self, filter):
        classes = []
        for cid, name in self.CATS:
            classes.append({"type_id": cid, "type_name": name})
        result = {"class": classes}
        if filter:
            values = [{"n": "全部", "v": ""}]
            for tid, name in self.STATIC_TAGS:
                values.append({"n": name, "v": str(tid)})
            result["filters"] = {"1": [{"key": "c2", "name": "题材", "init": "", "value": values}]}
        return result

    def homeVideoContent(self):
        try:
            return {"list": self._list_page("1", "", 1)}
        except Exception:
            return {"list": []}

    def _page_num(self, pg):
        try:
            page = int(pg)
        except Exception:
            page = 1
        return page if page >= 1 else 1

    def _empty(self, page):
        return {"list": [], "page": page, "pagecount": 1, "limit": PAGE_SIZE, "total": 0}

    def categoryContent(self, tid, pg, filter, extend):
        page = self._page_num(pg)
        cid = str(tid or "1")
        c2 = ""
        if isinstance(extend, dict) and extend.get("c2"):
            c2 = str(extend["c2"])
        try:
            items = self._list_page(cid, c2, page)
        except Exception:
            return self._empty(page)
        key = (cid, c2 or "0")
        if page <= 1:
            self.seen_map[key] = [it["vod_id"] for it in items]
            if not items:
                return self._empty(page)
            return {"list": items, "page": page, "pagecount": page + 1, "limit": PAGE_SIZE, "total": 0}
        if not items:
            return self._empty(page)
        seen = set(self.seen_map.get(key) or [])
        fresh = [it for it in items if it["vod_id"] not in seen]
        if not fresh:
            return self._empty(page)
        merged = list(self.seen_map.get(key) or []) + [it["vod_id"] for it in fresh]
        self.seen_map[key] = merged[-600:]
        return {"list": fresh, "page": page, "pagecount": page + 1, "limit": PAGE_SIZE, "total": 0}

    def searchContent(self, key, quick, pg="1"):
        page = self._page_num(pg)
        keyword = str(key or "").strip()
        if not keyword or page > 1:
            return self._empty(page)
        try:
            data = self._api("/v3/search", {"text": keyword})
        except Exception:
            return self._empty(page)
        sd = ((data.get("theater") or {}).get("search_data")) if isinstance(data.get("theater"), dict) else None
        out = []
        for t in (sd if isinstance(sd, list) else []):
            if not isinstance(t, dict):
                continue
            if keyword not in str(t.get("title") or "") and t.get("is_full_match_search") is not True:
                continue
            item = self._theater_item(t)
            if item:
                parts = []
                e = self._eps_text(t)
                if e:
                    parts.append(e)
                if t.get("score_str"):
                    parts.append(str(t["score_str"]))
                item["vod_remarks"] = format_remarks(self.brandName, " · ".join(parts))
                out.append(item)
        if not out:
            return self._empty(page)
        return {"list": out, "page": page, "pagecount": 1, "limit": PAGE_SIZE, "total": 0}

    def _fetch_detail(self, pid):
        return self._api("/v2/theater_parent/detail?theater_parent_id=" + quote(str(pid), safe=""))

    def _count_copy(self, text):
        if "解析汇聚" in text:
            return True
        return bool(re.search(r"共\s*\d+\s*(集|首|部|个|条|话|片段)", text))

    def _banned(self, text):
        if "导演" in text:
            return True
        return self._count_copy(text)

    def _fold(self, value):
        text = re.sub(r"<[^>]+>", "", str(value if value is not None else ""))
        text = text.replace("&amp;", "&").replace("&quot;", '"').replace("&lt;", "<").replace("&gt;", ">").replace("&nbsp;", " ")
        return re.sub(r"\s+", " ", text).strip()

    def _clean_desc(self, value):
        kept = []
        for line in re.split(r"[\r\n]+", str(value or "")):
            text = self._fold(line)
            if not text:
                continue
            if self._banned(text):
                continue
            kept.append(text)
        body = re.sub(r"\s+", " ", " ".join(kept)).strip()
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        if body in ("暂无剧情简介", "暂无简介，敬请期待", "暂无简介"):
            return ""
        if self._banned(body):
            return ""
        return body

    def _summary_field(self, value):
        text = self._fold(value)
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
            clean_parts = clean_parts[:-1]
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

    def _detail(self, video_id):
        pid = str(video_id or "")
        if not pid:
            raise ValueError("empty video id")
        d = self._fetch_detail(pid)
        if d.get("id") is None:
            raise ValueError("未找到该短剧")
        sons = list(d.get("theaters") or [])
        def num_of(s):
            try:
                return int((s or {}).get("num") or 0)
            except Exception:
                return 0
        sons.sort(key=num_of)
        parts = []
        for s in sons:
            if not isinstance(s, dict) or s.get("id") is None or not s.get("son_video_url"):
                continue
            num = num_of(s) or (len(parts) + 1)
            value = json.dumps({"pid": pid, "sid": str(s["id"])}, separators=(",", ":"))
            parts.append("第%s集$%s" % (num, value))
        if not parts and d.get("video_url"):
            value = json.dumps({"pid": pid, "sid": "main"}, separators=(",", ":"))
            parts.append("正片$%s" % value)
        if not parts:
            raise ValueError("该短剧暂无可播放集数")
        if isinstance(d.get("desc_tags"), list) and d.get("desc_tags"):
            meta = " · ".join(str(x) for x in d["desc_tags"])
        else:
            meta = self._eps_text(d)
        intro = str(d.get("introduction") or "")
        title = str(d.get("title") or pid)
        poster = str(d.get("cover_url") or "")
        structured = [
            "标题：%s" % title,
            "分类：短剧",
            "片源：%s" % self.lineName,
            "编号：%s" % pid
        ]
        vod = {
            "vod_id": pid,
            "vod_name": title,
            "vod_pic": poster,
            "vod_bg": poster,
            "vod_background": poster,
            "vod_banner": poster,
            "vod_actor": self.brandActor,
            "vod_director": self.brandDirector,
            "vod_remarks": format_remarks(self.brandName, meta),
            "vod_content": self._summary(intro, structured),
            "vod_play_from": self.lineName,
            "vod_play_url": "#".join(parts),
            "type_name": "短剧"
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

    def _play_result(self, url, headers):
        result = {"parse": 0, "url": url, "header": headers}
        path = urlsplit(str(url or "")).path.lower()
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        if not path.endswith((".m3u8", ".mp4", ".flv", ".ts")):
            result["format"] = "hls"
        return result

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        text = str(id or "")
        pid = ""
        sid = ""
        try:
            parsed = json.loads(text)
            if isinstance(parsed, dict):
                pid = str(parsed.get("pid") or "")
                sid = str(parsed.get("sid") or "")
        except Exception:
            pass
        if not pid or not sid:
            return {"parse": 0, "url": "", "msg": "播放参数无效"}
        try:
            d = self._fetch_detail(pid)
        except Exception:
            return {"parse": 0, "url": "", "msg": "播放信息获取失败"}
        url = ""
        if sid == "main":
            url = str(d.get("video_url") or "")
        else:
            for s in (d.get("theaters") if isinstance(d.get("theaters"), list) else []):
                if isinstance(s, dict) and str(s.get("id")) == sid:
                    url = str(s.get("son_video_url") or "")
                    break
        if not url:
            return {"parse": 0, "url": "", "msg": "该集暂不可播放"}
        if url.startswith("http://"):
            url = "https://" + url[7:]
        return self._play_result(url, {"User-Agent": self.UA_PLAY})

    def action(self, action):
        return {"msg": "ok"}

    def liveContent(self, url=""):
        return ""

    def proxy(self, params):
        return [404, "text/plain; charset=utf-8", "Proxy not configured"]

# --- System Signature ---
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
