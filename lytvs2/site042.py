# 爱瓜 FongMi 爬虫 v1.0.0（未命名管理员，2026-12-06）
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
import json
import re
import urllib.parse

try:
    from base.spider import Spider as BaseSpider
except ImportError:
    class BaseSpider:
        pass


BRAND_NAME = "蝴蝶影视"
BRAND_ACTOR = "🦋 TG群: @tvshare23"
BRAND_DIRECTOR = "🦋 蝴蝶影视"
TG_GROUP = "https://t.me/tvshare23"
SYNOPSIS_GROUP = "🦋 蝴蝶影视官方交流群：@tvshare23"
DIVIDER_THIN = "────────────────────"
DIVIDER_THICK = "━━━━━━━━━━━━━━"
MARKER = "〔影片简介〕"
LINE_NAME = "🦋 蝴蝶专线"
NODE_LINE = "当前节点：aigua8.com"

HOST = "https://aigua8.com"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
PAGE_SIZE = 16

CHANNELS = [
    ("1", "电影"),
    ("2", "电视剧"),
    ("3", "综艺"),
    ("4", "动漫"),
    ("32", "纪录片")
]

TAGS = {
    "1": [
        ("179", "魔幻"), ("154", "动作"), ("159", "科幻"), ("156", "惊悚"),
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        ("157", "犯罪"), ("161", "剧情"), ("160", "悬疑"), ("226", "奇幻"),
        ("155", "爱情"), ("164", "战争"), ("169", "恐怖"), ("153", "喜剧"),
        ("280", "冒险"), ("281", "灾难"), ("282", "歌舞"), ("283", "动画"),
        ("284", "经典"), ("285", "同性"), ("286", "网络电影"), ("178", "其他")
    ],
    "2": [
        ("364", "短剧"), ("251", "偶像"), ("252", "爱情"), ("253", "言情"),
        ("254", "古装"), ("255", "历史"), ("256", "玄幻"), ("257", "谍战"),
        ("258", "历险"), ("259", "都市"), ("260", "科幻"), ("261", "军旅"),
        ("262", "喜剧"), ("263", "武侠"), ("264", "江湖"), ("265", "罪案"),
        ("266", "青春"), ("267", "家庭"), ("268", "战争"), ("269", "悬疑"),
        ("270", "穿越"), ("271", "宫廷"), ("272", "神话"), ("273", "商战"),
        ("274", "警匪"), ("275", "动作"), ("276", "惊悚"), ("277", "剧情"),
        ("278", "同性"), ("279", "奇幻"), ("231", "其他"), ("385", "惊悚"),
        ("386", "恐怖"), ("387", "纪录片"), ("388", "犯罪"), ("389", "传记")
    ],
    "3": [
        ("229", "生活"), ("228", "脱口秀"), ("227", "真人秀"), ("168", "访谈"),
        ("287", "选秀"), ("288", "网综"), ("289", "搞笑"), ("290", "竞技"),
        ("291", "情感"), ("292", "演唱会"), ("293", "晚会"), ("232", "其他")
    ],
    "4": [
        ("363", "儿童"), ("167", "格斗"), ("165", "热血"), ("166", "机战"),
        ("294", "少女"), ("295", "竞技"), ("296", "科幻"), ("297", "爆笑"),
        ("298", "推理"), ("299", "魔幻"), ("300", "冒险"), ("301", "恋爱"),
        ("302", "校园"), ("303", "治愈"), ("304", "泡面"), ("305", "穿越"),
        ("306", "灵异"), ("307", "耽美"), ("308", "剧场版"), ("170", "其他")
    ],
    "32": [
        ("234", "文化"), ("309", "科技"), ("310", "历史"), ("311", "人物"),
        ("312", "自然"), ("236", "军事"), ("237", "解密"), ("235", "探索"),
        ("238", "其他")
    ]
}

AREAS = [
    ("18", "国产"), ("19", "欧美"), ("24", "日本"), ("20", "香港"),
    ("21", "韩国"), ("31", "泰国"), ("23", "台湾"), ("22", "英国"),
    ("29", "东南亚"), ("30", "其它")
]

