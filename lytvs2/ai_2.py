# 找剧AI FongMi 爬虫 v1.0.0（Pax，2026-12-08）
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍

import gzip
import hashlib
import hmac
import json
import re
import time
import urllib.parse
import uuid
import zlib

try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        pass


def format_remarks(brand="蝴蝶影视", meta=""):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    if clean_meta:
        return "%s | %s" % (brand, clean_meta)
    return brand


def _img_mime(raw):
    if raw.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if raw.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if raw.startswith(b"GIF87a") or raw.startswith(b"GIF89a"):
        return "image/gif"
    if len(raw) >= 12 and raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
        return "image/webp"
    return ""


SITE_HOST = "https://zhaoju1.com"
SIGN_KEY = "8f18c8e472a9fefbab7108f5c447f69b48a4b5d34f662ed83163167fc10fb3b8"
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
PAGE_SIZE = 20
TIMEOUT_MS = 8000
RECT = 0.75
BRAND_ACTOR = "🦋 TG群: @tvshare23"
BRAND_DIRECTOR = "🦋 蝴蝶影视"
SOURCE_NAME = "官方线路"
PLAY_FROM = "蝴蝶专线"

KIND_LABELS = {
    "movie": "电影",
    "series": "电视剧",
    "anime": "动漫",
    "variety": "综艺",
    "short_drama": "短剧",
}

KINDS = [
    "series",
    "movie",
    "anime",
    "variety",
    "short_drama",
]

CATEGORIES = [
    {"type_id": "recommend", "type_name": "AI找剧"},
    {"type_id": "updates", "type_name": "最近更新"},
    {"type_id": "series", "type_name": "电视剧"},
    {"type_id": "movie", "type_name": "电影"},
    {"type_id": "anime", "type_name": "动漫"},
    {"type_id": "variety", "type_name": "综艺"},
    {"type_id": "short_drama", "type_name": "短剧"},
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
]

AREA_OPTS = [
    "大陆",
    "香港",
    "台湾",
    "日本",
    "韩国",
    "欧美",
    "英国",
    "泰国",
    "其它",
]

LANG_OPTS = [
    "国语",
    "粤语",
    "英语",
    "韩语",
    "日语",
    "西班牙语",
    "法语",
    "德语",
    "意大利语",
    "泰国语",
    "其它",
]

YEAR_OPTS = [
    "今年",
    "去年",
    "更早",
    "90年代",
    "80年代",
    "1980年以前",
]

GENRE_MOVIE = [
    "喜剧", "爱情", "动作", "犯罪", "科幻", "奇幻",
    "冒险", "灾难", "恐怖", "惊悚", "剧情", "战争",
    "歌舞", "经典", "悬疑", "动画", "同性", "网络电影",
]

GENRE_SERIES = [
    "偶像", "爱情", "言情", "古装", "历史", "玄幻",
    "谍战", "历险", "都市", "科幻", "军旅", "喜剧",
    "武侠", "江湖", "罪案", "青春", "家庭", "战争",
    "悬疑", "穿越", "宫廷", "神话", "商战", "警匪",
    "动作", "惊悚", "剧情", "同性", "奇幻",
]

GENRE_ANIME = [
    "热血", "格斗", "机战", "少女", "竞技", "科幻",
    "魔幻", "爆笑", "推理", "冒险", "恋爱", "校园",
    "治愈", "泡面", "穿越", "灵异", "耽美", "剧场版",
    "其它",
]

GENRE_VARIETY = [
    "真人秀", "选秀", "网综", "脱口秀", "搞笑", "竞技",
    "情感", "访谈", "演唱会", "晚会", "其它",
]

GENRE_SHORT = [
    "真人剧", "comic", "偶像", "爱情", "言情", "古装",
    "历史", "玄幻", "谍战", "都市", "历险", "科幻",
    "军旅", "喜剧", "武侠", "江湖", "罪案", "青春",
    "家庭", "战争", "悬疑", "穿越", "宫廷", "神话",
    "商战", "警匪", "动作", "惊悚", "剧情",
]

AREA_MAP = {
    "大陆": "中国大陆",
    "香港": "中国香港",
    "台湾": "中国台湾",
}


def _filter_options(keys, all_label, label_map=None):
    opts = [{"n": all_label, "v": ""}]
    for key in keys:
        label = key
        if label_map and key in label_map:
            label = label_map[key]
        opts.append({"n": label, "v": key})
    return opts


