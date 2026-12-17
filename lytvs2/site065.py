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
