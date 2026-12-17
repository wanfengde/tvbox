# 星星短剧 FongMi 爬虫 v1.1.0（Rocky，2026-12-02）
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
import re
import json
import gzip
import zlib
import urllib.parse
from urllib.parse import urlsplit

from base.spider import Spider as BaseSpider

TIMEOUT_MS = 8000
PAGE_SIZE = 20


def format_remarks(brand="蝴蝶影视", meta=""):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    if clean_meta:
        return "%s | %s" % (brand, clean_meta)
    return brand


class Spider(BaseSpider):
    UA = "Mozilla/5.0 (Windows NT 6.1; WOW64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/50.0.2661.87 Safari/537.36"
    TOKEN = "202509271001001446030204698626"
    BASE_PARAMS = {
        "productId": "2a8c14d1-72e7-498b-af23-381028eb47c0",
        "vestId": "2be070e0-c824-4d0e-a67a-8f688890cadb",
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        "channel": "oppo19",
        "osType": "android",
        "version": "20",
        "token": TOKEN
    }
    AREAS = [("甜宠", "1287"), ("逆袭", "1288"), ("热血", "1289"), ("现代", "1290"), ("古代", "1291")]

    def __init__(self):
        super(Spider, self).__init__()
        self.siteName = "星星短剧"
        self.siteUrl = "http://read.api.duodutek.com"
        self.brandName = "蝴蝶影视"
        self.brandActor = "🦋 TG群: @tvshare23"
        self.brandDirector = "🦋 蝴蝶影视"
        self.lineName = "🦋 蝴蝶星星专线"
        self.ua = self.UA
        self.options = {}
        self.meta_cache = {}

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
                except Exception:
                    pass
        return raw.decode("utf-8", errors="ignore")

    def _get_json(self, url):
        headers = {
            "User-Agent": self.UA,
            "Accept": "application/json",
            "Accept-Encoding": "gzip, deflate"
        }
        last = None
        for attempt in range(2):
            try:
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                resp = self.net.req(url, {"headers": headers, "timeout": TIMEOUT_MS, "buffer": 3, "cookie": True})
            except Exception as e:
                last = e
                continue
            if resp.get("error"):
                last = ValueError(str(resp.get("error")))
                continue
            if resp.get("code", 0) != 200:
                last = ValueError("xingxing http %s" % resp.get("code", 0))
                continue
            try:
                parsed = json.loads(self._decode_body(resp))
            except Exception as e:
                last = e
                continue
            if isinstance(parsed, dict):
                return parsed
            return {}
        raise last if last else ValueError("xingxing request failed")

    def _heat_text(self, heat):
        if isinstance(heat, float) and heat.is_integer():
            return str(int(heat))
        if heat is None:
            return "0"
        return str(heat)

    def _list_by_area(self, area, page):
        p = dict(self.BASE_PARAMS)
        p["resourceId"] = str(area or "1287")
        p["pageNum"] = str(page)
        p["pageSize"] = "20"
        res = self._get_json(self.siteUrl + "/novel-api/app/pageModel/getResourceById?" + urllib.parse.urlencode(p))
        arr = ((res.get("data") or {}).get("datalist")) if isinstance(res, dict) else None
        out = []
        seen = set()
        for vod in (arr if isinstance(arr, list) else []):
            if not isinstance(vod, dict) or vod.get("id") is None:
                continue
            bid = str(vod["id"])
            if bid in seen:
                continue
            seen.add(bid)
            title = str(vod.get("name") or bid)
            poster = str(vod.get("icon") or "")
            intro = str(vod.get("introduction") or "")
            self.meta_cache[bid] = {"title": title, "poster": poster, "intro": intro}
            out.append({
                "vod_id": bid,
                "vod_name": title,
                "vod_pic": poster,
                "vod_remarks": format_remarks(self.brandName, "%s万播" % self._heat_text(vod.get("heat"))),
                "style": {"type": "rect", "ratio": 0.56}
            })
        return out

    def homeContent(self, filter):
        result = {"class": [{"type_id": "xingxing", "type_name": "星星短剧"}]}
        if filter:
            values = []
            for name, value in self.AREAS:
                values.append({"n": name, "v": value})
            result["filters"] = {"xingxing": [{"key": "area", "name": "分类", "init": "1287", "value": values}]}
        return result

    def homeVideoContent(self):
        try:
            return {"list": self._list_by_area("1287", 1)}
        except Exception:
            return {"list": []}

    def _page_num(self, pg):
        try:
            page = int(pg)
        except Exception:
            page = 1
        return page if page >= 1 else 1
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍

    def _empty(self, page):
        return {"list": [], "page": page, "pagecount": 1, "limit": PAGE_SIZE, "total": 0}

    def categoryContent(self, tid, pg, filter, extend):
        page = self._page_num(pg)
        area = "1287"
        if isinstance(extend, dict) and extend.get("area"):
            area = str(extend["area"])
        try:
            items = self._list_by_area(area, page)
        except Exception:
            return self._empty(page)
        if not items:
            return self._empty(page)
        return {"list": items, "page": page, "pagecount": page + 1, "limit": PAGE_SIZE, "total": 0}

    def searchContent(self, key, quick, pg="1"):
        return self._empty(self._page_num(pg))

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
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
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
        book_id = str(video_id or "")
        if not book_id:
            raise ValueError("empty video id")
        p = dict(self.BASE_PARAMS)
        p["bookId"] = book_id
        res = self._get_json(self.siteUrl + "/novel-api/basedata/book/getChapterList?" + urllib.parse.urlencode(p))
        chapters = res.get("data") if isinstance(res, dict) else None
        parts = []
        for ch in (chapters if isinstance(chapters, list) else []):
            u = ""
            try:
                u = ch["shortPlayList"][0]["chapterShortPlayVoList"][0]["shortPlayUrl"] or ""
            except Exception:
                u = ""
            if not u:
                continue
            n = len(parts) + 1
            parts.append("第%s集$%s" % (n, str(u)))
        if not parts:
            raise ValueError("未找到该短剧或暂无可播放集数")
        meta = self.meta_cache.get(book_id) or {}
        title = meta.get("title") or book_id
        poster = meta.get("poster") or ""
        intro = str(meta.get("intro") or "")
        structured = [
            "标题：%s" % title,
            "分类：短剧",
            "片源：%s" % self.lineName,
            "编号：%s" % book_id
        ]
        vod = {
            "vod_id": book_id,
            "vod_name": title,
            "vod_pic": poster,
            "vod_bg": poster,
            "vod_background": poster,
            "vod_banner": poster,
            "vod_actor": self.brandActor,
            "vod_director": self.brandDirector,
            "vod_remarks": format_remarks(self.brandName, "共%s集" % len(parts)),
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
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        result["list"] = merged
        return result

    def _play_result(self, url, headers):
        result = {"parse": 0, "url": url, "header": headers}
        path = urlsplit(str(url or "")).path.lower()
        if not path.endswith((".m3u8", ".mp4", ".flv", ".ts")):
            result["format"] = "hls"
        return result

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        url = str(id or "")
        if not url.startswith("http"):
            return {"parse": 0, "url": "", "msg": "播放参数无效"}
        return self._play_result(url, {"User-Agent": self.UA})

    def action(self, action):
        return {"msg": "ok"}

    def liveContent(self, url=""):
        return ""

    def proxy(self, params):
        return [404, "text/plain; charset=utf-8", "Proxy not configured"]

# --- System Signature ---
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
