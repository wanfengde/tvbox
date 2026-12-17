# AGE动漫 FongMi 爬虫 v1.1.0（Rocky，2026-12-04）
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
import gzip
import json
import re
import zlib
from urllib.parse import quote

try:
    from base.spider import Spider as BaseSpider
except ImportError:
    class BaseSpider(object):
        pass


DEFAULT_HOST = "https://www.agedm.io"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
TIMEOUT_MS = 8000
BRAND_ACTOR = "🦋 TG群: @tvshare23"
BRAND_DIRECTOR = "🦋 蝴蝶影视"
BRAND = "蝴蝶影视"
SITE_NAME = "AGE动漫"
LINE_NAME = "蝴蝶专线"
COVER = "https://cdn.aqdstatic.com:966/age/covers/"
PAGE_SIZE = 20
ASPECT = 0.72
MSG_NOT_FOUND = "未找到该影片"
MSG_NETWORK = "网络请求失败，请稍后重试"
MSG_NO_PLAY = "未找到播放地址"
MSG_BAD_PLAY = "播放地址无效"

AREA_OPTS = [
    "日本",
    "中国",
    "欧美",
]
VERSION_OPTS = [
    "TV",
    "剧场版",
    "OVA",
]
INITIAL_OPTS = [
    "A",
    "B",
    "C",
    "D",
    "E",
    "F",
    "H",
    "I",
    "J",
    "K",
    "L",
    "M",
    "N",
    "O",
    "P",
    "Q",
    "R",
    "S",
    "T",
    "U",
    "V",
    "W",
    "X",
    "Y",
    "Z",
]
YEAR_OPTS = [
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
    "2009",
    "2008",
    "2007",
    "2006",
    "2005",
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
    "2004",
    "2003",
    "2002",
    "2001",
    "2000以前",
]
QUARTER_OPTS = [
    ("1", "1月"),
    ("4", "4月"),
    ("7", "7月"),
    ("10", "10月"),
]
STATUS_OPTS = [
    "连载",
    "完结",
    "未播放",
]
TYPE_OPTS = [
    "搞笑",
    "运动",
    "励志",
    "热血",
    "战斗",
    "竞技",
    "校园",
    "青春",
    "爱情",
    "恋爱",
    "冒险",
    "后宫",
    "百合",
    "治愈",
    "萝莉",
    "魔法",
    "悬疑",
    "推理",
    "奇幻",
    "科幻",
    "游戏",
    "神魔",
    "恐怖",
    "血腥",
    "机战",
    "战争",
    "犯罪",
    "历史",
    "社会",
    "职场",
    "剧情",
    "伪娘",
    "耽美",
    "童年",
    "教育",
    "亲子",
    "真人",
    "歌舞",
    "肉番",
    "美少女",
    "轻小说",
    "吸血鬼",
    "女性向",
    "泡面番",
    "欢乐向",
]
RESOURCE_OPTS = [
    "BDRIP",
    "AGE-RIP",
]

CLASSES = [
    {
        "type_id": "latest",
        "type_name": "最新更新",
    },
    {
        "type_id": "catalog",
        "type_name": "全部动漫",
    },
    {
        "type_id": "update",
        "type_name": "一周更新",
    },
    {
        "type_id": "rank",
        "type_name": "排行榜",
    },
]

VIDEO_SUFFIXES = [
    ".m3u8",
    ".mp4",
    ".flv",
    ".mkv",
    ".avi",
    ".ts",
    ".mpd",
]

RETRY_CODES = [
    451,
    403,
    429,
]