def _filter_rows(genre_keys, genre_label_map=None):
    rows = []
    rows.append({
        "key": "genre",
        "name": "分类",
        "init": "",
        "value": _filter_options(genre_keys, "全部分类", genre_label_map),
    })
    rows.append({
        "key": "area",
        "name": "地区",
        "init": "",
        "value": _filter_options(AREA_OPTS, "全部地区"),
    })
    rows.append({
        "key": "language",
        "name": "语言",
        "init": "",
        "value": _filter_options(LANG_OPTS, "全部语言"),
    })
    rows.append({
        "key": "year",
        "name": "年份",
        "init": "",
        "value": _filter_options(YEAR_OPTS, "全部年份"),
    })
    rows.append({
        "key": "sort",
        "name": "排序",
        "init": "heat_desc",
        "value": [
            {"n": "最热", "v": "heat_desc"},
            {"n": "最新", "v": "updated_desc"},
        ],
    })
    return rows


FILTERS = {
    "movie": _filter_rows(GENRE_MOVIE),
    "series": _filter_rows(GENRE_SERIES),
    "anime": _filter_rows(GENRE_ANIME),
    "variety": _filter_rows(GENRE_VARIETY),
    "short_drama": _filter_rows(GENRE_SHORT, {"comic": "漫剧"}),
}


