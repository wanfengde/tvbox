# 喜福短剧 FongMi 爬虫 v1.1.0（Rocky，2026-12-02）
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
import re
import json
import gzip
import zlib
import time
import hmac
import base64
import hashlib
import uuid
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


class Spider(BaseSpider):
    def __init__(self):
        super(Spider, self).__init__()
        self.siteName = "喜福短剧"
        self.siteUrl = "https://minidrama-api.contentchina.com"
        self.webUrl = "https://minidrama.contentchina.com"
        self.brandName = "蝴蝶影视"
        self.brandActor = "🦋 TG群: @tvshare23"
        self.brandDirector = "🦋 蝴蝶影视"
        self.lineName = "🦋 蝴蝶专线"
        self.posterRatio = 0.56
        self._uaApi = "Mozilla/5.0 (Windows NT 6.1; WOW64) AppleWebKit/537.36"
        self._uaVod = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        self.options = {}
        self.meta_cache = {}
        self._countPattern = re.compile(r"已为您解析汇聚|共\s*\d+\s*(集|首|部|话|片段)")
        self.classes = [
            {"type_id": "all", "type_name": "全部"},
            {"type_id": "3", "type_name": "爽剧"},
            {"type_id": "6", "type_name": "甜宠"},
            {"type_id": "5", "type_name": "逆袭"},
            {"type_id": "1", "type_name": "现代言情"},
            {"type_id": "4", "type_name": "都市"},
            {"type_id": "23", "type_name": "玄幻"},
            {"type_id": "16", "type_name": "古代言情"}
        ]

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
        return path.endswith((".m3u8", ".mpd", ".mp4", ".mkv", ".flv", ".mp3", ".m4a", ".aac"))

    def manualVideoCheck(self):
        return False

    def destroy(self):
        self.options = {}
        self.meta_cache = {}
        return None

    def _fetch(self, target_url, headers=None):
        if not target_url:
            return ""
        req_headers = {
            "User-Agent": self._uaApi,
            "Accept-Encoding": "gzip, deflate"
        }
        if headers:
            req_headers.update(headers)
        for attempt in range(2):
            try:
                resp = self.net.req(target_url, {"headers": req_headers, "timeout": TIMEOUT_MS, "buffer": 3})
            except Exception:
                if attempt == 0:
                    continue
                return ""
            if resp.get("error"):
                if attempt == 0:
                    continue
                return ""
            if not 200 <= resp.get("code", 0) < 300:
                if attempt == 0:
                    continue
                return ""
            raw = resp.get("content") or b""
            if isinstance(raw, str):
                raw = raw.encode("utf-8", "ignore")
            resp_headers = resp.get("headers") or {}
            enc = ""
            if isinstance(resp_headers, dict):
                enc = resp_headers.get("Content-Encoding") or resp_headers.get("content-encoding") or ""
            decode_failed = False
            if raw.startswith(b"\x1f\x8b") or enc == "gzip":
                try:
                    raw = gzip.decompress(raw)
                except Exception:
                    decode_failed = True
            elif enc == "deflate":
                try:
                    raw = zlib.decompress(raw)
                except Exception:
                    try:
                        raw = zlib.decompress(raw, -zlib.MAX_WBITS)
                    except Exception:
                        decode_failed = True
            if decode_failed:
                if attempt == 0:
                    continue
                return ""
            try:
                return raw.decode("utf-8")
            except Exception:
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                return raw.decode("utf-8", errors="ignore")
        return ""

    def _get_json(self, url, headers=None):
        text = self._fetch(url, headers)
        if not text:
            raise ValueError("xifu request failed")
        try:
            parsed = json.loads(text)
        except Exception:
            raise ValueError("xifu invalid json")
        if isinstance(parsed, dict):
            return parsed
        return {}

    def _to_item(self, v):
        if not isinstance(v, dict) or v.get("albumId") is None:
            return None
        aid = str(v["albumId"])
        try:
            total = int(v.get("total") or 0)
        except Exception:
            total = 0
        title = str(v.get("title") or aid).strip()
        poster = str(v.get("coverUrl") or "")
        cats = v.get("categories") if isinstance(v.get("categories"), list) else []
        cat_text = " · ".join(str(c) for c in cats)
        intro = str(v.get("introduction") or "")
        actors = []
        raw_actors = v.get("leadActor")
        if isinstance(raw_actors, list):
            for name in raw_actors:
                clean = str(name or "").strip()
                if clean:
                    actors.append(clean)
        elif raw_actors:
            clean = str(raw_actors).strip()
            if clean:
                actors.append(clean)
        self.meta_cache[aid] = {
            "total": total,
            "title": title,
            "poster": poster,
            "cats": cat_text,
            "intro": intro,
            "actors": actors
        }
        return {
            "vod_id": aid,
            "vod_name": title,
            "vod_pic": poster,
            "vod_remarks": format_remarks(self.brandName, "共%s集" % total if total else "完结"),
            "style": {"type": "rect", "ratio": self.posterRatio}
        }

    def _list_page(self, cid, page):
        url = self.siteUrl + "/web/v1/drama/list?pageSize=%s&currentPage=%s" % (PAGE_SIZE, page)
        if cid and cid != "all":
            url += "&filterCategories[]=" + quote(str(cid), safe="")
        res = self._get_json(url)
        data = res.get("data") if isinstance(res, dict) else None
        arr = data.get("data") if isinstance(data, dict) else None
        pagination = data.get("pagination") if isinstance(data, dict) else None
        if not isinstance(pagination, dict):
            pagination = {}
        out = []
        seen = set()
        for v in (arr if isinstance(arr, list) else []):
            item = self._to_item(v)
            if item and item["vod_id"] not in seen:
                seen.add(item["vod_id"])
                out.append(item)
        return out, pagination

    def homeContent(self, filter):
        return {"class": [dict(item) for item in self.classes]}

    def homeVideoContent(self):
        try:
            items, pagination = self._list_page("all", 1)
            return {"list": items}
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
        tid = str(tid or "all")
        known = False
        for item in self.classes:
            if item["type_id"] == tid:
                known = True
                break
        if not known:
            return self._empty(page)
        try:
            items, pagination = self._list_page(tid, page)
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        except Exception:
            return self._empty(page)
        if not items:
            return self._empty(page)
        try:
            total = int(pagination.get("total") or 0)
        except Exception:
            total = 0
        try:
            total_pages = int(pagination.get("totalPages") or 0)
        except Exception:
            total_pages = 0
        if total_pages >= 1:
            pagecount = total_pages if total_pages >= page else page
        else:
            pagecount = page + 1
        return {"list": items, "page": page, "pagecount": pagecount, "limit": PAGE_SIZE, "total": total}

    def searchContent(self, key, quick, pg="1"):
        return self._empty(self._page_num(pg))

    def _lookup_meta(self, aid):
        meta = self.meta_cache.get(aid)
        if meta and meta.get("total"):
            return meta
        for page in range(1, 11):
            try:
                self._list_page("all", page)
            except Exception:
                break
            meta = self.meta_cache.get(aid)
            if meta and meta.get("total"):
                return meta
        return self.meta_cache.get(aid)

    def _fold(self, value):
        text = re.sub(r"\s+", " ", str(value or "")).strip()
        return text.replace("导演", "导·演")

    def _clean_intro(self, value):
        text = re.sub(r"<[^>]+>", "", str(value or ""))
        text = text.replace("&nbsp;", " ").replace("&amp;", "&")
        text = text.replace("&quot;", '"').replace("&#39;", "'")
        kept = []
        for line in text.splitlines():
            folded = re.sub(r"\s+", " ", line).strip()
            if not folded:
                continue
            if "导演" in folded:
                continue
            if self._countPattern.search(folded):
                continue
            kept.append(folded)
        desc = re.sub(r"\s+", " ", " ".join(kept)).strip()
        if "导演" in desc or self._countPattern.search(desc):
            return ""
        return desc

    def _structured_body(self, title, cats, aid):
        parts = ["标题：%s" % self._fold(title)]
        cat_text = self._fold(cats) or "短剧"
        parts.append("分类：%s" % cat_text)
        parts.append("片源：%s" % self.lineName)
        parts.append("编号：%s" % self._fold(aid))
        line = " · ".join(parts)
        if self._countPattern.search(line):
            kept = []
            for seg in line.split(" · "):
                cleaned = self._countPattern.sub("", seg)
                cleaned = re.sub(r"\s+", " ", cleaned).strip()
                cleaned = cleaned.strip(" ·、，,")
                if not cleaned or cleaned.endswith("："):
                    continue
                kept.append(cleaned)
            line = " · ".join(kept)
        return line.replace("导演", "导·演")

    def _brand_block(self):
        rule = ""
        for _ in range(28):
            rule += "━"
        return [
            "🦋 蝴蝶影视交流群: @tvshare23",
            "当前主站: %s" % self.siteUrl,
            rule
        ]

    def _detail(self, video_id):
        aid = str(video_id or "")
        if not aid:
            raise ValueError("empty video id")
        meta = self._lookup_meta(aid)
        if not meta or not meta.get("total"):
            raise ValueError("未找到该视频")
        total = int(meta["total"])
        title = meta.get("title") or aid
        poster = meta.get("poster") or ""
        parts = []
        for i in range(1, total + 1):
            value = json.dumps({"albumId": aid, "seq": i}, separators=(",", ":"))
            ep_name = ("第%s集" % i).replace("$", "").replace("#", "")
            parts.append("%s$%s" % (ep_name, value))
        lines = self._brand_block()
        desc = self._clean_intro(meta.get("intro") or "")
        if desc:
            lines.append(desc)
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        else:
            lines.append(self._structured_body(title, meta.get("cats") or "", aid))
        actors = list(meta.get("actors") or [])
        actors.append(self.brandActor)
        vod = {
            "vod_id": aid,
            "vod_name": title,
            "vod_pic": poster,
            "vod_bg": poster,
            "vod_background": poster,
            "vod_banner": poster,
            "vod_actor": "、".join(actors),
            "vod_director": self.brandDirector,
            "vod_remarks": format_remarks(self.brandName, "共%s集" % total),
            "vod_content": "\n".join(lines),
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

    def _rfc(self, s):
        return quote(str(s), safe="-_.~")

    def _resolve_once(self, aid, seq):
        auth_url = self.siteUrl + "/web/v1/drama/play_auth?albumId=" + quote(aid, safe="")
        auth_url += "&seq=" + quote(str(seq), safe="")
        ar = self._get_json(auth_url)
        ad = (ar.get("data") or {}) if isinstance(ar, dict) else {}
        if not ad.get("vid") or not ad.get("playAuth"):
            raise ValueError("xifu play_auth missing credential")
        cred = json.loads(base64.b64decode(str(ad["playAuth"])).decode("utf-8"))
        p = {
            "Action": "GetPlayInfo",
            "Version": "2017-03-21",
            "Format": "JSON",
            "AccessKeyId": cred.get("AccessKeyId"),
            "SecurityToken": cred.get("SecurityToken"),
            "VideoId": ad["vid"],
            "AuthInfo": cred.get("AuthInfo") or "",
            "Timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "SignatureMethod": "HMAC-SHA1",
            "SignatureVersion": "1.0",
            "SignatureNonce": str(uuid.uuid4())
        }
        if cred.get("PlayConfig"):
            p["PlayConfig"] = json.dumps(cred["PlayConfig"], ensure_ascii=False, separators=(",", ":"))
        cqs = "&".join(self._rfc(k) + "=" + self._rfc(p[k]) for k in sorted(p))
        sts = "GET&%2F&" + self._rfc(cqs)
        secret = str(cred.get("AccessKeySecret") or "") + "&"
        sig_raw = hmac.new(secret.encode("utf-8"), sts.encode("utf-8"), hashlib.sha1).digest()
        sig = base64.b64encode(sig_raw).decode("utf-8")
        vod_host = "https://vod." + str(cred.get("Region") or "cn-shanghai") + ".aliyuncs.com/"
        fu = vod_host + "?" + cqs + "&Signature=" + self._rfc(sig)
        vod_headers = {
            "Accept": "*/*",
            "Origin": self.webUrl,
            "Referer": self.webUrl + "/",
            "User-Agent": self._uaVod
        }
        vr = self._get_json(fu, vod_headers)
        infos = (((vr or {}).get("PlayInfoList") or {}).get("PlayInfo")) or []
        if not infos:
            raise ValueError("xifu no PlayInfo")
        best = None
        best_size = -1
        for inf in infos:
            if not isinstance(inf, dict):
                continue
            try:
                sz = int(inf.get("Size") or 0)
            except Exception:
                sz = 0
            if sz > best_size:
                best_size = sz
                best = inf
        url = str((best or {}).get("PlayURL") or "")
        if not url:
            raise ValueError("xifu empty PlayURL")
        return url

    def playerContent(self, flag, id, vipFlags):
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        if not isinstance(vipFlags, list):
            vipFlags = []
        text = str(id or "")
        aid = ""
        seq = 0
        try:
            parsed = json.loads(text)
            if isinstance(parsed, dict):
                aid = str(parsed.get("albumId") or "")
                seq = int(parsed.get("seq") or 0)
        except Exception:
            pass
        if not aid or not seq:
            return {"parse": 0, "url": "", "msg": "播放参数无效"}
        try:
            url = self._resolve_once(aid, seq)
        except Exception:
            return {"parse": 0, "url": "", "msg": "播放地址解析失败"}
        headers = {
            "User-Agent": self._uaVod,
            "Referer": self.webUrl + "/"
        }
        low = url.lower()
        if ".m3u8" in low or ".mp4" in low or ".flv" in low or ".mkv" in low or ".mpd" in low:
            return {"parse": 0, "url": url, "header": headers}
        if url.startswith("http") and ".html" not in low:
            return {"parse": 0, "url": url, "header": headers, "format": "hls"}
        return {"parse": 1, "playUrl": "", "url": url, "header": headers}

    def action(self, action):
        return {"msg": "ok"}

    def liveContent(self, url=""):
        return ""

    def proxy(self, params):
        return [404, "text/plain; charset=utf-8", "Proxy not configured"]

# --- System Signature ---
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
