# 动漫共和国 FongMi 爬虫 v1.1.0（Rocky，2026-12-04）
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
import gzip
import json
import re
import zlib
from urllib.parse import quote, unquote

try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        pass

DEFAULT_HOST = "https://www.dmghg1.com"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
BRAND_ACTOR = "🦋 TG群: @tvshare23"
BRAND_DIRECTOR = "🦋 蝴蝶影视"
BRAND_NAME = "蝴蝶影视"
SITE_NAME = "动漫共和国"
PAGE_SIZE = 18
ASPECT = 0.71
TIMEOUT_MS = 8000
NOT_FOUND_MSG = "未找到该影片"
NET_FAIL_MSG = "网络请求失败，请稍后重试"

CLASS_ANIME = [
    "冒险",
    "热血",
    "战斗",
    "搞笑",
    "奇幻",
    "科幻",
    "机战",
    "爱情",
    "悬疑",
    "惊悚",
    "后宫",
    "校园",
    "玄幻",
    "运动",
    "竞技",
    "百合",
    "治愈",
    "萝莉",
    "耽美",
    "游戏",
    "社会",
    "职场",
    "泡面番",
]
CLASS_DRAMA = [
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
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
    "社会",
    "原创",
    "亲子",
    "益智",
    "励志",
    "其他",
]
YEARS = [str(y) for y in range(2026, 1995, -1)]
BY_OPTIONS = [
    ("time", "时间排序"),
    ("hits", "人气排序"),
    ("score", "评分排序"),
]

CATEGORY_LIST = [
    ("hot", "正在热映"),
    ("1", "TV动画"),
    ("2", "剧场版"),
    ("3", "电影"),
    ("4", "电视剧"),
    ("5", "短剧"),
]
CAT_NAME = dict(CATEGORY_LIST)


def _options(values, all_name):
    opts = []
    if all_name:
        opts.append({
            "n": all_name,
            "v": "",
        })
    for v in values:
        opts.append({
            "n": v,
            "v": v,
        })
    return opts


def _class_row(values):
    return {
        "key": "class",
        "name": "剧情",
        "init": "",
        "value": _options(values, "全部"),
    }


def _year_row():
    return {
        "key": "year",
        "name": "年份",
        "init": "",
        "value": _options(YEARS, "全部"),
    }


def _by_row():
    values = []
    for val, name in BY_OPTIONS:
        values.append({
            "n": name,
            "v": val,
        })
    return {
        "key": "by",
        "name": "排序",
        "init": "time",
        "value": values,
    }


def _filters_by_cat():
    return {
        "1": [_class_row(CLASS_ANIME), _year_row(), _by_row()],
        "2": [_class_row(CLASS_ANIME), _year_row(), _by_row()],
        "3": [_year_row(), _by_row()],
        "4": [_class_row(CLASS_DRAMA), _year_row(), _by_row()],
        "5": [_year_row(), _by_row()],
    }


