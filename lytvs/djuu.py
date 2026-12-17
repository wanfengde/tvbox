# DJUU音乐 FongMi 爬虫 v1.1.1（Roman，2026-12-01)
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍

import json
import re
from urllib.parse import quote

try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        pass

DEFAULT_HOST = "https://m.djuu.com"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
BRAND = "蝴蝶影视"
LINE_NAME = "正片"
PAGE_SIZE = 30
LATEST_SIZE = 20
QUEUE_NEXT_MIN = 25
COVER_FILL_MAX = 24
TIMEOUT_MS = 8000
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

CATS = [
    (115, '独家舞曲', '独家舞曲'),
    (116, 'Y鼓(Electro)', 'Y鼓(Electro)'),
    (117, '福鼓(ProgHouse)', '福鼓(ProgHouse)'),
    (118, '咚鼓(FunkyHouse)', '咚鼓(FunkyHouse)'),
    (119, '外文', '外文'),
    (122, '独家舞曲·越南鼓(Vina/Lak)', '越南鼓(Vina/Lak)'),
    (120, '独家舞曲·CLUB', 'CLUB'),
    (123, '棒丝(Mel/Bounce)', '棒丝(Mel/Bounce)'),
    (121, '独家舞曲·DISCO', 'DISCO'),
    (125, 'BreakBeat / RnB', 'BreakBeat / RnB'),
    (1, '迪高串烧', '迪高串烧'),
    (13, '迪高串烧·中文串烧', '中文串烧'),
    (14, '迪高串烧·外语串烧', '外语串烧'),
    (96, '迪高串烧·中英串烧', '中英串烧'),
    (12, '迪高串烧·喊麦串烧', '喊麦串烧'),
    (2, '慢摇串烧', '慢摇串烧'),
    (16, '慢摇串烧·中文串烧', '中文串烧'),
    (17, '慢摇串烧·外语串烧', '外语串烧'),
    (98, '慢摇串烧·中英串烧', '中英串烧'),
    (97, '酒吧串烧', '酒吧串烧'),
    (15, '慢摇串烧·喊麦串烧', '喊麦串烧'),
    (3, '慢歌串烧', '慢歌串烧'),
    (18, '中文慢歌', '中文慢歌'),
    (19, '外语慢歌', '外语慢歌'),
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
    (20, '中英慢歌', '中英慢歌'),
    (4, '中文Remix', '中文Remix'),
    (21, '中文Remix·Club', 'Club'),
    (22, 'Electro', 'Electro'),
    (26, '中文Remix·ProgHouse', 'ProgHouse'),
    (107, 'Vina/LakHouse', 'Vina/LakHouse'),
    (99, '中文Remix·FunkyHouse', 'FunkyHouse'),
    (25, 'Melbourne', 'Melbourne'),
    (24, 'Bounce/ElectroBounce', 'Bounce/ElectroBounce'),
    (23, 'ElectroHouse', 'ElectroHouse'),
    (41, '中文Remix·车载版', '车载版'),
    (27, '另类...', '另类...'),
    (5, '外文Remix', '外文Remix'),
    (28, '中国风(Prog/Fk)', '中国风(Prog/Fk)'),
    (110, '外文Remix·越南鼓(Vina/Lak)', '越南鼓(Vina/Lak)'),
    (124, '新弹跳(Mel/Bounce)', '新弹跳(Mel/Bounce)'),
    (29, '外文Remix·车载版', '车载版'),
    (6, 'HOUSE', 'HOUSE'),
    (30, 'Electro/Vina/Bass', 'Electro/Vina/Bass'),
    (31, 'Bounce/K-Bounce', 'Bounce/K-Bounce'),
    (36, 'DeepHouse', 'DeepHouse'),
    (100, 'HOUSE·FunkyHouse', 'FunkyHouse'),
    (35, 'HOUSE·ProgHouse', 'ProgHouse'),
    (38, 'BounceHouse', 'BounceHouse'),
    (33, 'ElectroDutch', 'ElectroDutch'),
    (32, 'ElectroMelbourne', 'ElectroMelbourne'),
    (34, 'Speed/ClubHouse', 'Speed/ClubHouse'),
    (37, 'TechHouse/Vocal', 'TechHouse/Vocal'),
    (39, 'Nudisco/DiscoHouse', 'Nudisco/DiscoHouse'),
    (40, 'Future/Bigroom/Edm', 'Future/Bigroom/Edm'),
    (42, '另类风格...', '另类风格...'),
    (7, '霓虹风格', '霓虹风格'),
    (43, 'HipHop', 'HipHop'),
    (94, 'RnB', 'RnB'),
    (44, 'Funky/Rap', 'Funky/Rap'),
    (48, 'Trap', 'Trap'),
    (50, 'Rock', 'Rock'),
    (49, 'Pop', 'Pop'),
    (45, 'Reggae/Moombah', 'Reggae/Moombah'),
    (46, 'Dubstep', 'Dubstep'),
    (47, 'DanceHall', 'DanceHall'),
    (95, 'BreakBeat', 'BreakBeat'),
    (51, '暖场', '暖场'),
    (52, '蓝调', '蓝调'),
    (53, '中文', '中文'),
    (54, '霓虹风格·更多...', '更多...'),
    (8, 'Mashup', 'Mashup'),
    (55, 'Mashup', 'Mashup'),
    (56, 'PartyBreak', 'PartyBreak'),
    (108, 'E.D.M', 'E.D.M'),
    (57, 'Remixes', 'Remixes'),
    (58, '变速/反差', '变速/反差'),
    (59, 'Mashup·更多...', '更多...'),
    (9, '中文DISCO', '中文DISCO'),
    (60, '中文DISCO·Hard', 'Hard'),
    (61, '中文DISCO·DISCO', 'DISCO'),
    (10, '外文DISCO', '外文DISCO'),
    (114, '外文DISCO·Hard', 'Hard'),
    (62, 'Disco/PopDance', 'Disco/PopDance'),
    (63, 'PopTechno', 'PopTechno'),
    (64, 'Techno/Trance', 'Techno/Trance'),
    (65, '外文DISCO·更多...', '更多...'),
]

