# 275听书 FongMi 爬虫 v1.1.0（Rocky，2026-12-02）
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
import re
import os
import json
import gzip
import zlib
import time
import hashlib
import urllib.parse
from urllib.parse import quote, urlsplit

from base.spider import Spider as BaseSpider

TIMEOUT_MS = 8000


def format_remarks(brand="蝴蝶影视", meta=""):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    if clean_meta:
        return "%s | %s" % (brand, clean_meta)
    return brand


class Spider(BaseSpider):
    CLASSES = [
        ["6", "玄幻奇幻"],
        ["7", "都市言情"],
        ["8", "宫斗女频"],
        ["9", "官场商战"],
        ["10", "武侠仙侠"],
        ["11", "刑侦推理"],
        ["12", "探险科幻"],
        ["13", "重生穿越"],
        ["14", "恐怖惊悚"],
        ["15", "文学历史"],
        ["49", "两性情感"]
    ]
    API = "https://api.365ting.com"
    TY = "https://api.365ting.com/tingyou-app"
    UA275 = "TingShiJie/1.8.8 (m.i275.com)"
    APP_UA = "okhttp/4.9.3"
    BROWSER_UA = "Mozilla/5.0 (Linux; Android 13; M2102K1C) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Mobile Safari/537.36"
    SIGN_KEY = "J9gSpfUlzYxE8Hn5IXiGaD2jVMrwAm0K"
    SEARCH_TOKEN = "abcSEARCH-2025"
    PAGE_SIZE = 120

    def __init__(self):
        super(Spider, self).__init__()
        self.siteName = "275听书"
        self.siteUrl = "https://app.365ting.com/listen/Apitzg2025"
        self.brandName = "蝴蝶影视"
        self.brandActor = "🦋 TG群: @tvshare23"
        self.brandDirector = "🦋 蝴蝶影视"
        self.options = {}
        self.pageSize = self.PAGE_SIZE
        self._device_id = ""
        self._uid = None
        self._book_cache = {}
        self._bookalbum = {}
        self._tymiss = {}
        self._plat_cache = {}
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        self._tymeta = {}
        self._src_cache = {}

    def init(self, extend=""):
        if isinstance(extend, dict):
            self.options = extend
        elif extend:
            text = str(extend).strip()
            if text.startswith("http"):
                self.options = {"host": text}
            else:
                try:
                    parsed = json.loads(text)
                    self.options = parsed if isinstance(parsed, dict) else {}
                except Exception:
                    self.options = {}
        host = str(self.options.get("host") or "").strip()
        if host.startswith("http"):
            self.siteUrl = host.rstrip("/")
        return None

    def isVideoFormat(self, url):
        path = urlsplit(str(url or "")).path.lower()
        return path.endswith((".m3u8", ".mpd", ".mp4", ".mkv", ".flv", ".mp3", ".m4a", ".aac"))

    def manualVideoCheck(self):
        return False

    def destroy(self):
        self.options = {}
        return None

    def _sleep(self, seconds):
        try:
            self.net.sleep(int(seconds * 1000))
        except Exception:
            pass

    def _enc(self, value):
        return quote(str(value if value is not None else ""), safe="")

    def _md5(self, text):
        return hashlib.md5(str(text).encode("utf-8")).hexdigest()

    def _http_json(self, method, url, ua, json_body=None, tries=3):
        headers = {"User-Agent": ua, "Accept-Encoding": "gzip, deflate", "Connection": "keep-alive"}
        options = {"headers": headers, "timeout": TIMEOUT_MS, "buffer": 3}
        if method != "GET":
            options["method"] = method
        if json_body is not None:
            headers["Content-Type"] = "application/json"
            options["postType"] = "json"
            options["data"] = json_body
        last = None
        for i in range(tries):
            status = None
            try:
                resp = self.net.req(url, options)
                if resp.get("error"):
                    raise ValueError(str(resp.get("error")))
                status = resp.get("code", 0)
                raw = resp.get("content") or b""
                if isinstance(raw, str):
                    raw = raw.encode("utf-8", "ignore")
                resp_headers = resp.get("headers") or {}
                enc = ""
                if isinstance(resp_headers, dict):
                    enc = resp_headers.get("Content-Encoding") or resp_headers.get("content-encoding") or ""
                    if isinstance(enc, list):
                        enc = enc[0] if enc else ""
                if raw.startswith(b"\x1f\x8b") or enc == "gzip":
                    raw = gzip.decompress(raw)
                elif enc == "deflate":
                    try:
                        raw = zlib.decompress(raw)
                    except Exception:
                        raw = zlib.decompress(raw, -zlib.MAX_WBITS)
                if 200 <= status < 300:
                    parsed = json.loads(raw.decode("utf-8", errors="ignore"))
                    if isinstance(parsed, dict):
                        return parsed
                    raise ValueError("bad json")
                last = ValueError("HTTP %s" % status)
            except Exception as e:
                last = e
                if status is None:
                    status = 0
            if status is not None and status != 0 and status != 429 and status < 500:
                raise ValueError("HTTP %s" % status)
            if i < tries - 1:
                self._sleep(0.6 * (i + 1))
        if last is not None:
            raise last
        raise ValueError("network failure")

    def _api275(self, path):
        return self._http_json("GET", self.siteUrl + "/" + path, self.UA275, tries=3)

    def _device(self):
        if self._device_id:
            return self._device_id
        try:
            hex_text = os.urandom(8).hex()
        except Exception:
            hex_text = ""
        if not hex_text or len(hex_text) < 12:
            chars = "0123456789abcdef"
            seed = int(time.time() * 1000)
            hex_text = ""
            for i in range(16):
                seed = (seed * 1103515245 + 12345) % (2 ** 31)
                hex_text += chars[seed % 16]
        self._device_id = "tvbox-tingshijie-" + hex_text[:12].lower()
        return self._device_id

    def _user_id(self):
        if self._uid:
            return self._uid
        device = self._device()
        data = self._http_json("POST", self.API + "/api/auth/device-login", self.APP_UA, json_body={"device_id": device})
        uid = (data.get("data") or {}).get("user_id")
        if not uid:
            raise ValueError("device login failed")
        self._uid = uid
        return uid

    def _is_paid_book(self, x):
        price = x.get("bookChapterPrice")
        if price is None or price == "":
            return False
        try:
            return float(price) > 0
        except Exception:
            return False

    def _book_card(self, x):
        bid = str(x.get("id"))
        ref = {
            "kind": "book", "bid": bid, "title": x.get("bookTitle") or "",
            "teller": x.get("bookAnchor") or "", "pic": x.get("bookImage") or "",
            "count": x.get("count") or 0
        }
        parts = []
        if x.get("bookAnchor"):
            parts.append(str(x["bookAnchor"]))
        if x.get("count"):
            parts.append("%s集" % x["count"])
        return {
            "vod_id": json.dumps(ref, ensure_ascii=False, separators=(",", ":")),
            "vod_name": x.get("bookTitle") or "",
            "vod_pic": x.get("bookImage") or "",
            "vod_remarks": format_remarks(self.brandName, " · ".join(parts)),
            "style": {"type": "rect", "ratio": 1.0}
        }
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍

    def _list_by_cat(self, tid, page, size):
        data = self._api275("appHomeByCategory?categoryId=" + self._enc(tid) + "&page=" + str(page or 1) + "&size=" + str(size or self.PAGE_SIZE))
        rows = data.get("data") or []
        cards = []
        for x in rows:
            if not x or not x.get("id"):
                continue
            if self._is_paid_book(x):
                continue
            cards.append(self._book_card(x))
        return cards, len(rows)

    def _book_data(self, bid):
        if bid in self._book_cache:
            return self._book_cache[bid]
        book = {}
        try:
            data = self._api275("book?bookId=" + self._enc(bid))
            book = (data.get("data") or {}).get("bookData") or {}
        except Exception:
            book = {}
        if book and book.get("bookTitle"):
            self._book_cache[bid] = book
        return book or {}

    def _book_chapters(self, bid):
        out = []
        total = 0
        for page in range(1, 9):
            data = self._api275("chapter?size=1000&page=" + str(page) + "&sort=asc&bookId=" + self._enc(bid))
            body = data.get("data") or {}
            rows = body.get("list") or []
            try:
                total = int(body.get("count") or 0) or total
            except Exception:
                pass
            for ch in rows:
                cid = ch.get("chapterId") or ch.get("url")
                if not cid:
                    continue
                try:
                    price = float(ch.get("price") or 0)
                except Exception:
                    price = 0
                out.append({"cid": str(cid), "title": ch.get("title") or "", "price": price})
            if not rows or (total and len(out) >= total) or len(rows) < 1000:
                break
        return out

    def _ty_search(self, keyword):
        data = self._http_json("GET", self.TY + "/search?keyword=" + self._enc(keyword), self.APP_UA)
        items = (data.get("data") or {}).get("items") or []
        for it in items:
            if it and it.get("id"):
                self._tymeta[str(it["id"])] = {
                    "title": it.get("title") or "", "cover": it.get("cover_url") or "",
                    "teller": it.get("teller") or "", "author": it.get("author") or "",
                    "count": it.get("count") or 0
                }
        return items

    def _norm_title(self, text):
        return re.sub(r"\s+", "", str(text or ""))

    def _ty_match(self, title, teller):
        items = self._ty_search(title or "")
        nt = self._norm_title(title)
        if not nt or not items:
            return None

        def ok(it):
            t = self._norm_title(it.get("title"))
            return bool(t) and (t.startswith(nt) or nt.startswith(t) or nt in t)

        for it in items:
            if ok(it) and teller and str(it.get("teller") or "").find(teller) >= 0:
                return it
        for it in items:
            if ok(it):
                return it
        return None

    def _album_meta(self, uid, ty_id):
        try:
            data = self._http_json("GET", self.API + "/api/users/" + str(uid) + "/albums", self.APP_UA)
            for album in data.get("data") or []:
                if album and str(album.get("external_id")) == str(ty_id):
                    return album
        except Exception:
            pass
        return {}

    def _do_import(self, uid, ty_id):
        for round_no in range(2):
            task = None
            try:
                data = self._http_json("POST", self.TY + "/import", self.APP_UA,
                                       json_body={"user_id": uid, "album_id": str(ty_id)}, tries=3)
                task = (data.get("data") or {}).get("task_id")
            except Exception:
                task = None
            if not task:
                self._sleep(1)
                continue
            deadline = time.time() + 20
            failed = False
            while time.time() < deadline:
                state = {}
                try:
                    data = self._http_json("GET", self.TY + "/import/status?task_id=" + self._enc(task), self.APP_UA, tries=1)
                    state = data.get("data") or {}
                except Exception:
                    self._sleep(1)
                    continue
                if state.get("status") == "done" and state.get("album_id"):
                    return state["album_id"]
                if state.get("status") == "failed":
                    failed = True
                    break
                self._sleep(0.5)
            self._sleep(1)
        return None

    def _get_tracks(self, plat, uid):
        for i in range(3):
            try:
                data = self._http_json("GET", self.API + "/api/albums/" + str(plat) + "/tracks?user_id=" + str(uid), self.APP_UA, tries=1)
                tracks = data.get("data") or []
                if tracks and not isinstance(tracks, list):
                    tracks = tracks.get("tracks") or tracks.get("list") or []
                if isinstance(tracks, list) and tracks:
                    slim = []
                    for idx, track in enumerate(tracks):
                        try:
                            no = int(track.get("track_no") or idx + 1)
                        except Exception:
                            no = idx + 1
                        slim.append({"no": no, "title": track.get("title") or ""})
                    slim.sort(key=lambda item: item["no"])
                    return slim
            except Exception:
                pass
            if i < 2:
                self._sleep(0.8)
        return []

    def _ensure_album(self, ty_id, retried=False):
        ty_id = str(ty_id)
        uid = self._user_id()
        plat = self._plat_cache.get(ty_id) or ""
        meta = {}
        if not plat:
            meta = self._album_meta(uid, ty_id)
            if meta and meta.get("id"):
                plat = meta["id"]
        if not plat:
            plat = self._do_import(uid, ty_id)
            if not plat:
                raise ValueError("album import incomplete")
            self._plat_cache[ty_id] = plat
        if not meta or not meta.get("title"):
            cached_meta = self._tymeta.get(ty_id)
            if cached_meta:
                merged = dict(cached_meta)
                if meta and meta.get("title"):
                    merged = dict(meta)
                meta = merged
        tracks = self._get_tracks(plat, uid)
        if not tracks and not retried:
            self._plat_cache[ty_id] = ""
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            return self._ensure_album(ty_id, True)
        return {
            "tyId": ty_id,
            "title": (meta or {}).get("title") or "",
            "cover": (meta or {}).get("cover_url") or (meta or {}).get("cover") or "",
            "desc": (meta or {}).get("description") or "",
            "teller": (meta or {}).get("teller") or "",
            "count": (meta or {}).get("count") or len(tracks),
            "tracks": tracks
        }

    def _book_info(self, bid):
        book = self._book_data(bid)
        info = None
        mapped = self._bookalbum.get(bid) or ""
        if mapped:
            try:
                info = self._ensure_album(mapped)
            except Exception:
                info = None
        elif book.get("bookTitle"):
            if not self._tymiss.get(bid):
                hit = None
                try:
                    hit = self._ty_match(book["bookTitle"], book.get("bookAnchor") or "")
                except Exception:
                    hit = None
                if hit:
                    ty_id = str(hit["id"])
                    self._bookalbum[bid] = ty_id
                    try:
                        info = self._ensure_album(ty_id)
                    except Exception:
                        info = None
                else:
                    self._tymiss[bid] = 1
        if info and info.get("tracks"):
            if book.get("bookTitle"):
                info["title"] = book["bookTitle"]
                info["cover"] = book.get("bookImage") or info.get("cover")
                info["desc"] = book.get("bookDesc") or info.get("desc")
                info["teller"] = book.get("bookAnchor") or info.get("teller")
                info["genre"] = book.get("categoryName") or ""
            info["mode"] = "ty"
            return info
        if book.get("bookTitle"):
            try:
                chapters = self._book_chapters(bid)
                if chapters:
                    return {
                        "mode": "native", "bid": bid, "title": book["bookTitle"],
                        "cover": book.get("bookImage") or "", "desc": book.get("bookDesc") or "",
                        "teller": book.get("bookAnchor") or "", "genre": book.get("categoryName") or "",
                        "count": len(chapters), "chapters": chapters
                    }
            except Exception:
                pass
        if info and int(info.get("count") or 0) > 0:
            info["mode"] = "synth"
            return info
        if info:
            info["mode"] = "ty"
            info["tracks"] = info.get("tracks") or []
            return info
        raise ValueError("book unavailable")

    def _native_src(self, bid, cid):
        key = bid + "|" + cid
        cached = self._src_cache.get(key)
        if cached and time.time() - cached[1] < 300:
            return cached[0]
        paths = ["AppGetChapterUrl", "AppGetChapterUrl2023"]
        for round_no in range(2):
            for path in paths:
                try:
                    ts = str(int(time.time() * 1000))
                    sign = self._md5(self._md5(ts + self.SIGN_KEY) + self.SIGN_KEY)
                    url = (self.siteUrl + "/" + path + "?timeStamp=" + ts + "&uid=&chapterId=" +
                           self._enc(cid) + "&addItParapet=" + sign + "&bookId=" + self._enc(bid))
                    data = self._http_json("GET", url, self.APP_UA, tries=1)
                    if data and data.get("src"):
                        self._src_cache[key] = (data["src"], time.time())
                        return data["src"]
                except Exception:
                    pass
            if round_no < 1:
                self._sleep(0.8)
        return ""

    def _clean_name(self, text):
        return re.sub(r"[#$]", " ", str(text or "")).strip()

    def _page_num(self, pg):
        try:
            page = int(pg)
        except Exception:
            page = 1
        if page < 1:
            page = 1
        return page

    def _empty(self, page):
        return {"list": [], "page": page, "pagecount": 1, "limit": self.pageSize, "total": 0}

    def homeContent(self, filter):
        classes = [{"type_id": pair[0], "type_name": pair[1]} for pair in self.CLASSES]
        return {"class": classes}

    def homeVideoContent(self):
        try:
            cards, raw = self._list_by_cat("6", 1, 12)
            return {"list": cards}
        except Exception:
            return {"list": []}

    def categoryContent(self, tid, pg, filter, extend):
        page = self._page_num(pg)
        try:
            cards, raw = self._list_by_cat(str(tid or "6"), page, self.PAGE_SIZE)
        except Exception:
            return self._empty(page)
        if not cards:
            return self._empty(page)
        pagecount = page + 1 if raw >= self.PAGE_SIZE else page
        return {"list": cards, "page": page, "pagecount": pagecount, "limit": self.PAGE_SIZE, "total": 0}

    def searchContent(self, key, quick, pg="1"):
        page = self._page_num(pg)
        keyword = str(key or "").strip()
        if not keyword:
            return self._empty(page)
        if page > 1:
            return self._empty(page)
        items = []
        seen = {}
        ty_ok = False
        native_ok = False
        try:
            ty_items = self._ty_search(keyword)
            ty_ok = True
            for it in ty_items:
                if not it or not it.get("id"):
                    continue
                norm = self._norm_title(it.get("title"))
                if norm:
                    seen[norm] = True
                ref = {
                    "kind": "ty", "tyId": str(it["id"]), "title": it.get("title") or "",
                    "teller": it.get("teller") or "", "pic": it.get("cover_url") or "",
                    "count": it.get("count") or 0
                }
                parts = []
                if it.get("teller") or it.get("author"):
                    parts.append(str(it.get("teller") or it.get("author")))
                if it.get("count"):
                    parts.append("%s集" % it["count"])
                items.append({
                    "vod_id": json.dumps(ref, ensure_ascii=False, separators=(",", ":")),
                    "vod_name": it.get("title") or "",
                    "vod_pic": it.get("cover_url") or "",
                    "vod_remarks": format_remarks(self.brandName, " · ".join(parts)),
                    "style": {"type": "rect", "ratio": 1.0}
                })
        except Exception:
            pass
        try:
            data = self._api275("appSearch?client=babala-android&search=" + self._enc(keyword) + "&app_token=" + self.SEARCH_TOKEN)
            native_ok = True
            for x in (data.get("data") or {}).get("bookData") or []:
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                if not x or not x.get("id"):
                    continue
                norm = self._norm_title(x.get("bookTitle"))
                if not norm or norm in seen:
                    continue
                seen[norm] = True
                if self._is_paid_book(x):
                    continue
                items.append(self._book_card(x))
        except Exception:
            pass
        if not items and not ty_ok and not native_ok:
            return self._empty(page)
        return {"list": items, "page": 1, "pagecount": 1, "limit": self.pageSize, "total": 0}

    def _banned(self, text):
        if "导演" in text:
            return True
        if "已为您解析汇聚" in text:
            return True
        if re.search(r"共\s*\d+\s*(集|首|部|个片段)", text):
            return True
        return False

    def _clean_text(self, value):
        text = str(value if value is not None else "")
        text = re.sub(r"<[^>]+>", "", text)
        text = text.replace("&nbsp;", " ").replace("&amp;", "&").replace("&quot;", '"')
        return re.sub(r"\s+", " ", text).strip()

    def _clean_desc(self, value):
        raw = str(value if value is not None else "")
        kept = []
        for line in re.split(r"[\r\n]+", raw):
            text = self._clean_text(line)
            if text and not self._banned(text):
                kept.append(text)
        text = re.sub(r"\s+", " ", " ".join(kept)).strip()
        if self._banned(text):
            return ""
        return text

    def _summary_field(self, value):
        text = self._clean_text(value)
        text = text.replace("导演", "导·演")
        return re.sub(r"\s+", " ", text).strip()

    def _structured_body(self, parts):
        clean_parts = []
        for part in parts:
            text = self._summary_field(part)
            if text:
                clean_parts.append(text)
        while clean_parts:
            body = " · ".join(clean_parts)
            if not self._banned(body):
                return body
            clean_parts = clean_parts[:-1]
        return ""

    def _brand_block(self):
        rule = ""
        for _ in range(28):
            rule += "━"
        return [
            "🦋 蝴蝶影视交流群: @tvshare23",
            "当前主站: %s" % self.siteUrl,
            rule
        ]

    def _detail_vod(self, ref_id, info, source_name, genre, book_no):
        eps = []
        if info["mode"] == "native":
            for i, ch in enumerate(info["chapters"]):
                name = self._clean_name(ch["title"]) or ("第%s集" % (i + 1))
                if ch["price"] > 0:
                    name += "（付费）"
                ref = {
                    "src": "275",
                    "bid": info["bid"],
                    "cid": ch["cid"],
                    "paid": 1 if ch["price"] > 0 else 0
                }
                value = json.dumps(ref, ensure_ascii=False, separators=(",", ":"))
                eps.append("%s$%s" % (name, value))
        elif info["mode"] == "synth":
            count = int(info.get("count") or 0)
            for s in range(1, count + 1):
                value = json.dumps({"src": "ty", "tyId": info["tyId"], "idx": s}, ensure_ascii=False, separators=(",", ":"))
                eps.append("%s$%s" % ("第%s集" % s, value))
        else:
            for track in info.get("tracks") or []:
                name = self._clean_name(track["title"]) or ("第%s集" % track["no"])
                value = json.dumps({"src": "ty", "tyId": info["tyId"], "idx": track["no"]}, ensure_ascii=False, separators=(",", ":"))
                eps.append("%s$%s" % (name, value))
        desc = self._clean_desc(info.get("desc") or "")
        content_lines = self._brand_block()
        if desc:
            content_lines.append(desc)
        else:
            parts = ["标题：%s" % (info.get("title") or "")]
            parts.append("分类：%s" % (genre or "听书"))
            parts.append("片源：%s" % source_name)
            parts.append("编号：%s" % book_no)
            if info.get("teller"):
                parts.append("演播：%s" % info["teller"])
            body = self._structured_body(parts)
            if body:
                content_lines.append(body)
        cover = info.get("cover") or ""
        vod = {
            "vod_id": ref_id,
            "vod_name": info.get("title") or "",
            "vod_pic": cover,
            "vod_bg": cover,
            "vod_background": cover,
            "vod_banner": cover,
            "vod_actor": info.get("teller") or self.brandActor,
            "vod_director": self.brandDirector,
            "vod_remarks": format_remarks(self.brandName, "%s集" % len(eps)),
            "vod_content": "\n".join(content_lines),
            "vod_play_from": source_name,
            "vod_play_url": "#".join(eps),
            "type_name": genre or "听书"
        }
        vod["vod_tag"] = vod["type_name"]
        return vod

    def _detail(self, video_id):
        text = str(video_id or "").strip()
        ref = {}
        if text.startswith("{"):
            try:
                parsed = json.loads(text)
                if isinstance(parsed, dict):
                    ref = parsed
            except Exception:
                ref = {}
        if ref.get("kind") == "ty":
            info = self._ensure_album(str(ref.get("tyId")))
            info["mode"] = "ty"
            if ref.get("title") and not info.get("title"):
                info["title"] = ref["title"]
            if ref.get("pic") and not info.get("cover"):
                info["cover"] = ref["pic"]
            if ref.get("teller") and not info.get("teller"):
                info["teller"] = ref["teller"]
            if not info.get("tracks"):
                raise ValueError("该书暂无可播放章节")
            vod = self._detail_vod(text, info, "拾音盘", "", str(ref.get("tyId")))
            return {"list": [vod]}
        bid = str(ref.get("bid") or "")
        if not bid:
            if text.startswith("b") and text[1:].isdigit():
                bid = text[1:]
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            elif text.isdigit():
                bid = text
        if not bid:
            raise ValueError("empty book id")
        info = self._book_info(bid)
        if info["mode"] == "native":
            source_name = "275听书"
        else:
            source_name = "拾音盘"
        if info["mode"] == "native" or info["mode"] == "synth" or info.get("tracks"):
            vod = self._detail_vod(text, info, source_name, info.get("genre") or "", bid)
            return {"list": [vod]}
        raise ValueError("该书暂无可播放章节")

    def detailContent(self, ids):
        if not ids:
            return {"list": []}
        try:
            responses = [self._detail(video_id) for video_id in ids]
        except Exception as e:
            return {"list": [], "msg": str(e)}
        merged = []
        for response in responses:
            merged.extend(response.get("list", []))
        result = dict(responses[0])
        result["list"] = merged
        return result

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        text = str(id or "").strip()
        ref = {}
        if text.startswith("{"):
            try:
                parsed = json.loads(text)
                if isinstance(parsed, dict):
                    ref = parsed
            except Exception:
                ref = {}
        if ref.get("src") == "ty":
            if not ref.get("tyId") or not ref.get("idx"):
                return {"parse": 0, "url": ""}
            url = self.API + "/tingyou/stream?album=" + self._enc(ref["tyId"]) + "&idx=" + self._enc(ref["idx"])
            return {"parse": 0, "url": url, "header": {"User-Agent": self.BROWSER_UA}}
        if ref.get("src") == "275":
            src = self._native_src(str(ref.get("bid") or ""), str(ref.get("cid") or ""))
            if not src:
                return {"parse": 0, "url": ""}
            return {"parse": 0, "url": src, "header": {"User-Agent": self.APP_UA}}
        return {"parse": 0, "url": ""}

    def action(self, action):
        return {"msg": "ok"}

    def liveContent(self, url=""):
        return ""

    def proxy(self, params):
        return [404, "text/plain; charset=utf-8", "Proxy not configured"]

# --- System Signature ---
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
