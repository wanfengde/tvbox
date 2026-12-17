# 茶杯虎 FongMi 爬虫 v1.0.0（Pax，2026-12-06）
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍

import gzip
import html
import json
import re
import urllib.parse
import zlib

try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        pass

DEFAULT_HOST = "https://cuptgr.com"
USER_AGENT = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
ASPECT = 0.71
PAGE_SIZE = 24
TIMEOUT_MS = 8000
RETRY_CODES = [
    451,
    403,
    429,
]
BAR28 = "━" * 28
BRAND_ACTOR = "🦋 TG群: @tvshare23"
BRAND_DIRECTOR = "🦋 蝴蝶影视"

TYPE_NAMES = {
    "1": "电影",
    "2": "连续剧",
    "3": "综艺",
    "4": "动漫",
}

YEAR_VALUES = [
    "2027",
    "2026",
    "2025",
    "2024",
    "2023",
    "2022",
    "2021",
    "2020",
    "2019",
    "2018",
    "2017",
    "2016",
    "2015",
    "2014",
    "2013",
    "2012",
    "2011",
    "2010",
]

FILTER_OPTIONS = {
    "1": {
        "area": [
            "大陆",
            "香港",
            "台湾",
            "美国",
            "法国",
            "英国",
            "日本",
            "韩国",
            "德国",
            "泰国",
            "印度",
            "意大利",
            "西班牙",
            "加拿大",
            "其他",
        ],
        "genre": [
            "喜剧",
            "爱情",
            "恐怖",
            "动作",
            "科幻",
            "剧情",
            "战争",
            "警匪",
            "犯罪",
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            "动画",
            "奇幻",
            "武侠",
            "冒险",
            "枪战",
            "悬疑",
            "惊悚",
            "经典",
            "青春",
            "文艺",
            "微电影",
            "古装",
            "历史",
            "运动",
            "农村",
            "儿童",
            "网络电影",
        ],
        "lang": [
            "国语",
            "英语",
            "粤语",
            "闽南语",
            "韩语",
            "日语",
            "法语",
            "德语",
            "其它",
        ],
    },
    "2": {
        "area": [
            "内地",
            "韩国",
            "香港",
            "台湾",
            "日本",
            "美国",
            "泰国",
            "英国",
            "新加坡",
            "其他",
        ],
        "genre": [
            "古装",
            "战争",
            "青春偶像",
            "喜剧",
            "家庭",
            "犯罪",
            "动作",
            "奇幻",
            "剧情",
            "历史",
            "经典",
            "乡村",
            "情景",
            "商战",
            "网剧",
            "其他",
        ],
        "lang": [
            "国语",
            "英语",
            "粤语",
            "闽南语",
            "韩语",
            "日语",
            "其它",
        ],
    },
    "3": {
        "area": [
            "内地",
            "港台",
            "日韩",
            "欧美",
        ],
        "genre": [
            "选秀",
            "情感",
            "访谈",
            "播报",
            "旅游",
            "音乐",
            "美食",
            "纪实",
            "曲艺",
            "生活",
            "游戏互动",
            "财经",
            "求职",
        ],
        "lang": [
            "国语",
            "英语",
            "粤语",
            "闽南语",
            "韩语",
            "日语",
            "其它",
        ],
    },
    "4": {
        "area": [
            "国产",
            "日本",
            "欧美",
            "其他",
        ],
        "genre": [
            "情感",
            "科幻",
            "热血",
            "推理",
            "搞笑",
            "冒险",
            "萝莉",
            "校园",
            "动作",
            "机战",
            "运动",
            "战争",
            "少年",
            "少女",
            "社会",
            "原创",
            "亲子",
            "益智",
            "励志",
            "其他",
        ],
        "lang": [
            "国语",
            "英语",
            "粤语",
            "闽南语",
            "韩语",
            "日语",
            "其它",
        ],
    },
}