CAT_BY_CID = {}
for _cid, _cname, _cgroup in CATS:
    CAT_BY_CID[str(_cid)] = (_cname, _cgroup)

CLASSES = [
    {"type_id": "latest", "type_name": "最新推荐"},
    {"type_id": "albums", "type_name": "DJ专辑"},
]
for _cid, _cname, _cgroup in CATS:
    CLASSES.append({"type_id": "cat" + str(_cid), "type_name": _cname})

TRACK_RE = re.compile(r'djuu-list-item[^>]*?data-bs-id="(\d+)"[^>]*>[\s\S]{0,500}?<span>([^<]{2,200})</span>[\s\S]{0,600}?TIME:([0-9/]{8,10})')
ALBUM_RE = re.compile(r"djuuSwitch\.album\('(/(ablum|exclusive)/(\d+)\.html)'\)[\s\S]{0,600}?<img[^>]+src=\"([^\"]+)\"[^>]*alt=\"([^\"]*)\"[^>]*>[\s\S]{0,400}?<span>([^<]{1,80})</span>")
TITLE_RE = re.compile(r"<title>([^<]+)</title>", re.I)
TITLE_STRIP_RE = re.compile(r"作者DJ专辑|独家专辑")
TITLE_SUFFIX_RE = re.compile(r"-DJ呦呦音乐网$")
COVER_RE = re.compile(r"<img[^>]+src=\"(https://img\.djuu\.com[^\"]+)\"", re.I)
TAG_RE = re.compile(r"<[^>]+>")
WS_RE = re.compile(r"\s+")


def _clean_text(s):
    s = str(s or "").replace("&amp;", "&").replace("&nbsp;", " ")
    s = TAG_RE.sub("", s)
    return WS_RE.sub(" ", s).strip()


def _sanitize_ep_name(name):
    return str(name).replace("$", "_").replace("#", "_")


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


def _enc_uri(s):
    return quote(str(s), safe="-_.!~*'()")


def _is_known_media(url):
    path = str(url or "").split("?")[0].split("#")[0].lower().rstrip("/")
    for suffix in MEDIA_SUFFIXES:
        if path.endswith(suffix):
            return True
    return False


