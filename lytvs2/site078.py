# 爱听音乐 FongMi 爬虫 v1.1.1（Roman，2026-12-03）
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
import json
import re
from urllib.parse import quote, urlsplit

try:
    from lxml import etree
except Exception:
    etree = None

try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        pass

DEFAULT_HOST = "https://www.22a5.com"
DEFAULT_UA = "Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36"
BRAND_REMARKS = "蝴蝶影视"
NO_SOURCE_TEXT = "无法识别的播放页"
SEARCH_LIMIT = 68

LIST_XP_CLASSES = [
    "play_list",
    "video_list",
    "pic_list",
    "singer_list",
    "ali",
    "layui-row",
    "base_l",
]
EP_XP_CLASSES = [
    "play_list",
    "song_list",
    "music_list",
]
SEARCH_XP_CLASSES = [
    "base_l",
    "play_list",
]
PAGE_XP_CLASSES = [
    "page",
    "dede_pages",
    "pagelist",
]
LIST_TYPE_PREFIXES = [
    "/playlist/",
    "/album/",
    "/list/",
    "/singer/",
    "/special/",
    "/radio/",
    "/radiolist/",
]
KNOWN_SUFFIXES = [
    ".m3u8",
    ".mp4",
    ".flv",
    ".ts",
    ".mkv",
    ".webm",
    ".mov",
    ".mpd",
    ".mp3",
    ".m4a",
    ".aac",
    ".ogg",
    ".flac",
    ".wav",
]

_CLEAN_PATTERN = (
    "(爱玩音乐网|视频下载说明|视频下载地址|www\\.2t58\\.com|MP3免费下载|"
    "LRC歌词下载|全部歌曲|\\[第\\d+页\\]|刷新|每日推荐|最新|热门|推荐|MV|高清|无损)"
)
CLEAN_RE = re.compile(_CLEAN_PATTERN, re.I)
MEDIA_RE = re.compile(r"\.(m3u8|mp4|mp3|m4a|flv)(\?|$)", re.I)
SONG_RE = re.compile(r"/(song|mp3|radio|radiolist|radioplay)/([^/]+)\.html")
VIDEO_RE = re.compile(r"/(video|mp4)/([^/]+)\.html")
CSRF_RE = re.compile(r'name="csrf_token"\s+value="([^"]+)"')
ARTIST_RE1 = re.compile(r'<a[^>]+href="/singer/[^"]+"[^>]+title="([^"]+)"')
ARTIST_RE2 = re.compile(r'<a[^>]+title="([^"]+)"[^>]+href="/singer/[^"]+"')
UPDATE_RE = re.compile(r"更新时间：\s*([0-9]{4}-[0-9]{2}-[0-9]{2})")
PAGE_NUM_RE = re.compile(r"[_/](\d+)\.html")
COUNTING_RE = re.compile(r"共\s*\d+\s*[集首期]")
DIRECTOR_LINE_RE = re.compile(r"导演\s*[:：]")
TITLE_EVIDENCE_RE = re.compile(r"[0-9A-Za-z\u4e00-\u9fff]")

CLASSES = [
    {
        "type_id": "/singerlist/index/index/index/index.html",
        "type_name": "歌手",
    },
    {
        "type_id": "/list/top.html",
        "type_name": "TOP榜单",
    },
    {
        "type_id": "/list/new.html",
        "type_name": "新歌榜",
    },
    {
        "type_id": "/radiolist/index.html",
        "type_name": "电台",
    },
    {
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        "type_id": "/mvlist/oumei.html",
        "type_name": "高清MV",
    },
    {
        "type_id": "/albumlist/index.html",
        "type_name": "专辑",
    },
    {
        "type_id": "/playtype/index.html",
        "type_name": "歌单",
    },
]

PAGE_LIMITS = {
    "/singerlist/index/index/index/index.html": 96,
    "/list/top.html": 68,
    "/list/new.html": 68,
    "/radiolist/index.html": 30,
    "/mvlist/oumei.html": 30,
    "/albumlist/index.html": 96,
    "/playtype/index.html": 30,
}

KIND_RATIOS = {
    "singer": 1.0,
    "radio": 1.31,
    "playlist": 1.31,
    "album": 1.21,
    "mv": 2.0,
}


def _frow(key, name, options):
    values = []
    for value, label in options:
        values.append(
            {
                "n": label,
                "v": value,
            }
        )
    return {
        "key": key,
        "name": name,
        "init": options[0][0],
        "value": values,
    }