VIDEO_ITEM_RE = re.compile(r'<div class="video_item">[\s\S]*?(?:<span class="video_item--info[^>]*>([^<]*)</span>)?[\s\S]*?<a href="[^"]*/detail/(\d+)"[^>]*>([^<]+)</a>')
CATALOG_ITEM_RE = re.compile(r'<div class="card cata_video_item[\s\S]*?<a href="[^"]*/detail/(\d+)"[^>]*title="([^"]*)"[\s\S]*?<span class="video_play_status[^>]*>([^<]*)</span>[\s\S]*?<div class="video_detail_info"><span>剧情类型：</span>([^<]*)</div>')
RANK_ITEM_RE = re.compile(r'<div class="rank_list_item d-flex">[\s\S]*?<div class="rank_list_item_no[^>]*>(\d+)</div>[\s\S]*?<a href="[^"]*/detail/(\d+)"[^>]*>([^<]+)</a>[\s\S]*?<div class="rank_list_item_views">([^<]*)</div>')
INFO_ITEM_RE = re.compile(r'<li><span class="detail_imform_tag">([^：<]+)：</span><span class="detail_imform_value">([^<]*)</span></li>')
LINE_BTN_RE = re.compile(r'<button[^>]*data-bs-target="#playlist-source-([^"]+)"[^>]*>([\s\S]*?)</button>')
SPAN_STRIP_RE = re.compile(r'<span[^>]*>[\s\S]*?</span>')
PANE_RE = re.compile(r'id="playlist-source-([^"]+)"')
PLAY_A_RE = re.compile(r'<a href="/play/(\d+)/(\d+)/(\d+)"[^>]*>([^<]*)</a>')
TITLE_RE = re.compile(r'<title>([\s\S]*?)</title>')
H2_TITLE_RE = re.compile(r'<h2 class="video_detail_title">([\s\S]*?)</h2>')
DESC_META_RE = re.compile(r'<meta name="description" content="([^"]*)"')
DESC_DIV_RE = re.compile(r'<div class="video_detail_desc[^>]*>([\s\S]*?)</div>')
IFRAME_ID_RE = re.compile(r'<iframe[^>]*id="iframeForVideo"[^>]*src="([^"]+)"')
IFRAME_ANY_RE = re.compile(r'<iframe[^>]*src="([^"]+)"')
VURL_RE = re.compile(r"var Vurl\s*=\s*'([^']+)'")
TAG_RE = re.compile(r"<[^>]*>")
WS_RE = re.compile(r"\s+")


def decode_entities(s):
    if not s:
        return ""
    t = str(s)
    t = t.replace("&lt;", "<")
    t = t.replace("&gt;", ">")
    t = t.replace("&quot;", '"')
    t = t.replace("&#39;", "'")
    t = t.replace("&nbsp;", " ")
    t = t.replace("&amp;", "&")
    return t


def strip_tags(s):
    if not s:
        return ""
    t = TAG_RE.sub("", str(s))
    return WS_RE.sub(" ", decode_entities(t)).strip()


def clean_ep_name(name):
    s = str(name or "").strip()
    s = s.replace("$", "")
    s = s.replace("#", "")
    s = s.strip()
    return s if s else "正片"


def _opts(values):
    out = [
        {
            "n": "全部",
            "v": "",
        },
    ]
    for v in values:
        out.append(
            {
                "n": v,
                "v": v,
            }
        )
    return out


def _opts_pairs(pairs):
    out = [
        {
            "n": "全部",
            "v": "",
        },
    ]
    for val, name in pairs:
        out.append(
            {
                "n": name,
                "v": val,
            }
        )
    return out


def _catalog_filters():
    return [
        {
            "key": "area",
            "name": "地区",
            "init": "",
            "value": _opts(AREA_OPTS),
        },
        {
            "key": "version",
            "name": "版本",
            "init": "",
            "value": _opts(VERSION_OPTS),
        },
        {
            "key": "initial",
            "name": "首字母",
            "init": "",
            "value": _opts(INITIAL_OPTS),
        },
        {
            "key": "year",
            "name": "年份",
            "init": "",
            "value": _opts(YEAR_OPTS),
        },
        {
            "key": "quarter",
            "name": "季度",
            "init": "",
            "value": _opts_pairs(QUARTER_OPTS),
        },
        {
            "key": "status",
            "name": "状态",
            "init": "",
            "value": _opts(STATUS_OPTS),
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        },
        {
            "key": "type",
            "name": "类型",
            "init": "",
            "value": _opts(TYPE_OPTS),
        },
        {
            "key": "resource",
            "name": "资源",
            "init": "",
            "value": _opts(RESOURCE_OPTS),
        },
        {
            "key": "sort",
            "name": "排序",
            "init": "time",
            "value": [
                {
                    "n": "时间",
                    "v": "time",
                },
                {
                    "n": "点击量",
                    "v": "点击量",
                },
            ],
        },
    ]


