# 易听书 FongMi 爬虫 v1.1.1（Roman，2026-12-01）
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍

import base64
import json
import re
import time
from urllib.parse import quote
from urllib.parse import unquote

try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        pass

DEFAULT_HOST = "https://www.yitingshu.com"
HOSTS = [
    "https://www.yitingshu.com",
    "https://yitingshu.com",
]
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
CLASSES = [
    ("1", "言情"),
    ("2", "武侠"),
    ("3", "悬疑"),
    ("4", "历史"),
    ("5", "军事"),
    ("6", "评书"),
    ("7", "相声小品"),
    ("9", "商业财经"),
]
MAX_EP = 5000
PAGE_SIZE = 30
SEARCH_SIZE = 30
TIMEOUT_MS = 8000
CALL_TIMEOUT_MS = 25000
POSTER_RATIO = 1.0
LINE_NAME = "易听书网"
REL_LINE_NAME = "相关推荐"
DELETED_MARK = "该内容已被删除或者隐藏"
PLAYLIST_MARK = "stui-content__playlist"
AUDIO_EXT_RE = re.compile(r"\.(mp3|m4a|aac|ogg|m3u8)(\?|#|$)", re.I)
MEDIA_SUFFIXES = (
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
)


def _enc(s):
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
    return quote(str(s if s is not None else ""), safe="-_.!~*'()")


def _text(s):
    t = str(s or "")
    t = re.sub(r"<[^>]*>", "", t)
    t = t.replace("&nbsp;", " ")
    t = t.replace("&amp;", "&")
    t = t.replace("&lt;", "<")
    t = t.replace("&gt;", ">")
    t = t.replace("&quot;", '"')
    t = re.sub(r"&#39;|&apos;", "'", t)

    def _num(m):
        try:
            return chr(int(m.group(1)))
        except Exception:
            return m.group(0)

    t = re.sub(r"&#(\d+);", _num, t)
    t = re.sub(r"\s+", " ", t)
    return t.strip()


def _clean_name(s):
    return re.sub(r"\s+", " ", str(s or "").replace("#", " ").replace("$", " ")).strip()


FIELD_LABEL_RE = re.compile(r"\s*(?:作者|主播|演播|主演|导演|类型|地区|状态|更新|年代|语言|播放)\s*[:：]")


def _field_value(v):
    return FIELD_LABEL_RE.split(str(v or ""))[0].strip()


def _unescape_js(s):
    t = re.sub(r"%u([0-9a-fA-F]{4})", lambda m: chr(int(m.group(1), 16)), str(s or ""))
    t = re.sub(r"%([0-9a-fA-F]{2})", lambda m: chr(int(m.group(1), 16)), t)
    return t


def _b64_decode_text(s):
    clean = re.sub(r"[^A-Za-z0-9+/=]", "", str(s or ""))
    if not clean:
        return ""
    clean += "=" * (-len(clean) % 4)
    try:
        return base64.b64decode(clean).decode("utf-8", "replace")
    except Exception:
        return ""


def _to_page(pg):
    try:
        p = int(pg)
    except Exception:
        p = 1
    return p if p > 0 else 1


def _page_form(page, cards, limit):
    n = len(cards)
    if n == 0:
        return {
            "page": page,
            "pagecount": 1,
            "limit": limit,
            "total": 0,
            "list": [],
        }
    total = (page - 1) * limit + n
    pagecount = page + 1 if n >= limit else page
    return {
        "page": page,
        "pagecount": pagecount,
        "limit": limit,
        "total": total,
        "list": cards,
    }


def _is_known_media(url):
    path = str(url or "").split("?")[0].split("#")[0].lower()
    if path.endswith("/"):
        path = path[:-1]
    for suffix in MEDIA_SUFFIXES:
        if path.endswith(suffix):
            return True
    return False


