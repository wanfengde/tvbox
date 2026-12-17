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
