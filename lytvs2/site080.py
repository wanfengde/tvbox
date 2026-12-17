# 听友听书 FongMi 爬虫 v1.1.1（Roman，2026-12-01）
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍

import json
import re
from urllib.parse import urlencode

try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        pass

DEFAULT_BASE = "https://tingyou.fm"
API_HOST_1 = "https://appp.fdhtbz.cn/api/h5/listening"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
BRAND_AUTHOR = "蝴蝶影视"
LINE_NAME = "正片"
PAGE_SIZE = 20
SEARCH_PAGE_SIZE = 10
POSTER_RATIO = 1.0
TIMEOUT_MS = 8000

NOVEL_TYPE_OPTIONS = [
    ("", "全部类型"),
    ("46", "玄幻奇幻"),
    ("11", "武侠小说"),
    ("19", "言情通俗"),
    ("21", "相声小品"),
    ("14", "恐怖惊悚"),
    ("17", "官场商战"),
    ("15", "历史军事"),
    ("9", "百家讲坛"),
    ("16", "刑侦反腐"),
    ("10", "有声文学"),
    ("18", "人物纪实"),
    ("36", "广播剧"),
    ("22", "英文读物"),
    ("23", "轻音清心"),
    ("31", "二人转"),
    ("33", "健康养生"),
    ("34", "综艺娱乐"),
    ("40", "头条"),
    ("38", "戏曲"),
    ("41", "脱口秀"),
    ("42", "商业财经"),
    ("43", "亲子教育"),
    ("44", "教育培训"),
    ("45", "时尚生活"),
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
    ("20", "童话寓言"),
    ("47", "未分类"),
]

PINGSHU_TYPE_OPTIONS = [
    ("1", "单田芳"),
    ("2", "刘兰芳"),
    ("3", "田连元"),
    ("4", "袁阔成"),
    ("5", "连丽如"),
    ("8", "孙一"),
    ("30", "王子封臣"),
    ("25", "马长辉"),
    ("26", "昊儒书场"),
    ("27", "王军"),
    ("28", "王玥波"),
    ("29", "石连君"),
    ("12", "粤语评书"),
    ("35", "关永超"),
    ("6", "张少佐"),
    ("7", "田战义"),
    ("13", "其他评书"),
]

SORT_OPTIONS = [
    ("comprehensive", "综合排序"),
    ("popular", "播放最多"),
    ("updated", "最近更新"),
    ("new", "最新发布"),
]

STATUS_OPTIONS = [
    ("", "全部"),
    ("1", "连载中"),
    ("0", "已完结"),
]

ALL_TYPE_OPTIONS = [("", "全部类型")] + NOVEL_TYPE_OPTIONS[1:] + PINGSHU_TYPE_OPTIONS

CLASSES = [
    ("all", "全部"),
    ("有声小说", "有声小说"),
    ("评书", "评书"),
]

BLOCK_KEYWORDS = [
    "幼女",
    "幼齿",
    "萝莉",
    "未成年",
    "小学生",
    "中学生",
    "儿童色情",
    "强奸",
    "轮奸",
    "迷奸",
    "兽交",
    "人兽",
]


def _filter_row(key, name, init, options):
    values = []
    for v, n in options:
        values.append({
            "n": n,
            "v": v,
        })
    return {
        "key": key,
        "name": name,
        "init": init,
        "value": values,
    }


FILTERS = {
    "all": [
        _filter_row("type", "类型", "", ALL_TYPE_OPTIONS),
        _filter_row("sort", "排序", "comprehensive", SORT_OPTIONS),
        _filter_row("status", "状态", "", STATUS_OPTIONS),
    ],
    "有声小说": [
        _filter_row("type", "类型", "", NOVEL_TYPE_OPTIONS),
        _filter_row("sort", "排序", "comprehensive", SORT_OPTIONS),
        _filter_row("status", "状态", "", STATUS_OPTIONS),
    ],
    "评书": [
        _filter_row("type", "名家", "1", PINGSHU_TYPE_OPTIONS),
        _filter_row("sort", "排序", "comprehensive", SORT_OPTIONS),
        _filter_row("status", "状态", "", STATUS_OPTIONS),
    ],
}