class Spider(BaseSpider):
    def __init__(self):
        self.host = DEFAULT_HOST
        try:
            super().__init__()
        except Exception:
            pass

    def init(self, extend=""):
        cfg = {}
        if isinstance(extend, dict):
            cfg = extend
        elif isinstance(extend, str) and extend:
            text = extend.strip()
            if text.startswith("http"):
                cfg = {"host": text}
            else:
                try:
                    cfg = json.loads(text)
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                except Exception:
                    cfg = {}
        custom = ""
        if isinstance(cfg, dict):
            custom = str(cfg.get("host", "") or "").strip()
        if custom and custom.startswith("http"):
            self.host = custom.rstrip("/")
        return None

    def _headers(self):
        return {
            "User-Agent": UA,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9",
            "Referer": self.host + "/",
        }

    def _fetch_once(self, url):
        options = {
            "headers": self._headers(),
            "timeout": TIMEOUT_MS,
            "buffer": 3,
        }
        try:
            resp = self.net.req(url, options)
        except Exception:
            raise ValueError("页面请求失败")
        if not isinstance(resp, dict) or resp.get("error"):
            raise ValueError("页面请求失败")
        code = resp.get("code") or 0
        if code < 200 or code >= 300:
            raise ValueError("页面请求失败")
        content = resp.get("content")
        if isinstance(content, bytes):
            return content.decode("utf-8", "replace")
        return str(content or "")

    def _fetch_page(self, url, evidence):
        text = self._fetch_once(url)
        if evidence(text):
            return text
        text = self._fetch_once(url)
        if evidence(text):
            return text
        raise ValueError("页面请求失败")

    def _fetch_list_page(self, url):
        return self._fetch_page(url, lambda t: len(t) >= 1000 and "</html>" in t)

    def _post_music(self, rid, attempts=2):
        headers = self._headers()
        headers["X-Requested-With"] = "XMLHttpRequest"
        options = {
            "method": "POST",
            "postType": "form",
            "data": {"id": str(rid)},
            "headers": headers,
            "timeout": TIMEOUT_MS,
        }
        for _ in range(attempts):
            try:
                resp = self.net.req(self.host + "/play/music", options)
            except Exception:
                continue
            if not isinstance(resp, dict) or resp.get("error"):
                continue
            content = resp.get("content")
            if isinstance(content, bytes):
                content = content.decode("utf-8", "replace")
            try:
                data = json.loads(str(content or ""))
            except Exception:
                continue
            if isinstance(data, dict):
                return data
        return None

    def _parse_tracks(self, html_text):
        rows = []
        seen = set()
        for m in TRACK_RE.finditer(html_text or ""):
            rid = m.group(1)
            if not rid or rid in seen:
                continue
            seen.add(rid)
            title = _clean_text(m.group(2))
            if not title:
                continue
            rows.append({"rid": rid, "title": title, "time": m.group(3) or ""})
        return rows

    def _parse_albums(self, html_text):
        rows = []
        seen = set()
        for m in ALBUM_RE.finditer(html_text or ""):
            route = m.group(1)
            if not route or route in seen:
                continue
            seen.add(route)
            name = _clean_text(m.group(6)) or _clean_text(m.group(5))
            if not name:
                continue
            rows.append({
                "kind": m.group(2),
                "aid": m.group(3),
                "route": route,
                "cover": m.group(4),
                "name": name,
            })
        return rows

    def _row(self, r, src, src_id, page, idx, aname, apic, g, kw=""):
        return {
            "rid": r["rid"],
            "title": r["title"],
            "time": r["time"],
            "src": src,
            "srcId": src_id,
            "page": page,
            "idx": idx,
            "aname": aname,
            "apic": apic,
            "g": g,
            "kw": kw,
        }

    def _rows_latest(self):
        html_text = self._fetch_page(self.host + "/", lambda t: 'id="slider_new"' in t)
        start = html_text.find('id="slider_new"')
        end = html_text.find("index_a_0")
        region = html_text
        if start != -1 and end != -1 and end > start:
            region = html_text[start:end]
        rows = self._parse_tracks(region)
        return [self._row(r, "latest", "", 1, i, "", "", "") for i, r in enumerate(rows[:LATEST_SIZE])]

    def _rows_cat(self, cid, page):
        url = self.host + "/djlist/" + str(cid) + "_0_1_" + str(page) + ".html"
        html_text = self._fetch_list_page(url)
        rows = self._parse_tracks(html_text)
        cat = CAT_BY_CID.get(str(cid))
        g = cat[1] if cat else ""
        return [self._row(r, "cat", str(cid), page, i, "", "", g) for i, r in enumerate(rows)]

    def _rows_search(self, kw, page):
        url = self.host + "/search?musicname=" + _enc_uri(kw)
        if page > 1:
            url += "&page=" + str(page)
        html_text = self._fetch_list_page(url)
        rows = self._parse_tracks(html_text)
        return [self._row(r, "search", "", page, i, "", "", "", kw) for i, r in enumerate(rows)]

    def _album_tracks(self, aid):
        html_text = self._fetch_list_page(self.host + "/" + aid + ".html")
        m = TITLE_RE.search(html_text)
        t = m.group(1) if m else ""
        t = TITLE_STRIP_RE.sub("", t)
        t = TITLE_SUFFIX_RE.sub("", t).strip()
        cm = COVER_RE.search(html_text)
        cover = cm.group(1) if cm else ""
        rows = self._parse_tracks(html_text)
        tracks = [self._row(r, "album", aid, 1, i, t, cover, "") for i, r in enumerate(rows)]
        return {"title": t, "cover": cover, "tracks": tracks}

    def _queue_for(self, ref):
        src = ref.get("src") or ""
        if src == "cat" and ref.get("srcId"):
            page = ref.get("page") or 1
            first = self._rows_cat(ref["srcId"], page)
            items = list(first)
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            if len(first) >= QUEUE_NEXT_MIN:
                try:
                    items.extend(self._rows_cat(ref["srcId"], page + 1))
                except Exception:
                    pass
            return items
        if src == "search" and ref.get("kw"):
            page = ref.get("page") or 1
            first = self._rows_search(ref["kw"], page)
            items = list(first)
            if len(first) >= QUEUE_NEXT_MIN:
                try:
                    items.extend(self._rows_search(ref["kw"], page + 1))
                except Exception:
                    pass
            return items
        if src == "latest":
            return self._rows_latest()
        if src == "album" and ref.get("srcId"):
            return self._album_tracks(ref["srcId"])["tracks"]
        return None

    def _cover_for(self, rid):
        try:
            d = self._post_music(rid, attempts=1)
            if not d or d.get("code") != 0 or not d.get("data"):
                return None
            data = d["data"]
            img = ""
            dj = ""
            if data.get("img"):
                img = str(data["img"])
            alb = data.get("album")
            if isinstance(alb, dict):
                if alb.get("title"):
                    dj = str(alb["title"])
                if not img and alb.get("cover_img"):
                    ci = str(alb["cover_img"])
                    if ci.startswith("//"):
                        ci = "https:" + ci
                    if ci.startswith("http"):
                        img = ci
            return {"img": img, "dj": dj}
        except Exception:
            return None

    def _fill_covers(self, eps, limit=None):
        if not eps:
            return
        targets = eps if limit is None else eps[:limit]
        results = self.net.map(targets, lambda ep, i: self._cover_for(ep["rid"]), 4)
        for ep, c in zip(targets, results):
            if not c:
                continue
            if c["img"]:
                ep["still"] = c["img"]
            if c["dj"] and not ep["aname"]:
                ep["aname"] = c["dj"]
                if not ep["has_artist"]:
                    ep["name"] = ep["name"] + " - " + c["dj"]
                    ep["has_artist"] = True

    def _episodes(self, items):
        seen = set()
        eps = []
        for i, it in enumerate(items):
            eid = "music/" + str(it["rid"])
            if eid in seen:
                eid = eid + "-" + str(i)
            seen.add(eid)
            name = it["title"]
            has_artist = False
            if it.get("aname"):
                name = name + " - " + it["aname"]
                has_artist = True
            eps.append({
                "value": eid,
                "name": name,
                "rid": str(it["rid"]),
                "aname": it.get("aname") or "",
                "still": it.get("apic") or "",
                "has_artist": has_artist,
            })
        return eps

    def _play_url(self, eps):
        return "#".join(_sanitize_ep_name(ep["name"]) + "$" + ep["value"] for ep in eps)

    def _summary(self, body):
        sep = ""
        for _ in range(28):
            sep += "━"
        lines = [
            "🦋 蝴蝶影视交流群: @tvshare23",
            "当前主站: " + self.host,
            sep,
        ]
        if body:
            lines.append(body)
        return "\n".join(lines)

    def _track_ref(self, row):
        return {
            "rid": row["rid"],
            "name": row["title"],
            "src": row.get("src") or "",
            "srcId": row.get("srcId") or "",
            "page": row.get("page") or 1,
            "idx": row.get("idx") if isinstance(row.get("idx"), int) else 0,
            "meta": row.get("time") or "",
            "aname": row.get("aname") or "",
            "apic": row.get("apic") or "",
            "kw": row.get("kw") or "",
            "g": row.get("g") or "",
        }

    def _track_card(self, row):
        card = {
            "vod_id": json.dumps(self._track_ref(row), ensure_ascii=False),
            "vod_name": row["title"],
            "vod_pic": "",
            "vod_remarks": ("上传：" + row["time"]) if row.get("time") else "",
        }
        if row.get("g"):
            card["vod_class"] = row["g"]
        return card

    def _album_card(self, a):
        ref = {"aid": a["kind"] + "/" + a["aid"], "aname": a["name"], "apic": a["cover"]}
        return {
            "vod_id": json.dumps(ref, ensure_ascii=False),
            "vod_name": a["name"],
            "vod_pic": a["cover"],
            "vod_remarks": "独家专辑" if a["kind"] == "exclusive" else "DJ专辑",
            "vod_class": "DJ专辑",
            "style": {"type": "rect", "ratio": 1.0},
        }

    def homeContent(self, filter):
        return {"class": [dict(c) for c in CLASSES]}

    def homeVideoContent(self):
        items = []
        try:
            items = self._rows_latest()
        except Exception:
            items = []
        if not items:
            try:
                items = self._rows_cat("115", 1)
            except Exception:
                items = []
        return {"list": [self._track_card(r) for r in items]}

    def categoryContent(self, tid, pg, filter, extend):
        page = _to_page(pg)
        cid = str(tid or "")
        if cid == "latest":
            if page > 1:
                return _page_form(page, [], LATEST_SIZE)
            try:
                rows = self._rows_latest()
            except Exception:
                rows = []
            return _page_form(page, [self._track_card(r) for r in rows], LATEST_SIZE)
        if cid == "albums":
            if page > 1:
                return _page_form(page, [], PAGE_SIZE)
            try:
                html_text = self._fetch_page(self.host + "/", lambda t: "djuuSwitch.album" in t)
                cards = [self._album_card(a) for a in self._parse_albums(html_text)]
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            except Exception:
                cards = []
            if not cards:
                return _page_form(page, [], PAGE_SIZE)
            return {
                "page": page,
                "pagecount": 1,
                "limit": len(cards),
                "total": len(cards),
                "list": cards,
            }
        key = cid[3:] if cid.startswith("cat") else ""
        if not key or key not in CAT_BY_CID:
            return _page_form(page, [], PAGE_SIZE)
        try:
            rows = self._rows_cat(key, page)
        except Exception:
            rows = []
        return _page_form(page, [self._track_card(r) for r in rows], PAGE_SIZE)

    def searchContent(self, key, quick, pg="1"):
        page = _to_page(pg)
        kw = str(key or "").strip()
        if not kw:
            return _page_form(page, [], PAGE_SIZE)
        try:
            rows = self._rows_search(kw, page)
        except Exception:
            rows = []
        return _page_form(page, [self._track_card(r) for r in rows], PAGE_SIZE)

    def detailContent(self, ids):
        if isinstance(ids, str):
            ids = [ids]
        if not ids:
            return {"list": []}
        try:
            items = [self._detail(str(raw_id)) for raw_id in ids]
        except ValueError as exc:
            return {"list": [], "msg": str(exc) or "页面请求失败"}
        return {"list": items}

    def _detail(self, raw):
        ref = {}
        if raw.startswith("{"):
            try:
                parsed = json.loads(raw)
                if isinstance(parsed, dict):
                    ref = parsed
            except Exception:
                ref = {}
        elif raw:
            rid = raw[6:] if raw.startswith("music/") else raw
            if rid:
                ref = {"rid": rid}
        if ref.get("aid"):
            if not re.match(r"^(ablum|exclusive)/\d+$", str(ref.get("aid"))):
                raise ValueError("缺少歌曲标识")
            return self._detail_album(raw, ref)
        if not str(ref.get("rid") or "").isdigit():
            raise ValueError("缺少歌曲标识")
        return self._detail_song(raw, ref)

    def _detail_album(self, raw, ref):
        aid = str(ref.get("aid") or "")
        at = self._album_tracks(aid)
        if not at["tracks"]:
            raise ValueError("专辑暂无曲目")
        a_title = at["title"] or str(ref.get("aname") or "")
        a_name = a_title or "DJ专辑"
        eps = self._episodes(at["tracks"])
        try:
            self._fill_covers(eps, 1)
        except Exception:
            pass
        cover = at["cover"] or str(ref.get("apic") or "")
        vod = {
            "vod_id": raw,
            "vod_name": a_name,
            "vod_pic": cover,
            "vod_bg": cover,
            "vod_background": cover,
            "vod_banner": cover,
            "vod_content": self._summary("DJ：" + a_name),
            "vod_remarks": BRAND + " | " + str(len(at["tracks"])) + "首",
            "vod_actor": a_title,
            "vod_director": "",
            "vod_play_from": LINE_NAME,
            "vod_play_url": self._play_url(eps),
        }
        return vod

    def _detail_song(self, raw, ref):
        rid = str(ref.get("rid") or "")
        if not rid:
            raise ValueError("缺少歌曲标识")
        title = str(ref.get("name") or "") or ("歌曲 " + rid)
        artist = str(ref.get("aname") or "")
        pic = str(ref.get("apic") or "")
        q = None
        try:
            q = self._queue_for(ref)
        except Exception:
            q = None
        sliced = None
        if q:
            pos = -1
            idx = ref.get("idx")
            if isinstance(idx, int) and 0 <= idx < len(q) and str(q[idx]["rid"]) == rid:
                pos = idx
            if pos < 0:
                for i, it in enumerate(q):
                    if str(it["rid"]) == rid:
                        pos = i
                        break
            if pos >= 0:
                sliced = q[pos:]
        if sliced:
            ep_items = sliced
        else:
            ep_items = [{
                "rid": rid,
                "title": title,
                "time": str(ref.get("meta") or ""),
                "src": "",
                "srcId": "",
                "page": 1,
                "idx": 0,
                "aname": artist,
                "apic": pic,
                "g": "",
            }]
        eps = self._episodes(ep_items)
        try:
            self._fill_covers(eps, COVER_FILL_MAX)
        except Exception:
            pass
        cover = (eps[0]["still"] if eps else "") or pic
        dj = (eps[0]["aname"] if eps else "") or artist
        meta = str(ref.get("meta") or "")
        if dj:
            body = dj
        else:
            cat_name = str(ref.get("g") or "")
            if not cat_name and ep_items:
                cat_name = str(ep_items[0].get("g") or "")
            if not cat_name and ref.get("src") == "cat" and ref.get("srcId"):
                cat = CAT_BY_CID.get(str(ref["srcId"]))
                cat_name = cat[0] if cat else ""
            if not cat_name:
                src_labels = {
                    "latest": "最新推荐",
                    "search": "搜索",
                    "album": "DJ专辑",
                }
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                cat_name = src_labels.get(str(ref.get("src") or ""), "")
            body_lines = [
                "标题：" + title,
                "分类：" + cat_name,
                "片源：" + LINE_NAME,
                "编号：" + rid,
            ]
            body = "\n".join(body_lines)
        vod = {
            "vod_id": raw,
            "vod_name": title,
            "vod_pic": cover,
            "vod_bg": cover,
            "vod_background": cover,
            "vod_banner": cover,
            "vod_content": self._summary(body),
            "vod_remarks": (BRAND + " | " + meta) if meta else BRAND,
            "vod_actor": dj,
            "vod_director": "",
            "vod_play_from": LINE_NAME,
            "vod_play_url": self._play_url(eps),
        }
        if ref.get("g"):
            vod["vod_class"] = str(ref["g"])
        return vod

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        raw = str(id or "").strip()
        if raw.startswith("music/"):
            raw = raw[6:]
        rid = raw
        if rid and not rid.isdigit():
            rid = re.sub(r"-\d+$", "", rid)
        if not rid:
            return {"parse": 0, "msg": "缺少歌曲标识"}
        data = self._post_music(rid, attempts=2)
        url = ""
        if data and data.get("code") == 0 and isinstance(data.get("data"), dict) and data["data"].get("url"):
            url = str(data["data"]["url"])
        if not url:
            return {"parse": 0, "msg": "未返回播放地址"}
        result = {
            "parse": 0,
            "url": url,
            "header": {"User-Agent": UA, "Referer": self.host + "/"},
        }
        if not _is_known_media(url):
            result["format"] = "hls"
        return result

    def liveContent(self, url=""):
        return ""

    def proxy(self, params):
        return [404, "text/plain", "", {}]

    def destroy(self):
        return None

# --- System Signature ---
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
