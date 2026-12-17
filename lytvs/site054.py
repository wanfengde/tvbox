# 西饭短剧 FongMi 爬虫 v1.1.0（Rocky，2026-12-02）
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
import re
import json
import gzip
import zlib
import time
import urllib.parse
from urllib.parse import quote, urlsplit, urljoin

from base.spider import Spider as BaseSpider

TIMEOUT_MS = 8000
PAGE_SIZE = 30


def format_remarks(brand="蝴蝶影视", meta=""):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    if clean_meta:
        return "%s | %s" % (brand, clean_meta)
    return brand


class Spider(BaseSpider):
    UA = "okhttp/4.10.0"
    AREAS = [
        ("都市", "68@都市"),
        ("青春", "68@青春"),
        ("现代言情", "81@现代言情"),
        ("豪门", "81@豪门"),
        ("大女主", "80@大女主"),
        ("逆袭", "79@逆袭"),
        ("打脸虐渣", "79@打脸虐渣"),
        ("穿越", "81@穿越"),
    ]
    COUNT_RE = re.compile(r"共\s*\d+\s*(集|首|部|个|条|话|片段)|解析汇聚")

    def __init__(self):
        super(Spider, self).__init__()
        self.siteName = "西饭短剧"
        self.siteUrl = "https://xifan-api-cn.youlishipin.com"
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        self.brandName = "蝴蝶影视"
        self.brandActor = "🦋 TG群: @tvshare23"
        self.brandDirector = "🦋 蝴蝶影视"
        self.lineName = "🦋 蝴蝶专线"
        self.posterRatio = 0.75
        self.ua = self.UA
        self.options = {}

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
        return None

    def _get_json(self, url):
        headers = {
            "User-Agent": self.UA,
            "Content-Type": "application/json",
            "Accept": "application/json",
            "Accept-Encoding": "gzip, deflate",
        }
        last = None
        for attempt in range(2):
            try:
                resp = self.net.req(url, {"headers": headers, "timeout": TIMEOUT_MS, "buffer": 3})
            except Exception as e:
                last = e
                continue
            if resp.get("error"):
                last = RuntimeError(str(resp.get("error")))
                continue
            if resp.get("code") != 200:
                last = ValueError("xifan-west http %s" % resp.get("code"))
                continue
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
                last = ValueError("xifan-west decode failed")
                continue
            try:
                parsed = json.loads(raw.decode("utf-8", errors="ignore"))
            except Exception as e:
                last = e
                continue
            if isinstance(parsed, dict):
                return parsed
            return {}
        raise last if last else ValueError("xifan-west request failed")

    def _to_item(self, dj):
        if not isinstance(dj, dict) or dj.get("duanjuId") is None:
            return None
        did = str(dj["duanjuId"])
        source = str(dj.get("source") or "")
        return {
            "vod_id": did + "#" + source,
            "vod_name": str(dj.get("title") or did),
            "vod_pic": str(dj.get("coverImageUrl") or ""),
            "vod_remarks": format_remarks(self.brandName, "推荐"),
            "style": {"type": "rect", "ratio": self.posterRatio},
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        }

    def _collect(self, res):
        out = []
        seen = set()
        elements = ((res.get("result") or {}).get("elements")) if isinstance(res, dict) else None
        for soup in (elements if isinstance(elements, list) else []):
            if not isinstance(soup, dict):
                continue
            for vod in (soup.get("contents") if isinstance(soup.get("contents"), list) else []):
                item = self._to_item((vod or {}).get("duanjuVo") if isinstance(vod, dict) else None)
                if item and item["vod_id"] not in seen:
                    seen.add(item["vod_id"])
                    out.append(item)
        return out

    def _has_more(self, res, items):
        result = res.get("result") if isinstance(res, dict) else None
        if isinstance(result, dict) and isinstance(result.get("hasMore"), bool):
            return result["hasMore"]
        return bool(items)

    def _list_by_area(self, area, page):
        parts = str(area or "68@都市").split("@")
        type_id = parts[0] or "68"
        type_name = parts[1] if len(parts) > 1 and parts[1] else "都市"
        offset = (page - 1) * PAGE_SIZE
        query = "&".join([
            "reqType=aggregationPage",
            "offset=" + str(offset),
            "categoryId=" + quote(type_id, safe=""),
            "quickEngineVersion=-1",
            "scene=",
            "categoryNames=" + quote(type_name, safe=""),
            "categoryVersion=1",
            "density=1.5",
            "pageID=page_theater",
            "version=2001001",
            "androidVersionCode=28",
            "requestId=" + str(int(time.time())) + "aa498144140ef297",
            "appId=drama",
            "teenMode=false",
            "userBaseMode=false",
        ])
        res = self._get_json(self.siteUrl + "/xifan/drama/portalPage?" + query)
        items = self._collect(res)
        return items, self._has_more(res, items)

    def homeContent(self, filter):
        result = {"class": [{"type_id": "xifan", "type_name": "西饭短剧"}]}
        if filter:
            values = []
            for name, value in self.AREAS:
                values.append({"n": name, "v": value})
            result["filters"] = {"xifan": [{"key": "area", "name": "分类", "init": "68@都市", "value": values}]}
        return result

    def homeVideoContent(self):
        try:
            items, _has_more = self._list_by_area("68@都市", 1)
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
        area = "68@都市"
        if isinstance(extend, dict) and extend.get("area"):
            area = str(extend["area"])
        try:
            items, has_more = self._list_by_area(area, page)
        except Exception:
            return self._empty(page)
        if not items:
            return self._empty(page)
        pagecount = page + 1 if has_more else page
        return {"list": items, "page": page, "pagecount": pagecount, "limit": PAGE_SIZE, "total": 0}

    def searchContent(self, key, quick, pg="1"):
        page = self._page_num(pg)
        keyword = str(key or "").strip()
        if not keyword:
            return self._empty(page)
        query = "&".join([
            "keyword=" + quote(keyword, safe="") + "84",
            "pageIndex=" + str(page),
            "version=2001001",
            "androidVersionCode=28",
            "requestId=" + str(int(time.time())) + "ea3a14bc0317d76f",
            "appId=drama",
            "teenMode=false",
            "userBaseMode=false",
        ])
        try:
            res = self._get_json(self.siteUrl + "/xifan/search/getSearchList?" + query)
            items = self._collect(res)
        except Exception:
            return self._empty(page)
        for item in items:
            item["vod_name"] = item["vod_name"].replace("<tag>", "").replace("</tag>", "")
        if not items:
            return self._empty(page)
        pagecount = page + 1 if self._has_more(res, items) else page
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        return {"list": items, "page": page, "pagecount": pagecount, "limit": PAGE_SIZE, "total": 0}

    def _brand_block(self):
        rule = ""
        for _ in range(28):
            rule += "━"
        return [
            "🦋 蝴蝶影视交流群: @tvshare23",
            "当前主站: %s" % self.siteUrl,
            rule,
        ]

    def _is_banned(self, text):
        value = str(text or "")
        if "导演" in value:
            return True
        return bool(self.COUNT_RE.search(value))

    def _clean_intro(self, desc):
        text = str(desc or "")
        text = re.sub(r"(?i)<br\s*/?>", "\n", text)
        text = re.sub(r"<[^>]+>", "", text)
        if re.sub(r"\s+", " ", text).strip() in ("暂无剧情简介", "暂无简介，敬请期待", "暂无简介"):
            return ""
        kept = []
        for line in re.split(r"[\r\n]+", text):
            folded = re.sub(r"\s+", " ", line).strip()
            if folded and not self._is_banned(folded):
                kept.append(folded)
        joined = re.sub(r"\s+", " ", " ".join(kept)).strip()
        if joined and not self._is_banned(joined):
            return joined
        return ""

    def _purify_value(self, value):
        text = re.sub(r"\s+", " ", str(value or "")).strip()
        return text.replace("导演", "导·演")

    def _structured_body(self, title, did, related_names):
        elements = [
            ("标题", title),
            ("分类", "短剧"),
            ("片源", self.lineName),
            ("编号", did),
        ]
        clean_names = []
        for name in related_names[:6]:
            purified = self._purify_value(name)
            if purified and not self._is_banned(purified):
                clean_names.append(purified)
        if clean_names:
            elements.append(("相关推荐", "、".join(clean_names)))
        segments = []
        for key, value in elements:
            purified = self._purify_value(value)
            if purified:
                segments.append("%s：%s" % (key, purified))
        kept = [seg for seg in " · ".join(segments).split(" · ") if seg and not self._is_banned(seg)]
        return " · ".join(kept)

    def _related_items(self, data, did, source):
        raw = data.get("recommendDuanjuInfo") if isinstance(data, dict) else None
        rows = []
        if isinstance(raw, dict):
            rows = [raw]
        elif isinstance(raw, list):
            rows = [row for row in raw if isinstance(row, dict)]
        out = []
        seen = set()
        for row in rows:
            if row.get("duanjuId") is None:
                continue
            rid = str(row["duanjuId"])
            rsource = str(row.get("source") or "")
            key = rid + "#" + rsource
            if not rid or key in seen:
                continue
            if rid == did and rsource == source:
                continue
            seen.add(key)
            out.append((rid, rsource, str(row.get("title") or rid)))
        return out

    def _detail(self, video_id):
        raw = str(video_id or "")
        did, _sep, source = raw.partition("#")
        if not did:
            raise ValueError("empty video id")
        url = (self.siteUrl + "/xifan/drama/getDuanjuInfo?duanjuId=" + quote(did, safe="") +
               "&source=" + quote(source, safe=""))
        res = self._get_json(url)
        ret_raw = res.get("ret") if isinstance(res, dict) else None
        try:
            ret = int(ret_raw) if ret_raw is not None else None
        except Exception:
            ret = -1
        if ret == 1400:
            raise ValueError("未找到该视频")
        if ret is not None and ret != 0:
            raise RuntimeError("详情接口异常：%s" % str(res.get("errmsg") or ret))
        data = res.get("result") if isinstance(res, dict) else None
        if not isinstance(data, dict):
            raise RuntimeError("详情接口异常：返回结构异常")
        title = str(data.get("title") or "")
        has_title = bool(re.sub(r"\s+", " ", title).strip())
        raw_list = data.get("episodeList") if isinstance(data.get("episodeList"), list) else []
        parts = []
        for ep in raw_list:
            if not isinstance(ep, dict) or not ep.get("playUrl"):
                continue
            try:
                idx = int(ep.get("index") or 0)
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            except Exception:
                idx = 0
            if not idx:
                idx = len(parts) + 1
            parts.append("第%s集$%s" % (idx, str(ep["playUrl"]).strip()))
        if not parts:
            if has_title:
                raise RuntimeError("详情接口异常：暂无可播放选集")
            raise ValueError("未找到该视频")
        try:
            total_count = int(data.get("total") or 0)
        except Exception:
            total_count = 0
        if not total_count:
            total_count = len(parts)
        if data.get("updateStatus") == "over":
            meta = "%s集 已完结" % total_count
        else:
            meta = "更新至%s集" % total_count
        related = self._related_items(data, did, source)
        related_names = [name for _rid, _rsource, name in related]
        body = self._clean_intro(data.get("desc") or "")
        if not body:
            body = self._structured_body(title or did, did, related_names)
        if body and self._is_banned(body):
            body = self._structured_body(title or did, did, related_names)
            if body and self._is_banned(body):
                body = ""
        content_lines = self._brand_block()
        if body:
            content_lines.append(body)
        play_from = [self.lineName]
        play_url = ["#".join(parts)]
        if related:
            rel_parts = []
            for rid, rsource, rtitle in related:
                clean_title = re.sub(r"\s+", " ", rtitle).strip().replace("$", "").replace("#", "").strip()
                if not clean_title:
                    clean_title = rid
                rel_parts.append("%s$rel:%s@%s" % (clean_title, rid, rsource))
            play_from.append("相关推荐")
            play_url.append("#".join(rel_parts))
        poster = str(data.get("coverImageUrl") or "")
        vod = {
            "vod_id": raw,
            "vod_name": title or did,
            "vod_pic": poster,
            "vod_bg": poster,
            "vod_background": poster,
            "vod_banner": poster,
            "vod_actor": self.brandActor,
            "vod_director": self.brandDirector,
            "vod_remarks": format_remarks(self.brandName, meta),
            "vod_content": "\n".join(content_lines),
            "vod_play_from": "$$$".join(play_from),
            "vod_play_url": "$$$".join(play_url),
            "type_name": "短剧",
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

    def _play_result(self, url):
        headers = {"User-Agent": self.UA}
        if not url.startswith("http"):
            return {"parse": 0, "url": "", "msg": "播放参数无效"}
        path = urlsplit(url).path.lower()
        if path.endswith((".m3u8", ".mp4", ".flv", ".ts")):
            return {"parse": 0, "url": url, "header": headers}
        try:
            resp = self.net.req(url, {"headers": headers, "timeout": TIMEOUT_MS, "redirect": 0, "buffer": 3})
        except Exception:
            return {"parse": 0, "url": url, "header": headers}
        if resp.get("error"):
            return {"parse": 0, "url": url, "header": headers}
        code = resp.get("code") or 0
        location = ""
        resp_headers = resp.get("headers") or {}
        if isinstance(resp_headers, dict):
            for key, value in resp_headers.items():
                if str(key).lower() == "location":
                    location = value[0] if isinstance(value, list) and value else str(value or "")
                    break
        if 300 <= code < 400 and location.strip():
            final_url = urljoin(url, location.strip())
            if final_url.startswith("http"):
                result = {"parse": 0, "url": final_url, "header": headers}
                final_path = urlsplit(final_url).path.lower()
                if not final_path.endswith((".m3u8", ".mp4", ".flv", ".ts")):
                    result["format"] = "hls"
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                return result
        if code == 200:
            return {"parse": 0, "url": url, "header": headers, "format": "hls"}
        return {"parse": 0, "url": url, "header": headers}

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        raw = str(id or "").strip()
        if raw.startswith("rel:"):
            rid, _sep, rsource = raw[4:].rpartition("@")
            if not rid:
                return {"parse": 0, "url": "", "msg": "播放参数无效"}
            url = (self.siteUrl + "/xifan/drama/getDuanjuInfo?duanjuId=" + quote(rid, safe="") +
                   "&source=" + quote(rsource, safe=""))
            try:
                res = self._get_json(url)
            except Exception as e:
                return {"parse": 0, "url": "", "msg": "详情接口异常：%s" % str(e)}
            data = res.get("result") if isinstance(res, dict) else None
            episodes = data.get("episodeList") if isinstance(data, dict) else None
            play_url = ""
            for ep in (episodes if isinstance(episodes, list) else []):
                if isinstance(ep, dict) and ep.get("playUrl"):
                    play_url = str(ep["playUrl"]).strip()
                    break
            if not play_url:
                return {"parse": 0, "url": "", "msg": "该视频暂无可播放选集"}
            return self._play_result(play_url)
        return self._play_result(raw)

    def action(self, action):
        return {"msg": "ok"}

    def liveContent(self, url=""):
        return ""

    def proxy(self, params):
        return [404, "text/plain; charset=utf-8", "Proxy not configured"]

# --- System Signature ---
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
