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