TAG_STRIP_RE = re.compile(r"<[^>]*>")
WS_RE = re.compile(r"\s+")
POSTER_CARD_RE = re.compile(r'<a[^>]*class="module-poster-item module-item"[^>]*>([\s\S]*?)</a>')
SEARCH_CARD_RE = re.compile(r'<div class="module-card-item module-item">([\s\S]*?)<div class="module-card-item-footer">([\s\S]*?)</div>\s*</div>')
DETAIL_ID_RE = re.compile(r"/vod/detail/id/(\d+)\.html")
TITLE_ATTR_RE = re.compile(r'title="([^"]+)"')
POSTER_TITLE_RE = re.compile(r'module-poster-item-title">([^<]+)<')
DATA_ORIGINAL_RE = re.compile(r'data-original="([^"]+)"')
ITEM_NOTE_RE = re.compile(r'module-item-note">([^<]*)<')
STRONG_RE = re.compile(r"<strong>([^<]+)</strong>")
SEARCH_CAT_RE = re.compile(r'module-card-item-class">([^<]*)<')
H1_RE = re.compile(r"<h1>([^<]+)</h1>")
DETAIL_PIC_RE = re.compile(r'module-info-poster[\s\S]*?data-original="([^"]+)"')
TAG_LINK_RE = re.compile(r'module-info-tag-link"><a title="([^"]*)"')
YEAR4_RE = re.compile(r"^\d{4}$")
SHOW_ID_RE = re.compile(r"/vod/show/id/(\d+)/")
SYNOPSIS_RE = re.compile(r'module-info-introduction-content[^>]*>([\s\S]*?)</div>')
NOTE_RE = re.compile(r'<span class="module-info-item-title">备注：</span>\s*<div class="module-info-item-content">([\s\S]*?)</div>')
TAB_RE = re.compile(r'<div class="module-tab-item[^>]*data-dropdown-value="([^"]+)"')
PLAY_BLOCK_RE = re.compile(r'<div class="module-play-list-content[^>]*>([\s\S]*?)</div>')
EP_LINK_RE = re.compile(r'<a class="module-play-list-link" href="/index\.php/vod/play/id/(\d+)/sid/(\d+)/nid/(\d+)\.html"[^>]*><span>([^<]*)</span>')
PLAYER_RE = re.compile(r"var player_aaaa=(\{[\s\S]*?\})</script>")


def strip_tags(s):
    t = TAG_STRIP_RE.sub("", str(s or ""))
    t = t.replace("&nbsp;", " ").replace("&quot;", '"').replace("&#39;", "'").replace("&amp;", "&")
    return WS_RE.sub(" ", t).strip()


def unwrap_html(raw):
    if not raw:
        return ""
    t = str(raw).strip()
    if len(t) >= 2 and t[0] == '"' and t[-1] == '"':
        try:
            dec = json.loads(t)
            if isinstance(dec, str) and dec:
                return dec
        except Exception:
            t = t[1:-1]
    t = t.replace('\\"', '"').replace('\\/', '/')
    t = t.replace('\\r\\n', '\n').replace('\\n', '\n').replace('\\t', ' ')
    return t


def clean_img_url(raw, host):
    if not raw:
        return ""
    r = str(raw).strip().replace("&amp;", "&")
    if r.startswith("data:"):
        return ""
    if r.startswith("//"):
        return "https:" + r
    if r.startswith("/"):
        return host + r
    if not r.startswith("http"):
        return "https://" + r
    return r


def extract_module_by_heading(html_body, heading):
    html = unwrap_html(html_body)
    idx = html.find(heading)
    if idx == -1:
        return ""
    start = html.rfind('<div class="module">', 0, idx)
    if start == -1:
        start = 0
    end = html.find('<div class="module">', idx)
    if end == -1:
        end = len(html)
    return html[start:end]


def extract_player_data(html_body):
    html = unwrap_html(html_body)
    m = PLAYER_RE.search(html)
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
    if not m:
        return None
    try:
        data = json.loads(m.group(1))
        if isinstance(data, dict) and data.get("url"):
            return data
    except Exception:
        return None
    return None