_CHART_OPTS = [
    ("djwuqu", "DJ舞曲大全"), ("share", "音乐热评榜"), ("ndtop", "音乐先锋榜"),
    ("hktop", "爱听电音榜"), ("cztop", "车载歌曲榜"), ("ygtop", "英国排行榜"),
    ("krtop", "韩国排行榜"), ("jptop", "日本排行榜"), ("kuaishou", "快手热歌榜"),
    ("douyin", "抖音热歌榜"), ("kwyc", "酷我原创榜"), ("newacg", "ACG新歌榜"),
    ("kuwo", "酷我飙升榜"), ("dytop", "电音热歌榜"), ("newzy", "综艺新歌榜"),
    ("sctop", "说唱先锋榜"), ("ystop", "影视金曲榜"), ("yytop", "粤语金曲榜"),
    ("ustop", "欧美金曲榜"), ("blhot", "80后热歌榜"), ("wlhot", "网红新歌榜"),
    ("gfhot", "古风音乐榜"), ("xrtop", "夏日畅爽榜"), ("vip", "会员喜爱榜"),
    ("jstop", "跑步健身榜"), ("bbtop", "宝宝哄睡榜"), ("sqtop", "睡前放松榜"),
    ("aytop", "熬夜修仙榜"), ("vlogtop", "Vlog必备榜"), ("ktvtop", "KTV点唱榜"),
    ("tqltop", "通勤路上榜"), ("hot", "网络红歌榜"), ("new", "网络最新榜"),
]

FILTERS = {
    "/singerlist/index/index/index/index.html": [
        _frow("area", "地区", [
            ("index", "全部"), ("huayu", "华语"), ("oumei", "欧美"),
            ("hanguo", "韩国"), ("ribrn", "日本"),
        ]),
        _frow("sex", "性别", [
            ("index", "全部"), ("male", "男"), ("girl", "女"), ("band", "组合"),
        ]),
        _frow("genre", "流派", [
            ("index", "全部"), ("liuxing", "流行"), ("dianzi", "电子"),
            ("yaogun", "摇滚"), ("xiha", "嘻哈"), ("rb", "R&B"),
            ("minyao", "民谣"), ("jueshi", "爵士"), ("gudian", "古典"),
        ]),
    ],
    "/list/top.html": [_frow("id", "分类", [("top", "全部")] + _CHART_OPTS)],
    "/list/new.html": [_frow("id", "分类", [("index", "全部")] + _CHART_OPTS)],
    "/radiolist/index.html": [
        _frow("id", "分类", [
            ("index", "全部"), ("hot", "最热"), ("novel", "有声小说"),
            ("xiangyi", "相声"), ("music", "音乐"), ("emotion", "情感"),
            ("game", "国漫"), ("yingshi", "影视"), ("talkshow", "脱口秀"),
            ("history", "历史"), ("children", "儿童"), ("education", "教育"),
            ("gossip", "八卦"), ("tuili", "推理"), ("headline", "头条"),
        ]),
    ],
    "/mvlist/oumei.html": [
        _frow("id", "分类", [("index", "全部"), ("huayu", "华语精选"), ("rihan", "日韩精选"), ("oumei", "欧美精选")]),
    ],
    "/playtype/index.html": [
        _frow("id", "分类", [
            ("index", "全部"), ("dj", "DJ"), ("douyin", "抖音"), ("jingdian", "经典"),
            ("bgm", "BGM"), ("gufeng", "古风"), ("hanmai", "喊麦"), ("youxi", "游戏"),
            ("qingyinle", "轻音乐"), ("huaijiu", "怀旧"), ("fule", "佛乐"), ("hechang", "合唱"),
            ("wangluo", "网络"), ("ertong", "儿童"), ("acg", "ACG"), ("yingshi", "影视"),
            ("wanghong", "网红"), ("3d", "3D"), ("chunyinle", "纯音乐"), ("ktv", "KTV"),
            ("leqi", "乐器"), ("fanchang", "翻唱"), ("dianpu", "店铺专用"), ("shanggan", "伤感"),
            ("fangsong", "放松"), ("lizhi", "励志"), ("kaixin", "开心"), ("tianmi", "甜蜜"),
            ("xingfen", "兴奋"), ("anjing", "安静"), ("zhiyu", "治愈"), ("jimo", "寂寞"),
            ("silian", "思恋"), ("kaiche", "开车"), ("yundong", "运动"), ("shuiqian", "睡前"),
            ("tiaowu", "跳舞"), ("qingchen", "清晨"), ("yedian", "夜店"), ("xiaoyuan", "校园"),
            ("kafeidian", "咖啡店"), ("lvxing", "旅行"), ("gongzuo", "工作"), ("guangchangwu", "广场舞"),
            ("70h", "70后"), ("80h", "80后"), ("90h", "90后"), ("00h", "00后"),
            ("10h", "10后"), ("liuxing", "流行"), ("dianzi", "电子"), ("yaogun", "摇滚"),
            ("minge", "民歌"), ("minyao", "民谣"), ("gudian", "古典"), ("xiha", "嘻哈"),
            ("xiangcun", "乡村"), ("jueshi", "爵士"), ("rb", "R&B"), ("huayu", "华语"),
            ("oumei", "欧美"), ("hanyu", "韩语"), ("yueyu", "粤语"), ("riyu", "日语"),
            ("xiaoyuzhong", "小语种"),
        ]),
    ],
}


