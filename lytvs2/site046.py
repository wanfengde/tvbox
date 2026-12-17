# 西瓜影视 FongMi 爬虫 v1.0.0（Ember，2026-12-10）
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
import re
import json
import gzip
import zlib
import urllib.parse

TIMEOUT_MS = 8000
PAGE_SIZE = 20
DESKTOP_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)

CATS = [
    ("movie", "电影"),
    ("drama", "电视剧"),
    ("anime", "动漫"),
    ("variety", "综艺"),
    ("cn-drama", "国产剧"),
    ("us-drama", "美剧"),
    ("jp-drama", "日剧"),
    ("kr-drama", "韩剧"),
    ("th-drama", "泰剧"),
    ("latest", "最近更新"),
    ("hot", "热门"),
]

SOURCES = [
    ("bfzy.tv", "https://bfzyapi.com/api.php/provide/vod"),
    ("jszyapi.com", "https://jszyapi.com/api.php/provide/vod"),
    ("360zy.com", "https://360zy.com/api.php/provide/vod"),
    ("wujinzy.com", "https://wujinzy.com/api.php/provide/vod"),
    ("www.moduzy.net", "https://www.moduzy.net/api.php/provide/vod"),
]

PRIMARY_SOURCES = 3

SOURCE_NAMES = {
    "bfzy.tv": "暴风资源",
    "jszyapi.com": "极速资源",
    "wujinzy.com": "无尽资源",
    "360zy.com": "360资源",
    "www.moduzy.net": "魔都资源",
}

LEAF = {
    "movie": {
        "bfzy.tv": "21",
        "jszyapi.com": "10",
        "360zy.com": "7",
        "wujinzy.com": "7",
        "www.moduzy.net": "11",
    },
    "drama": {
        "bfzy.tv": "31",
        "jszyapi.com": "3",
        "360zy.com": "14",
        "wujinzy.com": "14",
        "www.moduzy.net": "26",
    },
    "anime": {
        "bfzy.tv": "40",
        "jszyapi.com": "25",
        "360zy.com": "39",
        "wujinzy.com": "31",
        "www.moduzy.net": "1",
    },
    "variety": {
        "bfzy.tv": "46",
        "jszyapi.com": "32",
        "360zy.com": "35",
        "wujinzy.com": "26",
        "www.moduzy.net": "34",
    },
    "cn-drama": {
        "bfzy.tv": "31",
        "jszyapi.com": "20",
        "wujinzy.com": "13",
        "360zy.com": "13",
        "www.moduzy.net": "26",
    },
    "us-drama": {
        "bfzy.tv": "32",
        "jszyapi.com": "3",
        "wujinzy.com": "16",
        "360zy.com": "16",
        "www.moduzy.net": "29",
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
    },
    "jp-drama": {
        "bfzy.tv": "36",
        "jszyapi.com": "6",
        "wujinzy.com": "23",
        "360zy.com": "31",
        "www.moduzy.net": "31",
    },
    "kr-drama": {
        "bfzy.tv": "34",
        "jszyapi.com": "5",
        "wujinzy.com": "22",
        "360zy.com": "15",
        "www.moduzy.net": "28",
    },
    "th-drama": {
        "bfzy.tv": "38",
        "jszyapi.com": "7",
        "wujinzy.com": "37",
        "360zy.com": "33",
        "www.moduzy.net": "33",
    },
}

BY_OPTS = [
    ("", "最新上线"),
    ("hits", "人气热度"),
    ("score", "口碑评分"),
]

AREAS = [
    "大陆",
    "香港",
    "台湾",
    "美国",
    "日本",
    "韩国",
    "泰国",
    "英国",
    "欧美",
]

YEARS = [
    "2026",
    "2025",
    "2024",
    "2023",
    "2022",
    "2021",
    "2020",
    "2019",
    "2018",
]

BRAND_REMARKS = "蝴蝶影视"
BRAND_DIRECTOR = "🦋 蝴蝶影视"
BRAND_ACTOR = "🦋 TG群: @tvshare23"