class Spider(BaseSpider):
    def __init__(self):
        super(Spider, self).__init__()
        self.siteUrl = SITE_HOST
        self._ua = USER_AGENT
        self.options = {}

    def init(self, extend=""):
        host = ""
        if isinstance(extend, dict):
            host = str(extend.get("host") or "").strip()
        elif extend:
            try:
                parsed = json.loads(extend)
                if isinstance(parsed, dict):
                    host = str(parsed.get("host") or "").strip()
            except Exception:
                host = ""
            if not host and isinstance(extend, str):
                text = extend.strip()
                if text.startswith("http"):
                    host = text
        if host and host.startswith("http"):
            self.siteUrl = host.rstrip("/")
        return None

    def isVideoFormat(self, url):
        if not url:
            return False
        low = url.lower()
        return any(k in low for k in (".m3u8", ".mp4", ".flv", ".mkv", ".avi", ".ts", ".mpd"))

    def manualVideoCheck(self):
        return False

    def _sign_headers(self, method, path_query):
        ts = str(int(time.time() * 1000))
        nonce = uuid.uuid4().hex
        msg = method + "\n" + path_query + "\n" + ts + "\n" + nonce
        sig = hmac.new(
            SIGN_KEY.encode("utf-8"),
            msg.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        return {
            "x-ai-movie-timestamp": ts,
            "x-ai-movie-nonce": nonce,
            "x-ai-movie-signature": sig,
        }
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍

    def _signed(self, method, path_query, body=None, cookie=""):
        url = self.siteUrl + path_query
        last_err = ""
        for attempt in range(2):
            headers = self._sign_headers(method, path_query)
            headers["Accept"] = "application/json"
            headers["User-Agent"] = self._ua
            if cookie:
                headers["Cookie"] = cookie
            options = {
                "method": method,
                "headers": headers,
                "timeout": TIMEOUT_MS,
                "buffer": 3,
            }
            if body is not None:
                options["postType"] = "json"
                options["data"] = body
                headers["Content-Type"] = "application/json"
            try:
                resp = self.net.req(url, options)
            except Exception as e:
                last_err = str(e)
                if attempt == 0:
                    continue
                raise RuntimeError(last_err)
            if resp.get("error"):
                last_err = str(resp.get("error"))
                if attempt == 0:
                    continue
                raise RuntimeError(last_err)
            code = resp.get("code", 0)
            if code in (451, 403, 429) and attempt == 0:
                continue
            content = resp.get("content", b"")
            if isinstance(content, str):
                raw = content.encode("utf-8")
            else:
                raw = bytes(content)
            headers_out = resp.get("headers") or {}
            enc = ""
            if isinstance(headers_out, dict):
                enc = headers_out.get("Content-Encoding", "") or ""
                if isinstance(enc, list):
                    enc = enc[0] if enc else ""
            if raw.startswith(b"\x1f\x8b") or enc == "gzip":
                try:
                    raw = gzip.decompress(raw)
                except Exception:
                    pass
            elif enc == "deflate":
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
                text = raw.decode("utf-8", "replace")
            resp["content"] = text
            return resp
        raise RuntimeError(last_err or "请求失败")

    def _parse_json(self, resp):
        content = resp.get("content", "")
        if isinstance(content, bytes):
            content = content.decode("utf-8", "replace")
        if not isinstance(content, str):
            raise RuntimeError("接口返回格式无效")
        text = content.strip()
        if not text:
            raise RuntimeError("接口返回为空")
        try:
            return json.loads(text)
        except Exception:
            raise RuntimeError("接口返回不是有效 JSON")

    def _err_text(self, resp):
        try:
            d = self._parse_json(resp)
        except Exception:
            return ""
        if isinstance(d, dict):
            if d.get("message"):
                return str(d.get("message"))
            err = d.get("error")
            if isinstance(err, dict) and err.get("message"):
                return str(err.get("message"))
            if isinstance(err, str):
                return err
        return ""

    def _signed_json(self, method, path_query, body=None, cookie=""):
        resp = self._signed(method, path_query, body=body, cookie=cookie)
        code = resp.get("code", 0)
        if not 200 <= code < 300:
            msg = self._err_text(resp)
            if msg:
                raise RuntimeError(msg)
            raise RuntimeError("HTTP %s" % code)
        return self._parse_json(resp)

    def _extract_session(self, headers):
        raw = None
        if isinstance(headers, dict):
            raw = headers.get("Set-Cookie")
            if raw is None:
                raw = headers.get("set-cookie")
        if isinstance(raw, list):
            text = "; ".join(raw)
        elif raw:
            text = str(raw)
        else:
            text = ""
        m = re.search(r"ai_movie_session=[^;]+", text)
        if m:
            return m.group(0)
        return ""

    def _local_get(self, key, default=""):
        try:
            value = self.local.get(key, default)
        except Exception:
            return default
        if value is None:
            return default
        return value

    def _local_set(self, key, value):
        try:
            self.local.set(key, value)
        except Exception:
            pass

    def _local_delete(self, key):
        try:
            self.local.delete(key)
        except Exception:
            pass

    def _ensure_session(self):
        cookie = self._local_get("zhaoju_session", "")
        if cookie:
            return cookie
        anon_id = self._local_get("zhaoju_anon_id", "")
        if not anon_id:
            anon_id = "web_" + str(uuid.uuid4())
            self._local_set("zhaoju_anon_id", anon_id)
        resp = self._signed("POST", "/v1/users/anonymous", body={"anonymous_id": anon_id})
        code = resp.get("code", 0)
        if code not in (200, 201):
            raise RuntimeError(self._err_text(resp) or ("创建匿名会话失败 HTTP %s" % code))
        cookie = self._extract_session(resp.get("headers") or {})
        if cookie:
            self._local_set("zhaoju_session", cookie)
            return cookie
        return ""

    def _clear_session(self):
        self._local_delete("zhaoju_session")

    def _encode_query(self, q):
        parts = []
        for key in q:
            parts.append(
                urllib.parse.quote(str(key), safe="")
                + "="
                + urllib.parse.quote(str(q[key]), safe="")
            )
        return "&".join(parts)

    def _path_segment(self, value):
        return urllib.parse.quote(str(value or ""), safe="-_")

    def _apply_year(self, q, year_key):
        now_year = time.localtime().tm_year
        if year_key == "今年":
            q["year"] = str(now_year)
        elif year_key == "去年":
            q["year"] = str(now_year - 1)
        elif year_key == "更早":
            q["year_lte"] = str(now_year - 2)
        elif year_key == "90年代":
            q["year_gte"] = "1990"
            q["year_lte"] = "1999"
        elif year_key == "80年代":
            q["year_gte"] = "1980"
            q["year_lte"] = "1989"
        elif year_key == "1980年以前":
            q["year_lte"] = "1979"

    def _catalog_query(self, kind, filters, page):
        q = {}
        if kind:
            q["kind"] = kind
        q["sort"] = "heat_desc"
        q["page"] = str(page)
        q["limit"] = str(PAGE_SIZE)
        filters = filters or {}
        sort = str(filters.get("sort") or "")
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        if sort:
            q["sort"] = sort
        if kind:
            genre = str(filters.get("genre") or "")
            area = str(filters.get("area") or "")
            language = str(filters.get("language") or "")
            year = str(filters.get("year") or "")
            if genre:
                if kind == "short_drama" and genre == "真人剧":
                    q["exclude_genres"] = "AI漫剧"
                elif kind == "short_drama" and genre == "comic":
                    q["genre"] = "AI漫剧"
                else:
                    q["genre"] = genre
            if area:
                q["area"] = AREA_MAP.get(area, area)
            if language:
                q["language"] = language
            if year:
                self._apply_year(q, year)
        return "/v1/browse/catalog?" + self._encode_query(q)

    def _catalog(self, kind, filters, page):
        path_query = self._catalog_query(kind, filters, page)
        d = self._signed_json("GET", path_query)
        cards = d.get("cards") or []
        items = []
        for card in cards:
            item = self._card(card)
            if item:
                items.append(item)
        items = self._dedupe(items)
        pagination = d.get("pagination") or {}
        total = pagination.get("total")
        if not isinstance(total, int) or isinstance(total, bool):
            total = None
        return items, total

    def _pic(self, url):
        if not url or not str(url).startswith("http"):
            return ""
        return self.proxyUrl({"type": "img", "url": str(url)})

    def _card(self, card):
        if not card or not card.get("id") or not card.get("title"):
            return None
        meta = str(card.get("remarks") or "")
        if not meta and card.get("year") is not None:
            meta = str(card.get("year"))
        return {
            "vod_id": str(card["id"]),
            "vod_name": str(card["title"]),
            "vod_pic": self._pic(card.get("poster_url") or ""),
            "vod_remarks": format_remarks("蝴蝶影视", meta),
            "style": {"type": "rect", "ratio": RECT},
        }

    def _dedupe(self, items):
        out = []
        seen = {}
        for item in items:
            if not item:
                continue
            vid = item.get("vod_id") or ""
            if not vid or vid in seen:
                continue
            seen[vid] = 1
            out.append(item)
        return out

    def _home_feed(self):
        d = self._signed_json("GET", "/v1/feed/home?scope=public&mode=preview&sections=3&cards=10")
        items = []
        for section in (d.get("sections") or []):
            for card in (section.get("cards") or []):
                item = self._card(card)
                if item:
                    items.append(item)
        return self._dedupe(items)

    def _page_result(self, items, page, total):
        if isinstance(total, int) and not isinstance(total, bool) and total > 0:
            pagecount = (total + PAGE_SIZE - 1) // PAGE_SIZE
            if pagecount < 1:
                pagecount = 1
            return {
                "list": items,
                "page": page,
                "pagecount": pagecount,
                "limit": PAGE_SIZE,
                "total": total,
            }
        if not items:
            return {
                "list": [],
                "page": page,
                "pagecount": 1,
                "limit": PAGE_SIZE,
                "total": 0,
            }
        if len(items) >= PAGE_SIZE:
            pagecount = page + 1
        else:
            pagecount = page
        return {
            "list": items,
            "page": page,
            "pagecount": pagecount,
            "limit": PAGE_SIZE,
            "total": len(items),
        }

    def _clean_text(self, text):
        if not text:
            return ""
        clean = str(text)
        clean = re.sub(r"<!--[\s\S]*?-->", " ", clean)
        clean = re.sub(r"<[^>]+>", " ", clean)
        clean = clean.replace("&amp;", "&")
        clean = clean.replace("&lt;", "<")
        clean = clean.replace("&gt;", ">")
        clean = clean.replace("&quot;", '"')
        clean = clean.replace("&#39;", "'")
        clean = clean.replace("&nbsp;", " ")
        clean = re.sub(r"[\r\n\t\s]+", " ", clean).strip()
        return clean

    def _synopsis(self, description, title, type_name, vid):
        lines = []
        lines.append("🦋 蝴蝶影视交流群: @tvshare23")
        lines.append("当前主站: " + self.siteUrl)
        lines.append("━" * 28)
        body = self._clean_text(description or "")
        if not body or "导演" in body or "導演" in body:
            parts = []
            if title and "导演" not in title and "導演" not in title:
                parts.append("标题：" + title)
            if type_name:
                parts.append("分类：" + type_name)
            parts.append("片源：" + SOURCE_NAME)
            parts.append("编号：" + vid)
            body = "\n".join(parts)
        lines.append(body)
        return "\n".join(lines)

    def _fetch_bytes(self, url):
        last_err = ""
        for attempt in range(2):
            headers = {
                "User-Agent": self._ua,
                "Referer": self.siteUrl + "/",
                "Accept": "image/avif,image/webp,image/apng,image/*,*/*;q=0.8",
                "Connection": "keep-alive",
            }
            try:
                resp = self.net.req(url, {
                    "headers": headers,
                    "timeout": TIMEOUT_MS,
                    "buffer": 3,
                })
            except Exception as e:
                last_err = str(e)
                if attempt == 0:
                    continue
                raise RuntimeError(last_err)
            if resp.get("error"):
                last_err = str(resp.get("error"))
                if attempt == 0:
                    continue
                raise RuntimeError(last_err)
            code = resp.get("code", 0)
            if not 200 <= code < 300:
                if code in (451, 403, 429) and attempt == 0:
                    continue
                raise RuntimeError("HTTP %s" % code)
            raw = resp.get("content", b"")
            if isinstance(raw, str):
                raw = raw.encode("utf-8")
            raw = bytes(raw)
            if raw.startswith(b"\x1f\x8b"):
                try:
                    raw = gzip.decompress(raw)
                except Exception:
                    pass
            return raw
        raise RuntimeError(last_err or "请求失败")

    def homeContent(self, filter):
        result = {
            "class": CATEGORIES,
        }
        if filter:
            result["filters"] = FILTERS
        return result

    def homeVideoContent(self):
        try:
            items = self._home_feed()
        except Exception:
            return {"list": []}
        return {"list": items}

    def categoryContent(self, tid, pg, filter, extend):
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        try:
            page = int(pg)
        except Exception:
            page = 1
        if page < 1:
            page = 1
        tid = str(tid or "")
        filters = extend if isinstance(extend, dict) else {}
        if tid == "recommend":
            if page == 1:
                items = self._home_feed()
                return {
                    "list": items,
                    "page": page,
                    "pagecount": 1,
                    "limit": PAGE_SIZE,
                    "total": len(items),
                }
            items, total = self._catalog("", filters, page)
            return self._page_result(items, page, total)
        if tid == "updates":
            items, total = self._catalog("", {"sort": "updated_desc"}, page)
            return self._page_result(items, page, total)
        if tid in KINDS:
            items, total = self._catalog(tid, filters, page)
            return self._page_result(items, page, total)
        return {
            "list": [],
            "page": page,
            "pagecount": 1,
            "limit": PAGE_SIZE,
            "total": 0,
        }

    def searchContent(self, key, quick, pg="1"):
        try:
            page = int(pg)
        except Exception:
            page = 1
        if page < 1:
            page = 1
        key = str(key or "").strip()
        if not key:
            return {
                "list": [],
                "page": page,
                "pagecount": 1,
                "limit": PAGE_SIZE,
                "total": 0,
            }
        q = {
            "q": key,
            "page": str(page),
            "limit": str(PAGE_SIZE),
        }
        path_query = "/v1/browse/catalog?" + self._encode_query(q)
        d = self._signed_json("GET", path_query)
        cards = d.get("cards") or []
        items = []
        for card in cards:
            item = self._card(card)
            if item:
                items.append(item)
        items = self._dedupe(items)
        pagination = d.get("pagination") or {}
        total = pagination.get("total")
        if not isinstance(total, int) or isinstance(total, bool):
            total = None
        return self._page_result(items, page, total)

    def _detail(self, video_id):
        vid = str(video_id or "").strip()
        if not vid:
            raise RuntimeError("影片条目无效")
        d = self._signed_json("GET", "/v1/catalog/" + self._path_segment(vid))
        if not isinstance(d, dict) or not d.get("title"):
            raise RuntimeError("影片不存在或暂不可用")
        title = str(d.get("title") or "")
        kind = str(d.get("content_kind") or "")
        type_name = KIND_LABELS.get(kind, "")
        episodes = []
        for ep in (d.get("episodes") or []):
            token = ep.get("token") or ""
            if not token:
                continue
            name = str(ep.get("title") or "")
            if not name and ep.get("number") is not None:
                name = "第" + str(ep["number"]) + "集"
            if not name:
                name = "第" + str(len(episodes) + 1) + "集"
            name = name.replace("$", "").replace("#", "")
            episodes.append(name + "$" + str(token))
        if not episodes:
            raise RuntimeError("该影片暂无可播放分集")
        pic = self._pic(d.get("poster_url") or "")
        actors = []
        for actor in (d.get("actors") or []):
            if actor:
                actors.append(str(actor))
        actors.append(BRAND_ACTOR)
        vod_actor = "，".join(actors)
        remarks = str(d.get("remarks") or "")
        if not remarks and d.get("year") is not None:
            remarks = str(d.get("year"))
        vod = {
            "vod_id": vid,
            "vod_name": title,
            "vod_pic": pic,
            "vod_bg": pic,
            "vod_background": pic,
            "vod_banner": pic,
            "vod_actor": vod_actor,
            "vod_director": BRAND_DIRECTOR,
            "vod_remarks": format_remarks("蝴蝶影视", remarks),
            "vod_content": self._synopsis(d.get("description") or "", title, type_name, vid),
            "vod_play_from": PLAY_FROM,
            "vod_play_url": "#".join(episodes),
        }
        if d.get("year") is not None and str(d.get("year")):
            vod["vod_year"] = str(d.get("year"))
        if type_name:
            vod["type_name"] = type_name
        if d.get("area"):
            vod["vod_area"] = str(d.get("area"))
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
            merged.extend(response.get("list") or [])
        return {"list": merged}

    def _resolve_line(self, ticket):
        last_err = ""
        for attempt in range(2):
            cookie = self._ensure_session()
            resp = self._signed(
                "POST",
                "/v1/playback/resolve-line?view=compact",
                body={"ticket": ticket},
                cookie=cookie,
            )
            code = resp.get("code", 0)
            if code == 401:
                self._clear_session()
                last_err = "该内容需要登录后播放（匿名会话已刷新，请重试）"
                continue
            if code not in (200, 201):
                raise RuntimeError(self._err_text(resp) or ("HTTP %s" % code))
            d = self._parse_json(resp)
            line = d.get("line") or {}
            media_url = str(line.get("url") or "")
            if not media_url:
                raise RuntimeError("未取得播放地址")
            kind = str(line.get("url_kind") or "")
            result = {
                "parse": 0,
                "url": media_url,
                "header": {
                    "User-Agent": self._ua,
                    "Referer": self.siteUrl + "/",
                },
            }
            if kind == "hls" and ".m3u8" not in media_url.lower():
                result["format"] = "hls"
            return result
        raise RuntimeError(last_err or "解析失败")

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        token = str(id or "").strip()
        if not token:
            return {
                "parse": 0,
                "url": "",
                "msg": "缺少播放单元",
            }
        try:
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            d = self._signed_json(
                "GET",
                "/v1/playback/resolve/" + self._path_segment(token) + "?view=compact",
            )
        except Exception as e:
            return {
                "parse": 0,
                "url": "",
                "msg": str(e),
            }
        lines = d.get("line_options") or []
        if not lines:
            return {
                "parse": 0,
                "url": "",
                "msg": "暂无可播放线路",
            }
        ordered = sorted(
            lines,
            key=lambda ln: (
                1 if (ln or {}).get("selected") else 0,
                (ln or {}).get("preference_weight") or 0,
            ),
            reverse=True,
        )
        last_err = ""
        tried = 0
        for ln in ordered:
            if tried >= 3:
                break
            url = str((ln or {}).get("url") or "")
            if not url.startswith("resolve://"):
                continue
            ticket = url[len("resolve://"):]
            if not ticket:
                continue
            tried += 1
            try:
                return self._resolve_line(ticket)
            except Exception as e:
                last_err = str(e)
        return {
            "parse": 0,
            "url": "",
            "msg": last_err or "解析失败",
        }

    def liveContent(self, url=""):
        return ""

    def action(self, action):
        return {"msg": "ok"}

    def proxy(self, params):
        if not isinstance(params, dict):
            return [404, "text/plain", b""]
        url = str(params.get("url") or "")
        if not url.startswith("http"):
            return [404, "text/plain", b""]
        try:
            raw = self._fetch_bytes(url)
        except Exception:
            return [404, "text/plain", b""]
        if len(raw) > 20971520:
            return [413, "text/plain", b""]
        mime = _img_mime(raw[:16])
        if not mime:
            return [404, "text/plain", b""]
        return [200, mime, raw]

    def destroy(self):
        self.options = {}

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
