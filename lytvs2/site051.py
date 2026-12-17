# 好看短剧 FongMi 爬虫 v1.1.0（Rocky，2026-12-02）
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
import re
import json
import gzip
import zlib
import time
import urllib.parse
from urllib.parse import quote, urlsplit

from base.spider import Spider as BaseSpider

TIMEOUT_MS = 8000
PAGE_SIZE = 20
SEARCH_PAGE_SIZE = 50


def format_remarks(brand="蝴蝶影视", meta=""):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    if clean_meta:
        return "%s | %s" % (brand, clean_meta)
    return brand


class Spider(BaseSpider):
    UA_APP = "Mozilla/5.0 (Linux; Android 11; M2012K10C Build/RP1A.200720.011; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/87.0.4280.141 Mobile Safari/537.36 haokan/7.80.0.18 (Baidu; P1 11)/imoaiX_03_11_C01K2102M/1043677m/5ACDB023CFB9D64743B08E51953F7C76%7CVSAJ32AVA/1/7.80.0.18/780001/1/immersiveMode/modeV4PlusWhite/isFirstInstall/bbqMode/bbqModeV2/blackStyle/isPlaylet Talos/1.8.7"
    BAIDUCUID = "giHCu0azv80G8SfQ0avU8gaaH8jfiv86ju2MugiR2i8-k3a35avAa1_mA"
    STATIC_TAGS = [
        ("1", "热播剧"),
        ("5", "漫剧"),
        ("2", "新剧"),
        ("1001", "战神"),
        ("2001", "神豪"),
        ("1002", "神医"),
        ("1007", "甜宠"),
        ("1003", "赘婿"),
        ("2004", "穿越重生"),
        ("2005", "异能"),
        ("1006", "虐恋"),
        ("2006", "宫斗宅斗"),
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        ("2009", "玄幻"),
        ("1005", "穿越")
    ]
    QUALITY_ORDER = ["4k", "2k", "高清", "蓝光", "超清", "标清"]
    SEARCH_SCAN_PAGES = 3

    def __init__(self):
        super(Spider, self).__init__()
        self.siteName = "好看短剧"
        self.siteUrl = "https://sv.baidu.com"
        self.brandName = "蝴蝶影视"
        self.brandActor = "🦋 TG群: @tvshare23"
        self.brandDirector = "🦋 蝴蝶影视"
        self.lineName = "🦋 蝴蝶专线"
        self.ua = self.UA_APP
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

    def _api_post(self, path, body, with_cookie=False):
        headers = {
            "User-Agent": self.UA_APP,
            "Talos-Module-Name": "shortDrama",
            "Talos-Module-Version": "1.0.71.1",
            "Content-Type": "application/x-www-form-urlencoded; charset=utf-8",
            "X-Requested-With": "XMLHttpRequest",
            "Accept-Encoding": "gzip, deflate"
        }
        if with_cookie:
            headers["Cookie"] = "BAIDUCUID=" + self.BAIDUCUID
        options = {
            "method": "POST",
            "headers": headers,
            "body": body,
            "timeout": TIMEOUT_MS,
            "buffer": 3
        }
        resp = self.net.req(self.siteUrl + path, options)
        if resp.get("error"):
            raise ValueError("haokan net error")
        code = resp.get("code", 0)
        if code < 200 or code >= 300:
            raise ValueError("haokan http %s" % code)
        raw = resp.get("content") or b""
        if isinstance(raw, str):
            raw = raw.encode("utf-8", "ignore")
        resp_headers = resp.get("headers") or {}
        enc = ""
        if isinstance(resp_headers, dict):
            enc = resp_headers.get("Content-Encoding") or resp_headers.get("content-encoding") or ""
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
        text = raw.decode("utf-8", errors="ignore")
        if not text.strip():
            raise ValueError("haokan empty response")
        try:
            parsed = json.loads(text)
        except Exception:
            raise ValueError("haokan bad json")
        return parsed if isinstance(parsed, dict) else {}

    def _appui(self, key, inner, has_data):
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        body = key + "=" + quote(inner, safe="")
        j = self._api_post("/appui/api?osbranch=a0", body, False)
        data = ((j.get(key) or {}).get("data")) or {}
        if not has_data(data):
            j = self._api_post("/appui/api?osbranch=a0", body, True)
            data = ((j.get(key) or {}).get("data")) or {}
        return data

    def _feed_item(self, b):
        if not isinstance(b, dict):
            return None
        pid = str(b.get("playlet_id") or "")
        if not pid:
            return None
        meta = str(b.get("episodes_num_text") or "").strip()
        return {
            "vod_id": pid,
            "vod_name": str(b.get("playlet_title") or pid),
            "vod_pic": str(b.get("playlet_poster") or ""),
            "vod_remarks": format_remarks(self.brandName, meta),
            "style": {"type": "rect", "ratio": 0.75}
        }

    def _feed_items(self, lst):
        out = []
        for b in (lst if isinstance(lst, list) else []):
            item = self._feed_item(b)
            if item:
                out.append(item)
        return out

    def _tag_feed_page(self, tag_id, page):
        body = "tag_id=" + quote(str(tag_id), safe="") + "&rn=" + str(PAGE_SIZE) + "&pn=" + str(page)
        j = self._api_post("/haokan/ui-feed/playletTagsFeed?osbranch=a0", body, False)
        return j.get("data") or {}

    def _load_tags(self):
        try:
            j = self._api_post("/haokan/ui-feed/playletShelfFeed?osbranch=a0", "", False)
            d = j.get("data") or {}
            tags = []
            for t in (d.get("playlet_tags") if isinstance(d.get("playlet_tags"), list) else []):
                if isinstance(t, dict) and t.get("tag_id") is not None and t.get("name"):
                    tags.append((str(t["tag_id"]), str(t["name"])))
            return (tags if tags else list(self.STATIC_TAGS)), d
        except Exception:
            return list(self.STATIC_TAGS), None

    def homeContent(self, filter):
        classes = []
        for tid, name in self.STATIC_TAGS:
            classes.append({"type_id": tid, "type_name": name})
        return {"class": classes}

    def homeVideoContent(self):
        tags, shelf = self._load_tags()
        items = []
        seen = set()

        def merge(lst):
            for it in self._feed_items(lst):
                if it["vod_id"] not in seen:
                    seen.add(it["vod_id"])
                    items.append(it)

        if shelf:
            merge(shelf.get("playlet_banner"))
            merge((shelf.get("playlet_hot_rank") or {}).get("list"))
            merge((shelf.get("playlet_feed_tags") or {}).get("list"))
        if not items and tags:
            try:
                d = self._tag_feed_page(tags[0][0], 1)
                merge(d.get("list"))
            except Exception:
                pass
        return {"list": items}

    def _page_num(self, pg):
        try:
            page = int(pg)
        except Exception:
            page = 1
        return page if page >= 1 else 1

    def _empty(self, page, page_size=PAGE_SIZE):
        return {"list": [], "page": page, "pagecount": 1, "limit": page_size, "total": 0}

    def categoryContent(self, tid, pg, filter, extend):
        page = self._page_num(pg)
        try:
            d = self._tag_feed_page(str(tid or "1"), page)
        except Exception:
            return self._empty(page)
        items = self._feed_items(d.get("list"))
        if not items:
            return self._empty(page)
        pagecount = page + 1 if d.get("has_more") else page
        return {"list": items, "page": page, "pagecount": pagecount, "limit": PAGE_SIZE, "total": 0}

    def searchContent(self, key, quick, pg="1"):
        page = self._page_num(pg)
        keyword = str(key or "").strip()
        if not keyword or page > 1:
            return self._empty(page, SEARCH_PAGE_SIZE)
        tags, shelf = self._load_tags()
        pool = []
        seen = set()

        def merge(lst):
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            for it in self._feed_items(lst):
                if it["vod_id"] not in seen:
                    seen.add(it["vod_id"])
                    pool.append(it)

        if shelf:
            merge(shelf.get("playlet_banner"))
            merge((shelf.get("playlet_hot_rank") or {}).get("list"))
        for tag_id, _name in tags:
            for p in range(1, self.SEARCH_SCAN_PAGES + 1):
                try:
                    d = self._tag_feed_page(tag_id, p)
                    merge(d.get("list"))
                except Exception:
                    pass
        exact = [it for it in pool if it["vod_name"] == keyword]
        partial = [it for it in pool if it["vod_name"] != keyword and keyword in it["vod_name"]]
        combined = (exact + partial)[:SEARCH_PAGE_SIZE]
        if not combined:
            return self._empty(page, SEARCH_PAGE_SIZE)
        return {"list": combined, "page": page, "pagecount": 1, "limit": SEARCH_PAGE_SIZE, "total": 0}

    def _count_hit(self, text):
        if re.search(r"共\s*\d+\s*(集|首|部|个|条|话|片段)", text):
            return True
        if "解析汇聚" in text:
            return True
        return False

    def _bad_line(self, text):
        if "导演" in text:
            return True
        return self._count_hit(text)

    def _clean_field(self, value):
        text = re.sub(r"<[^>]+>", "", str(value or ""))
        text = text.replace("导演", "导·演")
        text = re.sub(r"\s+", " ", text).strip()
        return text

    def _brand_block(self):
        rule = ""
        for _ in range(28):
            rule += "━"
        return [
            "🦋 蝴蝶影视交流群: @tvshare23",
            "当前主站: %s" % self.siteUrl,
            rule
        ]

    def _summary_body(self, intro, title, pid, related_names):
        kept = []
        for line in str(intro or "").splitlines():
            plain = re.sub(r"<[^>]+>", "", line).strip()
            if not plain:
                continue
            if self._bad_line(plain):
                continue
            kept.append(plain)
        joined = re.sub(r"\s+", " ", " ".join(kept)).strip()
        if joined and not self._bad_line(joined):
            return joined
        segments = []
        clean_title = self._clean_field(title)
        if clean_title:
            segments.append("标题：%s" % clean_title)
        segments.append("分类：短剧")
        segments.append("片源：%s" % self.lineName)
        segments.append("编号：%s" % pid)
        clean_related = []
        for name in related_names:
            cleaned = self._clean_field(name)
            if cleaned:
                clean_related.append(cleaned)
        if clean_related:
            segments.append("相关推荐：%s" % "、".join(clean_related))
        while segments and self._bad_line(" · ".join(segments)):
            segments.pop()
        if not segments:
            return ""
        return " · ".join(segments)

    def _detail(self, video_id):
        pid = str(video_id or "")
        if not pid:
            raise ValueError("empty video id")
        cid = str(int(time.time() * 1000))
        inner = ("enable_enter_playlet=0&seek_time=0&hotspot=0&auto_show_hot_point_panel=0&type=playlet&commonlist_id=" + cid +
                 "&scene=&vid=&enable_atlas=0&mark_pn=&uk=&ctime=0&from=playlet_new&id=" + pid + "&rn=20&pn=1&direction=3")
        cdata = self._appui("video/commonlist", inner, lambda d: isinstance(d.get("results"), list) and len(d.get("results")) > 0)
        results = cdata.get("results") if isinstance(cdata.get("results"), list) else []
        first = results[0] if results and isinstance(results[0], dict) else {}
        first_vid = str(first.get("vid") or ((first.get("content") or {}).get("vid")) or "")
        d = {}
        if first_vid:
            try:
                jd = self._api_post("/haokan/ui-video/playlet/rec/detail?osbranch=a0",
                                    "vid=" + quote(first_vid, safe="") + "&playlet_id=" + quote(pid, safe=""), True)
                d = jd.get("data") or {}
            except Exception:
                d = {}
        vids = []
        if isinstance(d.get("vid_list"), list) and d.get("vid_list"):
            for v in d["vid_list"]:
                if v:
                    vids.append(str(v))
        if not vids and isinstance(d.get("results"), list):
            for x in d["results"]:
                if isinstance(x, dict):
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                    vx = str(x.get("vid") or ((x.get("content") or {}).get("vid")) or "")
                    if vx:
                        vids.append(vx)
        if not vids:
            for rx in results:
                if isinstance(rx, dict):
                    vr = str(rx.get("vid") or ((rx.get("content") or {}).get("vid")) or "")
                    if vr:
                        vids.append(vr)
        if not vids:
            raise ValueError("未找到该短剧或暂无剧集")
        parts = []
        for i, v in enumerate(vids):
            value = json.dumps({"pid": pid, "vid": v}, separators=(",", ":"))
            parts.append("第%s集$%s" % (i + 1, value))
        c0 = first.get("content") or {}
        try:
            total_eps = int(d.get("episodes_num") or 0)
        except Exception:
            total_eps = 0
        if not total_eps:
            total_eps = len(parts)
        meta_parts = []
        if d.get("hot_value"):
            meta_parts.append("%s播放" % d["hot_value"])
        if total_eps > 0:
            meta_parts.append("%s集" % total_eps)
        title = str(d.get("playlet_title") or c0.get("title") or pid)
        poster = str(d.get("playlet_poster") or c0.get("poster") or c0.get("cover_src") or "")
        related_names = []
        seen_related = set()
        for item in (d.get("playlet_list") if isinstance(d.get("playlet_list"), list) else []):
            if not isinstance(item, dict):
                continue
            rid = str(item.get("playlet_id") or "")
            rtitle = str(item.get("playlet_title") or "").strip()
            if not rtitle or rid == pid or rid in seen_related:
                continue
            seen_related.add(rid)
            related_names.append(rtitle)
            if len(related_names) >= 6:
                break
        content_lines = self._brand_block()
        body = self._summary_body(str(d.get("description") or ""), title, pid, related_names)
        if body:
            content_lines.append(body)
        vod = {
            "vod_id": pid,
            "vod_name": title,
            "vod_pic": poster,
            "vod_bg": poster,
            "vod_background": poster,
            "vod_banner": poster,
            "vod_actor": self.brandActor,
            "vod_director": self.brandDirector,
            "vod_remarks": format_remarks(self.brandName, " · ".join(meta_parts)),
            "vod_content": "\n".join(content_lines),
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

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        text = str(id or "")
        pid = ""
        vid = ""
        try:
            parsed = json.loads(text)
            if isinstance(parsed, dict):
                pid = str(parsed.get("pid") or "")
                vid = str(parsed.get("vid") or "")
        except Exception:
            pass
        if not pid or not vid:
            return {"parse": 0, "url": "", "msg": "播放参数无效"}
        inner = ("method=post&vid=" + vid + "&immersive_mode=v4_5&tplname=feed_small_video&tag=playlet_talos&tab=detail" +
                 "&external_from=&is_dp_video=0&immersive_square_type=3&video_set_id=" + pid +
                 "&play_screen_type=1&play_volume_type=2&play_external_device_type=1")
        try:
            data = self._appui("video/relate", inner, lambda d: bool(d.get("cur_video")))
        except Exception:
            return {"parse": 0, "url": "", "msg": "播放请求失败"}
        cv = data.get("cur_video") or {}
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        cmap = {}
        clarity = cv.get("clarityUrl") if isinstance(cv.get("clarityUrl"), list) else []
        for c in clarity:
            if isinstance(c, dict) and c.get("title") and c.get("url"):
                cmap[str(c["title"])] = str(c["url"])
        vlist = cv.get("video_list")
        if isinstance(vlist, dict):
            for k, v in vlist.items():
                if v and k not in cmap:
                    cmap[k] = str(v)
        url = ""
        for q in self.QUALITY_ORDER:
            if cmap.get(q):
                url = cmap[q]
                break
        if not url:
            for k, v in cmap.items():
                if v:
                    url = v
                    break
        if not url:
            return {"parse": 0, "url": "", "msg": "未找到播放地址"}
        if url.startswith("http://"):
            url = "https://" + url[7:]
        result = {"parse": 0, "url": url, "header": {"User-Agent": self.UA_APP, "Referer": "https://haokan.baidu.com/"}}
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