YEARS = [
    ("132", "2026"), ("131", "2025"), ("130", "2024"), ("129", "2023"),
    ("21", "2022"), ("22", "2021"), ("23", "2020"), ("24", "2019"),
    ("25", "2018"), ("26", "2017"), ("27", "2016"), ("28", "2015"),
    ("29", "2014"), ("30", "2013"), ("31", "2012"), ("32", "2011"),
    ("33", "2010"), ("34", "2009"), ("35", "2008"), ("127", "更早")
]

STATUS = [
    ("1", "完结"),
    ("2", "更新中")
]

SORTS = [
    ("new", "添加时间"),
    ("hot", "人气高低"),
    ("score", "评分高低")
]


def _options(pairs, with_all=True):
    values = []
    if with_all:
        values.append({"n": "全部", "v": ""})
    for v, n in pairs:
        values.append({"n": n, "v": v})
    return values


def _filters_for(tid):
    return [
        {"key": "tag", "name": "类型", "value": _options(TAGS.get(tid, []))},
        {"key": "area", "name": "地区", "value": _options(AREAS)},
        {"key": "year", "name": "年代", "value": _options(YEARS)},
        {"key": "status", "name": "状态", "value": _options(STATUS)},
        {"key": "sort", "name": "排序", "value": _options(SORTS, False)}
    ]


def _strip_tags(html):
    text = re.sub(r"<[^>]+>", "", html or "")
    text = text.replace("&nbsp;", " ")
    return re.sub(r"\s+", " ", text).strip()


