# 搜剧AI FongMi 爬虫 v1.1.0（Rocky，2026-12-02）
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
import os
import re
import json
import gzip
import zlib
import time
import hmac
import hashlib
import urllib.parse
from urllib.parse import quote, urlsplit

from base.spider import Spider as BaseSpider

TIMEOUT_MS = 8000
PAGE_SIZE = 20
EPISODE_LIMIT = 100
COUNT_RE = re.compile(r"共\s*\d+\s*(集|首|部|个|条|话|片段)|已为您解析汇聚|解析汇聚")
MEDIA_SUFFIXES = (".m3u8", ".mp4", ".flv", ".ts")


def format_remarks(brand="蝴蝶影视", meta=""):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    if clean_meta:
        return "%s | %s" % (brand, clean_meta)
    return brand


class Spider(BaseSpider):
    SECRET = "f39d73aa7a6426203cdee1ef17b31d3b7ea8c23f4c59c62a3a8aa0f39ee5e79d"
    CLASSES = [
        ("latest", "最新上架"),
        ("trending", "大家都在看"),
        ("tv_domestic", "国产新剧"),
        ("tv_korean", "韩剧在追"),
        ("tv_japanese", "日剧上新"),
        ("tv_american", "美剧续看"),
        ("movie_high_score", "高分电影"),
        ("movie_hot", "电影热播"),
        ("movie_nowplaying", "院线热映")
    ]
    SORT_VALUES = ["latest", "trending"]

    def __init__(self):
        super(Spider, self).__init__()
        self.siteName = "搜剧AI"
        self.siteUrl = "https://ai.baipiaozhe.com"
        self.brandName = "蝴蝶影视"
        self.brandActor = "🦋 TG群: @tvshare23"
        self.brandDirector = "🦋 蝴蝶影视"
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        self.lineName = "🦋 蝴蝶专线"
        self.posterRatio = 0.70
        self.ua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        self.options = {}
        self.anonId = ""
        self.authed = False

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

    def _qs_encode(self, v):
        return quote(str(v), safe="").replace("%20", "+")

    def _build_query(self, pairs):
        parts = []
        for k, v in pairs:
            parts.append(self._qs_encode(k) + "=" + self._qs_encode(v))
        return "&".join(parts)

    def _sign_headers(self, method, full_path):
        ts = str(int(time.time() * 1000))
        nonce = os.urandom(16).hex()
        msg = method + "\n" + full_path + "\n" + ts + "\n" + nonce
        sig = hmac.new(self.SECRET.encode("utf-8"), msg.encode("utf-8"), hashlib.sha256).hexdigest()
        return {
            "x-ai-movie-timestamp": ts,
            "x-ai-movie-nonce": nonce,
            "x-ai-movie-signature": sig
        }

    def _headers(self, method, full_path):
        h = {
            "User-Agent": self.ua,
            "Referer": self.siteUrl + "/",
            "Accept": "application/json",
            "x-ai-movie-client-name": "web",
            "x-ai-movie-client-version": "1",
            "x-ai-movie-protocol-version": "1"
        }
        h.update(self._sign_headers(method, full_path))
        return h

    def _decode_body(self, resp):
        raw = resp.get("content") or b""
        if isinstance(raw, str):
            raw = raw.encode("utf-8", "ignore")
        resp_headers = resp.get("headers") or {}
        enc = ""
        if isinstance(resp_headers, dict):
            enc = resp_headers.get("Content-Encoding") or resp_headers.get("content-encoding") or ""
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
        return raw.decode("utf-8", errors="ignore")

    def _request(self, method, full_path, body=None):
        h = self._headers(method, full_path)
        options = {
            "method": method,
            "headers": h,
            "timeout": TIMEOUT_MS,
            "buffer": 3,
            "cookie": True
        }
        if body is not None:
            options["postType"] = "json"
            options["data"] = body
        try:
            resp = self.net.req(self.siteUrl + full_path, options)
        except Exception:
            return 0, ""
        if resp.get("error"):
            return 0, ""
        code = resp.get("code", 0)
        if not 200 <= code < 300:
            return code, ""
        return code, self._decode_body(resp)

    def _ensure_auth(self):
        if self.authed:
            return
        if not self.anonId:
            self.anonId = os.urandom(16).hex()
        code, _ = self._request("POST", "/v1/users/anonymous", {"anonymous_id": self.anonId})
        if code in (200, 201):
            self.authed = True

    def _api_get(self, full_path):
        self._ensure_auth()
        code, text = self._request("GET", full_path)
        if code == 401:
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            self.authed = False
            self._ensure_auth()
            code, text = self._request("GET", full_path)
        if code < 200 or code >= 300 or not text:
            return None
        try:
            data = json.loads(text)
            if isinstance(data, dict):
                return data
        except Exception:
            pass
        return None

    def _clean(self, value):
        if value is None:
            return ""
        text = re.sub(r"<[^>]+>", "", str(value))
        text = text.replace("&nbsp;", " ").replace("&#39;", "'").replace("&amp;", "&")
        text = text.replace("&quot;", '"').replace("&lt;", "<").replace("&gt;", ">")
        text = re.sub(r"\s+", " ", text)
        return text.strip()

    def _card(self, card):
        if not isinstance(card, dict):
            return None
        cid = str(card.get("id") or card.get("export_id") or "")
        title = str(card.get("title") or card.get("normalized_title") or "").strip()
        if not cid or not title:
            return None
        remark = str(card.get("remarks") or "")
        if not remark and card.get("year"):
            remark = str(card.get("year"))
        return {
            "vod_id": cid,
            "vod_name": title,
            "vod_pic": str(card.get("poster_url") or card.get("backdrop_url") or ""),
            "vod_remarks": format_remarks(self.brandName, remark),
            "style": {"type": "rect", "ratio": self.posterRatio}
        }

    def _cards(self, data):
        out = []
        if isinstance(data, dict) and isinstance(data.get("cards"), list):
            for card in data["cards"]:
                item = self._card(card)
                if item:
                    out.append(item)
        return out

    def _page_num(self, pg):
        try:
            page = int(pg)
        except Exception:
            page = 1
        return page if page >= 1 else 1

    def _empty(self, page):
        return {"list": [], "page": page, "pagecount": 1, "limit": PAGE_SIZE, "total": 0}

    def _page_result(self, data, page):
        cards = self._cards(data)
        if not cards:
            return self._empty(page)
        total = 0
        has_more = False
        if isinstance(data, dict) and isinstance(data.get("pagination"), dict):
            pag = data["pagination"]
            try:
                total = int(pag.get("total") or 0)
            except Exception:
                total = 0
            has_more = bool(pag.get("has_more"))
        if total > 0:
            pagecount = (total + PAGE_SIZE - 1) // PAGE_SIZE
            if pagecount < page:
                pagecount = page
        elif has_more:
            pagecount = page + 1
        else:
            pagecount = page
        return {"list": cards, "page": page, "pagecount": pagecount, "limit": PAGE_SIZE, "total": total}

    def _catalog(self, page, extra_pairs):
        pairs = [("page", str(page)), ("limit", str(PAGE_SIZE))]
        pairs.extend(extra_pairs)
        qs = self._build_query(pairs)
        return self._api_get("/v1/browse/catalog?" + qs)

    def homeContent(self, filter):
        classes = []
        for cid, name in self.CLASSES:
            classes.append({"type_id": cid, "type_name": name})
        result = {"class": classes}
        if filter:
            sort_row = {
                "key": "sort",
                "name": "排序",
                "init": "",
                "value": [
                    {"n": "默认", "v": ""},
                    {"n": "最新", "v": "latest"},
                    {"n": "热门", "v": "trending"}
                ]
            }
            filters = {}
            for cid, name in self.CLASSES:
                filters[cid] = [dict(sort_row)]
            result["filters"] = filters
        return result

    def homeVideoContent(self):
        data = self._api_get("/v1/feed/home")
        items = []
        if isinstance(data, dict):
            sections = data.get("sections") or []
            if sections and isinstance(sections[0], dict):
                for card in (sections[0].get("cards") or [])[:20]:
                    item = self._card(card)
                    if item:
                        items.append(item)
        return {"list": items}

    def categoryContent(self, tid, pg, filter, extend):
        page = self._page_num(pg)
        tid = str(tid or "")
        known = False
        for cid, name in self.CLASSES:
            if cid == tid:
                known = True
                break
        if not known:
            return self._empty(page)
        sort = ""
        if isinstance(extend, dict):
            sort = str(extend.get("sort") or "")
        if sort not in self.SORT_VALUES:
            sort = ""
        extra = []
        if sort:
            extra.append(("sort", sort))
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        elif tid == "latest":
            extra.append(("sort", "latest"))
        elif tid == "trending":
            extra.append(("sort", "trending"))
        else:
            extra.append(("hot_list_key", tid))
        data = self._catalog(page, extra)
        return self._page_result(data, page)

    def searchContent(self, key, quick, pg="1"):
        page = self._page_num(pg)
        keyword = str(key or "").strip()
        if not keyword:
            return self._empty(page)
        qs = self._build_query([("q", keyword), ("page", str(page)), ("limit", str(PAGE_SIZE))])
        data = self._api_get("/v1/browse/catalog?" + qs)
        return self._page_result(data, page)

    def _fetch_episodes(self, av_id, first_batch):
        episodes = []
        total = 0
        has_more = False
        if isinstance(first_batch, dict) and isinstance(first_batch.get("episodes"), list):
            episodes = list(first_batch["episodes"])
            pag = first_batch.get("episode_pagination") or {}
            total = pag.get("total_count") or len(episodes)
            has_more = bool(pag.get("has_more"))
        else:
            first = self._api_get("/v1/catalog/" + av_id + "/episodes?offset=0&limit=" + str(EPISODE_LIMIT))
            if not isinstance(first, dict):
                return episodes
            episodes = list(first.get("episodes") or [])
            pag = first.get("episode_pagination") or {}
            total = pag.get("total_count") or len(episodes)
            has_more = bool(pag.get("has_more"))
        offset = len(episodes)
        while has_more and offset < total and offset < 2000:
            page_data = self._api_get("/v1/catalog/" + av_id + "/episodes?offset=" + str(offset) + "&limit=" + str(EPISODE_LIMIT))
            if not isinstance(page_data, dict):
                break
            eps = page_data.get("episodes") or []
            if not eps:
                break
            episodes.extend(eps)
            pag = page_data.get("episode_pagination") or {}
            has_more = bool(pag.get("has_more"))
            total = pag.get("total_count") or total
            offset = len(episodes)
        return episodes

    def _discover_lines(self, token):
        data = self._api_get("/v1/playback/resolve/" + token)
        lines = []
        if isinstance(data, dict):
            for lo in data.get("line_options") or []:
                if not isinstance(lo, dict):
                    continue
                url = str(lo.get("url") or "")
                if lo.get("resolve_mode") == "direct" and lo.get("url_kind") == "m3u8" and url.startswith("http"):
                    lines.append({
                        "providerId": str(lo.get("provider_id") or ""),
                        "name": str(lo.get("provider_name") or lo.get("display_label") or lo.get("label") or "")
                    })
        lines.sort(key=lambda x: x["name"])
        return lines

    def _episode_name(self, ep, index):
        name = ""
        if ep.get("title"):
            name = str(ep["title"])
        elif ep.get("key"):
            name = str(ep["key"])
        elif ep.get("number"):
            name = "第%s集" % ep["number"]
        else:
            name = "第%s集" % (index + 1)
        name = re.sub(r"\s+", " ", name).replace("$", "").replace("#", "").strip()
        if not name:
            name = "第%s集" % (index + 1)
        return name

    def _brand_block(self):
        rule = ""
        for _ in range(28):
            rule += "━"
        return [
            "🦋 蝴蝶影视交流群: @tvshare23",
            "当前主站: %s" % self.siteUrl,
            rule
        ]

    def _is_banned(self, text):
        if "导演" in text:
            return True
        return COUNT_RE.search(text) is not None

    def _clean_intro(self, raw):
        kept = []
        for line in str(raw or "").splitlines():
            text = self._clean(line)
            if not text:
                continue
            if self._is_banned(text):
                continue
            kept.append(text)
        joined = re.sub(r"\s+", " ", " ".join(kept)).strip()
        if not joined:
            return ""
        if self._is_banned(joined):
            return ""
        return joined

    def _structured_body(self, title, cat_name, line_name, av_id):
        fields = [
            ("标题", title),
            ("分类", cat_name),
            ("片源", line_name),
            ("编号", av_id)
        ]
        parts = []
        for label, value in fields:
            clean_value = re.sub(r"\s+", " ", str(value or "")).strip()
            clean_value = clean_value.replace("导演", "导·演")
            if clean_value:
                parts.append("%s：%s" % (label, clean_value))
        body = " · ".join(parts)
        while body and self._is_banned(body):
            parts = parts[:-1]
            body = " · ".join(parts)
        return body

    def _detail(self, video_id):
        av_id = str(video_id or "")
        if not av_id:
            raise ValueError("empty video id")
        data = self._api_get("/v1/catalog/" + av_id)
        title = ""
        summary = ""
        poster = ""
        year = ""
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        cat_name = ""
        remarks = ""
        area = ""
        actors = []
        episodes = []
        if isinstance(data, dict):
            title = str(data.get("title") or "")
            summary = str(data.get("description") or "")
            poster = str(data.get("poster_url") or "")
            year = str(data.get("year") or "")
            remarks = str(data.get("remarks") or data.get("episode_progress_text") or "")
            area = self._clean(data.get("area") or "")
            genres = data.get("genres") or []
            if isinstance(genres, list) and genres:
                cat_name = self._clean(genres[0])
            raw_actors = data.get("actors") or []
            if isinstance(raw_actors, list):
                for actor in raw_actors:
                    clean_actor = self._clean(actor)
                    if clean_actor and clean_actor not in actors:
                        actors.append(clean_actor)
            episodes = self._fetch_episodes(av_id, data)
        else:
            ep_data = self._api_get("/v1/catalog/" + av_id + "/episodes?offset=0&limit=" + str(EPISODE_LIMIT))
            if isinstance(ep_data, dict):
                title = str(ep_data.get("title") or "")
                episodes = self._fetch_episodes(av_id, ep_data)
        if not episodes:
            raise ValueError("未找到该视频或暂无播放线路")
        if not title:
            title = av_id
        lines = []
        first_token = str(episodes[0].get("token") or "")
        if first_token:
            lines = self._discover_lines(first_token)
        if not lines:
            lines = [{"providerId": "", "name": ""}]
        play_from = []
        play_url = []
        for line in lines:
            parts = []
            for ei, ep in enumerate(episodes):
                token = str(ep.get("token") or "")
                if not token:
                    continue
                value = json.dumps({"t": token, "p": line["providerId"]}, separators=(",", ":"))
                parts.append("%s$%s" % (self._episode_name(ep, ei), value))
            if parts:
                provider_name = self._clean(line["name"])
                if provider_name:
                    play_from.append("%s·%s" % (self.lineName, provider_name))
                else:
                    play_from.append(self.lineName)
                play_url.append("#".join(parts))
        if not play_from:
            raise ValueError("未找到该视频或暂无播放线路")
        content_lines = self._brand_block()
        body = self._clean_intro(summary)
        if not body:
            body = self._structured_body(title, cat_name if cat_name else "影视", play_from[0], av_id)
        if body:
            content_lines.append(body)
        actor_parts = [self.brandActor]
        vod = {
            "vod_id": av_id,
            "vod_name": title,
            "vod_pic": poster,
            "vod_bg": poster,
            "vod_background": poster,
            "vod_banner": poster,
            "vod_year": year,
            "vod_actor": "、".join(actor_parts),
            "vod_director": self.brandDirector,
            "vod_remarks": format_remarks(self.brandName, remarks),
            "vod_content": "\n".join(content_lines),
            "vod_play_from": "$$$".join(play_from),
            "vod_play_url": "$$$".join(play_url),
            "type_name": cat_name if cat_name else "影视"
        }
        if area:
            vod["vod_area"] = area
        if cat_name:
            vod["vod_tag"] = cat_name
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

    def _direct_result(self, url, url_kind):
        result = {
            "parse": 0,
            "url": url,
            "header": {"User-Agent": self.ua}
        }
        path = urlsplit(url).path.lower()
        if not path.endswith(MEDIA_SUFFIXES) and url_kind == "m3u8":
            result["format"] = "hls"
        return result

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        token = ""
        provider_id = ""
        text = str(id or "")
        try:
            parsed = json.loads(text)
            if isinstance(parsed, dict):
                token = str(parsed.get("t") or "")
                provider_id = str(parsed.get("p") or "")
        except Exception:
            token = ""
        if not token:
            return {"parse": 0, "url": "", "msg": "播放参数无效"}
        data = self._api_get("/v1/playback/resolve/" + token)
        options = []
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        if isinstance(data, dict):
            options = data.get("line_options") or []
        picked_url = ""
        picked_kind = ""
        if provider_id:
            for lo in options:
                if not isinstance(lo, dict):
                    continue
                url = str(lo.get("url") or "")
                same_provider = str(lo.get("provider_id") or "") == provider_id
                if lo.get("resolve_mode") == "direct" and lo.get("url_kind") == "m3u8" and same_provider and url.startswith("http"):
                    picked_url = url
                    picked_kind = "m3u8"
                    break
        if not picked_url:
            for lo in options:
                if not isinstance(lo, dict):
                    continue
                url = str(lo.get("url") or "")
                if lo.get("resolve_mode") == "direct" and lo.get("url_kind") == "m3u8" and url.startswith("http"):
                    picked_url = url
                    picked_kind = "m3u8"
                    break
        if not picked_url:
            for lo in options:
                if not isinstance(lo, dict):
                    continue
                url = str(lo.get("url") or "")
                if lo.get("resolve_mode") == "direct" and url.startswith("http"):
                    picked_url = url
                    picked_kind = str(lo.get("url_kind") or "")
                    break
        if picked_url:
            return self._direct_result(picked_url, picked_kind)
        return {
            "parse": 1,
            "playUrl": "",
            "url": self.siteUrl + "/player/" + token,
            "header": {"User-Agent": self.ua, "Referer": self.siteUrl + "/"}
        }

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
