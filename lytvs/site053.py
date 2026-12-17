# 喜番短剧 FongMi 爬虫 v1.1.0（Rocky，2026-12-02）
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
import re
import json
import gzip
import zlib
import urllib.parse
from urllib.parse import urlsplit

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
    UA_API = "okhttp/4.12.0"
    UA_PLAY = "Mozilla/5.0 (Linux; Android 14; 23127PN0CC) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Mobile Safari/537.36"
    ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,200}$")
    CATS = [
        [68, "都市", 1],
        [68, "青春", 1],
        [81, "现代言情", 1],
        [81, "豪门", 1],
        [80, "大女主", 1],
        [79, "逆袭", 1],
        [79, "打脸虐渣", 1],
        [81, "穿越", 1],
        [68, "现代", 1],
        [79, "强者回归", 1],
        [79, "亲情", 1],
        [79, "高手下山", 1],
        [79, "破镜重圆", 1],
        [79, "隐藏大佬", 1],
        [79, "虐恋", 1],
        [79, "传承觉醒", 1],
        [79, "豪门恩怨", 1],
        [79, "追妻", 1],
        [79, "反转", 1],
        [79, "复仇", 1],
        [79, "先婚后爱", 1],
        [79, "重生", 1],
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        [79, "家庭伦理", 1],
        [79, "扮猪吃虎", 1],
        [80, "萌宝", 1],
        [80, "神医", 1],
        [80, "战神", 1],
        [80, "小人物", 1],
        [80, "赘婿", 1],
        [80, "龙王", 1],
        [80, "王妃", 1],
        [80, "天才", 1],
        [81, "玄幻", 1],
        [81, "异能", 1],
        [81, "架空", 1],
        [81, "爱情", 1],
        [82, "60集以下", 1],
        [82, "60~100集", 1],
        [82, "100集以上", 1]
    ]

    def __init__(self):
        super(Spider, self).__init__()
        self.siteName = "喜番短剧"
        self.siteUrl = "https://xifan-api-cn.youlishipin.com"
        self.brandName = "蝴蝶影视"
        self.brandActor = "🦋 TG群: @tvshare23"
        self.brandDirector = "🦋 蝴蝶影视"
        self.lineName = "🦋 蝴蝶专线"
        self.posterRatio = 0.56
        self.options = {}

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

    def _api_get(self, path, params):
        all_params = dict(params or {})
        all_params["version"] = 2001001
        all_params["androidVersionCode"] = 28
        url = self.siteUrl + path + "?" + urllib.parse.urlencode(all_params)
        headers = {
            "User-Agent": self.UA_API,
            "X-Requested-With": "XMLHttpRequest",
            "Accept-Encoding": "gzip, deflate"
        }
        options = {
            "headers": headers,
            "timeout": TIMEOUT_MS,
            "buffer": 3
        }
        last = None
        for attempt in range(2):
            try:
                resp = self.net.req(url, options)
            except Exception as e:
                last = e
                continue
            if resp.get("error"):
                last = ValueError(str(resp.get("error")))
                continue
            code = resp.get("code", 0)
            if code < 200 or code >= 300:
                last = ValueError("xifan http %s" % code)
                continue
            raw = resp.get("content") or b""
            if isinstance(raw, str):
                raw = raw.encode("utf-8", "ignore")
            resp_headers = resp.get("headers") or {}
            enc = ""
            if isinstance(resp_headers, dict):
                enc = resp_headers.get("Content-Encoding") or resp_headers.get("content-encoding") or ""
                if isinstance(enc, list):
                    enc = enc[0] if enc else ""
            decode_failed = False
            if raw.startswith(b"\x1f\x8b") or enc == "gzip":
                try:
                    raw = gzip.decompress(raw)
                except Exception:
                    decode_failed = True
            elif enc == "deflate":
                try:
                    raw = zlib.decompress(raw)
                except Exception:
                    try:
                        raw = zlib.decompress(raw, -zlib.MAX_WBITS)
                    except Exception:
                        decode_failed = True
            if decode_failed:
                last = ValueError("xifan decode failed")
                continue
            text = raw.decode("utf-8", errors="ignore")
            if not text.strip():
                last = ValueError("xifan empty response")
                continue
            try:
                v = json.loads(text)
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            except Exception:
                last = ValueError("xifan bad json")
                continue
            if not isinstance(v, dict) or v.get("ret") != 0 or not isinstance(v.get("result"), dict):
                raise ValueError("xifan rejected %s" % (v.get("ret") if isinstance(v, dict) else None))
            return v["result"]
        raise last if last else ValueError("xifan request failed")

    def _contents(self, result):
        out = []
        for e in (result.get("elements") if isinstance(result.get("elements"), list) else []):
            if isinstance(e, dict):
                for c in (e.get("contents") if isinstance(e.get("contents"), list) else []):
                    out.append(c)
        return out

    def _has_more(self, result):
        if isinstance(result, dict) and "hasMore" in result:
            return bool(result.get("hasMore"))
        elements = result.get("elements") if isinstance(result, dict) else None
        if isinstance(elements, list) and elements and isinstance(elements[0], dict):
            if "hasMore" in elements[0]:
                return bool(elements[0].get("hasMore"))
        return True

    def _plain(self, x):
        return re.sub(r"<[^>]*>", "", str(x if x is not None else "")).strip()

    def _vo_item(self, vo):
        if not isinstance(vo, dict):
            return None
        src = str(vo.get("source") or "")
        did = str(vo.get("duanjuId") or "")
        title = self._plain(vo.get("title"))
        if not self.ID_RE.match(src) or not self.ID_RE.match(did) or not title:
            return None
        try:
            total = int(vo.get("total") or 0)
        except Exception:
            total = 0
        return {
            "vod_id": src + ":" + did,
            "vod_name": title,
            "vod_pic": str(vo.get("coverImageUrl") or ""),
            "vod_remarks": format_remarks(self.brandName, "全%s集" % total if total > 0 else ""),
            "style": {"type": "rect", "ratio": self.posterRatio}
        }

    def _vo_items(self, result):
        out = []
        seen = set()
        for c in self._contents(result):
            item = self._vo_item((c or {}).get("duanjuVo") if isinstance(c, dict) else None)
            if item and item["vod_id"] not in seen:
                seen.add(item["vod_id"])
                out.append(item)
        return out

    def _aggregation(self, cat, page):
        r = self._api_get("/xifan/drama/portalPage", {
            "reqType": "aggregationPage",
            "offset": (page - 1) * PAGE_SIZE,
            "categoryId": cat[0],
            "categoryNames": cat[1],
            "categoryVersion": cat[2]
        })
        return self._vo_items(r), self._has_more(r)

    def homeContent(self, filter):
        classes = []
        for cid, name, _v in self.CATS:
            classes.append({"type_id": "%s|%s" % (cid, name), "type_name": name})
        return {"class": classes}

    def homeVideoContent(self):
        try:
            items, _has_more = self._aggregation(self.CATS[0], 1)
            return {"list": items}
        except Exception:
            return {"list": []}

    def _page_num(self, pg):
        try:
            page = int(pg)
        except Exception:
            page = 1
        return page if page >= 1 else 1

    def _empty(self, page):
        return {"list": [], "page": page, "pagecount": 1, "limit": PAGE_SIZE, "total": 0}

    def _list_result(self, items, page, has_more):
        if not items:
            return self._empty(page)
        pagecount = page + 1 if has_more else page
        return {"list": items, "page": page, "pagecount": pagecount, "limit": PAGE_SIZE, "total": 0}

    def categoryContent(self, tid, pg, filter, extend):
        page = self._page_num(pg)
        cid = str(tid or "")
        cat = None
        for c in self.CATS:
            if "%s|%s" % (c[0], c[1]) == cid:
                cat = c
                break
        if cat is None and "|" in cid:
            head, _sep, name = cid.partition("|")
            try:
                idn = int(head)
            except Exception:
                idn = 0
            if idn and name:
                cat = (idn, name, 1)
        if cat is None:
            cat = self.CATS[0]
        try:
            items, has_more = self._aggregation(cat, page)
        except Exception:
            return self._empty(page)
        return self._list_result(items, page, has_more)

    def searchContent(self, key, quick, pg="1"):
        page = self._page_num(pg)
        keyword = str(key or "").strip()
        if not keyword:
            return self._empty(page)
        try:
            r = self._api_get("/xifan/search/getSearchList", {"keyword": keyword, "pageIndex": page})
        except Exception:
            return self._empty(page)
        return self._list_result(self._vo_items(r), page, self._has_more(r))

    def _drama_info(self, src, did):
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        r = self._api_get("/xifan/drama/getDuanjuInfo", {"source": src, "duanjuId": did})
        if str(r.get("source") or "") != src or str(r.get("duanjuId") or "") != did or not isinstance(r.get("episodeList"), list):
            raise ValueError("xifan info mismatch")
        return r

    def _playable(self, info):
        eps = list(info.get("episodeList") or [])

        def idx_of(e):
            try:
                return int((e or {}).get("index") or 0)
            except Exception:
                return 0

        eps.sort(key=idx_of)
        out = []
        for e in eps:
            if not isinstance(e, dict):
                continue
            eid = str(e.get("episodeId") or "")
            url = str(e.get("playUrl") or "")
            if not self.ID_RE.match(eid):
                continue
            if e.get("unlock") is not True:
                continue
            if not url.startswith("https://"):
                continue
            out.append((e, eid, url))
        return out

    def _related(self, info, src, did):
        out = []
        seen = set()
        rec = info.get("recommendDuanjuInfo")
        if isinstance(rec, list):
            rows = rec
        elif isinstance(rec, dict):
            rows = [rec]
        else:
            rows = []
        for row in rows:
            if not isinstance(row, dict):
                continue
            rsrc = str(row.get("source") or "")
            rdid = str(row.get("duanjuId") or "")
            rtitle = self._plain(row.get("title"))
            if not self.ID_RE.match(rsrc) or not self.ID_RE.match(rdid) or not rtitle:
                continue
            if rsrc == src and rdid == did:
                continue
            key = rsrc + ":" + rdid
            if key in seen:
                continue
            seen.add(key)
            out.append((rsrc, rdid, rtitle))
            if len(out) >= 6:
                break
        return out

    def _brand_block(self):
        rule = ""
        for _ in range(28):
            rule += "━"
        return [
            "🦋 蝴蝶影视交流群: @tvshare23",
            "当前主站: %s" % self.siteUrl,
            rule
        ]

    def _is_count_copy(self, text):
        if "已为您解析汇聚" in text or "解析汇聚" in text:
            return True
        if re.search(r"共\s*\d+\s*[集首部]", text):
            return True
        return False

    def _clean_intro(self, value):
        kept = []
        for line in str(value or "").splitlines():
            text = re.sub(r"\s+", " ", self._plain(line)).strip()
            if not text:
                continue
            if "导演" in text:
                continue
            if self._is_count_copy(text):
                continue
            kept.append(text)
        body = " ".join(kept).strip()
        if self._is_count_copy(body):
            return ""
        return body

    def _safe_field(self, value):
        text = re.sub(r"\s+", " ", self._plain(value)).strip()
        return text.replace("导演", "导·演")

    def _structured_body(self, title, did, related):
        parts = []
        parts.append("标题：%s" % self._safe_field(title))
        parts.append("分类：短剧")
        parts.append("片源：%s" % self._safe_field(self.lineName))
        parts.append("编号：%s" % self._safe_field(did))
        if related:
            names = [self._safe_field(rtitle) for _rsrc, _rdid, rtitle in related[:6]]
            names = [name for name in names if name]
            if names:
                parts.append("相关推荐：%s" % "、".join(names))
        while parts:
            line = " · ".join(parts)
            if not self._is_count_copy(line):
                break
            parts = parts[:-1]
        else:
            return ""
        return line

    def _detail(self, video_id):
        raw = str(video_id or "")
        src, _sep, did = raw.partition(":")
        if not self.ID_RE.match(src or "") or not self.ID_RE.match(did or ""):
            raise ValueError("视频编号无效")
        info = self._drama_info(src, did)
        playable = self._playable(info)
        if not playable:
            raise ValueError("该视频暂无可播放集数")
        parts = []
        for i, (e, eid, _url) in enumerate(playable):
            try:
                idx = int(e.get("index") or 0)
            except Exception:
                idx = 0
            if not idx:
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                idx = i + 1
            name = self._plain(e.get("title")) or ("第%s集" % idx)
            name = name.replace("$", "").replace("#", "").strip()
            if not name:
                name = "第%s集" % idx
            value = json.dumps({"src": src, "did": did, "eid": eid}, separators=(",", ":"))
            parts.append("%s$%s" % (name, value))
        related = self._related(info, src, did)
        play_from = [self.lineName]
        play_url = ["#".join(parts)]
        if related:
            rel_parts = []
            for rsrc, rdid, rtitle in related:
                rel_name = rtitle.replace("$", "").replace("#", "").strip()
                if not rel_name:
                    rel_name = rdid
                rel_parts.append("%s$rel:%s:%s" % (rel_name, rsrc, rdid))
            play_from.append("相关推荐")
            play_url.append("#".join(rel_parts))
        state = "已完结" if info.get("updateStatus") == "over" else "连载中"
        meta = "%s · 全%s集" % (state, len(parts))
        title = self._plain(info.get("title")) or did
        poster = str(info.get("coverImageUrl") or "")
        actors = []
        actor_rows = info.get("actorList") if isinstance(info.get("actorList"), list) else []
        for row in actor_rows:
            if isinstance(row, dict):
                actor_name = self._plain(row.get("name"))
                if actor_name and actor_name not in actors:
                    actors.append(actor_name)
        actors.append(self.brandActor)
        lines = self._brand_block()
        intro = self._clean_intro(info.get("desc"))
        if intro:
            lines.append(intro)
        else:
            body = self._structured_body(title, did, related)
            if body:
                lines.append(body)
        vod = {
            "vod_id": raw,
            "vod_name": title,
            "vod_pic": poster,
            "vod_bg": poster,
            "vod_background": poster,
            "vod_banner": poster,
            "vod_actor": "、".join(actors),
            "vod_director": self.brandDirector,
            "vod_remarks": format_remarks(self.brandName, meta),
            "vod_content": "\n".join(lines),
            "vod_play_from": "$$$".join(play_from),
            "vod_play_url": "$$$".join(play_url),
            "type_name": "短剧"
        }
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

    def _resolve_redirect(self, url):
        try:
            resp = self.net.req(url, {
                "method": "HEAD",
                "headers": {"User-Agent": self.UA_PLAY},
                "timeout": TIMEOUT_MS,
                "buffer": 3,
                "redirect": 0
            })
        except Exception:
            return ""
        if resp.get("error"):
            return ""
        code = resp.get("code", 0)
        if code < 300 or code >= 400:
            return ""
        headers = resp.get("headers") or {}
        location = ""
        if isinstance(headers, dict):
            for key, value in headers.items():
                if str(key).lower() == "location":
                    if isinstance(value, list):
                        location = str(value[0]) if value else ""
                    else:
                        location = str(value or "")
                    break
        if not location.strip():
            return ""
        return urllib.parse.urljoin(url, location.strip())

    def _play_result(self, url):
        headers = {"User-Agent": self.UA_PLAY}
        path = urlsplit(url).path.lower()
        if path.endswith((".m3u8", ".mp4", ".mpd", ".flv", ".mkv")):
            return {"parse": 0, "url": url, "header": headers}
        final = self._resolve_redirect(url)
        if final:
            final_path = urlsplit(final).path.lower()
            if final_path.endswith((".m3u8", ".mp4", ".mpd", ".flv", ".mkv")):
                return {"parse": 0, "url": final, "header": headers}
            if final.startswith("http"):
                return {"parse": 0, "url": final, "header": headers, "format": "hls"}
        return {"parse": 0, "url": url, "header": headers}

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        text = str(id or "").strip()
        if text.startswith("rel:"):
            rsrc, _sep, rdid = text[4:].partition(":")
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            if not self.ID_RE.match(rsrc or "") or not self.ID_RE.match(rdid or ""):
                return {"parse": 0, "url": "", "msg": "播放参数无效"}
            try:
                rel_info = self._drama_info(rsrc, rdid)
                rel_playable = self._playable(rel_info)
            except Exception:
                return {"parse": 0, "url": "", "msg": "播放信息获取失败"}
            if not rel_playable:
                return {"parse": 0, "url": "", "msg": "推荐剧集暂无可播放集数"}
            return self._play_result(rel_playable[0][2])
        src = ""
        did = ""
        eid = ""
        try:
            parsed = json.loads(text)
            if isinstance(parsed, dict):
                src = str(parsed.get("src") or "")
                did = str(parsed.get("did") or "")
                eid = str(parsed.get("eid") or "")
        except Exception:
            pass
        if not self.ID_RE.match(src or "") or not self.ID_RE.match(did or "") or not self.ID_RE.match(eid or ""):
            return {"parse": 0, "url": "", "msg": "播放参数无效"}
        try:
            info = self._drama_info(src, did)
        except Exception:
            return {"parse": 0, "url": "", "msg": "播放信息获取失败"}
        found = None
        for e in (info.get("episodeList") or []):
            if isinstance(e, dict) and str(e.get("episodeId") or "") == eid:
                found = e
                break
        if found is None or found.get("unlock") is not True:
            return {"parse": 0, "url": "", "msg": "该集暂不可播放"}
        url = str(found.get("playUrl") or "")
        if not url.startswith("https://"):
            return {"parse": 0, "url": "", "msg": "该集暂不可播放"}
        return self._play_result(url)

    def action(self, action):
        return {"msg": "ok"}

    def liveContent(self, url=""):
        return ""

    def proxy(self, params):
        return [404, "text/plain; charset=utf-8", "Proxy not configured"]

# --- System Signature ---
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