CARD_RE = re.compile(r'<a[^>]*href="/detail/(\d+)\.html"[^>]*>\s*<div class="content-card">([\s\S]*?)</a>')
IMG_SRC_RE = re.compile(r'<img[^>]*src="([^"]+)"')
DATA_ORIG_RE = re.compile(r'data-original="([^"]+)"')
ALT_RE = re.compile(r'alt="([^"]*)"')
SCORE_RE = re.compile(r'<div class="score">([^<]*)</div>')
TAG_RE = re.compile(r'<div class="tag[^"]*">([^<]*)</div>')
RANK_RE = re.compile(r'<div class="main-item">[\s\S]*?<img src="([^"]+)"[\s\S]*?<div class="left">\s*<a href="/detail/(\d+)\.html">([^<]+)</a>[\s\S]*?<div class="fire-icon"></div>\s*(\d+)')
TAB_RE = re.compile(r'<a href="#playlist(\d+)"[^>]*class="swiper-slide-text">([^<]+)</a>')
PLAY_URL_RE = re.compile(r'player_aaaa=\{[^}]*"url":"((?:\\.|[^"\\])*)"')
TITLE_RE = re.compile(r"<title>([^<]*)</title>")
POSTER_RE = re.compile(r'<img[^>]*class="lazyload"[^>]*data-original="([^"]+)"')
CAST_RE = re.compile(r'<div class="name">主演:</div>\s*([^<]+)')
DATE_RE = re.compile(r'<div class="item-top">(\d{4})-\d{2}-\d{2}</div>\s*<div class="item-bottom">上映时间</div>')
LANG_RE = re.compile(r'<div class="item-top">([^<]+)</div>\s*<div class="item-bottom">语言</div>')
SYNOPSIS_RE = re.compile(r'<div class="wrapper_more_text">[\s\S]*?<div>([\s\S]*?)</div>')
GENRE_TAG_RE = re.compile(r'<a class="tag" href="/show/(\d+)---[^"]*">([^<]+)</a>')


