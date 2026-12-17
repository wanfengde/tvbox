# 爱站动漫 Python蜘蛛 v1.1.0 作者：未知 2026-12-03
# -*- coding: utf-8 -*-

import base64
import json
import re
import urllib.parse

TIMEOUT_MS = 8000

try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        pass


BRAND_NAME = "蝴蝶影视"
BRAND_ACTOR = "🦋 TG群: @tvshare23"
BRAND_DIRECTOR = "🦋 蝴蝶影视"
TG_GROUP = "https://t.me/tvshare23"
LINE_NAME = "蝴蝶专线"
HOST = "https://bg.girigirilove.com"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
GENRES = [
    "剧情",
    "动作",
    "冒险",
    "喜剧",
    "爱情",
    "科幻",
    "奇幻",
    "恐怖",
    "悬疑",
    "战争",
    "日常",
    "机甲",
    "校园",
    "热血",
    "后宫",
    "百合",
    "乙女",
    "异世界",
    "魔法少女",
    "运动",
    "音乐",
    "职场",
    "萌",
    "爱抖露"
]
MONTHS = [
    "一月",
    "四月",
    "七月",
    "十月"
]
LANGS = [
    "国语",
    "日语"
]


def _format_remarks(brand, meta):
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(
        r"[\r\n\t]+",
        " ",
        clean_meta
    ).strip()
    if clean_meta:
        return "%s | %s" % (brand, clean_meta)
    return brand