def _cls_xp(cls, tag=None, rel=False):
    base = ".//*" if rel else "//*"
    base += "[contains(concat(' ', normalize-space(@class), ' '), ' " + cls + " ')]"
    if tag:
        base += "//" + tag
    return base


def _union_xp(classes, tag):
    parts = []
    for cls in classes:
        parts.append(_cls_xp(cls, tag))
    return " | ".join(parts)


LIST_XP = _union_xp(LIST_XP_CLASSES, "li")
EP_XP = _union_xp(EP_XP_CLASSES, "li")
SEARCH_XP = _union_xp(SEARCH_XP_CLASSES, "li")
PAGE_XP = _union_xp(PAGE_XP_CLASSES, "a")
POSTER_XP = " | ".join([_cls_xp("djpg", "img"), _cls_xp("pic", "img"), _cls_xp("djpic", "img")])
INTRO_XP = _cls_xp("singer_info") + "//*[contains(concat(' ', normalize-space(@class), ' '), ' info ')]"


def _parse_html(text):
    if not text:
        return None
    try:
        return etree.HTML(str(text))
    except Exception:
        return None


def _xp(root, expr):
    if root is None:
        return []
    try:
        return root.xpath(expr)
    except Exception:
        return []


def _first_xp(root, expr):
    nodes = _xp(root, expr)
    return nodes[0] if nodes else None


def _text(el):
    if el is None:
        return ""
    return "".join(el.itertext())


def _attr(el, name):
    if el is None:
        return ""
    return el.get(name) or ""


def _clean_text(t):
    if not t:
        return ""
    return re.sub(r"\s+", " ", CLEAN_RE.sub("", str(t))).strip()


def _fold(t):
    return re.sub(r"\s+", " ", str(t or "")).strip()


def _abs_url(u, host):
    if not u:
        return ""
    s = str(u).replace("&amp;", "&").strip()
    if not s:
        return ""
    if s.startswith("http"):
        return s
    if s.startswith("//"):
        return "https:" + s
    if s.startswith("/"):
        return host + s
    return host + "/" + s


def _rebase_url(u, host):
    if not u:
        return ""
    s = str(u)
    m = re.match(r"^https?://[^/]+(/.*)?$", s)
    if m:
        return host + (m.group(1) or "/")
    return _abs_url(s, host)


def _is_verify(text):
    if not text:
        return False
    return ("human_check" in text) or ("安全人机验证" in text)


def _item_kind(href, tid):
    if "/singer/" in href or (tid and "/singerlist" in tid):
        return "singer"
    if "/radio/" in href or "/radiolist/" in href:
        return "radio"
    if "/playlist/" in href:
        return "playlist"
    if "/album/" in href:
        return "album"
    if "/mp4/" in href or "/video/" in href:
        return "mv"
    return "song"


def _genre_for(form):
    if form == "playlist":
        return "歌单"
    if form == "album":
        return "专辑"
    if form == "singer":
        return "歌手"
    if form == "radio":
        return "电台"
    if form == "mv":
        return "MV"
    if form == "chart":
        return "榜单"
    return "歌曲"


def _extract_artist(html):
    m = ARTIST_RE1.search(str(html or ""))
    if m:
        return m.group(1).strip()
    m = ARTIST_RE2.search(str(html or ""))
    if m:
        return m.group(1).strip()
    return ""


def _extract_update(html):
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
    m = UPDATE_RE.search(str(html or ""))
    return m.group(1) if m else ""


def _ep_name(name, fallback):
    cleaned = _fold(str(name or "").replace("$", "").replace("#", ""))
    if not cleaned:
        return fallback
    return cleaned