class Spider(BaseSpider):
    def __init__(self):
        self.custom = ""
        self.base_cached = ""
        self.base_exp = 0.0
        self.book_cache = {}
        try:
            super().__init__()
        except Exception:
            pass

    def init(self, extend=""):
        host = ""
        ext = extend
        if isinstance(ext, str) and ext.strip():
            s = ext.strip()
            if s.startswith("{"):
                try:
                    d = json.loads(s)
                    if isinstance(d, dict):
                        host = str(d.get("host") or "").strip()
                except Exception:
                    host = ""
            elif s.startswith("http"):
                host = s
        if host and host.startswith("http"):
            self.custom = host.rstrip("/")
        return None

    def _display_host(self):
        return self.custom if self.custom else DEFAULT_HOST

    def _headers(self, base):
        return {
            "User-Agent": UA,
            "Referer": base + "/",
            "Accept-Language": "zh-CN,zh;q=0.9",
        }

    def _get_raw(self, base, path):
        url = base + path
        options = {
            "headers": self._headers(base),
            "timeout": TIMEOUT_MS,
            "callTimeout": CALL_TIMEOUT_MS,
            "buffer": 3,
        }
        last = "网络失败"
        for _ in range(2):
            try:
                resp = self.net.req(url, options)
            except Exception as e:
                last = str(e) or "网络失败"
                continue
            if not isinstance(resp, dict) or resp.get("error"):
                last = "网络无响应"
                continue
            code = resp.get("code")
            if not isinstance(code, int):
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                last = "网络无响应"
                continue
            if code == 429 or code >= 500:
                last = "HTTP " + str(code)
                continue
            if code < 200 or code >= 300:
                last = "HTTP " + str(code)
                continue
            content = resp.get("content")
            if isinstance(content, bytes):
                text = content.decode("utf-8", "replace")
            else:
                text = str(content or "")
            if not text:
                last = "页面为空"
                continue
            return text
        raise ValueError(last)

    def _base(self):
        if self.custom:
            return self.custom
        now = time.time()
        if self.base_cached and self.base_cached in HOSTS and now < self.base_exp:
            return self.base_cached
        return HOSTS[0]

    def _host_order(self):
        first = self._base()
        order = [first]
        for h in HOSTS:
            if h not in order:
                order.append(h)
        return order

    def _get(self, path):
        if self.custom:
            return self.custom, self._get_raw(self.custom, path)
        last = None
        for h in self._host_order():
            try:
                html = self._get_raw(h, path)
                self.base_cached = h
                self.base_exp = time.time() + 3600
                return h, html
            except Exception as e:
                last = e
                if self.base_cached == h:
                    self.base_cached = ""
                    self.base_exp = 0.0
        raise last if last else ValueError("网络失败")

    def _abs(self, base, url):
        u = str(url or "").strip()
        if not u:
            return ""
        if re.match(r"https?://", u, re.I):
            return u
        if u.startswith("//"):
            return "https:" + u
        if u.startswith("/"):
            return base + u
        return base + "/" + u

    def _path_of(self, base, url):
        u = str(url or "").strip()
        if not u:
            return ""
        if u.startswith(base):
            u = u[len(base):]
        elif re.match(r"https?://[^/]+", u, re.I):
            u = re.sub(r"^https?://[^/]+", "", u, flags=re.I)
        if not u.startswith("/"):
            u = "/" + u
        return u

    def _item_from_block(self, b):
        hm = re.search(r"/tingshu/(\d+)\.html", b)
        if not hm:
            return None
        bid = hm.group(1)
        title = ""
        h4 = re.search(r"<h4[^>]*>[\s\S]*?<a[^>]*>([\s\S]*?)</a>", b)
        if h4:
            title = _text(h4.group(1))
        if not title:
            tm = re.search(r'class="[^"]*stui-vodlist__thumb[^"]*"[^>]*title="([^"]+)"', b) or re.search(r'title="([^"]+)"[^>]*href="[^"]*/tingshu/\d+\.html', b)
            if tm:
                title = _text(tm.group(1))
        pic = ""
        pm = re.search(r'data-original="([^"]+)"', b) or re.search(r'<img[^>]+src="([^"]+)"', b)
        if pm:
            pic = pm.group(1)
        note = ""
        nm = re.search(r'class="[^"]*pic-text[^"]*"[^>]*>([\s\S]*?)</', b)
        if nm:
            note = _text(nm.group(1))
        if not note:
            am = re.search(r'class="[^"]*text-muted[^"]*"[^>]*>([\s\S]*?)</p>', b)
            if am:
                note = _text(am.group(1))
        return {
            "bid": bid,
            "title": title,
            "pic": pic or "",
            "note": note,
        }

    def _parse_blocks(self, html):
        items = []
        seen = {}
        blocks = re.findall(r"<li[^>]*>[\s\S]*?</li>", str(html or ""))
        for b in blocks:
            it = self._item_from_block(b)
            if it is None:
                continue
            if it["bid"] in seen:
                continue
            seen[it["bid"]] = 1
            items.append(it)
        return items

    def _parse_list(self, html):
        return self._parse_blocks(html)

    def _parse_grid(self, html):
        h = str(html or "")
        i = h.find("stui-vodlist clearfix")
        if i < 0:
            return []
        seg = h[i:]
        j = seg.find("</ul>")
        if j >= 0:
            seg = seg[:j]
        return self._parse_blocks(seg)

    def _card_id(self, bid, title):
        return bid + "@@" + quote(str(title or ""), safe="")

    def _card(self, item):
        vod = {
            "vod_id": self._card_id(item["bid"], item["title"]),
            "vod_name": item["title"] or ("听书" + item["bid"]),
            "vod_pic": item["pic"],
        }
        if item["note"]:
            vod["vod_remarks"] = item["note"]
        if item["pic"]:
            vod["style"] = {
                "type": "rect",
                "ratio": POSTER_RATIO,
            }
        return vod

    def homeContent(self, filter):
        classes = []
        for cid, name in CLASSES:
            classes.append({
                "type_id": cid,
                "type_name": name,
            })
        return {
            "class": classes,
            "list": [],
        }
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍

    def homeVideoContent(self):
        try:
            base, html = self._get("/")
            items = self._parse_list(html)[:30]
        except Exception:
            items = []
        return {"list": [self._card(it) for it in items]}

    def categoryContent(self, tid, pg, filter, extend):
        page = _to_page(pg)
        try:
            base, html = self._get("/yi/" + _enc(tid) + "-" + str(page) + ".html")
            items = [self._card(it) for it in self._parse_grid(html)]
        except Exception:
            items = []
        return _page_form(page, items, PAGE_SIZE)

    def searchContent(self, key, quick, pg="1"):
        page = _to_page(pg)
        kw = str(key or "").strip()
        if not kw:
            return _page_form(page, [], SEARCH_SIZE)
        try:
            base, html = self._get("/search.php?searchword=" + _enc(kw) + "&page=" + str(page))
            items = [self._card(it) for it in self._parse_grid(html)]
        except Exception:
            items = []
        return _page_form(page, items, SEARCH_SIZE)

    def _parse_detail(self, html):
        h = str(html or "")
        title = ""
        t1 = re.search(r'<h1[^>]*class="[^"]*title[^"]*"[^>]*>([\s\S]*?)</h1>', h) or re.search(r"<h1[^>]*>([\s\S]*?)</h1>", h)
        if t1:
            title = _text(t1.group(1))
        if not title:
            t2 = re.search(r"<title>([\s\S]*?)</title>", h)
            if t2:
                title = re.sub(r"[-_].*$", "", _text(t2.group(1))).strip()
        pic = ""
        thumb = re.search(r"stui-content__thumb[\s\S]*?<img[^>]*>", h)
        if thumb:
            pm = re.search(r'data-original="([^"]+)"', thumb.group(0)) or re.search(r'src="([^"]+)"', thumb.group(0))
            if pm:
                pic = pm.group(1)
        if not pic:
            pm2 = re.search(r'<meta[^>]+property="og:image"[^>]+content="([^"]+)"', h)
            if pm2:
                pic = pm2.group(1)
        actor = ""
        director = ""
        category = ""
        for pm in re.finditer(r'<p[^>]*class="[^"]*data[^"]*"[^>]*>[\s\S]*?</p>', h):
            tx = _text(pm.group(0))
            cm = re.search(r"类型\s*[:：]\s*(.*?)地区\s*[:：]", tx)
            if cm and cm.group(1).strip():
                category = cm.group(1).strip()
            if not actor:
                lm = re.search(r"(作者|主播|演播|主演)\s*[:：]\s*(.+)", tx)
                if lm:
                    v = _field_value(lm.group(2))
                    if v and v != "内详":
                        actor = v
            if not director:
                dm = re.search(r"导演\s*[:：]\s*(.+)", tx)
                if dm:
                    v = _field_value(dm.group(1))
                    if v and v != "内详":
                        director = v
        desc = ""
        d1 = re.search(r'<div[^>]+id="desc"[^>]*>([\s\S]*?)</div>', h) or re.search(r'class="[^"]*desc[^"]*"[^>]*>([\s\S]*?)</(?:div|p|span)>', h)
        if d1:
            desc = _text(d1.group(1))
        if desc.startswith("剧情介绍"):
            desc = desc[len("剧情介绍"):].lstrip(" ：:、，")
        chapters = []
        pidx = h.find(PLAYLIST_MARK)
        if pidx >= 0:
            seg = h[pidx:pidx + 800000]
            end = seg.find("</ul>")
            list_html = seg[:end] if end >= 0 else seg
            for m in re.finditer(r'<a[^>]+href="([^"]+)"[^>]*>([\s\S]*?)</a>', list_html):
                href = m.group(1)
                if not href or href.startswith("javascript") or href == "#":
                    continue
                name = _clean_name(_text(m.group(2)))
                chapters.append({
                    "name": name or ("第" + str(len(chapters) + 1) + "集"),
                    "href": href,
                })
                if len(chapters) >= MAX_EP:
                    break
        return {
            "title": title,
            "pic": pic,
            "actor": actor,
            "director": director,
            "category": category,
            "desc": desc,
            "chapters": chapters,
        }

    def _parse_related(self, html, self_bid):
        idx = str(html or "").find("猜你喜欢")
        if idx < 0:
            return []
        seg = str(html)[idx:idx + 60000]
        end = seg.find("</ul>")
        blk = seg[:end] if end >= 0 else seg
        out = []
        for it in self._parse_list(blk):
            if it["bid"] == self_bid:
                continue
            out.append(it)
        return out

    def _fetch_book(self, bid):
        try:
            base, html = self._get("/tingshu/" + bid + ".html")
        except Exception:
            raise ValueError("网络失败")
        if DELETED_MARK in html:
            raise ValueError("这本书暂时没有可播章节，请稍后再试")
        if PLAYLIST_MARK not in html:
            try:
                base, html = self._get("/tingshu/" + bid + ".html")
            except Exception:
                raise ValueError("网络失败")
            if DELETED_MARK in html:
                raise ValueError("这本书暂时没有可播章节，请稍后再试")
            if PLAYLIST_MARK not in html:
                raise ValueError("这本书暂时没有可播章节，请稍后再试")
        return base, html

    def _summary(self, info, bid, related, title):
        sep = ""
        for _ in range(28):
            sep += "━"
        lines = [
            "🦋 蝴蝶影视交流群: @tvshare23",
            "当前主站: " + self._display_host(),
            sep,
        ]
        if info["desc"]:
            lines.append(re.sub(r"\s+", " ", info["desc"])[:120])
        else:
            lines.append("标题：" + (title or ""))
            if info["category"]:
                lines.append("分类：" + info["category"])
            lines.append("片源：" + LINE_NAME)
            lines.append("编号：" + bid)
            titles = []
            for it in related[:6]:
                t = _clean_name(it["title"])
                if t:
                    titles.append(t)
            if titles:
                lines.append("相关推荐：" + "、".join(titles))
        return "\n".join(lines)

    def detailContent(self, ids):
        if isinstance(ids, str):
            ids = [ids]
        if not ids:
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            return {"list": []}
        try:
            items = [self._detail(str(raw_id)) for raw_id in ids]
        except ValueError as exc:
            return {
                "list": [],
                "msg": str(exc) or "网络失败",
            }
        return {"list": items}

    def _detail(self, raw):
        body = raw[4:] if raw.startswith("rel:") else raw
        parts = body.split("@@")
        bid = parts[0].replace("b", "", 1) if parts and parts[0].startswith("b") else (parts[0] if parts else "")
        ref_title = ""
        if len(parts) > 1:
            ref_title = unquote(parts[1])
        if not bid or not bid.isdigit():
            raise ValueError("书目无效")
        now = time.time()
        cached = self.book_cache.get(bid)
        if cached and now < cached[0] and cached[1].get("chapters"):
            info = cached[1]
            related = cached[2]
        else:
            base, html = self._fetch_book(bid)
            d = self._parse_detail(html)
            chapters = []
            for c in d["chapters"]:
                chapters.append({
                    "n": c["name"],
                    "p": self._path_of(base, self._abs(base, c["href"])),
                })
            info = {
                "title": d["title"],
                "pic": self._abs(base, d["pic"]),
                "actor": d["actor"],
                "director": d["director"],
                "category": d["category"],
                "desc": d["desc"],
                "chapters": chapters,
            }
            related = self._parse_related(html, bid)
            if info["chapters"]:
                self.book_cache[bid] = (now + 1800, info, related)
        if not info["chapters"]:
            raise ValueError("这本书暂时没有可播章节，请稍后再试")
        title = info["title"] or ref_title or ""
        rel_eps = []
        for it in related:
            nm = _clean_name(it["title"]) or ("听书" + it["bid"])
            rel_eps.append(nm + "$rel:" + self._card_id(it["bid"], it["title"]))
        if len(info["chapters"]) == 1:
            main_name = _clean_name(title) or _clean_name(info["chapters"][0]["n"]) or "第1集"
            episodes = [main_name + "$" + info["chapters"][0]["p"]]
            episodes.extend(rel_eps)
            play_from = LINE_NAME
            play_url = "#".join(episodes)
        else:
            episodes = []
            for i, c in enumerate(info["chapters"]):
                name = _clean_name(c["n"]) or ("第" + str(i + 1) + "集")
                episodes.append(name + "$" + c["p"])
            play_from = LINE_NAME
            play_url = "#".join(episodes)
            if rel_eps:
                play_from = LINE_NAME + "$$$" + REL_LINE_NAME
                play_url = play_url + "$$$" + "#".join(rel_eps)
        pic = info["pic"]
        vod = {
            "vod_id": raw,
            "vod_name": title,
            "vod_pic": pic,
            "vod_bg": pic,
            "vod_background": pic,
            "vod_banner": pic,
            "vod_content": self._summary(info, bid, related, title),
            "vod_play_from": play_from,
            "vod_play_url": play_url,
        }
        if info["actor"]:
            vod["vod_actor"] = info["actor"]
        if info["director"]:
            vod["vod_director"] = info["director"]
        return vod

    def _audio_from_vars(self, html):
        for name in ("now", "url", "src", "mp3", "link"):
            m = re.search(r"var\s+" + name + r"\s*=\s*[\"']([^\"']+\.(?:mp3|m4a|aac|ogg|m3u8)[^\"']*)[\"']", html, re.I)
            if m:
                return m.group(1)
        return ""

    def _audio_from_player_data(self, html):
        blk = re.search(r"player_aaaa\s*=\s*(\{[\s\S]*?\})\s*(?:;|</script>)", html) or re.search(r"player_data\s*=\s*(\{[\s\S]*?\})\s*(?:;|</script>)", html)
        if not blk:
            return ""
        um = re.search(r'"url"\s*:\s*"([^"]+)"', blk.group(1))
        if not um:
            return ""
        u = um.group(1)
        em = re.search(r'"encrypt"\s*:\s*"?(\d)"?', blk.group(1))
        enc = int(em.group(1)) if em else 0
        try:
            if enc == 1:
                u = _unescape_js(u)
            elif enc == 2:
                u = _unescape_js(_b64_decode_text(u))
        except Exception:
            pass
        if AUDIO_EXT_RE.search(u) or (re.match(r"https?://", u, re.I) and not re.search(r"\.html(\?|#|$)", u, re.I)):
            return u
        return ""

    def _extract_audio(self, html, base):
        h = str(html or "")
        u = self._audio_from_player_data(h) or self._audio_from_vars(h)
        if not u:
            sm = re.search(r"<source[^>]+src=[\"']([^\"']+\.(?:mp3|m4a|aac|ogg|m3u8)[^\"']*)[\"']", h) or re.search(r"<audio[^>]+src=[\"']([^\"']+\.(?:mp3|m4a|aac|ogg|m3u8)[^\"']*)[\"']", h)
            if sm:
                u = sm.group(1)
        if not u:
            fm = re.search(r"(https?://[^\s\"'<>]+\.(?:mp3|m4a|aac|ogg|m3u8)[^\s\"'<>]*)", h)
            if fm:
                u = fm.group(1)
        return self._abs(base, u) if u else ""

    def _play_result(self, audio, base):
        result = {
            "parse": 0,
            "url": audio,
            "header": {
                "User-Agent": UA,
                "Referer": base + "/",
            },
        }
        if not _is_known_media(audio):
            result["format"] = "hls"
        return result

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        path = str(id or "")
        if not path or path.startswith("rel:"):
            return {
                "parse": 0,
                "msg": "播放单元无效",
            }
        if AUDIO_EXT_RE.search(path):
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            base = self._base()
            return self._play_result(self._abs(base, path), base)
        if re.match(r"https?://", path, re.I):
            path = self._path_of(self._base(), path)
        elif not path.startswith("/"):
            return {
                "parse": 0,
                "msg": "播放单元无效",
            }
        audio = ""
        base = ""
        for attempt in range(2):
            try:
                base, html = self._get(path)
            except Exception:
                return {
                    "parse": 0,
                    "msg": "这一集没拿到播放地址，请稍后再试",
                }
            if DELETED_MARK in html:
                return {
                    "parse": 0,
                    "msg": "这一集没拿到播放地址，请稍后再试",
                }
            audio = self._extract_audio(html, base)
            if audio:
                break
            im = re.search(r"<iframe[^>]+src=[\"']([^\"']+)[\"']", html)
            if im and not AUDIO_EXT_RE.search(im.group(1)):
                try:
                    base2, html2 = self._get(self._path_of(base, self._abs(base, im.group(1))))
                    audio = self._extract_audio(html2, base2)
                    if audio:
                        base = base2
                        break
                except Exception:
                    pass
                break
        if not audio:
            return {
                "parse": 0,
                "msg": "这一集没拿到播放地址，请稍后再试",
            }
        return self._play_result(audio, base)

    def liveContent(self, url=""):
        return ""

    def proxy(self, params):
        return [
            404,
            "text/plain",
            "",
            {},
        ]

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