class Spider(BaseSpider):
    def __init__(self):
        super(Spider, self).__init__()
        self.siteUrl = HOST
        self.tgGroup = TG_GROUP
        self.brandActor = BRAND_ACTOR
        self.brandDirector = BRAND_DIRECTOR
        self._ua = UA
        self.options = {}
        self.classes = [
            {
                "type_id": "2",
                "type_name": "日番"
            },
            {
                "type_id": "3",
                "type_name": "美番"
            },
            {
                "type_id": "21",
                "type_name": "劇場版"
            },
            {
                "type_id": "20",
                "type_name": "真人番劇"
            },
            {
                "type_id": "24",
                "type_name": "BD副音軌"
            }
        ]
        self.filters = self._build_filters()

    def _build_filters(self):
        filters = {}
        for c in self.classes:
            tid = c["type_id"]
            month_opts = [
                {
                    "n": "全部",
                    "v": ""
                }
            ]
            for item in MONTHS:
                month_opts.append(
                    {
                        "n": item,
                        "v": item
                    }
                )
            genre_opts = [
                {
                    "n": "全部",
                    "v": ""
                }
            ]
            for item in GENRES:
                genre_opts.append(
                    {
                        "n": item,
                        "v": item
                    }
                )
            lang_opts = [
                {
                    "n": "全部",
                    "v": ""
                }
            ]
            for item in LANGS:
                lang_opts.append(
                    {
                        "n": item,
                        "v": item
                    }
                )
            filters[tid] = [
                {
                    "key": "month",
                    "name": "月份",
                    "value": month_opts
                },
                {
                    "key": "genre",
                    "name": "类型",
                    "value": genre_opts
                },
                {
                    "key": "lang",
                    "name": "语言",
                    "value": lang_opts
                }
            ]
        return filters

    def init(self, extend=""):
        if isinstance(extend, dict):
            self.options = extend
        elif isinstance(extend, str) and extend.strip():
            try:
                self.options = json.loads(extend.strip())
            except Exception:
                self.options = {}
        return None

    def getDependence(self):
        return []

    def isVideoFormat(self, url):
        if not url:
            return False
        low = str(url).lower()
        return ".m3u8" in low or ".mp4" in low

    def manualVideoCheck(self):
        return False

    def destroy(self):
        self.options = {}

    def _fetch(self, url, params=None):
        headers = {
            "User-Agent": UA,
            "Referer": HOST + "/",
            "Accept": "*/*",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Connection": "keep-alive"
        }
        options = {
            "headers": headers,
            "timeout": TIMEOUT_MS
        }
        if params:
            options["params"] = params
        last_err = ""
        for attempt in range(2):
            try:
                resp = self.net.req(url, options)
            except Exception as exc:
                last_err = str(exc)
                if attempt == 0:
                    continue
                raise RuntimeError(last_err)
            if resp.get("error"):
                last_err = str(resp.get("error"))
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                if attempt == 0:
                    continue
                raise RuntimeError(last_err)
            code = resp.get("code", 0)
            if not 200 <= code < 300:
                if code in (451, 403, 429) and attempt == 0:
                    continue
                raise RuntimeError("HTTP %s" % code)
            text = resp.get("content", "")
            if isinstance(text, bytes):
                text = text.decode("utf-8", errors="ignore")
            if text:
                return text
            last_err = "HTTP %s empty body" % code
            if attempt == 0:
                continue
            raise RuntimeError(last_err)
        raise RuntimeError(last_err or "fetch failed")

    def _abs(self, url):
        if not url:
            return ""
        if url.startswith("http"):
            return url
        if url.startswith("/"):
            return HOST + url
        return HOST + "/" + url

    def _poster_url(self, raw_url):
        if not raw_url:
            return ""
        return self.proxyUrl(
            {
                "type": "img",
                "url": raw_url
            }
        )

    def _image_mime(self, raw):
        if raw.startswith(b"\xff\xd8\xff"):
            return "image/jpeg"
        if raw.startswith(b"\x89PNG\r\n\x1a\n"):
            return "image/png"
        if raw.startswith(b"GIF8"):
            return "image/gif"
        if raw.startswith(b"RIFF") and len(raw) >= 12:
            if raw[8:12] == b"WEBP":
                return "image/webp"
        return ""

    def proxy(self, params):
        target = ""
        if isinstance(params, dict):
            target = str(params.get("url") or "")
        if not target:
            return [
                404,
                "text/plain",
                b"missing url"
            ]
        headers = {
            "User-Agent": UA,
            "Referer": HOST + "/",
            "Accept": "image/*,*/*"
        }
        try:
            resp = self.net.req(
                target,
                {
                    "headers": headers,
                    "timeout": TIMEOUT_MS,
                    "buffer": 3
                }
            )
        except Exception as exc:
            return [
                502,
                "text/plain",
                ("proxy fetch failed: %s" % str(exc)).encode("utf-8")
            ]
        if resp.get("error"):
            return [
                502,
                "text/plain",
                ("proxy fetch failed: %s" % str(resp.get("error"))).encode("utf-8")
            ]
        code = resp.get("code", 0)
        if not 200 <= code < 300:
            return [
                502,
                "text/plain",
                ("proxy upstream HTTP %s" % code).encode("utf-8")
            ]
        raw = resp.get("content", b"")
        if isinstance(raw, str):
            raw = raw.encode("utf-8")
        if len(raw) > 20971520:
            return [
                502,
                "text/plain",
                b"proxy body over 20 MiB"
            ]
        mime = self._image_mime(raw)
        if not mime:
            return [
                502,
                "text/plain",
                b"proxy unknown image magic"
            ]
        return [
            200,
            mime,
            raw
        ]

    def _cards(self, html_text):
        videos = []
        seen = set()
        pattern = re.compile(
            r'class="public-list-exp" href="/GV(\d+)/" title="([^"]*)"><img[^>]*data-src="([^"]+)"[^>]*>(.*?)</a>',
            re.S
        )
        for m in pattern.finditer(html_text):
            vid, name, pic, inner = m.groups()
            if vid in seen:
                continue
            seen.add(vid)
            rm = re.search(r"public-list-prb[^>]*>([^<]*)<", inner)
            remarks = ""
            if rm:
                remarks = rm.group(1).strip()
            videos.append(
                {
                    "vod_id": vid,
                    "vod_name": name,
                    "vod_pic": self._poster_url(self._abs(pic)),
                    "vod_remarks": _format_remarks(BRAND_NAME, remarks),
                    "style": {
                        "type": "rect",
                        "ratio": 0.75
                    }
                }
            )
        return videos

    def _show_url(self, tid, pg, extend):
        extend = extend or {}
        segs = [
            str(tid),
            extend.get("month") or "",
            "",
            extend.get("genre") or "",
            extend.get("lang") or "",
            "",
            "",
            "",
            str(pg),
            "",
            "",
            ""
        ]
        return HOST + "/show/" + "-".join(segs) + "/"

    def homeContent(self, filter):
        result = {
            "class": self.classes
        }
        if filter:
            result["filters"] = self.filters
        return result

    def homeVideoContent(self):
        html_text = self._fetch(HOST + "/")
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        return {"list": self._cards(html_text)[:48]}

    def categoryContent(self, tid, pg, filter, extend):
        try:
            page = int(pg)
        except Exception:
            page = 1
        if page < 1:
            page = 1
        html_text = self._fetch(self._show_url(tid, page, extend))
        videos = self._cards(html_text)
        if not videos:
            return {
                "list": [],
                "page": page,
                "pagecount": 1,
                "limit": 48,
                "total": 0
            }
        pm = re.search(r"(\d+)\s*/\s*(\d+)页", html_text)
        if pm:
            pagecount = int(pm.group(2))
        else:
            pagecount = page
        if pagecount < 1:
            pagecount = 1
        if len(videos) < 48 and page == pagecount:
            total = (page - 1) * 48 + len(videos)
        else:
            total = 0
        return {
            "list": videos,
            "page": page,
            "pagecount": pagecount,
            "limit": 48,
            "total": total
        }

    def _text(self, html_text):
        t = re.sub(
            r"<script.*?</script>|<style.*?</style>",
            " ",
            html_text,
            flags=re.S
        )
        t = re.sub(r"<[^>]+>", " ", t)
        t = t.replace("&nbsp;", " ")
        return re.sub(r"\s+", " ", t).strip()

    def _grab(self, pat, text):
        m = re.search(pat, text)
        if m:
            return m.group(1).strip()
        return ""

    def _build_content(self, name, genre, did, related, intro):
        brand_lines = [
            "🦋 蝴蝶影视官方交流群：@tvshare23",
            "当前主站：" + HOST,
            "━" * 28,
            "━" * 7
        ]
        lines = list(brand_lines)
        if intro:
            lines.append(intro)
            return "\n".join(lines)
        lines.append("标题：" + name)
        lines.append("分类：" + genre)
        lines.append("片源：" + HOST)
        lines.append("编号：" + did)
        for rel_id, rel_title in related[:6]:
            lines.append(rel_title)
        return "\n".join(lines)

    def _detail(self, video_id):
        did = str(video_id)
        html_text = self._fetch(HOST + "/GV" + did + "/")
        tm = re.search(r"<title>([^_<]+)", html_text)
        name = ""
        if tm:
            name = tm.group(1).strip()
        if not name:
            raise RuntimeError("detail empty: " + did)
        pm = re.search(
            r'class="detail-pic"><img[^>]*data-src="([^"]+)"',
            html_text
        )
        pic = ""
        if pm:
            pic = self._abs(pm.group(1))
        text = self._text(html_text)
        status = self._grab(r"(更新至\d+集)", text)
        actor_raw = self._grab(r"演员\s*:\s*(.*?)\s*类型\s*:", text)
        director = self._grab(r"导演\s*:\s*([^,，]+)", text)
        year = self._grab(r"(\d{4})\s*·", text)
        genre_raw = self._grab(r"类型\s*:\s*(.*?)\s*\d{4}\s*·", text)
        genre = genre_raw.replace(",", " ")
        genre = genre.replace("，", " ")
        genre = re.sub(r"\s+", " ", genre).strip()
        area = ""
        intro = ""
        im = re.search(r"简介\s*角色(.*?)(?:展开|角色表)", text)
        if im:
            intro = re.sub(r"#\S+", "", im.group(1))
            intro = re.sub(r"\s+", " ", intro).strip()
        actors = []
        if actor_raw:
            cleaned = actor_raw.replace(",", " ")
            cleaned = cleaned.replace("，", " ")
            for part in cleaned.split():
                if part:
                    actors.append(part)
        eps_by_sid = {}
        order = []
        for m in re.finditer(
            r'href="/playGV(\d+)-(\d+)-(\d+)/"[^>]*>([^<]*)</a>',
            html_text
        ):
            vid2, sid, nid, label = m.groups()
            if vid2 != did:
                continue
            if sid not in eps_by_sid:
                eps_by_sid[sid] = []
                order.append(sid)
            label = label.strip()
            if not label or label.isdigit():
                label = "第%02d集" % int(nid)
            eps_by_sid[sid].append((int(nid), label))
        labels = re.findall(
            r'swiper-slide"[^>]*>\s*(?:<i[^>]*></i>)?\s*(?:&nbsp;)?\s*([^<]+?)\s*<span class="badge">(\d+)</span>',
            html_text
        )
        label_map = {}
        counts = {}
        for sid in order:
            counts[sid] = len(eps_by_sid[sid])
        used = set()
        for lab, cnt in labels:
            for sid in order:
                if sid not in used and counts.get(sid) == int(cnt):
                    label_map[sid] = lab.strip()
                    used.add(sid)
                    break
        if len(label_map) < len(order) and len(labels) == len(order):
            for sid, pair in zip(order, labels):
                if sid not in label_map:
                    label_map[sid] = pair[0].strip()
        froms = []
        urls = []
        for sid in order:
            eps = sorted(eps_by_sid[sid])
            lab = label_map.get(sid) or ("线路" + sid)
            if len(order) == 1:
                froms.append(LINE_NAME)
            else:
                froms.append(LINE_NAME + "-" + lab)
            ep_parts = []
            for nid, label2 in eps:
                clean_label = label2.replace("$", "")
                clean_label = clean_label.replace("#", "")
                ep_parts.append(
                    "%s$%s-%s-%s" % (clean_label, did, sid, nid)
                )
            urls.append("#".join(ep_parts))
        related = []
        seen_rel = set()
        rel_idx = html_text.find("相关作品")
        if rel_idx >= 0:
            rel_html = html_text[rel_idx:]
            for rel_id, rel_title in re.findall(
                r'class="public-list-exp" href="/GV(\d+)/" title="([^"]*)"',
                rel_html
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            ):
                if rel_id == did:
                    continue
                if rel_id in seen_rel:
                    continue
                seen_rel.add(rel_id)
                related.append((rel_id, rel_title))
        if related:
            froms.append(LINE_NAME + "-相关作品")
            rel_parts = []
            for rel_id, rel_title in related:
                rel_url = HOST + "/GV" + rel_id + "/"
                rel_name = rel_title.replace("$", "")
                rel_name = rel_name.replace("#", "")
                rel_parts.append("%s@@@%s" % (rel_url, rel_name))
            urls.append("#".join(rel_parts))
        if not froms:
            raise RuntimeError("no episodes: " + did)
        vod = {
            "vod_id": did,
            "vod_name": name,
            "vod_pic": self._poster_url(pic),
            "vod_bg": pic,
            "vod_background": pic,
            "vod_banner": pic,
            "vod_year": year,
            "vod_area": area,
            "vod_remarks": _format_remarks(BRAND_NAME, status),
            "vod_actor": BRAND_ACTOR,
            "vod_director": BRAND_DIRECTOR,
            "vod_content": self._build_content(
                name,
                genre,
                did,
                related,
                intro
            ),
            "type_name": genre,
            "vod_play_from": "$$$".join(froms),
            "vod_play_url": "$$$".join(urls)
        }
        return {"list": [vod]}

    def detailContent(self, ids):
        if not ids:
            return {"list": []}
        try:
            responses = []
            for video_id in ids:
                responses.append(self._detail(video_id))
        except Exception as exc:
            msg = str(exc)
            if not msg:
                msg = "detail failed"
            return {
                "list": [],
                "msg": msg
            }
        merged = []
        for response in responses:
            merged.extend(response.get("list", []))
        return {"list": merged}

    def _extract_play_url(self, html_text):
        m = re.search(
            r"player_aaaa\s*=\s*(\{.*?\})\s*</script>",
            html_text,
            re.S
        )
        if not m:
            return ""
        try:
            data = json.loads(m.group(1))
        except Exception:
            return ""
        raw = data.get("url") or ""
        try:
            enc = int(data.get("encrypt") or 0)
        except Exception:
            enc = 0
        try:
            if enc == 2:
                raw = raw + "=" * (-len(raw) % 4)
                url = urllib.parse.unquote(
                    base64.b64decode(raw).decode("utf-8", "ignore")
                )
            elif enc == 1:
                url = urllib.parse.unquote(raw)
            else:
                url = raw
        except Exception:
            return ""
        return url

    def _resolve_first_episode(self, detail_url):
        try:
            html_text = self._fetch(detail_url)
        except Exception:
            return ""
        first = None
        for m in re.finditer(
            r'href="/playGV(\d+)-(\d+)-(\d+)/"',
            html_text
        ):
            first = m.groups()
            break
        if not first:
            return ""
        vid2, sid, nid = first
        play_page = HOST + "/playGV" + vid2 + "-" + sid + "-" + nid + "/"
        try:
            play_html = self._fetch(play_page)
        except Exception:
            return ""
        return self._extract_play_url(play_html)

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        raw_target = str(id).strip()
        header = {
            "User-Agent": UA,
            "Referer": HOST + "/"
        }
        if "@@@" in raw_target:
            detail_url = raw_target.split("@@@", 1)[0].strip()
            play_url = self._resolve_first_episode(detail_url)
            if play_url:
                return {
                    "parse": 0,
                    "playUrl": "",
                    "url": play_url,
                    "header": header
                }
            return {
                "parse": 1,
                "playUrl": "",
                "url": detail_url,
                "header": header
            }
        html_text = self._fetch(HOST + "/playGV" + raw_target + "/")
        url = self._extract_play_url(html_text)
        if url and (".m3u8" in url or ".mp4" in url):
            return {
                "parse": 0,
                "playUrl": "",
                "url": url,
                "header": header
            }
        if url:
            return {
                "parse": 1,
                "playUrl": "",
                "url": url,
                "header": header
            }
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        return {
            "parse": 1,
            "playUrl": "",
            "url": HOST + "/playGV" + raw_target + "/",
            "header": header
        }

    def searchContent(self, key, quick, pg="1"):
        try:
            page = int(pg)
        except Exception:
            page = 1
        if page < 1:
            page = 1
        if page > 1:
            return {
                "list": [],
                "page": page,
                "pagecount": 1,
                "limit": 50,
                "total": 0
            }
        data = json.loads(
            self._fetch(
                HOST + "/index.php/ajax/suggest",
                {
                    "mid": 1,
                    "wd": key,
                    "limit": 50
                }
            )
        )
        videos = []
        for item in data.get("list") or []:
            videos.append(
                {
                    "vod_id": str(item.get("id")),
                    "vod_name": item.get("name") or "",
                    "vod_pic": self._poster_url(
                        self._abs(item.get("pic") or "")
                    ),
                    "vod_remarks": _format_remarks(BRAND_NAME, ""),
                    "style": {
                        "type": "rect",
                        "ratio": 0.75
                    }
                }
            )
        total = data.get("total")
        if not isinstance(total, int):
            total = len(videos)
        return {
            "list": videos,
            "page": page,
            "pagecount": 1,
            "limit": 50,
            "total": total
        }

    def liveContent(self, url=""):
        return {"list": []}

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