def _is_blocked(text):
    if not text:
        return False
    s = str(text).lower()
    for k in BLOCK_KEYWORDS:
        if k in s:
            return True
    return False


def _page_num(v):
    try:
        n = int(v)
    except (TypeError, ValueError):
        return 1
    return n if n >= 1 else 1


class Spider(BaseSpider):
    host = DEFAULT_BASE

    def init(self, extend=""):
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        self.host = DEFAULT_BASE
        custom = ""
        if isinstance(extend, dict):
            custom = str(extend.get("host") or "")
        elif extend:
            s = str(extend).strip()
            if s.startswith("{"):
                try:
                    obj = json.loads(s)
                except ValueError:
                    obj = None
                if isinstance(obj, dict):
                    custom = str(obj.get("host") or "")
            else:
                custom = s
        custom = custom.strip()
        if custom.startswith("http"):
            self.host = custom.rstrip("/")
        return None

    def destroy(self):
        return None

    def _api_hosts(self, prefer_proxy=False):
        hosts = [
            API_HOST_1,
            self.host + "/listening-api",
        ]
        if prefer_proxy:
            hosts = [hosts[1], hosts[0]]
        return hosts

    def _api_headers(self):
        return {
            "User-Agent": UA,
            "Referer": self.host + "/",
            "Origin": self.host,
            "Accept": "application/json, text/plain, */*",
        }

    def _api_call(self, url, options):
        try:
            resp = self.net.req(url, options)
        except Exception:
            return None
        if not isinstance(resp, dict):
            return None
        if resp.get("error"):
            return None
        code = resp.get("code", 0)
        if not isinstance(code, int) or code < 200 or code >= 300:
            return None
        raw = resp.get("content", b"")
        if isinstance(raw, str):
            raw = raw.encode("utf-8")
        if not isinstance(raw, (bytes, bytearray)):
            return None
        try:
            data = json.loads(bytes(raw).decode("utf-8"))
        except ValueError:
            return None
        if isinstance(data, (dict, list)):
            return data
        return None

    def _api_get(self, path, prefer_proxy=False):
        for h in self._api_hosts(prefer_proxy):
            url = h.rstrip("/") + "/" + path.lstrip("/")
            data = self._api_call(url, {
                "headers": self._api_headers(),
                "timeout": TIMEOUT_MS,
                "buffer": 3,
            })
            if data is not None:
                return data
        return {}

    def _api_post(self, path, body):
        headers = self._api_headers()
        headers["Content-Type"] = "application/json"
        for h in self._api_hosts(False):
            url = h.rstrip("/") + "/" + path.lstrip("/")
            data = self._api_call(url, {
                "method": "POST",
                "postType": "json",
                "data": body,
                "headers": headers,
                "timeout": TIMEOUT_MS,
                "buffer": 3,
            })
            if data is not None:
                return data
        return {}

    def _format_poster(self, url):
        if not url:
            return ""
        raw = str(url).strip().replace("&amp;", "&")
        if raw.startswith("//"):
            return "https:" + raw
        if raw.startswith("/"):
            return self.host + raw
        return raw

    def _parse_items(self, raw_list):
        items = []
        if not isinstance(raw_list, list):
            return items
        for it in raw_list:
            if not isinstance(it, dict):
                continue
            name = str(it.get("title") or "").strip()
            if not name or _is_blocked(name):
                continue
            vid = str(it.get("id") or "").strip()
            if not vid:
                continue
            pic = self._format_poster(it.get("cover_url"))
            st = it.get("status")
            cnt = it.get("count") or 0
            remarks = ""
            if st == 1:
                remarks = "连载中"
            elif st == 0:
                remarks = "已完结"
            if cnt:
                remarks = (remarks + " · " if remarks else "") + str(cnt) + "集"
            clean = remarks.strip()
            final = (BRAND_AUTHOR + " | " + clean) if clean else BRAND_AUTHOR
            card = {
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                "vod_id": vid,
                "vod_name": name,
                "vod_pic": pic,
                "vod_remarks": final,
            }
            if pic:
                card["style"] = {
                    "type": "rect",
                    "ratio": POSTER_RATIO,
                }
            if it.get("cat"):
                card["vod_class"] = str(it.get("cat"))
            items.append(card)
        return items

    def _fetch_list(self, cat, sub_type, sort_by, status, page):
        params = [
            ("sort", sort_by if sort_by else "comprehensive"),
            ("page", str(page)),
        ]
        if cat:
            params.append(("cat", cat))
        if sub_type:
            params.append(("type", sub_type))
        if status != "" and status is not None:
            params.append(("status", str(status)))
        data = self._api_get("category?" + urlencode(params), False)
        raw = data.get("data") if isinstance(data, dict) else None
        return self._parse_items(raw)

    def _page_form(self, page, items, limit):
        n = len(items)
        if n == 0:
            return {
                "list": [],
                "page": page,
                "pagecount": 1,
                "limit": limit,
                "total": 0,
            }
        if n >= limit:
            pagecount = page + 1
        else:
            pagecount = page
        total = (page - 1) * limit + n
        return {
            "list": items,
            "page": page,
            "pagecount": pagecount,
            "limit": limit,
            "total": total,
        }

    def homeContent(self, filter=False):
        classes = []
        for cid, name in CLASSES:
            classes.append({
                "type_id": cid,
                "type_name": name,
            })
        result = {
            "class": classes,
        }
        if filter:
            result["filters"] = FILTERS
        return result

    def homeVideoContent(self):
        items = self._fetch_list("", "", "popular", "", 1)
        return {
            "list": items,
        }

    def categoryContent(self, tid, pg, filter, extend):
        page = _page_num(pg)
        category_id = str(tid or "").strip() or "all"
        cat = "" if category_id == "all" else category_id
        ext = extend if isinstance(extend, dict) else {}
        sub_type = str(ext.get("type") or "").strip()
        sort_by = str(ext.get("sort") or "").strip() or "comprehensive"
        status_val = str(ext.get("status")).strip() if ext.get("status") is not None else ""
        if cat == "评书" and not sub_type:
            sub_type = "1"
        items = self._fetch_list(cat, sub_type, sort_by, status_val, page)
        return self._page_form(page, items, PAGE_SIZE)

    def searchContent(self, key, quick, pg="1"):
        keyword = str(key or "").strip()
        page = _page_num(pg)
        if not keyword or _is_blocked(keyword):
            return self._page_form(page, [], SEARCH_PAGE_SIZE)
        data = self._api_post("search", {
            "keyword": keyword,
            "page": page,
        })
        raw = None
        if isinstance(data, dict):
            if isinstance(data.get("results"), list):
                raw = data["results"]
            elif isinstance(data.get("data"), list):
                raw = data["data"]
        items = self._parse_items(raw)
        return self._page_form(page, items, SEARCH_PAGE_SIZE)

    def _fetch_chapters(self, album_id):
        data = self._api_get("chapters/" + str(album_id), True)
        chapters = []
        if isinstance(data, dict) and isinstance(data.get("chapters"), list):
            for c in data["chapters"]:
                if not isinstance(c, dict):
                    continue
                idx = c.get("index")
                if idx is None:
                    continue
                try:
                    idx_num = int(idx)
                except (TypeError, ValueError):
                    continue
                title = str(c.get("title") or ("第" + str(idx) + "集")).strip()
                chapters.append({
                    "index": idx_num,
                    "title": title,
                })
        chapters.sort(key=lambda x: x["index"])
        return chapters

    def _summary(self, body):
        lines = [
            "🦋 蝴蝶影视交流群: @tvshare23",
            "当前主站: " + self.host,
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            "━" * 28,
        ]
        if body:
            lines.append(body)
        return "\n".join(lines)

    def _detail(self, raw):
        raw = str(raw)
        item_id = raw.strip()
        if not item_id:
            raise ValueError("Item not found")
        album = self._api_get("album/" + item_id, False)
        if not isinstance(album, dict) or not album.get("id"):
            album = self._api_get("album/" + item_id, True)
        if not isinstance(album, dict) or not album.get("id"):
            raise ValueError("Album not found")
        title = str(album.get("title") or "").strip()
        if _is_blocked(title):
            raise ValueError("Content blocked")
        author = str(album.get("author") or "").strip()
        teller = str(album.get("teller") or "").strip()
        pic = self._format_poster(album.get("cover_url"))
        synopsis = str(album.get("synopsis") or "").strip()
        typ = str(album.get("type") or "").strip()
        cat = str(album.get("cat") or "").strip()
        cnt = album.get("count") or 0
        try:
            total_count = int(cnt)
        except (TypeError, ValueError):
            total_count = 0
        st = album.get("status")
        status_txt = "连载中" if st == 1 else ("已完结" if st == 0 else "")
        genres = []
        if typ:
            genres.append(typ)
        if cat and cat != typ:
            genres.append(cat)
        chapters = []
        if total_count <= 400:
            chapters = self._fetch_chapters(item_id)
        ep_strs = []
        if chapters:
            for ch in chapters:
                ep_title = re.sub(r"[\$#\r\n\t]+", " ", ch["title"]).strip()
                if not ep_title:
                    ep_title = "第" + str(ch["index"]) + "集"
                ep_strs.append(ep_title + "$" + item_id + "@@" + str(ch["index"]))
        else:
            limit_n = total_count if total_count > 0 else 1
            if limit_n > 5000:
                limit_n = 5000
            for i in range(1, limit_n + 1):
                ep_strs.append("第" + str(i) + "集" + "$" + item_id + "@@" + str(i))
        if len(ep_strs) == 1:
            main_name = re.sub(r"[\$#\r\n\t]+", " ", title).strip()
            if main_name:
                ep_strs[0] = main_name + "$" + item_id + "@@" + ep_strs[0].split("@@")[-1]
        actor_info = teller
        if author and author != teller:
            actor_info = (author + " / " + teller) if teller else author
        clean_actor = re.sub(r"_免费听书|\|免费|免费收听", "", actor_info).strip()
        if synopsis:
            body = synopsis
        else:
            body_lines = [
                "标题：" + title,
                "分类：" + (",".join(genres) if genres else cat),
                "片源：" + LINE_NAME,
                "编号：" + item_id,
            ]
            body = "\n".join(body_lines)
        remarks_meta = (status_txt + (" · " + str(total_count) + "集" if total_count else "")).strip()
        final_remarks = (BRAND_AUTHOR + " · " + remarks_meta) if remarks_meta else BRAND_AUTHOR
        vod = {
            "vod_id": raw,
            "vod_name": title,
            "vod_pic": pic,
            "vod_bg": pic,
            "vod_background": pic,
            "vod_banner": pic,
            "vod_actor": clean_actor,
            "vod_director": "",
            "vod_class": ",".join(genres),
            "vod_remarks": final_remarks,
            "vod_content": self._summary(body),
            "vod_play_from": LINE_NAME,
            "vod_play_url": "#".join(ep_strs),
        }
        return vod

    def detailContent(self, ids):
        if not ids:
            return {
                "list": [],
            }
        if isinstance(ids, (list, tuple)):
            id_list = list(ids)
        else:
            id_list = [ids]
        vods = []
        for video_id in id_list:
            try:
                vods.append(self._detail(video_id))
            except ValueError as e:
                msg = str(e) or "页面请求失败"
                return {
                    "list": [],
                    "msg": msg,
                }
        return {
            "list": vods,
        }

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        parts = str(id or "").split("@@")
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        album_id = parts[0] if parts else ""
        chapter_idx = 1
        if len(parts) > 1:
            try:
                chapter_idx = int(parts[1])
            except ValueError:
                chapter_idx = 1
        if not album_id:
            return {
                "parse": 0,
                "msg": "Missing album ID",
            }
        data = self._api_post("play", {
            "album_id": str(album_id),
            "chapter_idx": chapter_idx,
        })
        play_url = ""
        if isinstance(data, dict):
            play_url = str(data.get("play_url") or "").strip()
        headers = {
            "User-Agent": UA,
            "Referer": self.host + "/",
            "Origin": self.host,
        }
        if play_url and play_url.startswith("http"):
            return {
                "parse": 0,
                "url": play_url,
                "header": headers,
            }
        return {
            "parse": 1,
            "url": self.host + "/listening/album/" + album_id,
            "header": headers,
        }

    def liveContent(self, url=""):
        return ""

    def proxy(self, params):
        return [
            404,
            "text/plain; charset=utf-8",
            b"Proxy not configured",
            {},
        ]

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