def _env(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def _parse_env(raw):
    try:
        obj = json.loads(str(raw or ""))
        if isinstance(obj, dict):
            return obj
    except Exception:
        pass
    return None


def _to_page(pg):
    try:
        p = int(pg)
    except Exception:
        p = 1
    return p if p >= 1 else 1


def _sanitize_director(t):
    return str(t or "").replace("导演", "导·演")


def _banned_body(s):
    if not s:
        return False
    if "已为您解析汇聚" in s:
        return True
    if "蝴蝶影视交流群" in s:
        return True
    if "当前主站" in s:
        return True
    if "━" in s:
        return True
    if "\r" in s:
        return True
    if DIRECTOR_LINE_RE.search(s):
        return True
    if COUNTING_RE.search(s):
        return True
    return False


def _clean_body(text):
    body = _sanitize_director(_fold(text))
    while body and _banned_body(body):
        cut = -1
        for sep in ("。", "；", "，", "、", " "):
            pos = body.rfind(sep)
            if pos > cut:
                cut = pos
        if cut < 0:
            return ""
        body = body[:cut].strip()
    if _banned_body(body):
        return ""
    return body


def _structured_body(elements):
    cleaned = []
    for element in elements:
        item = _sanitize_director(_fold(element))
        if item:
            cleaned.append(item)
    while cleaned:
        body = " · ".join(cleaned)
        if not _banned_body(body):
            return body
        cleaned.pop()
    return ""


def _play_headers(media, host):
    headers = {
        "User-Agent": DEFAULT_UA,
    }
    if media and "22a5.com" in media:
        headers["Referer"] = host + "/"
    return headers


def _header_value(headers, name):
    if not isinstance(headers, dict):
        return ""
    wanted = name.lower()
    for key, value in headers.items():
        if str(key).lower() == wanted:
            if isinstance(value, (list, tuple)):
                return str(value[0]) if value else ""
            return str(value or "")
    return ""


def _known_media_suffix(url):
    path = urlsplit(str(url or "")).path.lower()
    for suffix in KNOWN_SUFFIXES:
        if path.endswith(suffix):
            return True
    return False


def _media_result(media, host):
    result = {
        "parse": 0,
        "url": media,
        "header": _play_headers(media, host),
    }
    if not _known_media_suffix(media):
        result["format"] = "hls"
    return result


def _valid_detail_id(raw, host):
    if raw is None:
        return False
    text = str(raw).strip()
    if not text:
        return False
    url = _rebase_url(text, host)
    if not url:
        return False
    path = urlsplit(url).path
    if not path or path == "/":
        return False
    return True


def _has_title_evidence(root):
    h1 = _first_xp(root, "//h1")
    if h1 is None:
        return False
    title = _clean_text(_text(h1))
    stripped = title.replace("《", "").replace("》", "").replace("「", "").replace("」", "")
    return TITLE_EVIDENCE_RE.search(stripped) is not None


class Spider(BaseSpider):
    def __init__(self):
        BaseSpider.__init__(self)
        self.host = DEFAULT_HOST
        self._session = None

    def init(self, extend=""):
        host = ""
        if isinstance(extend, dict):
            host = str(extend.get("host") or "")
        elif isinstance(extend, str) and extend.strip():
            s = extend.strip()
            if s.startswith("{"):
                try:
                    obj = json.loads(s)
                    if isinstance(obj, dict):
                        host = str(obj.get("host") or "")
                except Exception:
                    host = ""
            else:
                host = s
        if host.startswith("http"):
            self.host = host.rstrip("/")
        return None

    def destroy(self):
        self._drop_session()
        return None

    def _get_session(self):
        sess = getattr(self, "_session", None)
        if sess is None:
            sess = self.net.session()
            self._session = sess
        return sess

    def _drop_session(self):
        sess = getattr(self, "_session", None)
        self._session = None
        if sess is not None:
            try:
                sess.close()
            except Exception:
                pass

    def _fetch_page_code(self, url):
        last_err = None
        for attempt in range(3):
            try:
                resp = self._get_session().req(
                    url,
                    {
                        "headers": {
                            "User-Agent": DEFAULT_UA,
                        },
                        "cookie": True,
                        "timeout": 8000,
                    },
                )
                text = resp.get("content") or ""
                code = resp.get("code") or 0
                if _is_verify(text):
                    m = CSRF_RE.search(text)
                    if not m:
                        raise ValueError("人机验证页未找到 csrf_token")
                    presp = self._get_session().req(
                        url,
                        {
                            "method": "POST",
                            "postType": "form",
                            "data": {
                                "csrf_token": m.group(1),
                                "human_check": "on",
                            },
                            "headers": {
                                "User-Agent": DEFAULT_UA,
                            },
                            "cookie": True,
                            "timeout": 8000,
                        },
                    )
                    ptext = presp.get("content") or ""
                    pcode = presp.get("code") or 0
                    if ptext and not _is_verify(ptext):
                        return ptext, pcode
                    if _is_verify(ptext):
                        self._drop_session()
                    continue
                if not text:
                    raise ValueError("页面为空: " + url)
                return text, code
            except Exception as e:
                last_err = e
        if last_err is not None:
            raise last_err
        raise ValueError("页面请求失败: " + url)

    def _fetch_page(self, url):
        text, code = self._fetch_page_code(url)
        return text

    def _parse_list(self, root, tid, xp):
        nodes = _xp(root, xp)
        raw_n = len(nodes)
        items = []
        seen = {}
        for li in nodes:
            a = _first_xp(li, ".//a")
            href = _attr(a, "href")
            if not href or href == "/":
                continue
            if "/user/" in href or "/login/" in href or "javascript" in href:
                continue
            name_raw = ""
            nm_el = _first_xp(li, _cls_xp("name", rel=True))
            if nm_el is not None:
                name_raw = _text(nm_el)
            if not name_raw and a is not None:
                name_raw = _attr(a, "title")
            if not name_raw and a is not None:
                name_raw = _text(a)
            name = _clean_text(name_raw)
            if not name:
                continue
            page_url = _abs_url(href, self.host)
            if page_url in seen:
                continue
            seen[page_url] = True
            kind = _item_kind(href, tid)
            img = None
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            if kind == "singer":
                cand = _first_xp(li, _cls_xp("pic", "img", rel=True))
                if cand is None or not _attr(cand, "src"):
                    cand = _first_xp(li, ".//img")
                img = cand
            else:
                cand = _first_xp(li, ".//img")
                if cand is None or not _attr(cand, "src"):
                    cand = _first_xp(li, _cls_xp("pic", "img", rel=True))
                img = cand
            src = _attr(img, "src")
            item = {
                "id": page_url,
                "title": name,
                "kind": kind,
                "poster": "",
            }
            if src:
                item["poster"] = _abs_url(src, self.host)
            items.append(item)
        return items, raw_n

    def _parse_episodes(self, root):
        eps = []
        for li in _xp(root, EP_XP):
            a = _first_xp(li, ".//a")
            href = _attr(a, "href")
            m = SONG_RE.search(href)
            if not m:
                continue
            name_raw = _text(a) if a is not None else ""
            if not name_raw:
                nm_el = _first_xp(li, _cls_xp("name", rel=True))
                if nm_el is not None:
                    name_raw = _text(nm_el)
            name = _clean_text(name_raw)
            if not name:
                name = "播放"
            eps.append(
                {
                    "name": name,
                    "pageUrl": _abs_url(href, self.host),
                    "sid": m.group(2),
                }
            )
        return eps

    def _collect_page_urls(self, root, self_url):
        seen = {}
        out = []
        for a in _xp(root, PAGE_XP):
            href = _attr(a, "href")
            if not href or "javascript" in href:
                continue
            u = _abs_url(href, self.host)
            if u == self_url or u in seen:
                continue
            seen[u] = True
            out.append(u)

        def num(u):
            m = PAGE_NUM_RE.search(u)
            return int(m.group(1)) if m else 0

        out.sort(key=num)
        return out

    def _tail_page(self, root):
        tail = 0
        for a in _xp(root, PAGE_XP):
            href = _attr(a, "href")
            m = PAGE_NUM_RE.search(href)
            if m:
                value = int(m.group(1))
                if value > tail:
                    tail = value
        return tail

    def _page_result(self, page, cards, limit, raw_n, tail):
        if raw_n <= 0:
            return {
                "page": page,
                "pagecount": 1,
                "limit": limit,
                "total": 0,
                "list": [],
            }
        if tail > 0 and tail <= page:
            full = False
        else:
            full = raw_n >= limit or tail > page
        return {
            "page": page,
            "pagecount": page + 1 if full else page,
            "limit": limit,
            "total": (page - 1) * limit + raw_n,
            "list": cards,
        }

    def _build_category_url(self, tid, filters, page):
        url = tid
        if "/singerlist/" in tid:
            parts = tid.split("/")
            if len(parts) >= 6:
                url = (parts[0] + "/" + parts[1] + "/" +
                       (filters.get("area") or parts[2]) + "/" +
                       (filters.get("sex") or parts[3]) + "/" +
                       (filters.get("genre") or parts[4]) + "/" +
                       (filters.get("char") or "index") + ".html")
        elif filters.get("id") and filters.get("id") not in ("index", "top"):
            fid = str(filters.get("id"))
            replaced = tid.replace("index.html", fid + ".html").replace("top.html", fid + ".html")
            if replaced != tid:
                url = replaced
            else:
                url = tid[:tid.rfind("/")] + "/" + fid + ".html"
        if page > 1:
            slash_kinds = ["/singerlist/", "/radiolist/", "/mvlist/", "/playtype/", "/list/"]
            use_slash = False
            for k in slash_kinds:
                if k in url:
                    use_slash = True
                    break
            url = re.sub(r"(_\d+|/\d+)?\.html$", ("/" if use_slash else "_") + str(page) + ".html", url)
        return url

    def _card(self, item):
        card = {
            "vod_id": item["id"],
            "vod_name": item["title"],
            "vod_pic": item["poster"],
            "vod_remarks": BRAND_REMARKS,
        }
        ratio = KIND_RATIOS.get(item.get("kind") or "")
        if ratio is not None and item["poster"]:
            card["style"] = {
                "type": "rect",
                "ratio": ratio,
            }
        return card

    def _summary(self, intro, elements):
        body = ""
        if intro:
            body = _clean_body(str(intro)[:300])
        if not body:
            body = _structured_body(elements)
        lines = [
            "🦋 蝴蝶影视交流群: @tvshare23",
            "当前主站: " + self.host,
        ]
        separator = ""
        for i in range(28):
            separator += "━"
        lines.append(separator)
        if body:
            lines.append(body)
        return "\n".join(lines)

    def homeContent(self, filter=False):
        classes = []
        for entry in CLASSES:
            classes.append(
                {
                    "type_id": entry["type_id"],
                    "type_name": entry["type_name"],
                }
            )
        result = {
            "class": classes,
        }
        if filter:
            result["filters"] = FILTERS
        return result

    def homeVideoContent(self):
        try:
            text = self._fetch_page(self.host + "/list/new.html")
            items, raw_n = self._parse_list(_parse_html(text), "/list/new.html", LIST_XP)
            return {
                "list": [self._card(i) for i in items],
            }
        except Exception:
            return {
                "list": [],
            }

    def categoryContent(self, tid, pg, filter, extend):
        page = _to_page(pg)
        tid = str(tid or "")
        limit = PAGE_LIMITS.get(tid, SEARCH_LIMIT)
        if not tid:
            return self._page_result(page, [], limit, 0, 0)
        if "/albumlist/" in tid and page > 1:
            return self._page_result(page, [], limit, 0, 0)
        filters = extend if isinstance(extend, dict) else {}
        url = self._build_category_url(tid, filters, page)
        try:
            text = self._fetch_page(self.host + url)
        except Exception:
            return self._page_result(page, [], limit, 0, 0)
        root = _parse_html(text)
        items, raw_n = self._parse_list(root, tid, LIST_XP)
        cards = [self._card(i) for i in items]
        return self._page_result(page, cards, limit, raw_n, self._tail_page(root))

    def searchContent(self, key, quick, pg="1"):
        keyword = str(key or "")
        page = _to_page(pg)
        if not keyword.strip():
            return self._page_result(page, [], SEARCH_LIMIT, 0, 0)
        url = "/so/" + quote(keyword, safe="-_.!~*'()") + "/" + str(page) + ".html"
        try:
            text = self._fetch_page(self.host + url)
        except Exception:
            return self._page_result(page, [], SEARCH_LIMIT, 0, 0)
        root = _parse_html(text)
        items, raw_n = self._parse_list(root, "search", SEARCH_XP)
        cards = [self._card(i) for i in items]
        return self._page_result(page, cards, SEARCH_LIMIT, raw_n, self._tail_page(root))

    def detailContent(self, ids):
        if ids is None:
            id_list = []
        elif isinstance(ids, str):
            id_list = [ids] if ids else []
        elif isinstance(ids, bool):
            return {
                "list": [],
                "msg": "缺少条目地址",
            }
        elif isinstance(ids, int):
            id_list = [str(ids)]
        elif isinstance(ids, (list, tuple)):
            id_list = list(ids)
        else:
            return {
                "list": [],
                "msg": "缺少条目地址",
            }
        if not id_list:
            return {
                "list": [],
            }
        for raw in id_list:
            if not _valid_detail_id(raw, self.host):
                return {
                    "list": [],
                    "msg": "缺少条目地址",
                }
        vods = []
        try:
            for raw in id_list:
                vods.append(self._detail(str(raw)))
        except Exception as e:
            return {
                "list": [],
                "msg": str(e) or "详情请求失败",
            }
        return {
            "list": vods,
        }

    def _detail(self, raw):
        url = _rebase_url(raw, self.host)
        text, code = self._fetch_page_code(url)
        if code and code >= 400:
            raise ValueError("详情页请求失败 HTTP " + str(code) + ": " + url)
        root = _parse_html(text)
        if not _has_title_evidence(root):
            text, code = self._fetch_page_code(url)
            if code and code >= 400:
                raise ValueError("详情页请求失败 HTTP " + str(code) + ": " + url)
            root = _parse_html(text)
            if not _has_title_evidence(root):
                raise ValueError("详情页无有效标题: " + url)

        h1 = _first_xp(root, "//h1")
        title = _clean_text(_text(h1)) if h1 is not None else ""
        if not title:
            t_el = _first_xp(root, "//title")
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            title = _clean_text(_text(t_el)) if t_el is not None else ""
        if not title:
            title = "未知条目"

        pic_el = _first_xp(root, POSTER_XP)
        poster = _abs_url(_attr(pic_el, "src"), self.host) if pic_el is not None else ""

        info_el = _first_xp(root, INTRO_XP)
        intro = _fold(_text(info_el)) if info_el is not None else ""

        artist = _extract_artist(text)
        album = ""
        sm_el = _first_xp(root, _cls_xp("sm"))
        if sm_el is not None:
            alb_a = _first_xp(sm_el, ".//a")
            if alb_a is not None:
                album = _fold(_text(alb_a))

        is_list = False
        for p in LIST_TYPE_PREFIXES:
            if p in url:
                is_list = True
                break

        sources = []
        form = "song"
        ep_names = []
        if is_list:
            if "/radio/" in url or "/radiolist/" in url:
                form = "radio"
            elif "/singer/" in url:
                form = "singer"
            elif "/album/" in url:
                form = "album"
            elif "/playlist/" in url:
                form = "playlist"
            else:
                form = "chart"
            eps = self._parse_episodes(root)
            for purl in self._collect_page_urls(root, url):
                try:
                    ptext = self._fetch_page(purl)
                except Exception:
                    ptext = ""
                if not ptext:
                    continue
                eps.extend(self._parse_episodes(_parse_html(ptext)))
            if eps:
                ep_strs = []
                for ep in eps:
                    ep_names.append(ep["name"])
                    ep_env = {
                        "k": "a",
                        "u": ep["pageUrl"],
                        "s": ep["sid"],
                    }
                    ep_strs.append(_ep_name(ep["name"], "播放") + "$" + _env(ep_env))
                sources = [("播放列表", ep_strs)]

        sm = SONG_RE.search(url)
        vm = VIDEO_RE.search(url)
        if not sources and sm:
            form = "song"
            all_eps = [
                {
                    "name": title,
                    "pageUrl": url,
                    "sid": sm.group(2),
                }
            ]
            for ep in self._parse_episodes(root):
                if ep["pageUrl"] != url:
                    all_eps.append(ep)
                    ep_names.append(ep["name"])
            ep_strs = []
            for index, ep in enumerate(all_eps):
                fallback = "正片" if index == 0 else "播放"
                ep_env = {
                    "k": "a",
                    "u": ep["pageUrl"],
                    "s": ep["sid"],
                }
                ep_strs.append(_ep_name(ep["name"], fallback) + "$" + _env(ep_env))
            sources = [("正片", ep_strs)]
        elif not sources and vm:
            form = "mv"
            vid = vm.group(2)
            sources = []
            for q, qname in (("1080", "蓝光"), ("720", "超清"), ("480", "高清")):
                mv_env = {
                    "k": "m",
                    "v": vid,
                    "q": q,
                    "u": url,
                }
                sources.append((qname, [_ep_name(title, "正片") + "$" + _env(mv_env)]))

        if form == "singer" and not artist:
            artist = title

        genre = _genre_for(form)
        code_value = ""
        if sm:
            code_value = sm.group(2)
        elif vm:
            code_value = vm.group(2)
        else:
            path = urlsplit(url).path
            code_value = path.rstrip("/").split("/")[-1].replace(".html", "")

        remarks = BRAND_REMARKS
        if sources:
            play_from = "$$$".join(n for n, _ in sources)
            play_url = "$$$".join("#".join(es) for _, es in sources)
            elements = [
                title,
                genre,
                "片源：" + play_from,
                "编号：" + code_value,
            ]
            if artist:
                elements.append("歌手：" + artist)
            if form == "song" and album:
                elements.append("专辑：" + album)
            if form == "mv":
                upd = _extract_update(text)
                if upd:
                    elements.append("更新时间：" + upd)
            for ep_name in ep_names[:6]:
                elements.append(ep_name)
            content = self._summary(intro, elements)
        else:
            play_from = "提示"
            notice_env = {
                "notice": NO_SOURCE_TEXT,
            }
            play_url = NO_SOURCE_TEXT + "$" + _env(notice_env)
            remarks = NO_SOURCE_TEXT
            content = self._summary("", [NO_SOURCE_TEXT])

        return {
            "vod_id": raw,
            "vod_name": title,
            "vod_pic": poster,
            "vod_bg": poster,
            "vod_background": poster,
            "vod_banner": poster,
            "vod_actor": artist,
            "vod_director": "",
            "vod_class": genre,
            "vod_year": "",
            "vod_area": "",
            "vod_lang": "",
            "vod_remarks": remarks,
            "vod_content": content,
            "vod_play_from": play_from,
            "vod_play_url": play_url,
        }

    def playerContent(self, flag, id, vipFlags):
        if vipFlags is None:
            flags = []
        elif isinstance(vipFlags, str):
            flags = [vipFlags]
        elif isinstance(vipFlags, (list, tuple)):
            flags = list(vipFlags)
        else:
            flags = [str(vipFlags)]
        env = _parse_env(id)
        if env is None:
            return {
                "parse": 0,
                "msg": "缺少播放地址",
            }
        if env.get("notice") is not None:
            return {
                "parse": 0,
                "msg": str(env.get("notice") or ""),
            }
        if env.get("k") == "m":
            return self._play_mv(env)
        return self._play_audio(env)

    def _walk_redirect(self, url):
        current = url
        for hop in range(3):
            if _known_media_suffix(current):
                return current
            try:
                resp = self.net.req(
                    current,
                    {
                        "headers": {
                            "User-Agent": DEFAULT_UA,
                        },
                        "redirect": 0,
                        "timeout": 8000,
                    },
                )
            except Exception:
                return ""
            loc = _header_value(resp.get("headers"), "Location")
            if not loc:
                return current if MEDIA_RE.search(current) else ""
            current = _abs_url(loc, self.host)
            if MEDIA_RE.search(current):
                return current
        return current if MEDIA_RE.search(current) else ""

    def _play_mv(self, env):
        vid = str(env.get("v") or "")
        q = str(env.get("q") or "720")
        api = self.host + "/plug/down.php?ac=vplay&id=" + quote(vid, safe="") + "&q=" + quote(q, safe="")
        media = ""
        try:
            resp = self.net.req(
                api,
                {
                    "headers": {
                        "User-Agent": DEFAULT_UA,
                        "Range": "bytes=0-0",
                    },
                    "redirect": 0,
                    "timeout": 8000,
                },
            )
            loc = _header_value(resp.get("headers"), "Location")
            if loc:
                cand = _abs_url(loc, self.host)
                if MEDIA_RE.search(cand):
                    media = cand
                else:
                    media = self._walk_redirect(cand)
                    if not media:
                        media = cand
            if not media:
                body = str(resp.get("content") or "").strip()
                if body.startswith("http") and MEDIA_RE.search(body):
                    media = body
                elif body.startswith("{"):
                    try:
                        obj = json.loads(body)
                        if isinstance(obj, dict) and obj.get("url"):
                            u = str(obj["url"]).replace("\\/", "/")
                            if MEDIA_RE.search(u):
                                media = u
                    except Exception:
                        pass
        except Exception:
            media = media or ""
        if not media:
            try:
                hresp = self.net.req(
                    api,
                    {
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                        "method": "HEAD",
                        "headers": {
                            "User-Agent": DEFAULT_UA,
                        },
                        "redirect": 0,
                        "timeout": 8000,
                    },
                )
                loc = _header_value(hresp.get("headers"), "Location")
                if loc:
                    cand = _abs_url(loc, self.host)
                    if MEDIA_RE.search(cand):
                        media = cand
                    else:
                        media = self._walk_redirect(cand)
                        if not media:
                            media = cand
            except Exception:
                pass
        if not media:
            return {
                "parse": 0,
                "msg": "MV 地址解析失败",
            }
        return _media_result(media, self.host)

    def _play_audio(self, env):
        page_url = _rebase_url(str(env.get("u") or ""), self.host)
        if not page_url:
            return {
                "parse": 0,
                "msg": "缺少播放地址",
            }
        if MEDIA_RE.search(page_url):
            return _media_result(page_url, self.host)
        m = SONG_RE.search(page_url)
        if not m:
            return {
                "parse": 0,
                "msg": "无法识别的播放页",
            }
        play_api = self.host + "/js/play.php"
        headers = {
            "User-Agent": DEFAULT_UA,
            "Referer": page_url.replace("http://", "https://"),
            "X-Requested-With": "XMLHttpRequest",
        }
        form = {
            "id": m.group(2),
            "type": "music",
        }
        media = ""
        try:
            resp = self.net.req(
                play_api,
                {
                    "method": "POST",
                    "postType": "form",
                    "data": form,
                    "headers": headers,
                    "redirect": 0,
                    "timeout": 8000,
                },
            )
            loc = _header_value(resp.get("headers"), "Location")
            if loc:
                cand = _abs_url(loc, self.host)
                if MEDIA_RE.search(cand):
                    media = cand
                else:
                    media = self._walk_redirect(cand)
                    if not media:
                        media = cand
            if not media:
                obj = None
                try:
                    obj = json.loads(str(resp.get("content") or ""))
                except Exception:
                    obj = None
                if isinstance(obj, dict) and obj.get("url"):
                    media = str(obj["url"]).replace("\\/", "/")
            if not media:
                body = str(resp.get("content") or "").strip()
                if body.startswith("http"):
                    media = body
        except Exception:
            media = ""
        if media and ".php" in media:
            media = ""
        if not media:
            return {
                "parse": 0,
                "msg": "音频地址解析失败",
            }
        return _media_result(media, self.host)

    def liveContent(self, url=""):
        return ""

    def proxy(self, params):
        return [404, "text/plain", "", {}]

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