try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        pass


def format_remarks(*parts):
    out = []
    for part in parts:
        if not part:
            continue
        text = str(part).strip()
        if not text:
            continue
        out.append(text)
    if not out:
        return BRAND_REMARKS
    if BRAND_REMARKS not in out[0]:
        out.insert(0, BRAND_REMARKS)
    return " | ".join(out)


class Spider(BaseSpider):
    def __init__(self):
        super(Spider, self).__init__()
        self.siteUrl = "https://www.kanmovie.com.cn"
        self.siteName = "西瓜影视"
        self._ua = DESKTOP_UA
        self.brandRemarks = BRAND_REMARKS
        self.brandDirector = BRAND_DIRECTOR
        self.brandActor = BRAND_ACTOR
        self.options = {}

    def init(self, extend=""):
        if isinstance(extend, dict):
            self.options = extend
        elif isinstance(extend, str) and extend.strip():
            try:
                parsed = json.loads(extend)
                if isinstance(parsed, dict):
                    self.options = parsed
            except Exception:
                self.options = {}
        host = str(self.options.get("host", "")).strip().rstrip("/")
        if host.startswith("http://") or host.startswith("https://"):
            self.siteUrl = host
        return None

    def _full_url(self, url):
        if not url:
            return ""
        return urllib.parse.urljoin(self.siteUrl + "/", url)

    def _req_options(self, referer=""):
        headers = {
            "User-Agent": self._ua,
            "Accept": (
                "application/json, text/html, */*"
            ),
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Connection": "keep-alive",
        }
        if referer:
            headers["Referer"] = referer
        return {
            "headers": headers,
            "timeout": TIMEOUT_MS,
            "buffer": 3,
        }

    def _decode_response(self, resp):
        if not isinstance(resp, dict):
            return {"code": -1, "text": "", "bytes": b"", "err": "bad response"}
        if resp.get("error"):
            return {
                "code": -1,
                "text": "",
                "bytes": b"",
                "err": str(resp.get("error")),
            }
        code = resp.get("code", 0)
        raw = resp.get("content", b"")
        if isinstance(raw, str):
            raw = raw.encode("utf-8")
        headers_out = resp.get("headers") or {}
        enc = ""
        if isinstance(headers_out, dict):
            enc = headers_out.get("Content-Encoding", "") or ""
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
        try:
            text = raw.decode("utf-8")
        except Exception:
            text = raw.decode("latin1", errors="ignore")
        err = "" if 200 <= code < 300 else "HTTP %s" % code
        return {"code": code, "text": text, "bytes": raw, "err": err}

    def _fetch(self, url, referer="", follow=True, timeout_ms=None):
        target_url = str(url or "")
        if target_url.startswith("//"):
            target_url = "https:" + target_url
        elif target_url.startswith("/"):
            target_url = self.siteUrl + target_url
        options = self._req_options(referer)
        if timeout_ms:
            options["timeout"] = timeout_ms
        if not follow:
            options["redirect"] = 0
        last_err = ""
        for attempt in range(2):
            try:
                resp = self.net.req(target_url, options)
            except Exception as e:
                last_err = str(e)
                if attempt == 0:
                    continue
                return {"code": -1, "text": "", "bytes": b"", "err": last_err}
            decoded = self._decode_response(resp)
            if decoded.get("code", 0) == -1:
                last_err = decoded.get("err", "")
                if attempt == 0:
                    continue
                return decoded
            code = decoded.get("code", 0)
            if code in (451, 403, 429) and attempt == 0:
                continue
            return decoded
        return {"code": -1, "text": "", "bytes": b"", "err": last_err}

    def _api_proxy(self, target):
        return (
            self.siteUrl
            + "/api-proxy?url="
            + urllib.parse.quote(str(target), safe="")
        )

    def _image_url(self, pic):
        raw = str(pic or "").strip()
        if not raw:
            return ""
        if "#" in raw:
            raw = raw.split("#", 1)[0]
        if raw.startswith("/api/image"):
            return self.siteUrl + raw
        if raw.startswith("/"):
            return self.siteUrl + raw
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        if raw.startswith("http://") or raw.startswith("https://"):
            return (
                self.siteUrl
                + "/api/image?url="
                + urllib.parse.quote(raw, safe="")
                + "&w=480"
            )
        return self.siteUrl + "/" + raw

    def _pic_url(self, url):
        if not url:
            return ""
        try:
            return self.proxyUrl({"type": "img", "url": url})
        except Exception:
            return url

    def _page_result(self, items, page, pagecount=None, total=None):
        if not items:
            return {
                "list": [],
                "page": page,
                "pagecount": 1,
                "limit": PAGE_SIZE,
                "total": 0,
            }
        if not pagecount:
            if len(items) >= PAGE_SIZE:
                pagecount = page + 1
            else:
                pagecount = page
        result = {
            "list": items,
            "page": page,
            "pagecount": pagecount,
            "limit": PAGE_SIZE,
        }
        if total:
            result["total"] = total
        return result

    def _videolist(self, api, params, page):
        query = dict(params)
        query["ac"] = "videolist"
        query["pg"] = str(page)
        target = api + "?" + urllib.parse.urlencode(query)
        res = self._fetch(self._api_proxy(target), referer=self.siteUrl + "/")
        code = res.get("code", 0)
        if code == -1:
            raise RuntimeError("列表请求失败：" + str(res.get("err") or "网络错误"))
        if not 200 <= code < 300:
            raise RuntimeError("列表暂时不可用（HTTP %s）" % code)
        try:
            data = json.loads(res.get("text", ""))
        except Exception:
            raise RuntimeError("列表解析失败")
        if not isinstance(data, dict) or data.get("code") != 1:
            return [], 0, 0
        items = data.get("list") or []
        total = data.get("total") or 0
        pagecount = data.get("pagecount") or 0
        try:
            total = int(total)
        except Exception:
            total = 0
        try:
            pagecount = int(pagecount)
        except Exception:
            pagecount = 0
        return items, total, pagecount

    def _videolist_batch(self, jobs, page):
        reqs = []
        for skey, api, params in jobs:
            query = dict(params)
            query["ac"] = "videolist"
            query["pg"] = str(page)
            target = api + "?" + urllib.parse.urlencode(query)
            reqs.append({
                "url": self._api_proxy(target),
                "options": self._req_options(self.siteUrl + "/"),
            })
        responses = self.net.batch(reqs, 4)
        out = []
        for idx, resp in enumerate(responses):
            skey = jobs[idx][0]
            try:
                decoded = self._decode_response(resp)
            except Exception:
                out.append((skey, [], 0, 0, False))
                continue
            if decoded.get("code", 0) != 200:
                out.append((skey, [], 0, 0, False))
                continue
            try:
                data = json.loads(decoded.get("text", ""))
            except Exception:
                out.append((skey, [], 0, 0, False))
                continue
            if not isinstance(data, dict) or data.get("code") != 1:
                out.append((skey, [], 0, 0, True))
                continue
            items = data.get("list") or []
            try:
                total = int(data.get("total") or 0)
            except Exception:
                total = 0
            try:
                pagecount = int(data.get("pagecount") or 0)
            except Exception:
                pagecount = 0
            out.append((skey, items, total, pagecount, True))
        return out

    def _batch_or_sequential(self, jobs, page):
        try:
            return self._videolist_batch(jobs, page)
        except Exception:
            results = []
            for skey, api, params in jobs:
                try:
                    items, total, pc = self._videolist(api, params, page)
                    results.append((skey, items, total, pc, True))
                except Exception:
                    results.append((skey, [], 0, 0, False))
            return results

    def _sort_key(self, item, by):
        if by == "hits":
            try:
                return float(item.get("vod_hits") or 0)
            except Exception:
                return 0.0
        if by == "score":
            try:
                return float(item.get("vod_score") or 0)
            except Exception:
                return 0.0
        return str(item.get("vod_time") or "")

    def _card_from_video(self, item, source_key=""):
        if not isinstance(item, dict):
            return None
        api_id = str(item.get("apiId") or "").strip()
        if not api_id:
            vod_id = str(item.get("vod_id") or "").strip()
            if not vod_id:
                return None
            if source_key:
                api_id = source_key + "~" + vod_id
            else:
                api_id = vod_id
        title = str(item.get("name") or item.get("vod_name") or "").strip()
        if not title:
            return None
        if "[广告" in title or "[廣告" in title:
            return None
        pic = str(item.get("pic") or item.get("vod_pic") or "").strip()
        remarks = str(item.get("remarks") or item.get("vod_remarks") or "").strip()
        card = {
            "vod_id": api_id,
            "vod_name": title,
            "vod_pic": self._pic_url(self._image_url(pic)),
            "vod_remarks": format_remarks(BRAND_REMARKS, remarks),
            "vod_year": str(item.get("year") or item.get("vod_year") or ""),
            "vod_area": str(item.get("area") or item.get("vod_area") or ""),
            "vod_class": str(item.get("typeName") or item.get("type_name") or ""),
            "style": {
                "type": "rect",
                "ratio": 0.75,
            },
        }
        return card

    def _filter_rows(self, tid):
        rows = []
        rows.append({
            "key": "by",
            "name": "排序",
            "init": "",
            "value": [
                {"n": n, "v": v} for v, n in BY_OPTS
            ],
        })
        rows.append({
            "key": "area",
            "name": "地区",
            "init": "",
            "value": [{"n": "全部", "v": ""}] + [
                {"n": a, "v": a} for a in AREAS
            ],
        })
        rows.append({
            "key": "year",
            "name": "年份",
            "init": "",
            "value": [{"n": "全部", "v": ""}] + [
                {"n": y, "v": y} for y in YEARS
            ],
        })
        return rows

    def homeContent(self, filter):
        result = {
            "class": [
                {"type_id": cid, "type_name": name} for cid, name in CATS
            ],
        }
        if filter:
            filters = {}
            for cid, _name in CATS:
                filters[cid] = self._filter_rows(cid)
            result["filters"] = filters
        return result

    def homeVideoContent(self):
        res = self._fetch(self.siteUrl + "/api/home", referer=self.siteUrl + "/")
        code = res.get("code", 0)
        if code == -1:
            raise RuntimeError("首页请求失败：" + str(res.get("err") or "网络错误"))
        if not 200 <= code < 300:
            raise RuntimeError("首页暂时不可用（HTTP %s）" % code)
        try:
            data = json.loads(res.get("text", ""))
        except Exception:
            raise RuntimeError("首页解析失败")
        videos = data.get("videos") or []
        cards = []
        for item in videos:
            card = self._card_from_video(item)
            if card:
                cards.append(card)
            if len(cards) >= PAGE_SIZE:
                break
        return {"list": cards}

    def categoryContent(self, tid, pg, filter, extend):
        try:
            page = int(pg)
        except Exception:
            page = 1
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        if page < 1:
            page = 1
        ext = extend if isinstance(extend, dict) else {}
        tid = str(tid or "movie")
        known = [cid for cid, _name in CATS]
        if tid not in known:
            tid = "movie"
        return self._list_category(tid, page, ext)

    def _list_category(self, tid, page, ext):
        area = str(ext.get("area") or "")
        year = str(ext.get("year") or "")
        by = str(ext.get("by") or "")
        leaf_map = None
        if tid == "latest":
            if not by:
                by = "time"
        elif tid == "hot":
            if not by:
                by = "hits"
        else:
            leaf_map = LEAF.get(tid, {})
        merged = []
        seen_ids = set()
        pagecount = 0
        any_ok = False
        groups = [SOURCES[:PRIMARY_SOURCES], SOURCES[PRIMARY_SOURCES:]]
        for group in groups:
            if len(merged) >= PAGE_SIZE:
                break
            jobs = []
            for skey, api in group:
                params = {}
                if leaf_map:
                    leaf = leaf_map.get(skey, "")
                    if leaf:
                        params["t"] = leaf
                if area:
                    params["area"] = area
                if year:
                    params["year"] = year
                if by:
                    params["by"] = by
                jobs.append((skey, api, params))
            results = self._batch_or_sequential(jobs, page)
            for skey, items, _total, pc, ok in results:
                if ok:
                    any_ok = True
                if pc and pc > pagecount:
                    pagecount = pc
                for item in items:
                    card = self._card_from_video(item, skey)
                    if not card:
                        continue
                    if card["vod_id"] in seen_ids:
                        continue
                    seen_ids.add(card["vod_id"])
                    merged.append((item, card))
        if not any_ok:
            raise RuntimeError("列表请求失败")
        merged.sort(key=lambda pair: self._sort_key(pair[0], by), reverse=True)
        cards = [card for _item, card in merged[:PAGE_SIZE]]
        if not pagecount:
            if len(cards) >= PAGE_SIZE:
                pagecount = page + 1
            else:
                pagecount = page
        return self._page_result(cards, page, pagecount=pagecount)

    def searchContent(self, key, quick, pg="1"):
        try:
            page = int(pg)
        except Exception:
            page = 1
        if page < 1:
            page = 1
        keyword = str(key or "").strip()
        if not keyword:
            return self._page_result([], page)
        lowered = keyword.lower()
        merged = []
        seen_ids = set()
        pagecount = 0
        any_ok = False
        groups = [SOURCES[:PRIMARY_SOURCES], SOURCES[PRIMARY_SOURCES:]]
        for group_idx, group in enumerate(groups):
            if len(merged) >= PAGE_SIZE:
                break
            if group_idx > 0 and len(merged) >= 5:
                break
            jobs = []
            for skey, api in group:
                jobs.append((skey, api, {"wd": keyword}))
            results = self._batch_or_sequential(jobs, page)
            for skey, items, _total, pc, ok in results:
                if ok:
                    any_ok = True
                if pc and pc > pagecount:
                    pagecount = pc
                for item in items:
                    title = str(item.get("vod_name") or item.get("name") or "")
                    if lowered not in title.lower():
                        continue
                    card = self._card_from_video(item, skey)
                    if not card:
                        continue
                    if card["vod_id"] in seen_ids:
                        continue
                    seen_ids.add(card["vod_id"])
                    merged.append(card)
        if not any_ok:
            raise RuntimeError("搜索请求失败")
        cards = merged[:PAGE_SIZE]
        if not pagecount:
            if len(cards) >= PAGE_SIZE:
                pagecount = page + 1
            else:
                pagecount = page
        return self._page_result(cards, page, pagecount=pagecount)

    def detailContent(self, ids):
        if not ids:
            return {"list": []}
        try:
            home_videos = self._home_videos()
        except Exception:
            home_videos = []
        try:
            responses = []
            for video_id in ids:
                responses.append(self._detail(video_id, home_videos))
        except Exception as e:
            return {"list": [], "msg": str(e)}
        return {"list": [item for response in responses for item in response["list"]]}

    def _home_videos(self):
        res = self._fetch(self.siteUrl + "/api/home", referer=self.siteUrl + "/")
        code = res.get("code", 0)
        if code == -1 or not 200 <= code < 300:
            return []
        try:
            data = json.loads(res.get("text", ""))
        except Exception:
            return []
        videos = data.get("videos")
        if not isinstance(videos, list):
            return []
        return videos

    def _upstream_detail(self, source_key, vod_id):
        apis = dict(SOURCES)
        api = apis.get(source_key, "")
        if not api:
            return None
        target = (
            api
            + "?ac=detail&ids="
            + urllib.parse.quote(str(vod_id), safe="")
        )
        res = self._fetch(self._api_proxy(target), referer=self.siteUrl + "/")
        if res.get("code", 0) != 200:
            return None
        try:
            data = json.loads(res.get("text", ""))
        except Exception:
            return None
        if not isinstance(data, dict) or data.get("code") != 1:
            return None
        items = data.get("list") or []
        if not items or not isinstance(items[0], dict):
            return None
        return items[0]

    def _normalize_upstream(self, up, source_key, vid):
        name = str(up.get("vod_name") or "").strip()
        if not name:
            return None
        content = str(up.get("vod_content") or "").strip()
        if content in ("暂无简介", "暂无介绍", "无"):
            content = ""
        video = {
            "apiId": vid,
            "sourceKey": source_key,
            "sourceName": SOURCE_NAMES.get(source_key, source_key),
            "vodId": str(up.get("vod_id") or ""),
            "name": name,
            "pic": str(up.get("vod_pic") or ""),
            "remarks": str(up.get("vod_remarks") or ""),
            "area": str(up.get("vod_area") or ""),
            "year": str(up.get("vod_year") or ""),
            "typeName": str(up.get("type_name") or ""),
            "class": str(up.get("vod_class") or ""),
            "actor": str(up.get("vod_actor") or ""),
            "content": content,
            "playFrom": str(up.get("vod_play_from") or ""),
            "playUrl": str(up.get("vod_play_url") or ""),
        }
        return video

    def _video_for_id(self, vid):
        try:
            return self._snapshot(vid)
        except ValueError:
            pass
        source_key, _sep, vod_id = vid.partition("~")
        up = self._upstream_detail(source_key, vod_id)
        if up is None:
            raise ValueError("未找到该影片")
        video = self._normalize_upstream(up, source_key, vid)
        if video is None:
            raise ValueError("未找到该影片")
        return video

    def _snapshot(self, api_id):
        url = (
            self.siteUrl
            + "/api/detail-snapshot?id="
            + urllib.parse.quote(str(api_id), safe="")
        )
        res = self._fetch(url, referer=self.siteUrl + "/")
        code = res.get("code", 0)
        if code == 404:
            raise ValueError("未找到该影片")
        if code == -1:
            raise RuntimeError("详情请求失败：" + str(res.get("err") or "网络错误"))
        if not 200 <= code < 300:
            raise RuntimeError("详情暂时不可用（HTTP %s）" % code)
        try:
            data = json.loads(res.get("text", ""))
        except Exception:
            raise ValueError("未找到该影片")
        video = data.get("video")
        if not isinstance(video, dict) or not video.get("name"):
            raise ValueError("未找到该影片")
        return video

    def _lines(self, name):
        url = (
            self.siteUrl
            + "/api/detail-lines?name="
            + urllib.parse.quote(str(name), safe="")
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        )
        res = self._fetch(url, referer=self.siteUrl + "/")
        code = res.get("code", 0)
        if code == -1 or not 200 <= code < 300:
            return []
        try:
            data = json.loads(res.get("text", ""))
        except Exception:
            return []
        items = data.get("items")
        if not isinstance(items, list):
            return []
        return items

    def _split_lines(self, play_from, play_url):
        froms = (play_from or "").split("$$$")
        urls = (play_url or "").split("$$$")
        out = []
        for idx, from_name in enumerate(froms):
            if idx >= len(urls):
                break
            eps = []
            for part in urls[idx].split("#"):
                if "$" not in part:
                    continue
                name, _sep, addr = part.partition("$")
                name = name.strip()
                addr = addr.strip()
                if not name or not addr:
                    continue
                eps.append((name, addr))
            if eps:
                out.append((from_name.strip(), eps))
        return out

    def _collect_lines(self, lines, seen, parsed, src_key, src_vod, prefix):
        for from_name, eps in parsed:
            key = (src_key, src_vod, from_name)
            if key in seen:
                continue
            seen.add(key)
            if prefix:
                display = prefix + " · " + from_name
            else:
                display = from_name
            lines.append((display, eps))

    def _detail(self, api_id, home_videos):
        vid = str(api_id or "").strip()
        if not vid:
            raise ValueError("未找到该影片")
        video = self._video_for_id(vid)
        title = str(video.get("name") or "").strip()
        if not title:
            raise ValueError("未找到该影片")
        type_name = str(video.get("typeName") or "").strip()
        video_year = str(video.get("year") or "")
        lines = []
        seen = set()
        items = self._lines(title)
        for item in items:
            if not isinstance(item, dict):
                continue
            item_year = str(item.get("year") or "")
            if item_year and video_year and item_year != video_year:
                continue
            parsed_item = self._split_lines(item.get("playFrom"), item.get("playUrl"))
            if not parsed_item:
                continue
            source_name = str(item.get("sourceName") or "").strip()
            self._collect_lines(
                lines,
                seen,
                parsed_item,
                str(item.get("sourceKey") or ""),
                str(item.get("vodId") or ""),
                source_name,
            )
        parsed = self._split_lines(video.get("playFrom"), video.get("playUrl"))
        self._collect_lines(
            lines,
            seen,
            parsed,
            str(video.get("sourceKey") or ""),
            str(video.get("vodId") or ""),
            "",
        )
        play_from_parts = []
        play_url_parts = []
        for idx, line in enumerate(lines):
            display, eps = line
            if idx == 0:
                display = "蝴蝶专线"
            ep_texts = []
            for ep_name, ep_url in eps:
                ep_texts.append(ep_name + "$" + ep_url)
            play_from_parts.append(display)
            play_url_parts.append("#".join(ep_texts))
        related = []
        for cand in home_videos or []:
            if not isinstance(cand, dict):
                continue
            if str(cand.get("typeName") or "") != type_name:
                continue
            if str(cand.get("apiId") or "") == str(video.get("apiId") or ""):
                continue
            if str(cand.get("name") or "") == title:
                continue
            related.append(cand)
            if len(related) >= 8:
                break
        if related:
            rel_eps = []
            for cand in related:
                rel_eps.append(
                    str(cand.get("apiId") or "")
                    + "@@@"
                    + str(cand.get("name") or "")
                )
            play_from_parts.append("相关推荐")
            play_url_parts.append("#".join(rel_eps))
        if not play_url_parts:
            raise RuntimeError("该影片暂无播放线路")
        pic = str(video.get("pic") or "").strip()
        pic_url = self._pic_url(self._image_url(pic))
        actor_raw = str(video.get("actor") or "").strip()
        actor = self.brandActor
        if actor_raw:
            actor = actor_raw + " " + self.brandActor
        summary = str(video.get("content") or "").strip()
        if len(summary) > 600:
            summary = summary[:600]
        if "导演" in summary:
            summary = ""
        brand_lines = [
            "🦋 蝴蝶影视官方交流群：@tvshare23",
            "当前主站：" + self.siteUrl,
            "━" * 28,
            "━" * 7,
        ]
        body = summary
        if not body:
            parts = [title]
            if type_name:
                parts.append("分类：" + type_name)
            parts.append("片源：" + self.siteUrl)
            parts.append("编号：" + vid)
            for cand in related[:6]:
                parts.append(str(cand.get("name") or ""))
            body = "\n".join(parts)
        vod_content = "\n".join(brand_lines) + "\n" + body
        remarks = str(video.get("remarks") or "").strip()
        vod = {
            "vod_id": vid,
            "vod_name": title,
            "vod_pic": pic_url,
            "vod_bg": pic_url,
            "vod_background": pic_url,
            "vod_banner": pic_url,
            "vod_year": video_year,
            "vod_area": str(video.get("area") or ""),
            "vod_actor": actor,
            "vod_director": self.brandDirector,
            "vod_remarks": format_remarks(BRAND_REMARKS, remarks),
            "vod_content": vod_content,
            "vod_play_from": "$$$".join(play_from_parts),
            "vod_play_url": "$$$".join(play_url_parts),
        }
        if type_name:
            vod["vod_class"] = type_name
        return {"list": [vod]}

    def _extract_media(self, text, page_url):
        body = text or ""
        m = re.search(r"const\s+vid\s*=\s*['\"]([^'\"]+)['\"]", body)
        if m:
            return m.group(1).strip()
        m = re.search(
            r"['\"](https?://[^'\"\s<>]+\.(?:m3u8|mp4)[^'\"\s<>]*)['\"]",
            body,
        )
        if m:
            return m.group(1).strip()
        m = re.search(
            r"['\"](/[^'\"\s<>]+\.(?:m3u8|mp4)[^'\"\s<>]*)['\"]",
            body,
        )
        if m:
            parts = page_url.split("/", 3)
            if len(parts) > 2:
                origin = parts[0] + "//" + parts[2]
            else:
                origin = ""
            return origin + m.group(1).strip()
        return ""

    def _resolve_playpage(self, url):
        for via_proxy in (True, False):
            if via_proxy:
                fetch_url = self._api_proxy(url)
                timeout_ms = None
            else:
                fetch_url = url
                timeout_ms = 5000
            try:
                res = self._fetch(
                    fetch_url, referer=self.siteUrl + "/", timeout_ms=timeout_ms
                )
            except Exception:
                continue
            if res.get("code", 0) != 200:
                continue
            media = self._extract_media(res.get("text", ""), url)
            if media:
                return self._resolve_media(media)
        return {"parse": 1, "url": url}

    def _resolve_media(self, url):
        target = str(url or "").strip()
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        if not target:
            return {"parse": 0, "url": "", "msg": "未找到播放地址"}
        if self.isVideoFormat(target):
            headers = {
                "User-Agent": self._ua,
                "Referer": self.siteUrl + "/",
                "Origin": self.siteUrl,
            }
            result = {
                "parse": 0,
                "url": target,
                "header": headers,
            }
            lower = target.lower()
            if (
                ".m3u8" not in lower
                and ".mp4" not in lower
                and ".mkv" not in lower
                and ".avi" not in lower
                and ".flv" not in lower
                and ".mov" not in lower
                and ".ts" not in lower
            ):
                result["format"] = "hls"
            return result
        return self._resolve_playpage(target)

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        raw = str(id or "").strip()
        if not raw:
            return {"parse": 0, "url": "", "msg": "选集编号无效"}
        if "@@@" in raw:
            api_id = raw.split("@@@", 1)[0].strip()
            try:
                video = self._video_for_id(api_id)
            except Exception:
                return {"parse": 0, "url": "", "msg": "相关影片暂无播放地址"}
            parsed = self._split_lines(video.get("playFrom"), video.get("playUrl"))
            if not parsed or not parsed[0][1]:
                return {"parse": 0, "url": "", "msg": "相关影片暂无播放地址"}
            return self._resolve_media(parsed[0][1][0][1])
        if raw.startswith("http://") or raw.startswith("https://"):
            return self._resolve_media(raw)
        return {"parse": 0, "url": "", "msg": "选集地址无效"}

    def proxy(self, params):
        ptype = str(params.get("type") or "")
        url = str(params.get("url") or "")
        if ptype != "img" or not url:
            return [404, "text/plain", b"not found"]
        res = self._fetch(url, referer=self.siteUrl + "/")
        raw = res.get("bytes", b"")
        if res.get("code", 0) != 200 or not raw:
            return [502, "text/plain", b"upstream error"]
        if len(raw) > 20 * 1024 * 1024:
            return [502, "text/plain", b"too large"]
        mime = ""
        if raw.startswith(b"\xff\xd8\xff"):
            mime = "image/jpeg"
        elif raw.startswith(b"\x89PNG"):
            mime = "image/png"
        elif raw.startswith(b"GIF8"):
            mime = "image/gif"
        elif raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
            mime = "image/webp"
        if not mime:
            return [502, "text/plain", b"bad image"]
        return [200, mime, raw]

    def isVideoFormat(self, url):
        lower = str(url or "").lower()
        for ext in (".m3u8", ".mp4", ".mkv", ".avi", ".flv", ".mov", ".ts"):
            if ext in lower:
                return True
        return False

    def manualVideoCheck(self):
        return False

    def liveContent(self, url):
        return {"list": []}

    def destroy(self):
        self.options = {}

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