class Spider(BaseSpider):
    def __init__(self):
        super(Spider, self).__init__()
        self.host = DEFAULT_HOST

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
        return None

    def isVideoFormat(self, url):
        low = (url or "").lower()
        return any(k in low for k in (".m3u8", ".mp4", ".flv", ".ts"))

    def manualVideoCheck(self):
        return False

    def destroy(self):
        return None

    def _headers(self, referer):
        return {
            "User-Agent": UA,
            "Referer": referer if referer else (self.host + "/"),
            "Accept-Encoding": "gzip, deflate",
        }

    def _decompress(self, raw, headers):
        enc = ""
        if isinstance(headers, dict):
            for key in headers:
                if str(key).lower() == "content-encoding":
                    value = headers[key]
                    if isinstance(value, list):
                        value = value[0] if value else ""
                    enc = str(value or "")
                    break
        if raw.startswith(b"\x1f\x8b") or enc == "gzip":
            try:
                return gzip.decompress(raw)
            except Exception:
                return raw
        if enc == "deflate":
            try:
                return zlib.decompress(raw)
            except Exception:
                try:
                    return zlib.decompress(raw, -zlib.MAX_WBITS)
                except Exception:
                    return raw
        return raw

    def _req_once(self, url, referer=None):
        try:
            resp = self.net.req(url, {
                "headers": self._headers(referer),
                "timeout": TIMEOUT_MS,
                "buffer": 3,
            })
        except Exception as exc:
            return "", 0, str(exc)
        if resp.get("error"):
            return "", 0, str(resp.get("error"))
        code = resp.get("code", 0)
        raw = resp.get("content", b"")
        if isinstance(raw, str):
            raw = raw.encode("utf-8")
        raw = self._decompress(raw, resp.get("headers") or {})
        try:
            text = raw.decode("utf-8")
        except Exception:
            text = raw.decode("latin1", errors="ignore")
        return text, code, ""

    def _fetch_result(self, url, referer=None):
        text, code, err = self._req_once(url, referer)
        if err and url.startswith("https://"):
            text, code, err = self._req_once("http://" + url[8:], referer)
        return text, code, err

    def _fetch(self, url, referer=None):
        text, code, err = self._fetch_result(url, referer)
        if err:
            return ""
        if 200 <= code < 400 and text:
            return text
        return ""

    def _parse_poster_cards(self, html_body, cat_name):
        html = unwrap_html(html_body)
        items = []
        seen = set()
        for m in POSTER_CARD_RE.finditer(html):
            chunk = m.group(0)
            im = DETAIL_ID_RE.search(chunk)
            if not im:
                continue
            vid = im.group(1)
            if vid in seen:
                continue
            name = ""
            tm = TITLE_ATTR_RE.search(chunk)
            if tm:
                name = strip_tags(tm.group(1))
            if not name:
                nm = POSTER_TITLE_RE.search(chunk)
                if nm:
                    name = strip_tags(nm.group(1))
            if not name:
                name = vid
            pic = ""
            pm = DATA_ORIGINAL_RE.search(chunk)
            if pm:
                pic = pm.group(1).strip()
            note = ""
            nt = ITEM_NOTE_RE.search(chunk)
            if nt:
                note = strip_tags(nt.group(1))
            seen.add(vid)
            items.append({
                "vid": vid,
                "title": name,
                "pic": pic,
                "note": note,
                "cat": cat_name or "",
            })
        return items

    def _parse_search_cards(self, html_body):
        html = unwrap_html(html_body)
        items = []
        seen = set()
        for m in SEARCH_CARD_RE.finditer(html):
            chunk = m.group(0)
            im = DETAIL_ID_RE.search(chunk)
            if not im:
                continue
            vid = im.group(1)
            if vid in seen:
                continue
            name = ""
            nm = STRONG_RE.search(chunk)
            if nm:
                name = strip_tags(nm.group(1))
            if not name:
                name = vid
            pic = ""
            pm = DATA_ORIGINAL_RE.search(chunk)
            if pm:
                pic = pm.group(1).strip()
            note = ""
            nt = ITEM_NOTE_RE.search(chunk)
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            if nt:
                note = strip_tags(nt.group(1))
            cat = ""
            cm = SEARCH_CAT_RE.search(chunk)
            if cm:
                cat = strip_tags(cm.group(1))
            seen.add(vid)
            items.append({
                "vid": vid,
                "title": name,
                "pic": pic,
                "note": note,
                "cat": cat,
            })
        return items

    def _card_vod(self, card):
        remarks = (BRAND_NAME + " | " + card["note"]) if card["note"] else BRAND_NAME
        vod_id = (card["vid"] + "@@" + quote(card["pic"], safe="") + "@@"
                  + quote(card["note"], safe="") + "@@" + quote(card["cat"], safe=""))
        return {
            "vod_id": vod_id,
            "vod_name": card["title"],
            "vod_pic": clean_img_url(card["pic"], self.host),
            "vod_remarks": remarks,
            "style": {
                "type": "rect",
                "ratio": ASPECT,
            },
        }

    def _page_form(self, vods, page):
        return {
            "list": vods,
            "page": page,
            "pagecount": (page + 1) if vods else page,
            "limit": PAGE_SIZE,
            "total": 0,
        }

    def _page_num(self, pg):
        try:
            page = int(pg)
        except Exception:
            page = 1
        if page < 1:
            page = 1
        return page

    def homeContent(self, filter):
        classes = []
        for cid, cname in CATEGORY_LIST:
            classes.append({
                "type_id": cid,
                "type_name": cname,
            })
        result = {
            "class": classes,
        }
        if filter:
            result["filters"] = _filters_by_cat()
        return result

    def homeVideoContent(self):
        items = []
        html = self._fetch(self.host + "/")
        if html:
            items = self._parse_poster_cards(html, "")
        if not items:
            fb = self._fetch(self.host + "/index.php/vod/type/id/1.html")
            if fb:
                items = self._parse_poster_cards(fb, "TV动画")
        return {
            "list": [self._card_vod(c) for c in items],
        }

    def categoryContent(self, tid, pg, filter, extend):
        page = self._page_num(pg)
        cid = str(tid or "")
        if cid == "hot":
            if page > 1:
                return self._page_form([], page)
            html = self._fetch(self.host + "/")
            seg = extract_module_by_heading(html, "正在热映") if html else ""
            items = self._parse_poster_cards(seg, "正在热映") if seg else []
            return self._page_form([self._card_vod(c) for c in items], page)
        cat_name = CAT_NAME.get(cid)
        if not cat_name:
            return self._page_form([], page)
        ext = extend if isinstance(extend, dict) else {}
        cls = str(ext.get("class") or "")
        year = str(ext.get("year") or "")
        by = str(ext.get("by") or "")
        use_show = bool(cls or year or by)
        if use_show:
            path = "/index.php/vod/show/"
            if cls:
                path += "class/" + quote(cls, safe="") + "/"
            if by:
                path += "by/" + by + "/"
            path += "id/" + cid
            if year:
                path += "/year/" + year
            if page > 1:
                path += "/page/" + str(page)
            path += ".html"
        elif page > 1:
            path = "/index.php/vod/type/id/" + cid + "/page/" + str(page) + ".html"
        else:
            path = "/index.php/vod/type/id/" + cid + ".html"
        html = self._fetch(self.host + path)
        if use_show and html and "筛选页功能关闭中" in html:
            return self._page_form([], page)
        items = self._parse_poster_cards(html, cat_name) if html else []
        if page == 1 and not items and not use_show:
            alt = self._fetch(self.host + "/index.php/vod/type/id/" + cid + "/page/1.html")
            if alt:
                items = self._parse_poster_cards(alt, cat_name)
        return self._page_form([self._card_vod(c) for c in items], page)

    def searchContent(self, key, quick, pg="1"):
        page = self._page_num(pg)
        keyword = str(key or "").strip()
        if not keyword:
            return self._page_form([], page)
        kw = quote(keyword, safe="")
        if page > 1:
            path = "/index.php/vod/search/page/" + str(page) + "/wd/" + kw + ".html"
        else:
            path = "/index.php/vod/search.html?wd=" + kw
        html = self._fetch(self.host + path)
        items = self._parse_search_cards(html) if html else []
        return self._page_form([self._card_vod(c) for c in items], page)

    def _brand_block(self):
        lines = [
            "🦋 蝴蝶影视官方交流群：@tvshare23",
            "当前主站：" + self.host,
            "━" * 28,
            "━" * 7,
        ]
        return "\n".join(lines)

    def _summary(self, synopsis, title, cat, first_line_name, vid, rel_titles):
        block = self._brand_block()
        if synopsis:
            return (block + "\n" + synopsis).replace("导演", "")
        lines = [
            block,
            "标题：" + title,
            "分类：" + cat,
            "片源：" + first_line_name,
            "编号：" + vid,
        ]
        if rel_titles:
            lines.append("相关推荐：" + "、".join(rel_titles[:6]))
        return "\n".join(lines).replace("导演", "")

    def _parse_play_sources(self, clean):
        tab_names = [strip_tags(x) for x in TAB_RE.findall(clean)]
        sources = []
        first_line_name = "播放线路1"
        block_idx = 0
        for bm in PLAY_BLOCK_RE.finditer(clean):
            block = bm.group(1)
            eps = []
            seen_nid = set()
            for em in EP_LINK_RE.finditer(block):
                nid = em.group(3)
                if nid in seen_nid:
                    continue
                seen_nid.add(nid)
                ep_name = strip_tags(em.group(4)) or ("第" + nid + "集")
                ep_name = ep_name.replace("$", "_").replace("#", "_")
                val = json.dumps({
                    "vid": em.group(1),
                    "sid": int(em.group(2)),
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                    "nid": int(nid),
                }, ensure_ascii=False)
                eps.append(ep_name + "$" + val)
            if eps:
                if block_idx < len(tab_names) and tab_names[block_idx]:
                    line_name = tab_names[block_idx]
                else:
                    line_name = "播放线路" + str(block_idx + 1)
                if not sources:
                    first_line_name = line_name
                sources.append((line_name, eps))
            block_idx += 1
        return sources, first_line_name

    def detailContent(self, ids):
        if not ids:
            return {
                "list": [],
            }
        vods = []
        for raw_id in ids:
            vod, err = self._detail(str(raw_id))
            if err:
                return {
                    "list": [],
                    "msg": err,
                }
            vods.append(vod)
        return {
            "list": vods,
        }

    def _detail(self, raw):
        parts = raw.split("@@")
        vid = parts[0] if parts else ""
        ref_pic = unquote(parts[1]) if len(parts) > 1 else ""
        ref_date = unquote(parts[2]) if len(parts) > 2 else ""
        ref_cat = unquote(parts[3]) if len(parts) > 3 else ""
        if not vid:
            return None, NOT_FOUND_MSG
        detail_url = self.host + "/index.php/vod/detail/id/" + vid + ".html"
        html, code, err = self._fetch_result(detail_url)
        if err:
            return None, NET_FAIL_MSG
        if code == 404:
            return None, NOT_FOUND_MSG
        if not html:
            return None, NET_FAIL_MSG
        clean = unwrap_html(html)
        title = vid
        tm = H1_RE.search(clean)
        if tm:
            title = strip_tags(tm.group(1))
        pic = ""
        pm = DETAIL_PIC_RE.search(clean)
        if pm:
            pic = pm.group(1).strip()
        elif ref_pic:
            pic = ref_pic
        poster = clean_img_url(pic, self.host)
        tags = TAG_LINK_RE.findall(clean)
        year = tags[0] if (tags and YEAR4_RE.match(tags[0])) else ""
        cat = ref_cat
        tid = ""
        sm = SHOW_ID_RE.search(clean)
        if sm:
            tid = sm.group(1)
            if CAT_NAME.get(tid):
                cat = CAT_NAME[tid]
        synopsis = ""
        ym = SYNOPSIS_RE.search(clean)
        if ym:
            synopsis = strip_tags(ym.group(1))
        note = ""
        nm = NOTE_RE.search(clean)
        if nm:
            note = strip_tags(nm.group(1))
        sources, first_line_name = self._parse_play_sources(clean)
        if not sources:
            return None, "未找到可播放资源"
        rel_seg = extract_module_by_heading(clean, "相关推荐")
        related = self._parse_poster_cards(rel_seg, "") if rel_seg else []
        rel_eps = []
        rel_titles = []
        for c in related:
            if c["vid"] == vid:
                continue
            rel_titles.append(c["title"])
            ep_name = c["title"].replace("$", "_").replace("#", "_")
            rel_eps.append(ep_name + "$" + json.dumps({
                "rel": c["vid"],
            }, ensure_ascii=False))
        play_from = []
        play_url = []
        for idx, (line_name, eps) in enumerate(sources):
            play_from.append("蝴蝶专线" if idx == 0 else line_name)
            play_url.append("#".join(eps))
        if rel_eps:
            play_from.append("相关推荐")
            play_url.append("#".join(rel_eps))
        date = note or ref_date
        remarks = (BRAND_NAME + " | " + date) if date else BRAND_NAME
        vod = {
            "vod_id": raw,
            "vod_name": title,
            "vod_pic": poster,
            "vod_bg": poster,
            "vod_background": poster,
            "vod_banner": poster,
            "vod_actor": BRAND_ACTOR,
            "vod_director": BRAND_DIRECTOR,
            "vod_remarks": remarks,
            "vod_year": year,
            "vod_class": cat,
            "vod_content": self._summary(synopsis, title, cat, "蝴蝶专线", vid, rel_titles),
            "vod_play_from": "$$$".join(play_from),
            "vod_play_url": "$$$".join(play_url),
            "style": {
                "type": "rect",
                "ratio": ASPECT,
            },
        }
        return vod, ""

    def _first_play_ref(self, vid):
        html = self._fetch(self.host + "/index.php/vod/detail/id/" + vid + ".html")
        if not html:
            return None
        clean = unwrap_html(html)
        for bm in PLAY_BLOCK_RE.finditer(clean):
            for em in EP_LINK_RE.finditer(bm.group(1)):
                return {
                    "vid": em.group(1),
                    "sid": int(em.group(2)),
                    "nid": int(em.group(3)),
                }
        return None

    def playerContent(self, flag, pid, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        headers = {
            "User-Agent": UA,
            "Referer": self.host + "/",
            "Origin": self.host,
        }
        data = None
        try:
            parsed = json.loads(pid)
            if isinstance(parsed, dict):
                data = parsed
        except Exception:
            data = None
        if data is not None and data.get("rel"):
            target = str(data["rel"])
            first = self._first_play_ref(target)
            if first is not None:
                data = first
            else:
                return {
                    "parse": 0,
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                    "msg": "未取到播放地址，请稍后重试",
                }
        if data is not None and data.get("vid"):
            vid = str(data["vid"])
            try:
                sid = int(data.get("sid") or 1)
            except Exception:
                sid = 1
            try:
                nid = int(data.get("nid") or 1)
            except Exception:
                nid = 1
            play_url = (self.host + "/index.php/vod/play/id/" + vid + "/sid/" + str(sid)
                        + "/nid/" + str(nid) + ".html")
            html, code, err = self._fetch_result(play_url)
            if err:
                return {
                    "parse": 0,
                    "msg": NET_FAIL_MSG,
                }
            if code == 404:
                return {
                    "parse": 0,
                    "msg": NOT_FOUND_MSG,
                }
            pdata = extract_player_data(html) if html else None
            if pdata and pdata.get("url"):
                media = str(pdata["url"])
                result = {
                    "parse": 0,
                    "url": media,
                    "header": headers,
                }
                low = media.lower()
                if ".m3u8" not in low and ".mp4" not in low:
                    result["format"] = "hls"
                return result
            return {
                "parse": 0,
                "msg": "未取到播放地址，请稍后重试",
            }
        if isinstance(pid, str) and pid.startswith("http"):
            result = {
                "parse": 0,
                "url": pid,
                "header": headers,
            }
            low = pid.lower()
            if ".m3u8" not in low and ".mp4" not in low:
                result["format"] = "hls"
            return result
        return {
            "parse": 0,
            "msg": "无效的播放标识",
        }

    def liveContent(self, url=""):
        return ""

    def action(self, action):
        return {
            "msg": "ok",
        }

# --- System Signature ---
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
