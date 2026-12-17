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
