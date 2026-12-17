# 七猫短剧 FongMi 爬虫 v1.1.0（Rocky，2026-12-02）
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
import base64
import gzip
import hashlib
import json
import re
import time
import urllib.parse
import zlib
from urllib.parse import urlsplit

from base.spider import Spider as BaseSpider


def format_remarks(brand="蝴蝶影视", meta=""):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    if clean_meta:
        return "%s | %s" % (brand, clean_meta)
    return brand


class Spider(BaseSpider):
    REG_KEY = "d3dGiJc651gSQ8w1"
    TRACK_ID = "ec1280db127955061754851657967"
    PLAY_UA = (
        "Mozilla/5.0 (Linux; Android 12; 22021211RC Build/SP1A.210812.016) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.6099.230 Mobile Safari/537.36"
    )
    PAGE_SIZE = 20
    CHAR_MAP = {
        "+": "P", "/": "X", "0": "M", "1": "U", "2": "l", "3": "E", "4": "r",
        "5": "Y", "6": "W", "7": "b", "8": "d", "9": "J", "A": "9", "B": "s",
        "C": "a", "D": "I", "E": "0", "F": "o", "G": "y", "H": "_", "I": "H",
        "J": "G", "K": "i", "L": "t", "M": "g", "N": "A", "O": "A", "P": "8",
        "Q": "F", "R": "k", "S": "3", "T": "h", "U": "f", "V": "R", "W": "q",
        "X": "C", "Y": "4", "Z": "p", "a": "m", "b": "B", "c": "O", "d": "u",
        "e": "c", "f": "6", "g": "K", "h": "x", "i": "5", "j": "T", "k": "-",
        "l": "2", "m": "z", "n": "S", "o": "Z", "p": "1", "q": "V", "r": "v",
        "s": "j", "t": "Q", "u": "7", "v": "D", "w": "w", "x": "n", "y": "L",
        "z": "e"
    }
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍

    def __init__(self):
        super(Spider, self).__init__()
        self.siteName = "七猫短剧"
        self.siteUrl = "https://api-store.qmplaylet.com"
        self.readUrl = "https://api-read.qmplaylet.com"
        self.brandName = "蝴蝶影视"
        self.brandActor = "🦋 TG群: @tvshare23"
        self.brandDirector = "🦋 蝴蝶影视"
        self.ua = self.PLAY_UA
        self.options = {}
        self._headers = None
        self._headers_at = 0.0
        self._home_items = None
        self._classes = []

    def init(self, extend=""):
        text = str(extend or "").strip()
        if text.startswith("http"):
            self.siteUrl = text.rstrip("/")
        try:
            d = self._api_index("0", 1)
            if isinstance(d, dict):
                self._classes = self._build_categories(d.get("tag_categories"))
                self._home_items = self._card_items(d.get("list"), self._card_item)
        except Exception:
            self._classes = []
            self._home_items = None
        return None

    def isVideoFormat(self, url):
        path = urlsplit(str(url or "")).path.lower()
        return path.endswith((".m3u8", ".mpd", ".mp4", ".mkv", ".flv", ".mp3", ".m4a", ".aac"))

    def manualVideoCheck(self):
        return False

    def destroy(self):
        self.options = {}
        return None

    def _decode_body(self, content, headers):
        raw = content if isinstance(content, (bytes, bytearray)) else str(content or "").encode("utf-8", "ignore")
        raw = bytes(raw)
        enc = ""
        for key, value in (headers or {}).items():
            if str(key).lower() == "content-encoding":
                enc = str(value).lower()
                break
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
        return raw.decode("utf-8", errors="ignore")

    def _md5(self, text):
        return hashlib.md5(text.encode("utf-8")).hexdigest()

    def _sign_params(self, params):
        s = ""
        for k in sorted(params.keys()):
            s += k + "=" + str(params[k])
        return self._md5(s + self.REG_KEY)

    def _app_headers(self, force=False):
        now = time.time()
        if not force and self._headers and (now - self._headers_at) * 1000 < 600000:
            return self._headers
        device = {
            "static_score": "0.8",
            "uuid": "00000000-7fc7-08dc-0000-000000000000",
            "device-id": "20250220125449b9b8cac84c2dd3d035c9052a2572f7dd0122edde3cc42a70",
            "mac": "",
            "sourceuid": "aa7de295aad621a6",
            "refresh-type": "0",
            "model": "22021211RC",
            "wlb-imei": "",
            "client-id": "aa7de295aad621a6",
            "brand": "Redmi",
            "oaid": "",
            "oaid-no-cache": "",
            "sys-ver": "12",
            "trusted-id": "",
            "phone-level": "H",
            "imei": "",
            "wlb-uid": "aa7de295aad621a6",
            "session-id": str(int(now * 1000))
        }
        enc = base64.b64encode(json.dumps(device, separators=(",", ":"), ensure_ascii=True).encode("utf-8")).decode("utf-8")
        qm = "".join(self.CHAR_MAP.get(ch, ch) for ch in enc)
        head_sign = self._md5(
            "AUTHORIZATION=" + "app-version=10001" + "application-id=com.duoduo.read" +
            "channel=unknown" + "is-white=" + "net-env=5" + "platform=android" +
            "qm-params=" + qm + "reg=" + self.REG_KEY)
        self._headers = {
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            "net-env": "5",
            "reg": "",
            "channel": "unknown",
            "is-white": "",
            "platform": "android",
            "application-id": "com.duoduo.read",
            "authorization": "",
            "app-version": "10001",
            "user-agent": "webviewversion/0",
            "qm-params": qm,
            "sign": head_sign
        }
        self._headers_at = now
        return self._headers

    def _get_data(self, url, params):
        full = url + "?" + urllib.parse.urlencode(params)
        last = None
        for attempt in range(2):
            headers = dict(self._app_headers(attempt > 0))
            headers["Accept-Encoding"] = "gzip, deflate"
            try:
                resp = self.net.req(full, {"headers": headers, "timeout": 8000, "buffer": 3})
                code = int(resp.get("code") or 0) if isinstance(resp, dict) else 0
                text = self._decode_body(resp.get("content") if isinstance(resp, dict) else "", resp.get("headers") if isinstance(resp, dict) else {})
                if 200 <= code < 300:
                    parsed = json.loads(text)
                    if isinstance(parsed, dict) and parsed.get("data") is not None:
                        return parsed["data"]
                last = ValueError("qimao http %s" % code)
            except Exception as e:
                last = e
        raise last if last else ValueError("qimao no response")


    def _brand_block(self):
        rule = ""
        for _ in range(28):
            rule += "━"
        return [
            "🦋 蝴蝶影视交流群: @tvshare23",
            "当前主站: %s" % self.siteUrl,
            rule
        ]

    def _summary_field(self, value):
        text = re.sub(r"\s+", " ", str(value or "")).strip()
        return text.replace("导演", "导·演")

    def _summary_banned(self, text):
        t = str(text or "")
        if "导演" in t:
            return True
        if "已为您解析汇聚" in t:
            return True
        if re.search(r"共\s*\d+\s*(集|部|首|个)", t):
            return True
        if re.search(r"已解析\s*\d+", t):
            return True
        if re.search(r"汇聚\s*\d+\s*个", t):
            return True
        return False

    def _build_content(self, desc, title, cat_name, source_name, vid, related_names):
        lines = self._brand_block()
        body = ""
        if desc:
            kept = []
            for raw_line in str(desc).splitlines():
                clean = re.sub(r"\s+", " ", str(raw_line or "")).strip()
                if clean and not self._summary_banned(clean):
                    kept.append(clean)
            body = self._summary_field(" ".join(kept))
            if self._summary_banned(body):
                body = ""
        if not body:
            parts = []
            title_f = self._summary_field(title)
            if title_f:
                parts.append("标题：" + title_f)
            cat_f = self._summary_field(cat_name)
            if cat_f:
                parts.append("分类：" + cat_f)
            src_f = self._summary_field(source_name)
            if src_f:
                parts.append("片源：" + src_f)
            vid_f = self._summary_field(vid)
            if vid_f:
                parts.append("编号：" + vid_f)
            names = []
            for rn in (related_names or [])[:6]:
                nf = self._summary_field(rn)
                if nf:
                    names.append(nf)
            if names:
                parts.append("相关推荐：" + "、".join(names))
            while parts and self._summary_banned(" · ".join(parts)):
                parts.pop()
            body = " · ".join(parts)
        if body:
            lines.append(body)
        return "\n".join(lines)

    def _detail_result(self, ids):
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
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        return result

    def _api_index(self, tag_id, page):
        p = {"tag_id": str(tag_id), "playlet_privacy": "1", "operation": "1"}
        if page > 1:
            p["next_id"] = str(page)
        p["sign"] = self._sign_params(p)
        return self._get_data(self.siteUrl + "/api/v1/playlet/index", p)

    def _api_search(self, keyword, page):
        p = {"extend": "", "page": str(page), "wd": keyword, "read_preference": "0", "track_id": self.TRACK_ID}
        p["sign"] = self._sign_params(p)
        return self._get_data(self.siteUrl + "/api/v1/playlet/search", p)

    def _api_info(self, did):
        p = {"playlet_id": str(did)}
        p["sign"] = self._sign_params(p)
        return self._get_data(self.readUrl + "/player/api/v1/playlet/info", p)

    def _to_int(self, v, d=0):
        try:
            return int(float(v))
        except Exception:
            return d

    def _strip_tags(self, s):
        text = re.sub(r"<[^>]+>", "", str(s if s is not None else ""))
        return re.sub(r"\s+", " ", text).strip()

    def _status_text(self, b):
        total = self._to_int(b.get("total_episode_num"), 0)
        latest = self._to_int(b.get("latest_watch_index"), 0)
        raw = ""
        if str(b.get("is_over") or "") == "1" and total > 0:
            raw = "全%s集" % total
        elif latest > 0:
            raw = "更新至%s集" % latest
        elif total > 0:
            raw = "共%s集" % total
        elif b.get("hot_value"):
            raw = str(b["hot_value"])
        return format_remarks(self.brandName, raw)

    def _card_item(self, b):
        if not isinstance(b, dict):
            return None
        pid = str(b.get("playlet_id") or b.get("id") or "")
        title = self._strip_tags(b.get("title") or b.get("name") or "")
        if not pid or not title:
            return None
        return {
            "vod_id": pid,
            "vod_name": title,
            "vod_pic": str(b.get("image_link") or b.get("cover") or ""),
            "vod_remarks": self._status_text(b),
            "style": {"type": "rect", "ratio": 0.7}
        }

    def _search_card(self, b):
        if not isinstance(b, dict):
            return None
        pid = str(b.get("id") or b.get("playlet_id") or "")
        title = self._strip_tags(b.get("title") or b.get("name") or "")
        if not pid or not title:
            return None
        raw_status = str(b.get("total_num") or b.get("hot_value") or "")
        return {
            "vod_id": pid,
            "vod_name": title,
            "vod_pic": str(b.get("image_link") or b.get("cover") or ""),
            "vod_remarks": format_remarks(self.brandName, raw_status),
            "style": {"type": "rect", "ratio": 0.7}
        }

    def _card_items(self, lst, mapper):
        out = []
        seen = set()
        for b in (lst if isinstance(lst, list) else []):
            item = mapper(b)
            if not item or item["vod_id"] in seen:
                continue
            seen.add(item["vod_id"])
            out.append(item)
        return out

    def _build_categories(self, tag_categories):
        seen = set()
        cats = []
        for g in (tag_categories if isinstance(tag_categories, list) else []):
            tags = (g or {}).get("tags") if isinstance(g, dict) else None
            for t in (tags if isinstance(tags, list) else []):
                if not isinstance(t, dict):
                    continue
                tid = str(t.get("tag_id")) if t.get("tag_id") is not None else ""
                name = str(t.get("tag_name") or "")
                if not name or tid in seen:
                    continue
                seen.add(tid)
                cats.append({"type_id": tid, "type_name": name})
        return cats

    def homeContent(self, filter):
        classes = self._classes or [{"type_id": "0", "type_name": "推荐"}]
        return {"class": classes}

    def homeVideoContent(self):
        if self._home_items is not None:
            return {"list": self._home_items}
        try:
            d = self._api_index("0", 1)
            if isinstance(d, dict):
                return {"list": self._card_items(d.get("list"), self._card_item)}
        except Exception:
            pass
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        return {"list": []}

    def _page_num(self, pg):
        try:
            page = int(pg)
        except Exception:
            page = 1
        return page if page >= 1 else 1

    def _empty(self, page):
        return {"list": [], "page": page, "pagecount": 1, "limit": self.PAGE_SIZE, "total": 0}

    def categoryContent(self, tid, pg, filter, extend):
        page = self._page_num(pg)
        try:
            d = self._api_index(str(tid or "0"), page)
        except Exception:
            return self._empty(page)
        items = self._card_items(d.get("list"), self._card_item) if isinstance(d, dict) else []
        if not items:
            return self._empty(page)
        return {"list": items, "page": page, "pagecount": page + 1, "limit": self.PAGE_SIZE, "total": 0}

    def searchContent(self, key, quick, pg="1"):
        page = self._page_num(pg)
        keyword = str(key or "").strip()
        if not keyword:
            return self._empty(page)
        try:
            d = self._api_search(keyword, page)
        except Exception:
            return self._empty(page)
        items = self._card_items(d.get("list"), self._search_card) if isinstance(d, dict) else []
        if not items:
            return self._empty(page)
        return {"list": items, "page": page, "pagecount": page + 1, "limit": self.PAGE_SIZE, "total": 0}

    def detailContent(self, ids):
        return self._detail_result(ids)

    def _detail(self, raw_id):
        did = str(raw_id or "")
        if not did:
            raise ValueError("视频 ID 为空")
        d = self._api_info(did)
        if not isinstance(d, dict):
            raise ValueError("详情数据异常")
        raw_list = list(d.get("play_list") or [])
        eps = []
        for e in raw_list:
            if isinstance(e, dict) and (e.get("video_url") or e.get("video_h265_url")):
                eps.append(e)
        eps.sort(key=lambda e: self._to_int(e.get("sort"), 0))
        if not eps:
            raise ValueError("暂无可播放线路")
        parts = []
        for e in eps:
            s = str(e.get("sort"))
            ep_name = ("第%s集" % s).replace("$", " ").replace("#", " ").strip()
            value = json.dumps({"did": did, "ep": s}, separators=(",", ":"))
            parts.append(ep_name + "$" + value)
        total = self._to_int(d.get("total_episode_num"), 0)
        latest = self._to_int(d.get("latest_watch_index"), 0)
        status_parts = []
        if str(d.get("is_over") or "") == "1" and total > 0:
            status_parts.append("全%s集" % total)
        elif latest > 0:
            status_parts.append("更新至%s集" % latest)
        elif total > 0:
            status_parts.append("共%s集" % total)
        if total > 0 and len(eps) < total:
            status_parts.append("可播%s集" % len(eps))
        genres = []
        for t in re.split(r"[,，、/|]", str(d.get("tags") or "")):
            t = t.strip()
            if t:
                genres.append(t)
        title = self._strip_tags(d.get("title") or "") or did
        intro = str(d.get("intro") or "")
        cover = str(d.get("image_link") or "")
        vod = {
            "vod_id": did,
            "vod_name": title,
            "vod_pic": cover,
            "vod_bg": cover,
            "vod_background": cover,
            "vod_banner": cover,
            "vod_actor": self.brandActor,
            "vod_director": self.brandDirector,
            "vod_remarks": format_remarks(self.brandName, " · ".join(status_parts)),
            "vod_content": self._build_content(intro, title, "、".join(genres) if genres else "短剧", "🦋 蝴蝶专线", did, []),
            "vod_play_from": "🦋 蝴蝶专线",
            "vod_play_url": "#".join(parts),
            "type_name": "·".join(genres) if genres else "短剧",
            "vod_year": "",
            "vod_area": ""
        }
        return {"list": [vod]}

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        text = str(id or "")
        did = ""
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        ep = ""
        try:
            parsed = json.loads(text)
            if isinstance(parsed, dict):
                did = str(parsed.get("did") or "")
                ep = str(parsed.get("ep") or "")
        except Exception:
            pass
        empty = {"parse": 0, "url": ""}
        if not did or not ep:
            return empty
        try:
            d = self._api_info(did)
        except Exception:
            return empty
        play_list = (d or {}).get("play_list") if isinstance(d, dict) else None
        hit = None
        for e in (play_list if isinstance(play_list, list) else []):
            if isinstance(e, dict) and str(e.get("sort")) == ep:
                hit = e
                break
        if not hit:
            return empty
        url = str(hit.get("video_url") or hit.get("video_h265_url") or "")
        if not url:
            return empty
        result = {"parse": 0, "url": url, "header": {"User-Agent": self.PLAY_UA}}
        path = url.split("?", 1)[0].lower()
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