class Spider(BaseSpider):
    def __init__(self):
        super(Spider, self).__init__()
        self.host = HOST

    def init(self, extend=""):
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        if isinstance(extend, dict):
            url = str(extend.get("host") or extend.get("url") or "")
            if url.startswith("http"):
                self.host = url.rstrip("/")
        elif isinstance(extend, str) and extend.startswith("http"):
            self.host = extend.strip().rstrip("/")

    def _get(self, path, params):
        qs = urllib.parse.urlencode(params)
        url = "%s%s?%s" % (self.host, path, qs)
        last_err = None
        for attempt in range(6):
            try:
                response = self.net.req(
                    url,
                    {
                        "headers": {
                            "User-Agent": UA,
                            "Referer": self.host + "/",
                        },
                        "timeout": 8000,
                    },
                )
                if response.get("error"):
                    raise RuntimeError(response["error"])
                if not 200 <= response["code"] < 300:
                    raise RuntimeError("HTTP %s" % response["code"])
                return response["content"]
            except Exception as err:
                last_err = err
        raise last_err

    def _get_json(self, path, params):
        text = self._get(path, params)
        data = json.loads(text)
        if not isinstance(data, dict) or data.get("errno") != 0:
            raise RuntimeError("接口返回异常")
        return data.get("data") or {}

    def _list_page(self, channel_id, pg, ext):
        ext = ext or {}
        data = self._get_json("/video/refresh-cate", {
            "page_num": int(pg),
            "page_size": PAGE_SIZE,
            "sorttype": "desc",
            "channel_id": channel_id,
            "tag": ext.get("tag", ""),
            "area": ext.get("area", ""),
            "year": ext.get("year", ""),
            "status": ext.get("status", ""),
            "sort": ext.get("sort", "new")
        })
        cards = []
        for vod in data.get("list") or []:
            chapters = vod.get("chapters") or []
            if len(chapters) > 1:
                remarks = "共%d集" % len(chapters)
            else:
                remarks = _strip_tags(vod.get("category") or "")
            cards.append({
                "vod_id": str(vod.get("video_id")),
                "vod_name": vod.get("video_name") or "",
                "vod_pic": vod.get("cover") or "",
                "vod_remarks": remarks
            })
        return {
            "list": cards,
            "page": int(pg),
            "pagecount": int(data.get("total_page") or 1),
            "limit": PAGE_SIZE,
            "total": int(data.get("total_count") or 0)
        }

    def homeContent(self, filter=False):
        classes = []
        filters = {}
        for tid, name in CHANNELS:
            classes.append({"type_id": tid, "type_name": name})
            filters[tid] = _filters_for(tid)
        return {"class": classes, "filters": filters}

    def homeVideoContent(self):
        result = self._list_page(0, 1, {})
        return {"list": result["list"]}

    def categoryContent(self, tid, pg, filter, extend):
        return self._list_page(str(tid), pg, extend or {})

    def searchContent(self, key, quick, pg="1"):
        html = self._get("/video/refresh-video", {
            "page_num": int(pg),
            "page_size": PAGE_SIZE,
            "sort": "new",
            "keyword": key
        })
        total = 0
        pagecount = 1
        m = re.search(r'value="(\d+)" id="parcount"', html)
        if m:
            total = int(m.group(1))
        m = re.search(r'value="(\d+)" id="parpages"', html)
        if m:
            pagecount = int(m.group(1))
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        cards = []
        blocks = html.split('SSbox" name="zt"')
        for block in blocks[1:]:
            mid = re.search(r'href="/video/detail\?video_id=(\d+)"', block)
            if not mid:
                continue
            vid = mid.group(1)
            mname = re.search(r'SSjgName"[^>]*>.*?<a href="/video/detail\?video_id=\d+">(.*?)</a>', block, re.S)
            name = _strip_tags(mname.group(1)) if mname else ""
            if not name:
                continue
            mpic = re.search(r'originalSrc="([^"]+)"', block)
            mchan = re.search(r'SSjgTitle">([^<]*)</', block)
            myear = re.search(r'年份：\s*(\d{4})', block)
            remarks = ""
            parts = []
            if mchan:
                parts.append(mchan.group(1).strip())
            if myear:
                parts.append(myear.group(1))
            remarks = " · ".join(parts)
            cards.append({
                "vod_id": vid,
                "vod_name": name,
                "vod_pic": mpic.group(1) if mpic else "",
                "vod_remarks": remarks
            })
        return {
            "list": cards,
            "page": int(pg),
            "pagecount": pagecount,
            "limit": PAGE_SIZE,
            "total": total
        }

    def _parse_detail(self, html, vid):
        out = {"title": "", "poster": "", "year": "", "area": "", "genres": [], "intro": "", "episodes": []}
        m = re.search(r'<em class="title-txt">([^<]+)</em>', html)
        if m:
            out["title"] = m.group(1).strip()
        m = re.search(r'GNbox-xq-img">.*?originalSrc="([^"]+)"', html, re.S)
        if m:
            out["poster"] = m.group(1)
        m = re.search(r'GNbox-type[^>]*>(.*?)</div>', html, re.S)
        if m:
            texts = []
            for span in re.findall(r"<span>([^<]*)</span>", m.group(1)):
                text = _strip_tags(span)
                if text:
                    texts.append(text)
            for i, text in enumerate(texts):
                if re.match(r"^\d{4}$", text):
                    out["year"] = text
                elif i == len(texts) - 1:
                    out["area"] = text
                else:
                    out["genres"].append(text)
        m = re.search(r"简介：<span>(.*?)</span>", html, re.S)
        if m:
            out["intro"] = _strip_tags(m.group(1))
        seen = set()
        pattern = r"""href=["']/video/detail\?video_id=(\d+)&chapter_id=(\d+)["'][^>]*>([^<]*)</a>"""
        for ev, cid, name in re.findall(pattern, html):
            if ev != str(vid):
                continue
            if cid in seen:
                continue
            seen.add(cid)
            name = _strip_tags(name)
            if not name:
                name = "第%d集" % (len(out["episodes"]) + 1)
            out["episodes"].append((cid, name))
        return out

    def detailContent(self, ids):
        if not ids:
            return {
                "list": [],
            }
        if isinstance(ids, str):
            ids = [ids]
        items = []
        for vid in ids:
            try:
                item = self._detail(str(vid).strip())
            except Exception as e:
                return {
                    "list": [],
                    "msg": str(e)[:120] or "详情加载失败",
                }
            items.append(item)
        return {
            "list": items,
        }

    def _detail(self, vid):
        vid = str(vid).strip()
        html = self._get("/video/detail", {"video_id": vid})
        parsed = self._parse_detail(html, vid)
        if not parsed["title"]:
            raise RuntimeError("详情解析失败，作品可能已下架")
        eps = []
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        for cid, name in parsed["episodes"]:
            eps.append("%s$aigua@@%s@@%s" % (name, vid, cid))
        if len(eps) == 1 and not re.search(r"正片|全集", eps[0]):
            eps[0] = "正片$aigua@@%s@@%s" % (vid, parsed["episodes"][0][0])
        meta_parts = []
        if parsed["genres"]:
            meta_parts.append(" ".join(parsed["genres"]))
        if parsed["area"]:
            meta_parts.append(parsed["area"])
        if parsed["year"]:
            meta_parts.append(parsed["year"])
        lines = [NODE_LINE, BRAND_NAME]
        if meta_parts:
            lines.append(" · ".join(meta_parts))
        lines.append(DIVIDER_THIN)
        lines.append(MARKER)
        lines.append(parsed["intro"] or "站方未提供简介。")
        lines.append(DIVIDER_THIN)
        lines.append(SYNOPSIS_GROUP)
        out = {
            "vod_id": vid,
            "vod_name": parsed["title"],
            "vod_pic": parsed["poster"],
            "vod_actor": BRAND_ACTOR,
            "vod_director": BRAND_DIRECTOR,
            "vod_content": "\n".join(lines),
            "vod_play_from": LINE_NAME if eps else "",
            "vod_play_url": "#".join(eps)
        }
        if parsed["genres"]:
            out["type_name"] = " ".join(parsed["genres"])
        if parsed["year"]:
            out["vod_year"] = parsed["year"]
        if parsed["area"]:
            out["vod_area"] = parsed["area"]
        return out

    def _probe_playlist(self, url, referer, depth=0):
        try:
            response = self.net.req(
                url,
                {
                    "headers": {
                    "User-Agent": UA,
                    "Referer": referer,
                    "Range": "bytes=0-4095",
                },
                    "timeout": 8000,
                },
            )
            if response.get("error"):
                raise RuntimeError(response["error"])
            if not 200 <= response["code"] < 300:
                raise RuntimeError("HTTP %s" % response["code"])
            text = response["content"]
        except Exception as err:
            text = ""
            read = getattr(err, "read", None)
            if callable(read):
                try:
                    raw = read()
                    if isinstance(raw, bytes):
                        text = raw.decode("utf-8", "ignore")
                    elif isinstance(raw, str):
                        text = raw
                except Exception:
                    text = ""
            if not text:
                return ""
        if not isinstance(text, str) or not text:
            return ""
        if not text.lstrip().startswith("#EXTM3U"):
            return "dead"
        if "#EXT-X-STREAM-INF" in text and depth < 1:
            child = ""
            for line in text.splitlines():
                line = line.strip()
                if line and not line.startswith("#"):
                    child = line
                    break
            if child:
                if child.startswith("http"):
                    child_url = child
                elif child.startswith("/"):
                    m = re.match(r"^(https?://[^/]+)", url)
                    child_url = (m.group(1) if m else "") + child
                else:
                    child_url = url.rsplit("/", 1)[0] + "/" + child
                if child_url:
                    return self._probe_playlist(child_url, referer, depth + 1)
        return "ok"
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍

    def playerContent(self, flag, id, vipFlags):
        pid = id[0] if isinstance(id, (list, tuple)) else id
        pid = str(pid or "").strip()
        parts = pid.split("@@")
        if len(parts) != 3 or parts[0] != "aigua":
            return {"parse": 0, "url": "", "msg": "播放标识无效"}
        try:
            data = self._get_json("/video/play-url", {
                "citycode": "",
                "page": "detail",
                "chapterId": parts[2],
                "videoId": parts[1],
                "sourceId": "1"
            })
        except Exception as err:
            return {"parse": 0, "url": "", "msg": "取址失败：%s" % err}
        info = data.get("urlinfo") or {}
        url = info.get("resource_url")
        if not isinstance(url, str) or not url.startswith("http"):
            return {"parse": 0, "url": "", "msg": "普快线路未返回播放地址"}
        if str(info.get("play_limit")) == "1":
            return {"parse": 0, "url": "", "msg": "该线路需要登录，模块已固定使用免登录的普快线路"}
        referer = "%s/video/detail?video_id=%s" % (self.host, parts[1])
        if self._probe_playlist(url, referer) == "dead":
            return {"parse": 0, "url": "", "msg": "该集的片源服务器拒绝了当前网络的访问（站方老片源限制，站方未提供其他免费线路）；可切换直连或国内节点后重试"}
        return {
            "parse": 0,
            "url": url,
            "header": {
                "User-Agent": UA,
                "Referer": referer
            }
        }

    def proxy(self, params):
        return [404, "text/plain", ""]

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