def _text(raw):
    if not raw:
        return ""
    text = re.sub(r"<[^>]*>", " ", str(raw))
    text = html.unescape(text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def _is_clean(text):
    if not text:
        return False
    return "导演" not in text and "導演" not in text


def _clean_ep_name(text):
    text = _text(text)
    text = text.replace("$", "＄").replace("#", "＃")
    return text


def _img_mime(raw):
    if raw.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if raw.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if raw.startswith(b"GIF87a") or raw.startswith(b"GIF89a"):
        return "image/gif"
    if len(raw) >= 12 and raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
        return "image/webp"
    return ""


def _unescape_url(s):
    if not s:
        return ""
    return str(s).replace("\\/", "/")


def _abs_url(url):
    url = (url or "").strip()
    if url.startswith("//"):
        return "https:" + url
    return url


def _format_remarks(meta=""):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    if clean_meta:
        return "%s | %s" % ("蝴蝶影视", clean_meta)
    return "蝴蝶影视"
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍


def _opt_list(names):
    opts = []
    opts.append({"n": "全部", "v": ""})
    for name in names:
        opts.append({"n": name, "v": name})
    return opts


def _filter_rows(tid):
    spec = FILTER_OPTIONS.get(tid)
    if not spec:
        return []
    rows = []
    rows.append({
        "key": "area",
        "name": "地区",
        "init": "",
        "value": _opt_list(spec["area"]),
    })
    rows.append({
        "key": "year",
        "name": "年份",
        "init": "",
        "value": _opt_list(YEAR_VALUES),
    })
    rows.append({
        "key": "genre",
        "name": "剧情",
        "init": "",
        "value": _opt_list(spec["genre"]),
    })
    rows.append({
        "key": "lang",
        "name": "语言",
        "init": "",
        "value": _opt_list(spec["lang"]),
    })
    return rows


class Spider(BaseSpider):
    def __init__(self):
        try:
            super(Spider, self).__init__()
        except Exception:
            pass
        self.host = DEFAULT_HOST
        self.proxy_url = ""

    def init(self, extend=""):
        ext = (extend or "").strip()
        if not ext:
            return
        host = ""
        if ext.startswith("{"):
            try:
                data = json.loads(ext)
                if isinstance(data, dict):
                    host = str(data.get("host") or "").strip()
            except Exception:
                host = ""
        elif ext.startswith("http"):
            host = ext
        if host:
            self.host = host.rstrip("/")
        return

    def isVideoFormat(self, url):
        url = (url or "").lower()
        for ext in (".m3u8", ".mp4", ".flv", ".ts"):
            if ext in url:
                return True
        return False

    def manualVideoCheck(self):
        return True

    def _abs(self, url):
        url = (url or "").strip()
        if not url:
            return ""
        if url.startswith("http"):
            return url
        if url.startswith("//"):
            return "https:" + url
        if url.startswith("/"):
            return self.host + url
        return url

    def _pic(self, url):
        url = _abs_url(url)
        if not url:
            return ""
        return self.proxyUrl({
            "type": "img",
            "url": url,
        })

    def _fetch(self, url, referer="", retries=2, timeout=TIMEOUT_MS):
        ref = referer or (self.host + "/")
        options = {
            "headers": {
                "User-Agent": USER_AGENT,
                "Referer": ref,
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
                "Accept-Encoding": "gzip, deflate",
                "Connection": "keep-alive",
            },
            "timeout": timeout,
            "buffer": 3,
        }
        last_err = ""
        for attempt in range(retries + 1):
            try:
                resp = self.net.req(url, options)
            except Exception as e:
                last_err = str(e)
                if attempt < retries:
                    continue
                raise ValueError("fetch failed: %s" % last_err[:80])
            if resp.get("error"):
                last_err = str(resp.get("error"))
                if attempt < retries:
                    continue
                raise ValueError("fetch failed: %s" % last_err[:80])
            code = int(resp.get("code", 0) or 0)
            raw = resp.get("content", b"")
            if isinstance(raw, str):
                raw = raw.encode("utf-8", "ignore")
            if code == 200:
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
                return raw.decode("utf-8", "ignore")
            if code in RETRY_CODES and attempt < retries:
                continue
            raise ValueError("HTTP %d" % code)
        raise ValueError("fetch failed: %s" % last_err[:80])

    def _fetch_bytes(self, url, referer="", retries=2, timeout=TIMEOUT_MS):
        ref = referer or (self.host + "/")
        options = {
            "headers": {
                "User-Agent": USER_AGENT,
                "Referer": ref,
                "Accept": "image/avif,image/webp,image/apng,image/*,*/*;q=0.8",
                "Connection": "keep-alive",
            },
            "timeout": timeout,
            "buffer": 3,
        }
        last_err = ""
        for attempt in range(retries + 1):
            try:
                resp = self.net.req(url, options)
            except Exception as e:
                last_err = str(e)
                if attempt < retries:
                    continue
                raise ValueError("fetch failed: %s" % last_err[:80])
            if resp.get("error"):
                last_err = str(resp.get("error"))
                if attempt < retries:
                    continue
                raise ValueError("fetch failed: %s" % last_err[:80])
            code = int(resp.get("code", 0) or 0)
            raw = resp.get("content", b"")
            if isinstance(raw, str):
                raw = raw.encode("utf-8", "ignore")
            if code == 200:
                return raw
            if code in RETRY_CODES and attempt < retries:
                continue
            raise ValueError("HTTP %d" % code)
        raise ValueError("fetch failed: %s" % last_err[:80])

    def _to_page(self, pg):
        try:
            value = int(pg)
        except Exception:
            return 1
        if value < 1:
            return 1
        return value

    def _page_meta(self, pg, items):
        if len(items) >= PAGE_SIZE:
            pagecount = pg + 1
        else:
            pagecount = pg
        if pg >= pagecount:
            total = (pagecount - 1) * PAGE_SIZE + len(items)
        else:
            total = 0
        return {
            "page": pg,
            "pagecount": pagecount,
            "limit": PAGE_SIZE,
            "total": total,
        }

    def _show_url(self, tid, area="", genre="", lang="", year="", page=1):
        segs = []
        segs.append(str(tid))
        segs.append(urllib.parse.quote(area, safe=""))
        segs.append("")
        segs.append(urllib.parse.quote(genre, safe=""))
        segs.append(urllib.parse.quote(lang, safe=""))
        segs.append("")
        segs.append("")
        segs.append("")
        segs.append("" if page == 1 else str(page))
        segs.append("")
        segs.append("")
        segs.append(urllib.parse.quote(year, safe=""))
        return "%s/show/%s.html" % (self.host, "-".join(segs))
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍

    def _search_url(self, keyword, page=1):
        url = "%s/search/%s-------------.html" % (
            self.host,
            urllib.parse.quote(keyword, safe=""),
        )
        if page > 1:
            url += "?page=%d" % page
        return url

    def _parse_cards(self, html_text):
        items = []
        for m in CARD_RE.finditer(html_text):
            vid = m.group(1)
            body = m.group(2)
            poster = ""
            src = IMG_SRC_RE.search(body)
            if src:
                poster = src.group(1).strip()
            if not poster:
                original = DATA_ORIG_RE.search(body)
                if original:
                    poster = original.group(1).strip()
            title = ""
            alt = ALT_RE.search(body)
            if alt:
                title = _text(alt.group(1))
            score = ""
            sc = SCORE_RE.search(body)
            if sc:
                score = _text(sc.group(1))
            tag = ""
            tg = TAG_RE.search(body)
            if tg:
                tag = _text(tg.group(1))
            if not vid or not title:
                continue
            remarks = _format_remarks(score)
            if tag:
                remarks = _format_remarks(tag)
            items.append({
                "vod_id": vid,
                "vod_name": title,
                "vod_pic": self._pic(poster),
                "vod_remarks": remarks,
                "style": {
                    "type": "rect",
                    "ratio": ASPECT,
                },
            })
        return items

    def _parse_rank(self, html_text):
        items = []
        for m in RANK_RE.finditer(html_text):
            poster = m.group(1).strip()
            vid = m.group(2)
            title = _text(m.group(3))
            score = m.group(4).strip()
            if not vid or not title:
                continue
            items.append({
                "vod_id": vid,
                "vod_name": title,
                "vod_pic": self._pic(poster),
                "vod_remarks": _format_remarks(score + "分"),
                "style": {
                    "type": "rect",
                    "ratio": ASPECT,
                },
            })
        return items

    def _parse_sources(self, html_text, vid):
        tabs = TAB_RE.findall(html_text)
        tabs = sorted(tabs, key=lambda x: int(x[0]))
        lines = []
        for sid, name in tabs:
            pattern = (
                r'<a[^>]*href="/play/'
                + re.escape(vid)
                + "-"
                + re.escape(sid)
                + r'-(\d+)\.html"[^>]*>([^<]*)</a>'
            )
            ep_re = re.compile(pattern)
            episodes = []
            for em in ep_re.finditer(html_text):
                ep_name = _clean_ep_name(em.group(2))
                if not ep_name:
                    ep_name = "第" + em.group(1) + "集"
                episodes.append({
                    "name": ep_name,
                    "url": "%s/play/%s-%s-%s.html" % (
                        self.host,
                        vid,
                        sid,
                        em.group(1),
                    ),
                })
            if episodes:
                lines.append({
                    "sid": int(sid),
                    "name": name.strip(),
                    "episodes": episodes,
                })
        return lines

    def _parse_related(self, html_text):
        idx = html_text.find("猜你喜欢")
        if idx < 0:
            return []
        tail = html_text[idx:]
        related = []
        seen = set()
        for m in CARD_RE.finditer(tail):
            vid = m.group(1)
            body = m.group(2)
            if vid in seen:
                continue
            seen.add(vid)
            title = ""
            alt = ALT_RE.search(body)
            if alt:
                title = _text(alt.group(1))
            if not vid or not title:
                continue
            related.append({
                "vid": vid,
                "title": title,
            })
        return related

    def _build_summary(self, title, category, line_name, vid, related, synopsis):
        lines = []
        lines.append("🦋 蝴蝶影视交流群: @tvshare23")
        lines.append("当前主站: " + self.host)
        lines.append(BAR28)
        body = ""
        if synopsis:
            body = synopsis.strip()
        if body:
            lines.append(body)
        else:
            lines.append("标题：" + title)
            lines.append("分类：" + category)
            lines.append("片源：" + line_name)
            lines.append("编号：" + vid)
            if related:
                shown = related[:6]
                names = []
                for r in shown:
                    names.append(r["title"])
                if names:
                    lines.append("相关推荐：" + "、".join(names))
        return "\n".join(lines)

    def _not_found(self, msg="未找到该影片"):
        return {
            "list": [],
            "msg": msg,
        }

    def homeContent(self, filter):
        classes = []
        for tid in ("1", "2", "3", "4"):
            classes.append({
                "type_id": tid,
                "type_name": TYPE_NAMES[tid],
            })
        classes.append({
            "type_id": "rank",
            "type_name": "排行榜",
        })
        result = {
            "class": classes,
        }
        if filter:
            filters = {}
            for tid in ("1", "2", "3", "4"):
                filters[tid] = _filter_rows(tid)
            result["filters"] = filters
        return result

    def homeVideoContent(self):
        url = self.host + "/"
        html_text = self._fetch(url)
        items = self._parse_cards(html_text)
        return {
            "list": items,
            "page": 1,
            "pagecount": 1,
            "limit": PAGE_SIZE,
            "total": len(items),
        }

    def categoryContent(self, tid, pg, filter, extend):
        if not isinstance(extend, dict):
            extend = {}
        page = self._to_page(pg)
        tid = str(tid or "")
        if tid == "rank":
            if page > 1:
                return {
                    "list": [],
                    "page": page,
                    "pagecount": 1,
                    "limit": PAGE_SIZE,
                    "total": 0,
                }
            html_text = self._fetch(self.host + "/label/rank.html")
            items = self._parse_rank(html_text)
            return {
                "list": items,
                "page": page,
                "pagecount": 1,
                "limit": PAGE_SIZE,
                "total": len(items),
            }
        area = str(extend.get("area") or "")
        genre = str(extend.get("genre") or "")
        lang = str(extend.get("lang") or "")
        year = str(extend.get("year") or "")
        url = self._show_url(tid, area, genre, lang, year, page)
        html_text = self._fetch(url)
        items = self._parse_cards(html_text)
        meta = self._page_meta(page, items)
        meta["list"] = items
        return meta

    def searchContent(self, key, quick, pg):
        keyword = (key or "").strip()
        if not keyword:
            return {
                "list": [],
                "page": 1,
                "pagecount": 1,
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                "limit": PAGE_SIZE,
                "total": 0,
            }
        page = self._to_page(pg)
        url = self._search_url(keyword, page)
        html_text = self._fetch(url)
        items = self._parse_cards(html_text)
        meta = self._page_meta(page, items)
        meta["list"] = items
        return meta

    def _parse_detail(self, html_text, vid):
        if "player_name" not in html_text and "playlist1" not in html_text:
            raise ValueError("未找到该影片")
        title = ""
        tm = TITLE_RE.search(html_text)
        if tm:
            title = _text(tm.group(1))
            idx = title.find("详情介绍")
            if idx >= 0:
                title = title[:idx].strip()
        poster = ""
        pm = POSTER_RE.search(html_text)
        if pm:
            poster = pm.group(1).strip()
        score = ""
        sc = SCORE_RE.search(html_text)
        if sc:
            score = _text(sc.group(1))
        actors = []
        cm = CAST_RE.search(html_text)
        if cm:
            for name in cm.group(1).split(","):
                name = _text(name)
                if name:
                    actors.append(name)
        year = ""
        dm = DATE_RE.search(html_text)
        if dm:
            year = dm.group(1).strip()
        lang = ""
        lm = LANG_RE.search(html_text)
        if lm:
            lang = _text(lm.group(1))
        synopsis = ""
        sm = SYNOPSIS_RE.search(html_text)
        if sm:
            synopsis = _text(sm.group(1))
        if synopsis and not _is_clean(synopsis):
            synopsis = ""
        type_id = ""
        gm = GENRE_TAG_RE.search(html_text)
        if gm:
            type_id = gm.group(1)
        type_name = TYPE_NAMES.get(type_id, "")
        lines = self._parse_sources(html_text, vid)
        if not lines:
            raise ValueError("未找到该影片")
        related = self._parse_related(html_text)
        related = [r for r in related if _is_clean(r["title"])]
        main = lines[0]
        main_eps = len(main["episodes"])
        from_names = []
        url_parts = []
        for line in lines:
            from_names.append(line["name"])
            eps = []
            for ep in line["episodes"]:
                eps.append("%s$%s" % (ep["name"], ep["url"]))
            if line is main and main_eps == 1:
                for r in related:
                    clean_title = _clean_ep_name(r["title"])
                    play_url = "%s/play/%s-1-1.html" % (self.host, r["vid"])
                    eps.append("%s$%s@@@%s" % (clean_title, play_url, clean_title))
            url_parts.append("#".join(eps))
        if main_eps > 1 and related:
            from_names.append("相关推荐")
            rel_eps = []
            for r in related:
                clean_title = _clean_ep_name(r["title"])
                rel_eps.append("%s$rel:%s" % (clean_title, r["vid"]))
            url_parts.append("#".join(rel_eps))
        actor_list = list(actors)
        actor_list.append(BRAND_ACTOR)
        vod_actor = "，".join(actor_list)
        remarks = _format_remarks(score + "分" if score else "")
        summary = self._build_summary(
            title,
            type_name,
            main["name"],
            vid,
            related,
            synopsis,
        )
        item = {
            "vod_id": vid,
            "vod_name": title,
            "vod_pic": self._pic(poster),
            "vod_bg": self._abs(poster),
            "vod_background": self._abs(poster),
            "vod_banner": self._abs(poster),
            "vod_actor": vod_actor,
            "vod_director": BRAND_DIRECTOR,
            "vod_remarks": remarks,
            "vod_content": summary,
            "type_name": type_name,
            "vod_year": year,
            "vod_lang": lang,
            "vod_play_from": "$$$".join(from_names),
            "vod_play_url": "$$$".join(url_parts),
        }
        return item

    def _detail(self, vid):
        url = "%s/detail/%s.html" % (self.host, vid)
        html_text = self._fetch(url)
        return self._parse_detail(html_text, vid)

    def detailContent(self, ids):
        if not ids:
            return {
                "list": [],
            }
        items = []
        for vid in ids:
            try:
                item = self._detail(str(vid))
            except Exception as e:
                return {
                    "list": [],
                    "msg": str(e)[:120] or "详情加载失败",
                }
            items.append(item)
        return {
            "list": items,
        }

    def _extract_play_url(self, play_url):
        vid_m = re.search(r"/play/(\d+)-\d+-\d+\.html", play_url)
        referer = self.host + "/"
        if vid_m:
            referer = "%s/detail/%s.html" % (self.host, vid_m.group(1))
        try:
            html_text = self._fetch(play_url, referer=referer)
        except Exception:
            return None
        pm = PLAY_URL_RE.search(html_text)
        if not pm:
            return None
        raw_url = _unescape_url(pm.group(1))
        if not raw_url:
            return None
        header = {
            "User-Agent": USER_AGENT,
            "Referer": play_url,
        }
        if ".m3u8" in raw_url.lower():
            return {
                "parse": 0,
                "url": raw_url,
                "header": header,
            }
        return {
            "parse": 1,
            "url": raw_url,
            "header": header,
        }

    def _resolve_first_episode(self, vid):
        try:
            item = self._detail(str(vid))
        except Exception as e:
            return {
                "parse": 0,
                "url": "",
                "msg": str(e)[:120] or "详情加载失败",
            }
        froms = str(item.get("vod_play_from") or "").split("$$$")
        urls = str(item.get("vod_play_url") or "").split("$$$")
        if not froms or not urls:
            return {
                "parse": 0,
                "url": "",
                "msg": "该影片暂无可用线路",
            }
        first_eps = urls[0].split("#") if urls[0] else []
        if not first_eps:
            return {
                "parse": 0,
                "url": "",
                "msg": "该影片暂无可用分集",
            }
        first_value = first_eps[0].split("$", 1)[1] if "$" in first_eps[0] else first_eps[0]
        if "@@@" in first_value:
            first_value = first_value.split("@@@", 1)[0]
        if first_value.startswith("rel:"):
            return {
                "parse": 0,
                "url": "",
                "msg": "播放解析失败",
            }
        if not first_value.startswith("http"):
            return {
                "parse": 0,
                "url": "",
                "msg": "播放地址无效",
            }
        result = self._extract_play_url(first_value)
        if result:
            return result
        return {
            "parse": 0,
            "url": "",
            "msg": "播放解析失败",
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        }

    def playerContent(self, flag, id, vipFlags=None):
        if not isinstance(vipFlags, list):
            vipFlags = []
        value = str(id or "").strip()
        if not value:
            return {
                "parse": 0,
                "url": "",
                "msg": "缺少播放地址",
            }
        if value.startswith("rel:"):
            vid = value[4:].strip()
            if not vid:
                return {
                    "parse": 0,
                    "url": "",
                    "msg": "相关视频编号无效",
                }
            return self._resolve_first_episode(vid)
        if "@@@" in value:
            play_url = value.split("@@@", 1)[0].strip()
            if play_url.startswith("/"):
                play_url = self.host + play_url
            if not play_url.startswith("http"):
                return {
                    "parse": 0,
                    "url": "",
                    "msg": "播放地址无效",
                }
            result = self._extract_play_url(play_url)
            if result:
                return result
            vid_m = re.search(r"/play/(\d+)-\d+-\d+\.html", play_url)
            if vid_m:
                return self._resolve_first_episode(vid_m.group(1))
            return {
                "parse": 0,
                "url": "",
                "msg": "播放解析失败",
            }
        if value.startswith("/"):
            value = self.host + value
        if not value.startswith("http"):
            return {
                "parse": 0,
                "url": "",
                "msg": "播放地址无效",
            }
        result = self._extract_play_url(value)
        if result:
            return result
        return {
            "parse": 0,
            "url": "",
            "msg": "播放解析失败",
        }

    def liveContent(self, url):
        return ""

    def proxy(self, params):
        if not isinstance(params, dict):
            return [404, "text/plain", b""]
        url = str(params.get("url") or "")
        if not url.startswith("http"):
            return [404, "text/plain", b""]
        try:
            raw = self._fetch_bytes(url, referer=self.host + "/")
        except Exception:
            return [404, "text/plain", b""]
        if len(raw) > 20971520:
            return [413, "text/plain", b""]
        mime = _img_mime(raw[:16])
        if not mime:
            return [404, "text/plain", b""]
        return [200, mime, raw]

    def action(self, action):
        return {}

    def destroy(self):
        return None

# --- System Signature ---
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
