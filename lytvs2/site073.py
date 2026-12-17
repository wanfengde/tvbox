# 酷狗音乐 FongMi 爬虫 v1.1.0（Rocky，2026-12-02）
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
import re
import json
import gzip
import zlib
import base64
import urllib.parse
from urllib.parse import quote, urlsplit

from base.spider import Spider as BaseSpider

TIMEOUT_MS = 8000
PAGE_SIZE = 30


def format_remarks(brand="蝴蝶影视", meta=""):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    if clean_meta:
        return "%s | %s" % (brand, clean_meta)
    return brand


class Spider(BaseSpider):
    RANKS = [
        ["8888", "TOP500"],
        ["31308", "内地榜"],
        ["6666", "飙升榜"],
        ["74534", "新歌榜"],
        ["85897", "国潮音乐榜"],
        ["100530", "视频号热歌榜"],
        ["51341", "民谣榜"],
        ["59900", "纯音乐榜"],
        ["33160", "电音榜"],
        ["82831", "网络热歌榜"],
        ["52144", "短视频热歌榜"],
        ["59896", "摇滚榜"],
        ["24971", "DJ热歌榜"],
        ["80025", "国乐榜"],
        ["85432", "百万收藏榜"],
        ["52767", "短视频收藏人气榜"],
        ["84235", "名品堂"],
        ["33165", "粤语金曲榜"],
        ["31310", "欧美榜"],
        ["51340", "伤感榜"],
        ["31311", "韩国榜"],
        ["31312", "日本榜"],
        ["31313", "香港地区榜"],
        ["42807", "JOOX香港热歌榜"],
        ["49225", "80后热歌榜"],
        ["54848", "台湾地区榜"],
        ["59895", "R&B榜"],
        ["44412", "说唱先锋榜"],
        ["49223", "90后热歌榜"],
        ["42808", "KKBOX风云榜"],
        ["49224", "00后热歌榜"],
        ["33162", "ACG新歌榜"],
        ["35811", "会员热歌榜"],
        ["33166", "欧美金曲榜"],
        ["33163", "影视金曲榜"],
        ["59897", "爵士榜"],
        ["59898", "乡村音乐榜"],
        ["65234", "儿歌榜"],
        ["60170", "闽南语榜"],
        ["46910", "综艺新歌榜"],
        ["30972", "酷狗音乐人原创榜"],
        ["37361", "酷狗识曲榜"],
        ["59899", "古典榜"],
        ["4681", "美国BillBoard榜"],
        ["108332", "粤剧榜"],
        ["25028", "Beatport电子舞曲榜"],
        ["108333", "京剧榜"],
        ["4680", "英国单曲榜"],
        ["108335", "南音榜"],
        ["38623", "韩国Melon音乐榜"],
        ["4673", "日本公信榜"],
        ["46868", "日本SS榜"],
        ["36107", "小语种热歌榜"],
        ["60171", "越南语榜"],
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        ["60172", "泰语榜"]
    ]
    RANK_BASE = [
        ["8888", "TOP500"],
        ["6666", "飙升榜"],
        ["74534", "新歌榜"],
        ["31308", "内地榜"],
        ["31310", "欧美榜"],
        ["31311", "韩国榜"],
        ["31312", "日本榜"],
        ["33165", "粤语金曲榜"],
        ["51341", "民谣榜"],
        ["24971", "DJ热歌榜"]
    ]
    ACATS = [
        {"type_id": "ac-1-1", "type_name": "华语男", "type": 1, "sex": 1},
        {"type_id": "ac-1-2", "type_name": "华语女", "type": 1, "sex": 2},
        {"type_id": "ac-1-3", "type_name": "华语组合", "type": 1, "sex": 3},
        {"type_id": "ac-2-1", "type_name": "欧美男", "type": 2, "sex": 1},
        {"type_id": "ac-2-2", "type_name": "欧美女", "type": 2, "sex": 2},
        {"type_id": "ac-2-3", "type_name": "欧美组合", "type": 2, "sex": 3},
        {"type_id": "ac-3-1", "type_name": "日韩男", "type": 3, "sex": 1},
        {"type_id": "ac-3-2", "type_name": "日韩女", "type": 3, "sex": 2},
        {"type_id": "ac-3-3", "type_name": "日韩组合", "type": 3, "sex": 3},
        {"type_id": "ac-5-1", "type_name": "日本男", "type": 5, "sex": 1},
        {"type_id": "ac-5-2", "type_name": "日本女", "type": 5, "sex": 2},
        {"type_id": "ac-5-3", "type_name": "日本组合", "type": 5, "sex": 3},
        {"type_id": "ac-4-0", "type_name": "其他歌手", "type": 4, "sex": 0}
    ]
    CDN_HOSTS = ["mobilecdnbj.kugou.com", "mobilecdn.kugou.com"]
    SINGER_PAGE_SIZE = 100
    QUEUE_MAX = 300

    def __init__(self):
        super(Spider, self).__init__()
        self.siteName = "酷狗音乐"
        self.siteUrl = "https://www.kugou.com"
        self.brandName = "蝴蝶影视"
        self.brandDirector = "🦋 蝴蝶影视"
        self.songLine = "标准"
        self.singerLine = "热门歌曲"
        self.kgUa = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
        self.kgMUa = "Mozilla/5.0 (Linux; Android 10; SM-G975F) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36"
        self.options = {}
        self._rank_cache = {}
        self._search_cache = {}
        self._singer_cache = {}
        self._singer_stats = {}
        self._ref_cache = {}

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

    def _qs(self, obj):
        parts = []
        for key in obj:
            value = obj[key]
            if value is None:
                continue
            parts.append(quote(str(key), safe="") + "=" + quote(str(value), safe=""))
        return "&".join(parts)

    def _fetch_json(self, url, ua, referer=None):
        headers = {"User-Agent": ua, "Accept-Encoding": "gzip, deflate", "Connection": "keep-alive"}
        if referer:
            headers["Referer"] = referer
        try:
            resp = self.net.req(url, {"headers": headers, "timeout": TIMEOUT_MS, "buffer": 3})
        except Exception:
            return None
        if resp.get("error"):
            return None
        if not 200 <= resp.get("code", 0) < 300:
            return None
        raw = resp.get("content") or b""
        if isinstance(raw, str):
            raw = raw.encode("utf-8", "ignore")
        if not raw:
            return None
        resp_headers = resp.get("headers") or {}
        enc = ""
        if isinstance(resp_headers, dict):
            enc = resp_headers.get("Content-Encoding") or resp_headers.get("content-encoding") or ""
        try:
            if raw.startswith(b"\x1f\x8b") or enc == "gzip":
                raw = gzip.decompress(raw)
            elif enc == "deflate":
                try:
                    raw = zlib.decompress(raw)
                except Exception:
                    raw = zlib.decompress(raw, -zlib.MAX_WBITS)
        except Exception:
            return None
        try:
            return json.loads(raw.decode("utf-8"))
        except Exception:
            try:
                return json.loads(raw.decode("utf-8", errors="ignore"))
            except Exception:
                return None

    def _cdn_json(self, path):
        for host in self.CDN_HOSTS:
            data = self._fetch_json("http://" + host + path, self.kgMUa, "http://m.kugou.com/")
            if isinstance(data, dict) and data.get("errcode", 0) == 0:
                return data
        return None

    def _strip_tags(self, value):
        return re.sub(r"<[^>]*>", "", str(value if value is not None else "")).strip()

    def _cover(self, url, size=400):
        text = str(url or "")
        if not text:
            return ""
        return text.replace("{size}", str(size))

    def _join_artists(self, names):
        out = []
        for name in names or []:
            cleaned = self._strip_tags(name)
            if cleaned:
                out.append(cleaned)
        return "、".join(out)

    def _tier_cdn(self, s):
        if s.get("hash_super"):
            return "母带"
        if s.get("hash_high"):
            return "Hi-Res"
        if s.get("sqhash"):
            return "无损"
        if s.get("320hash"):
            return "320k"
        return "128k"

    def _tier_search(self, s):
        if s.get("SuperFileHash"):
            return "母带"
        if s.get("ResFileHash"):
            return "Hi-Res"
        if s.get("SQFileHash"):
            return "无损"
        if s.get("HQFileHash"):
            return "320k"
        return "128k"

    def _mk_ref(self, base, ctx=None):
        ref = {
            "hash": base.get("hash") or "",
            "name": base.get("name") or "",
            "artist": base.get("artist") or "",
            "album": base.get("album") or "",
            "albumId": str(base.get("albumId")) if base.get("albumId") is not None else "",
            "pic": base.get("pic") or "",
            "duration": int(base.get("duration") or 0),
            "fee": 1 if base.get("fee") else 0,
            "q": base.get("q") or ""
        }
        if ctx:
            if ctx.get("src"):
                ref["src"] = ctx["src"]
            if ctx.get("srcId") is not None:
                ref["srcId"] = str(ctx["srcId"])
            if ctx.get("kw"):
                ref["kw"] = ctx["kw"]
            if ctx.get("page"):
                ref["page"] = ctx["page"]
            if isinstance(ctx.get("idx"), int):
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                ref["idx"] = ctx["idx"]
        return ref

    def _ref_id(self, ref):
        return json.dumps(ref, ensure_ascii=False, separators=(",", ":"))

    def _song_card(self, ref, genre_name=""):
        card = {
            "vod_id": self._ref_id(ref),
            "vod_name": ref.get("name") or "",
            "vod_pic": ref.get("pic") or "",
            "vod_remarks": format_remarks(self.brandName, ref.get("q") or ""),
            "style": {"type": "rect", "ratio": 1.0}
        }
        return card

    def _cdn_song_ref(self, s, ctx):
        artists = []
        for author in s.get("authors") or []:
            artists.append(author.get("author_name") or "")
        trans = s.get("trans_param") or {}
        pic = self._cover(s.get("album_sizable_cover") or trans.get("union_cover") or "", 400)
        name = s.get("songname") or ""
        if not name:
            filename = self._strip_tags(s.get("filename") or "")
            name = " - ".join(filename.split(" - ")[1:])
        try:
            privilege = int(s.get("privilege") or 0)
        except Exception:
            privilege = 0
        return self._mk_ref({
            "hash": s.get("hash") or "",
            "name": name,
            "artist": self._join_artists(artists),
            "album": s.get("album_name") or "",
            "albumId": s.get("album_id"),
            "pic": pic,
            "duration": s.get("duration"),
            "fee": 1 if privilege >= 10 else 0,
            "q": self._tier_cdn(s)
        }, ctx)

    def _search_song_ref(self, s, ctx):
        singers = []
        for singer in s.get("Singers") or []:
            singers.append(singer.get("name") or "")
        artist = self._join_artists(singers) or self._strip_tags(s.get("SingerName") or "")
        trans = s.get("trans_param") or {}
        pic = self._cover(trans.get("union_cover") or "", 400)
        try:
            privilege = int(s.get("Privilege") or 0)
        except Exception:
            privilege = 0
        return self._mk_ref({
            "hash": s.get("FileHash") or "",
            "name": self._strip_tags(s.get("SongName") or s.get("OriSongName") or ""),
            "artist": artist,
            "album": s.get("AlbumName") or "",
            "albumId": s.get("AlbumID"),
            "pic": pic,
            "duration": s.get("Duration"),
            "fee": 1 if privilege > 0 else 0,
            "q": self._tier_search(s)
        }, ctx)

    def _rank_name(self, rankid):
        for pair in self.RANKS:
            if str(pair[0]) == str(rankid):
                return pair[1]
        for pair in self.RANK_BASE:
            if str(pair[0]) == str(rankid):
                return pair[1]
        return "榜单"

    def _rank_page(self, rankid, page):
        key = "%s:%s" % (rankid, page)
        if key in self._rank_cache:
            return self._rank_cache[key]
        data = self._cdn_json("/api/v3/rank/song?" + self._qs({
            "rankid": rankid, "page": page, "pagesize": PAGE_SIZE, "plat": 0, "version": 9108
        }))
        rows = []
        total = 0
        if isinstance(data, dict):
            body = data.get("data") or {}
            rows = body.get("info") or []
            try:
                total = int(body.get("total") or 0)
            except Exception:
                total = 0
        genre = self._rank_name(rankid)
        refs = []
        for row in rows:
            if not row.get("hash"):
                continue
            ref = self._cdn_song_ref(row, {"src": "rank", "srcId": rankid, "page": page, "idx": len(refs)})
            if ref["fee"]:
                continue
            refs.append(ref)
        result = (refs, len(rows), total, genre)
        self._rank_cache[key] = result
        return result

    def _search_page(self, keyword, page):
        key = "%s:%s" % (keyword, page)
        if key in self._search_cache:
            return self._search_cache[key]
        data = self._fetch_json("http://songsearch.kugou.com/song_search_v2?" + self._qs({
            "keyword": keyword, "page": page, "pagesize": PAGE_SIZE, "userid": -1, "clientver": "",
            "platform": "WebFilter", "tag": "em", "filter": 2, "iscorrection": 1, "privilege_filter": 0
        }), self.kgUa)
        rows = []
        total = 0
        if isinstance(data, dict):
            body = data.get("data") or {}
            rows = body.get("lists") or []
            try:
                total = int(body.get("total") or 0)
            except Exception:
                total = 0
        refs = []
        for row in rows:
            if not row.get("FileHash"):
                continue
            ref = self._search_song_ref(row, {"src": "search", "kw": keyword, "page": page, "idx": len(refs)})
            if ref["fee"]:
                continue
            refs.append(ref)
        result = (refs, len(rows), total)
        self._search_cache[key] = result
        return result

    def _singer_songs(self, sid):
        sid = str(sid)
        if sid in self._singer_cache:
            return self._singer_cache[sid]

        def path(p):
            return "/api/v3/singer/song?" + self._qs({
                "singerid": sid, "page": p, "pagesize": self.SINGER_PAGE_SIZE, "plat": 0, "version": 9108
            })

        first = self._cdn_json(path(1))
        state = "ok"
        total = 0
        rows = []
        if first is None:
            state = "fail"
        elif str(first.get("status")) == "0" or "data" not in first:
            state = "notfound"
        else:
            body = first.get("data") or {}
            try:
                total = int(body.get("total") or 0)
            except Exception:
                total = 0
            rows = list(body.get("info") or [])
        pages = 1
        if rows:
            pages = min(3, -(-min(total or len(rows), self.QUEUE_MAX) // self.SINGER_PAGE_SIZE))
        for p in range(2, pages + 1):
            data = self._cdn_json(path(p))
            if isinstance(data, dict):
                rows.extend((data.get("data") or {}).get("info") or [])
        rows = rows[:self.QUEUE_MAX]
        derived_name = ""
        for row in rows:
            filename = self._strip_tags(row.get("filename") or "")
            if " - " in filename:
                derived_name = filename.split(" - ")[0].strip()
                if derived_name:
                    break
        refs = []
        for row in rows:
            if not row.get("hash"):
                continue
            ref = self._cdn_song_ref(row, {"src": "artist", "srcId": sid, "idx": len(refs)})
            if ref["fee"]:
                continue
            refs.append(ref)
        self._singer_cache[sid] = refs
        self._singer_stats[sid] = (state, len(rows), total, derived_name)
        return refs

    def _page_num(self, pg):
        try:
            page = int(pg)
        except Exception:
            page = 1
        if page < 1:
            page = 1
        return page

    def _empty(self, page):
        return {"list": [], "page": page, "pagecount": 1, "limit": PAGE_SIZE, "total": 0}

    def _paged(self, cards, page, raw_count, total):
        if not cards:
            return self._empty(page)
        if total > 0:
            pagecount = -(-total // PAGE_SIZE)
            total_out = total
        else:
            pagecount = page + 1 if raw_count >= PAGE_SIZE else page
            total_out = 0
        if pagecount < 1:
            pagecount = 1
        return {"list": cards, "page": page, "pagecount": pagecount, "limit": PAGE_SIZE, "total": total_out}

    def homeContent(self, filter):
        classes = []
        for pair in self.RANKS:
            classes.append({"type_id": "rank-" + str(pair[0]), "type_name": pair[1]})
        for acat in self.ACATS:
            classes.append({"type_id": acat["type_id"], "type_name": acat["type_name"]})
        return {"class": classes}
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍

    def homeVideoContent(self):
        refs, raw, total, genre = self._rank_page("8888", 1)
        return {"list": [self._song_card(ref, genre) for ref in refs]}

    def categoryContent(self, tid, pg, filter, extend):
        tid = str(tid or "")
        page = self._page_num(pg)
        if tid.startswith("rank-"):
            refs, raw, total, genre = self._rank_page(tid[5:], page)
            return self._paged([self._song_card(ref, genre) for ref in refs], page, raw, total)
        for acat in self.ACATS:
            if acat["type_id"] == tid:
                data = self._cdn_json("/api/v3/singer/list?" + self._qs({
                    "plat": 0, "version": 9108, "type": acat["type"], "sextype": acat["sex"],
                    "musician": 0, "page": page, "pagesize": PAGE_SIZE
                }))
                rows = []
                total = 0
                if isinstance(data, dict):
                    body = data.get("data") or {}
                    rows = body.get("info") or []
                    try:
                        total = int(body.get("total") or 0)
                    except Exception:
                        total = 0
                cards = []
                for a in rows:
                    sid = str(a.get("singerid") or "")
                    pic = self._cover(a.get("imgurl") or "", 400)
                    ref = {"aid": sid, "aname": a.get("singername") or "", "apic": pic}
                    try:
                        fans = int(a.get("fanscount") or 0)
                    except Exception:
                        fans = 0
                    fans_text = ""
                    if fans > 0:
                        if fans >= 10000:
                            num = ("%.1f" % (fans / 10000.0)).rstrip("0").rstrip(".")
                            fans_text = num + "万"
                        else:
                            fans_text = str(fans)
                        fans_text += " 粉丝"
                    cards.append({
                        "vod_id": self._ref_id(ref),
                        "vod_name": a.get("singername") or "",
                        "vod_pic": pic,
                        "vod_remarks": format_remarks(self.brandName, fans_text),
                        "style": {"type": "rect", "ratio": 1.0}
                    })
                return self._paged(cards, page, len(rows), total)
        return self._empty(page)

    def searchContent(self, key, quick, pg="1"):
        page = self._page_num(pg)
        keyword = str(key or "").strip()
        if not keyword:
            return self._empty(page)
        refs, raw, total = self._search_page(keyword, page)
        return self._paged([self._song_card(ref) for ref in refs], page, raw, total)

    def _brand_block(self):
        rule = ""
        for _ in range(28):
            rule += "━"
        return [
            "🦋 蝴蝶影视交流群: @tvshare23",
            "当前主站: %s" % self.siteUrl,
            rule
        ]

    def _banned(self, text):
        if "导演" in text:
            return True
        if "解析汇聚" in text:
            return True
        if re.search(r"共\s*\d+\s*(集|首|部|个|条|话|片段)", text):
            return True
        return False

    def _fold(self, value):
        text = re.sub(r"<[^>]*>", "", str(value if value is not None else ""))
        return re.sub(r"\s+", " ", text).strip()

    def _clean_desc(self, value):
        raw = str(value if value is not None else "")
        kept = []
        for line in re.split(r"[\r\n]+", raw):
            text = self._fold(line)
            if text and not self._banned(text):
                kept.append(text)
        text = self._fold(" ".join(kept))
        if self._banned(text):
            return ""
        return text

    def _summary_field(self, value):
        text = self._fold(value)
        text = text.replace("导演", "导·演")
        return self._fold(text)

    def _structured_body(self, parts):
        clean_parts = []
        for part in parts:
            text = self._summary_field(part)
            if text and not self._banned(text):
                clean_parts.append(text)
        while clean_parts:
            body = " · ".join(clean_parts)
            if not self._banned(body):
                return body
            clean_parts = clean_parts[:-1]
        return ""

    def _summary_body(self, desc_raw, parts):
        desc = self._clean_desc(desc_raw)
        if desc:
            return desc
        return self._structured_body(parts)

    def _parse_ref(self, raw):
        text = str(raw or "").strip()
        if text.startswith("{"):
            try:
                parsed = json.loads(text)
                if isinstance(parsed, dict):
                    return parsed
            except Exception:
                pass
        if text.startswith("ar") and text[2:].isdigit():
            return {"aid": text[2:]}
        if text:
            return {"hash": text}
        return {}

    def _queue_for(self, ref):
        try:
            src = ref.get("src")
            if src == "rank" and ref.get("srcId"):
                pg = ref.get("page") or 1
                first, raw, total, genre = self._rank_page(ref["srcId"], pg)
                items = list(first)
                if len(first) >= PAGE_SIZE:
                    try:
                        nxt, nraw, ntotal, ngenre = self._rank_page(ref["srcId"], pg + 1)
                        items.extend(nxt)
                    except Exception:
                        pass
                return items, self._rank_name(ref["srcId"])
            if src == "search" and ref.get("kw"):
                pg = ref.get("page") or 1
                first, raw, total = self._search_page(ref["kw"], pg)
                items = list(first)
                if len(first) >= PAGE_SIZE:
                    try:
                        nxt, nraw, ntotal = self._search_page(ref["kw"], pg + 1)
                        items.extend(nxt)
                    except Exception:
                        pass
                return items, "搜索：" + ref["kw"]
            if src == "artist" and ref.get("srcId"):
                return self._singer_songs(ref["srcId"]), "歌手歌曲"
        except Exception:
            return None
        return None

    def _clean_ep_name(self, name):
        text = str(name or "").replace("$", "").replace("#", "")
        return re.sub(r"\s+", " ", text).strip()

    def _episodes(self, items, with_artist):
        seen = {}
        eps = []
        for i, ref in enumerate(items):
            song_hash = ref.get("hash") or ""
            if not song_hash:
                continue
            eid = song_hash
            if eid in seen:
                eid = "%s-%s" % (song_hash, i)
            seen[eid] = True
            name = ref.get("name") or ""
            artist = ref.get("artist") or ""
            if with_artist and artist:
                name = " - ".join([part for part in [name, artist] if part])
            name = self._clean_ep_name(name)
            if not name:
                name = "第%s首" % (len(eps) + 1)
            eps.append("%s$%s" % (name, eid))
            self._ref_cache[song_hash] = ref
        return eps

    def _play_info(self, song_hash):
        return self._fetch_json(
            "https://m.kugou.com/app/i/getSongInfo.php?cmd=playInfo&hash=" + quote(song_hash, safe=""),
            self.kgMUa, "https://m.kugou.com/")

    def _play_state(self, data):
        if not isinstance(data, dict):
            return "fail"
        url = str(data.get("url") or "")
        if url.startswith("http"):
            return "playable"
        try:
            priv = int(data.get("privilege") or 0)
        except Exception:
            priv = 0
        err_text = str(data.get("error") or "")
        if priv >= 10 or re.search(r"付费|购买|会员", err_text):
            return "paid"
        errcode = str(data.get("errcode") or "")
        if errcode in ("2", "30001") or err_text in ("请求参数无效", "data not found"):
            return "notfound"
        if data.get("songName") or data.get("fileName") or data.get("hash"):
            return "exists"
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        return "unknown"

    def _detail(self, video_id):
        raw_id = str(video_id or "")
        if not raw_id.strip():
            raise ValueError("empty video id")
        ref = self._parse_ref(raw_id)
        if ref.get("aid"):
            aid = str(ref["aid"])
            songs = self._singer_songs(aid)
            state, raw_count, total, derived_name = self._singer_stats.get(aid, ("fail", 0, 0, ""))
            if state == "fail":
                raise RuntimeError("详情请求失败")
            if state == "notfound":
                raise ValueError("未找到该歌手")
            if raw_count == 0:
                raise ValueError("该歌手暂无歌曲")
            if not songs:
                raise ValueError("该歌手暂无可播放歌曲")
            eps = self._episodes(songs, True)
            if not eps:
                raise ValueError("该歌手暂无可播放歌曲")
            aname = ref.get("aname") or derived_name or "歌手"
            apic = ref.get("apic") or ""
            parts = ["标题：%s" % aname]
            parts.append("分类：歌手")
            parts.append("片源：%s" % self.singerLine)
            parts.append("编号：%s" % aid)
            content_lines = self._brand_block()
            body = self._summary_body("", parts)
            if body:
                content_lines.append(body)
            vod = {
                "vod_id": raw_id,
                "vod_name": aname,
                "vod_pic": apic,
                "vod_bg": apic,
                "vod_background": apic,
                "vod_banner": apic,
                "vod_actor": ref.get("aname") or derived_name or "",
                "vod_director": self.brandDirector,
                "vod_remarks": format_remarks(self.brandName, ""),
                "vod_content": "\n".join(content_lines),
                "vod_play_from": self.singerLine,
                "vod_play_url": "#".join(eps),
                "type_name": "歌手"
            }
            return {"list": [vod]}
        song_hash = str(ref.get("hash") or "")
        if not song_hash:
            raise ValueError("未找到该歌曲")
        play_data = self._play_info(song_hash)
        state = self._play_state(play_data)
        if state == "fail":
            raise RuntimeError("详情请求失败")
        if state == "notfound":
            raise ValueError("未找到该歌曲")
        if state == "unknown":
            raise RuntimeError("歌曲信息异常")
        play_data = play_data if isinstance(play_data, dict) else {}
        title = ref.get("name") or self._strip_tags(play_data.get("songName") or "") or ("歌曲 " + song_hash)
        artist = ref.get("artist") or self._strip_tags(play_data.get("singerName") or "")
        album = ref.get("album") or ""
        try:
            dur = int(ref.get("duration") or 0)
        except Exception:
            dur = 0
        if not dur:
            try:
                dur = int(play_data.get("timeLength") or 0)
            except Exception:
                dur = 0
        fee_eff = 1 if ref.get("fee") or state == "paid" else 0
        sliced = None
        queue = self._queue_for(ref)
        if queue and queue[0]:
            items = queue[0]
            pos = -1
            idx = ref.get("idx")
            if isinstance(idx, int) and 0 <= idx < len(items) and str(items[idx].get("hash")) == song_hash:
                pos = idx
            if pos < 0:
                for i, item in enumerate(items):
                    if str(item.get("hash")) == song_hash:
                        pos = i
                        break
            if pos >= 0:
                sliced = items[pos:]
        if sliced is not None:
            ep_items = sliced
        else:
            ep_items = [self._mk_ref({
                "hash": song_hash, "name": title, "artist": artist, "album": album,
                "albumId": ref.get("albumId"), "pic": ref.get("pic") or "",
                "duration": dur, "fee": fee_eff, "q": ref.get("q") or ""
            })]
        queue_form = bool(sliced and len(sliced) >= 2)
        eps = self._episodes(ep_items, queue_form)
        if not eps:
            raise ValueError("该歌曲暂无可播放曲目")
        genre_name = ""
        if ref.get("src") == "rank" and ref.get("srcId"):
            genre_name = self._rank_name(ref["srcId"])
        parts = ["标题：%s" % title]
        if artist:
            parts.append("歌手：%s" % artist)
        if album:
            parts.append("专辑：《%s》" % album)
        parts.append("分类：%s" % (genre_name or "音乐"))
        parts.append("片源：%s" % self.songLine)
        if album:
            parts.append("专辑：%s" % album)
        parts.append("编号：%s" % song_hash)
        if fee_eff:
            parts.append("付费")
        if ref.get("q"):
            parts.append("音质：%s" % ref["q"])
        if dur:
            parts.append("时长：%s:%02d" % (dur // 60, dur % 60))
        if sliced and len(sliced) >= 2:
            rel_names = []
            for item in sliced[1:7]:
                rel_name = self._fold(item.get("name") or "")
                if rel_name:
                    rel_names.append(rel_name)
            if rel_names:
                parts.append("相关推荐：%s" % "、".join(rel_names))
        content_lines = self._brand_block()
        body = self._summary_body("", parts)
        if body:
            content_lines.append(body)
        pic = ref.get("pic") or self._cover(play_data.get("album_img") or play_data.get("imgUrl") or "", 400)
        vod = {
            "vod_id": raw_id,
            "vod_name": title,
            "vod_pic": pic,
            "vod_bg": pic,
            "vod_background": pic,
            "vod_banner": pic,
            "vod_actor": artist,
            "vod_director": self.brandDirector,
            "vod_remarks": format_remarks(self.brandName, ref.get("q") or ""),
            "vod_content": "\n".join(content_lines),
            "vod_play_from": self.songLine,
            "vod_play_url": "#".join(eps),
            "type_name": genre_name or "音乐"
        }
        vod["vod_tag"] = vod["type_name"]
        return {"list": [vod]}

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

    def _lyric_candidates(self, params):
        data = self._fetch_json("http://lyrics.kugou.com/search?" + self._qs(params), self.kgUa)
        if isinstance(data, dict):
            return data.get("candidates") or []
        return []

    def _fetch_lyric(self, song_hash, duration, name, artist):
        cands = None
        try:
            cands = self._lyric_candidates({
                "ver": 1, "man": "yes", "client": "pc", "keyword": "",
                "duration": duration or "", "hash": song_hash
            })
        except Exception:
            cands = None
        if not cands and (name or artist):
            try:
                cands = self._lyric_candidates({
                    "ver": 1, "man": "yes", "client": "pc",
                    "keyword": (artist + " " + name).strip(), "duration": duration or "", "hash": ""
                })
            except Exception:
                cands = None
        if not cands:
            return ""
        best = None
        best_score = -1
        for cand in cands:
            score = 0
            if name and str(cand.get("song") or "") == name:
                score += 4
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            if artist and str(cand.get("singer") or "") == artist:
                score += 4
            if duration > 0 and cand.get("duration"):
                try:
                    diff = abs(round(int(cand["duration"]) / 1000.0) - duration)
                except Exception:
                    diff = 999
                if diff <= 2:
                    score += 4
                elif diff <= 5:
                    score += 2
                elif diff <= 15:
                    score += 1
            if score > best_score:
                best_score = score
                best = cand
        if not best or not best.get("id") or not best.get("accesskey"):
            return ""
        data = self._fetch_json("http://lyrics.kugou.com/download?" + self._qs({
            "ver": 1, "client": "pc", "id": best["id"], "accesskey": best["accesskey"],
            "fmt": "lrc", "charset": "utf8"
        }), self.kgUa)
        content = (data or {}).get("content") if isinstance(data, dict) else None
        if not content:
            return ""
        try:
            text = base64.b64decode(content).decode("utf-8")
        except Exception:
            return ""
        text = text.replace("\r\n", "\n").strip()
        if not re.search(r"\[\d{1,2}:\d{2}", text):
            return ""
        return text

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        song_hash = str(id or "").split("-")[0]
        if not song_hash:
            return {"parse": 0, "url": "", "msg": "播放参数无效"}
        headers = {"User-Agent": self.kgMUa, "Referer": "https://m.kugou.com/"}
        last_state = "fail"
        for attempt in range(2):
            data = self._play_info(song_hash)
            state = self._play_state(data)
            last_state = state
            if state == "playable":
                url = str(data.get("url") or "")
                result = {"parse": 0, "url": url, "header": headers}
                ref = self._ref_cache.get(song_hash) or {}
                try:
                    lyric = self._fetch_lyric(
                        song_hash,
                        int(ref.get("duration") or 0),
                        ref.get("name") or "",
                        ref.get("artist") or "")
                except Exception:
                    lyric = ""
                if lyric:
                    result["lyric"] = lyric
                return result
            if state == "paid":
                return {"parse": 0, "url": "", "msg": "该歌曲需要付费"}
        if last_state == "notfound":
            return {"parse": 0, "url": "", "msg": "未找到该歌曲"}
        if last_state == "exists":
            return {"parse": 0, "url": "", "msg": "暂无可播放地址"}
        return {"parse": 0, "url": "", "msg": "播放地址获取失败"}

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