def _empty_result():
    return {
        "code": 0,
        "text": "",
        "err": "",
        "kind": "network",
    }


class Spider(BaseSpider):
    def __init__(self):
        super(Spider, self).__init__()
        self.host = DEFAULT_HOST
        self.siteUrl = DEFAULT_HOST
        self.options = {}
        self._page_cache = {}

    def init(self, extend=""):
        host = ""
        ext = extend
        if isinstance(ext, str) and ext.strip():
            text = ext.strip()
            if text.startswith("http"):
                host = text
            else:
                try:
                    data = json.loads(text)
                    if isinstance(data, dict):
                        host = str(data.get("host") or "")
                except Exception:
                    pass
        elif isinstance(ext, dict):
            host = str(ext.get("host") or "")
        if host.startswith("http"):
            self.host = host.rstrip("/")
            self.siteUrl = self.host
        return None

    def isVideoFormat(self, url):
        low = str(url or "").lower()
        for suffix in VIDEO_SUFFIXES:
            if suffix in low:
                return True
        return False

    def manualVideoCheck(self):
        return False

    def destroy(self):
        self.options = {}
        self._page_cache = {}
        return None

    def _fetch_cached(self, url, referer=None):
        key = str(url)
        cached = self._page_cache.get(key)
        if cached is not None:
            return cached
        res = self._fetch(url, referer)
        if res["code"] == 200 and res["text"]:
            self._page_cache[key] = res
        return res

    def _fetch(self, url, referer=None):
        if not url:
            return _empty_result()
        target = str(url)
        if target.startswith("//"):
            target = "https:" + target
        elif target.startswith("/"):
            target = self.host + target
        headers = {
            "User-Agent": UA,
            "Referer": referer if referer else (self.host + "/"),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9",
            "Accept-Encoding": "gzip, deflate",
            "Connection": "keep-alive",
        }
        last_err = ""
        for attempt in range(2):
            try:
                resp = self.net.req(
                    target,
                    {
                        "headers": headers,
                        "timeout": TIMEOUT_MS,
                        "buffer": 3,
                    },
                )
            except Exception as e:
                last_err = str(e)
                if attempt == 0:
                    continue
                result = _empty_result()
                result["err"] = last_err
                return result
            if not isinstance(resp, dict):
                last_err = "net.req 回传格式异常"
                if attempt == 0:
                    continue
                result = _empty_result()
                result["err"] = last_err
                return result
            err_text = resp.get("error") or ""
            if err_text:
                last_err = str(err_text)
                if attempt == 0:
                    continue
                result = _empty_result()
                result["err"] = last_err
                return result
            code = resp.get("code") or 0
            if code in RETRY_CODES and attempt == 0:
                last_err = "HTTP %s" % code
                continue
            raw = resp.get("content") or b""
            if isinstance(raw, str):
                raw = raw.encode("utf-8", errors="ignore")
            headers_out = resp.get("headers") or {}
            enc = ""
            if isinstance(headers_out, dict):
                for key in headers_out:
                    if str(key).lower() == "content-encoding":
                        value = headers_out[key]
                        if isinstance(value, list):
                            enc = ", ".join(str(v) for v in value)
                        else:
                            enc = str(value)
                        break
            enc = enc.lower()
            if raw[:2] == b"\x1f\x8b" or "gzip" in enc:
                try:
                    raw = gzip.decompress(raw)
                except Exception:
                    try:
                        raw = zlib.decompress(raw, 31)
                    except Exception:
                        pass
            elif "deflate" in enc:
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
            err = ""
            kind = ""
            if code != 200:
                err = "HTTP %s" % code
                kind = "http"
            return {
                "code": code,
                "text": text,
                "err": err,
                "kind": kind,
            }
        result = _empty_result()
        result["err"] = last_err
        return result

    def _card(self, vid, name, remarks):
        return {
            "vod_id": vid,
            "vod_name": name,
            "vod_pic": COVER + vid + ".jpg",
            "vod_remarks": remarks,
            "style": {
                "type": "rect",
                "ratio": ASPECT,
            },
        }

    def _parse_video_items(self, html):
        raw = []
        seen = set()
        for m in VIDEO_ITEM_RE.finditer(html or ""):
            status = decode_entities(m.group(1) or "").strip()
            vid = m.group(2)
            name = strip_tags(m.group(3))
            if not vid or not name or vid in seen:
                continue
            seen.add(vid)
            raw.append(
                {
                    "vid": vid,
                    "title": name,
                    "status": status,
                }
            )
        return raw

    def _video_cards(self, html):
        cards = []
        for it in self._parse_video_items(html):
            remarks = (BRAND + " | " + it["status"]) if it["status"] else BRAND
            cards.append(self._card(it["vid"], it["title"], remarks))
        return cards

    def _catalog_cards(self, html):
        cards = []
        seen = set()
        for m in CATALOG_ITEM_RE.finditer(html or ""):
            vid = m.group(1)
            name = decode_entities(m.group(2)).strip()
            status = decode_entities(m.group(3) or "").strip()
            if not vid or not name or vid in seen:
                continue
            seen.add(vid)
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            remarks = (BRAND + " | " + status) if status else BRAND
            cards.append(self._card(vid, name, remarks))
        return cards

    def _rank_cards(self, html):
        cards = []
        seen = set()
        for m in RANK_ITEM_RE.finditer(html or ""):
            vid = m.group(2)
            name = strip_tags(m.group(3))
            views = decode_entities(m.group(4) or "").strip()
            if not vid or not name or vid in seen:
                continue
            seen.add(vid)
            remarks = (BRAND + " | 排行榜 · " + views) if views else BRAND
            cards.append(self._card(vid, name, remarks))
        return cards

    def _catalog_value(self, filters, key):
        v = filters.get(key)
        if v is None:
            return "all"
        s = str(v).strip()
        if s == "" or s == "全部":
            return "all"
        return s

    def _catalog_url(self, extend, page):
        f = extend if isinstance(extend, dict) else {}
        version = self._catalog_value(f, "version")
        year = self._catalog_value(f, "year")
        initial = self._catalog_value(f, "initial")
        type_v = self._catalog_value(f, "type")
        resource = self._catalog_value(f, "resource")
        sort = self._catalog_value(f, "sort")
        if sort == "all":
            sort = "time"
        area = self._catalog_value(f, "area")
        quarter = self._catalog_value(f, "quarter")
        status = self._catalog_value(f, "status")
        segs = [
            version,
            year,
            initial,
            type_v,
            resource,
            sort,
            str(page),
        ]
        if area != "all" or quarter != "all" or status != "all":
            segs.append(area)
            segs.append(quarter)
            segs.append(status)
        return self.host + "/catalog/" + "-".join(segs)

    def homeContent(self, filter):
        classes = []
        for c in CLASSES:
            classes.append(dict(c))
        result = {
            "class": classes,
        }
        if filter:
            result["filters"] = {
                "catalog": _catalog_filters(),
            }
        return result

    def homeVideoContent(self):
        res = self._fetch(self.host + "/", self.host + "/")
        return {
            "list": self._video_cards(res["text"]),
        }

    def _page_form(self, items, page):
        count = len(items)
        if count == 0:
            return {
                "list": [],
                "page": page,
                "pagecount": 1,
                "limit": PAGE_SIZE,
                "total": 0,
            }
        if count >= PAGE_SIZE:
            return {
                "list": items,
                "page": page,
                "pagecount": page + 1,
                "limit": PAGE_SIZE,
                "total": page * PAGE_SIZE + 1,
            }
        return {
            "list": items,
            "page": page,
            "pagecount": page,
            "limit": PAGE_SIZE,
            "total": (page - 1) * PAGE_SIZE + count,
        }

    def _to_page(self, pg):
        try:
            page = int(pg)
        except Exception:
            page = 1
        if page < 1:
            page = 1
        return page

    def categoryContent(self, tid, pg, filter, extend):
        page = self._to_page(pg)
        cid = str(tid or "").strip("/")
        if not cid:
            cid = "latest"
        items = []
        if cid == "latest":
            if page <= 1:
                res = self._fetch(self.host + "/", self.host + "/")
                items = self._video_cards(res["text"])
        elif cid == "catalog":
            url = self._catalog_url(extend, page)
            res = self._fetch(url, self.host + "/")
            items = self._catalog_cards(res["text"])
        elif cid == "update":
            if page <= 1:
                res = self._fetch(self.host + "/update", self.host + "/")
                items = self._video_cards(res["text"])
        elif cid == "rank":
            if page <= 1:
                res = self._fetch(self.host + "/rank", self.host + "/")
                items = self._rank_cards(res["text"])
        return self._page_form(items, page)

    def searchContent(self, key, quick, pg="1"):
        page = self._to_page(pg)
        keyword = str(key or "").strip()
        items = []
        if keyword and page <= 1:
            url = self.host + "/search?query=" + quote(keyword, safe="")
            res = self._fetch(url, self.host + "/")
            items = self._catalog_cards(res["text"])
        return self._page_form(items, page)

    def _parse_info(self, html):
        info = {}
        for m in INFO_ITEM_RE.finditer(html or ""):
            info[m.group(1).strip()] = decode_entities(m.group(2) or "").strip()
        return info

    def _parse_episodes(self, html):
        names = {}
        for m in LINE_BTN_RE.finditer(html or ""):
            raw = SPAN_STRIP_RE.sub("", m.group(2) or "")
            nm = strip_tags(raw)
            if m.group(1) and nm:
                names[m.group(1)] = nm
        panes = []
        for m in PANE_RE.finditer(html or ""):
            panes.append((m.group(1), m.start()))
        lines = {}
        order = []
        for m in PLAY_A_RE.finditer(html or ""):
            line_no = int(m.group(2))
            ep_no = int(m.group(3))
            ep_name = clean_ep_name(m.group(4))
            key = ""
            for pkey, pidx in reversed(panes):
                if pidx < m.start():
                    key = pkey
                    break
            if line_no not in lines:
                lines[line_no] = {
                    "line": line_no,
                    "key": key,
                    "eps": [],
                    "seen": set(),
                }
                order.append(line_no)
            if ep_no in lines[line_no]["seen"]:
                continue
            lines[line_no]["seen"].add(ep_no)
            lines[line_no]["eps"].append(
                {
                    "ep": ep_no,
                    "name": ep_name,
                }
            )
        out = []
        for line_no in sorted(order):
            ln = lines[line_no]
            ln["eps"].sort(key=lambda e: e["ep"])
            lname = names.get(ln["key"]) or ("线路" + str(line_no))
            out.append(
                {
                    "line": line_no,
                    "key": ln["key"],
                    "name": lname,
                    "eps": ln["eps"],
                }
            )
        return out

    def _parse_related(self, html, self_vid):
        wi = (html or "").find("video_detail_recommend_wrapper")
        if wi < 0:
            return []
        rel = []
        for it in self._parse_video_items(html[wi:]):
            if it["vid"] == self_vid:
                continue
            rel.append(it)
        return rel

    def _brand_block(self):
        lines = [
            "🦋 蝴蝶影视官方交流群：@tvshare23",
            "当前主站：" + self.host,
            "━" * 28,
            "━" * 7,
        ]
        return "\n".join(lines)

    def _summary(self, desc, name, type_name, vid, related):
        block = self._brand_block()
        if desc:
            return block + "\n" + desc
        titles = []
        for r in related:
            if r["title"] and len(titles) < 6:
                titles.append(r["title"])
        lines = [
            "标题：" + name,
            "分类：" + type_name,
            "片源：蝴蝶专线",
            "编号：" + vid,
            "相关推荐：" + "、".join(titles),
        ]
        return block + "\n" + "\n".join(lines)

    def _detail(self, video_id):
        raw = str(video_id or "")
        vid = raw
        if vid.startswith("age/"):
            vid = vid[4:]
        vid = vid.strip()
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        if not vid or not vid.isdigit():
            return {
                "list": [],
                "msg": MSG_NOT_FOUND,
            }
        detail_url = self.host + "/detail/" + vid
        res = self._fetch_cached(detail_url, self.host + "/")
        if res["kind"] == "network":
            self.net.sleep(800)
            res = self._fetch_cached(detail_url, self.host + "/")
        if res["kind"] == "network":
            return {
                "list": [],
                "msg": MSG_NETWORK,
            }
        if res["code"] != 200:
            return {
                "list": [],
                "msg": MSG_NETWORK,
            }
        html = res["text"]
        if not html:
            return {
                "list": [],
                "msg": MSG_NETWORK,
            }
        name = ""
        tm = TITLE_RE.search(html)
        if tm:
            name = strip_tags(tm.group(1))
            if name.endswith(" - AGE动漫"):
                name = name[: -len(" - AGE动漫")]
        if not name:
            h2 = H2_TITLE_RE.search(html)
            if h2:
                name = strip_tags(h2.group(1))
        if not name:
            return {
                "list": [],
                "msg": MSG_NOT_FOUND,
            }
        desc = ""
        dm = DESC_META_RE.search(html)
        if dm:
            desc = decode_entities(dm.group(1)).strip()
        if not desc:
            dd = DESC_DIV_RE.search(html)
            if dd:
                desc = strip_tags(dd.group(1))
        info = self._parse_info(html)
        lines = self._parse_episodes(html)
        related = self._parse_related(html, vid)
        type_name = info.get("剧情类型") or info.get("动画种类") or ""
        play_status = info.get("播放状态") or ""
        year = ""
        first = info.get("首播时间") or ""
        if len(first) >= 4 and first[:4].isdigit():
            year = first[:4]
        primary = -1
        for i, ln in enumerate(lines):
            if ln["line"] == 2:
                primary = i
        if primary < 0 and lines:
            primary = 0
        order = []
        if primary >= 0:
            order.append(primary)
        for i in range(len(lines)):
            if i != primary:
                order.append(i)
        play_from = []
        play_url = []
        for pos, li in enumerate(order):
            ln = lines[li]
            if not ln["eps"]:
                continue
            ep_strs = []
            for e in ln["eps"]:
                token = "play:" + vid + ":" + str(ln["line"]) + ":" + str(e["ep"])
                ep_strs.append(clean_ep_name(e["name"]) + "$" + token)
            play_from.append(LINE_NAME if pos == 0 else ln["name"])
            play_url.append("#".join(ep_strs))
        if related:
            ep_strs = []
            for r in related:
                ep_strs.append(clean_ep_name(r["title"]) + "$" + "rel:" + r["vid"])
            play_from.append("相关推荐")
            play_url.append("#".join(ep_strs))
        if not play_from:
            return {
                "list": [],
                "msg": MSG_NOT_FOUND,
            }
        max_ep = 0
        for ln in lines:
            for e in ln["eps"]:
                if e["ep"] > max_ep:
                    max_ep = e["ep"]
        status = BRAND
        if max_ep > 0:
            n = ("0" + str(max_ep)) if max_ep < 10 else str(max_ep)
            status = BRAND + " | 第" + n + "集"
            if play_status == "完结":
                status = status + "(完结)"
        elif play_status:
            status = BRAND + " | " + play_status
        poster = COVER + vid + ".jpg"
        vod = {
            "vod_id": raw,
            "vod_name": name,
            "vod_pic": poster,
            "vod_bg": poster,
            "vod_background": poster,
            "vod_banner": poster,
            "vod_actor": BRAND_ACTOR,
            "vod_director": BRAND_DIRECTOR,
            "vod_remarks": status,
            "vod_content": self._summary(desc, name, type_name, vid, related),
            "vod_play_from": "$$$".join(play_from),
            "vod_play_url": "$$$".join(play_url),
        }
        if year:
            vod["vod_year"] = year
        return {
            "list": [
                vod,
            ],
        }

    def detailContent(self, ids):
        if not ids:
            return {
                "list": [],
            }
        responses = self.net.map(
            list(ids),
            lambda video_id, index: self._detail(video_id),
            4,
        )
        for response in responses:
            if not response.get("list"):
                return {
                    "list": [],
                    "msg": response.get("msg") or MSG_NOT_FOUND,
                }
        merged = []
        for response in responses:
            for item in response["list"]:
                merged.append(item)
        result = dict(responses[0])
        result["list"] = merged
        return result

    def _play_headers(self, play_url):
        return {
            "User-Agent": UA,
            "Referer": play_url,
        }

    def _extract_iframe(self, html):
        m = IFRAME_ID_RE.search(html or "")
        if m and m.group(1):
            return decode_entities(m.group(1))
        m2 = IFRAME_ANY_RE.search(html or "")
        if m2 and m2.group(1):
            return decode_entities(m2.group(1))
        return ""

    def _direct_result(self, direct, headers):
        result = {
            "parse": 0,
            "url": direct,
            "header": headers,
        }
        low = direct.lower()
        has_suffix = False
        for suffix in VIDEO_SUFFIXES:
            if suffix in low:
                has_suffix = True
                break
        if not has_suffix:
            result["format"] = "hls"
        return result

    def _resolve_direct(self, vid, line, ep):
        play_url = self.host + "/play/" + vid + "/" + str(line) + "/" + str(ep)
        headers = self._play_headers(play_url)
        res = self._fetch_cached(play_url, self.host + "/detail/" + vid)
        if res["kind"] == "network" or res["code"] != 200:
            return {
                "parse": 0,
                "msg": MSG_NETWORK,
            }
        iframe_url = self._extract_iframe(res["text"])
        if not iframe_url:
            return {
                "parse": 1,
                "url": play_url,
                "header": headers,
            }
        ires = self._fetch(iframe_url, play_url)
        if ires["kind"] == "network" or ires["code"] != 200:
            return {
                "parse": 1,
                "url": iframe_url,
                "header": headers,
            }
        v = VURL_RE.search(ires["text"] or "")
        if not v or not v.group(1):
            return {
                "parse": 1,
                "url": iframe_url,
                "header": headers,
            }
        direct = decode_entities(v.group(1))
        if direct.startswith("https://"):
            direct = "http://" + direct[8:]
        return self._direct_result(direct, headers)

    def _resolve_web(self, vid, line, ep):
        play_url = self.host + "/play/" + vid + "/" + str(line) + "/" + str(ep)
        headers = self._play_headers(play_url)
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        res = self._fetch(play_url, self.host + "/detail/" + vid)
        if res["kind"] == "network" or res["code"] != 200:
            return {
                "parse": 0,
                "msg": MSG_NETWORK,
            }
        iframe_url = self._extract_iframe(res["text"])
        if not iframe_url:
            return {
                "parse": 1,
                "url": play_url,
                "header": headers,
            }
        return {
            "parse": 1,
            "url": iframe_url,
            "header": headers,
        }

    def _resolve_related(self, rel_id):
        detail_url = self.host + "/detail/" + rel_id
        res = self._fetch(detail_url, self.host + "/")
        if res["kind"] == "network" or res["code"] != 200:
            return {
                "parse": 0,
                "msg": MSG_NETWORK,
            }
        lines = self._parse_episodes(res["text"]) if res["text"] else []
        for ln in lines:
            if ln["line"] == 2 and ln["eps"]:
                return self._resolve_direct(rel_id, 2, ln["eps"][0]["ep"])
        for ln in lines:
            if ln["eps"]:
                return self._resolve_web(rel_id, ln["line"], ln["eps"][0]["ep"])
        return {
            "parse": 0,
            "msg": MSG_NO_PLAY,
        }

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        token = str(id or "")
        if token.startswith("rel:"):
            rel_id = token[4:]
            if rel_id.isdigit():
                return self._resolve_related(rel_id)
            return {
                "parse": 0,
                "msg": MSG_BAD_PLAY,
            }
        if token.startswith("play:"):
            parts = token.split(":")
            if len(parts) == 4:
                vid = parts[1]
                try:
                    line_no = int(parts[2])
                except Exception:
                    line_no = 2
                try:
                    ep_no = int(parts[3])
                except Exception:
                    ep_no = 1
                if not ep_no or ep_no < 1:
                    ep_no = 1
                if vid and vid.isdigit():
                    if line_no == 2:
                        return self._resolve_direct(vid, 2, ep_no)
                    return self._resolve_web(vid, line_no, ep_no)
        return {
            "parse": 0,
            "msg": MSG_BAD_PLAY,
        }

    def liveContent(self, url=""):
        return ""

    def action(self, action):
        return {
            "msg": "ok",
        }

    def proxy(self, params):
        return [
            404,
            "text/plain",
            b"Proxy not configured",
        ]

# --- System Signature ---
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
