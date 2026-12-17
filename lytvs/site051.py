# 好看短剧 FongMi 爬虫 v1.1.0（Rocky，2026-12-02）
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
import re
import json
import gzip
import zlib
import time
import urllib.parse
from urllib.parse import quote, urlsplit

from base.spider import Spider as BaseSpider

TIMEOUT_MS = 8000
PAGE_SIZE = 20
SEARCH_PAGE_SIZE = 50


def format_remarks(brand="蝴蝶影视", meta=""):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    if clean_meta:
        return "%s | %s" % (brand, clean_meta)
    return brand


class Spider(BaseSpider):
    UA_APP = "Mozilla/5.0 (Linux; Android 11; M2012K10C Build/RP1A.200720.011; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/87.0.4280.141 Mobile Safari/537.36 haokan/7.80.0.18 (Baidu; P1 11)/imoaiX_03_11_C01K2102M/1043677m/5ACDB023CFB9D64743B08E51953F7C76%7CVSAJ32AVA/1/7.80.0.18/780001/1/immersiveMode/modeV4PlusWhite/isFirstInstall/bbqMode/bbqModeV2/blackStyle/isPlaylet Talos/1.8.7"
    BAIDUCUID = "giHCu0azv80G8SfQ0avU8gaaH8jfiv86ju2MugiR2i8-k3a35avAa1_mA"
    STATIC_TAGS = [
        ("1", "热播剧"),
        ("5", "漫剧"),
        ("2", "新剧"),
        ("1001", "战神"),
        ("2001", "神豪"),
        ("1002", "神医"),
        ("1007", "甜宠"),
        ("1003", "赘婿"),
        ("2004", "穿越重生"),
        ("2005", "异能"),
        ("1006", "虐恋"),
        ("2006", "宫斗宅斗"),
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        ("2009", "玄幻"),
        ("1005", "穿越")
    ]
    QUALITY_ORDER = ["4k", "2k", "高清", "蓝光", "超清", "标清"]
    SEARCH_SCAN_PAGES = 3

    def __init__(self):
        super(Spider, self).__init__()
        self.siteName = "好看短剧"
        self.siteUrl = "https://sv.baidu.com"
        self.brandName = "蝴蝶影视"
        self.brandActor = "🦋 TG群: @tvshare23"
        self.brandDirector = "🦋 蝴蝶影视"
        self.lineName = "🦋 蝴蝶专线"
        self.ua = self.UA_APP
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

    def _api_post(self, path, body, with_cookie=False):
        headers = {
            "User-Agent": self.UA_APP,
            "Talos-Module-Name": "shortDrama",
            "Talos-Module-Version": "1.0.71.1",
            "Content-Type": "application/x-www-form-urlencoded; charset=utf-8",
            "X-Requested-With": "XMLHttpRequest",
            "Accept-Encoding": "gzip, deflate"
        }
        if with_cookie:
            headers["Cookie"] = "BAIDUCUID=" + self.BAIDUCUID
        options = {
            "method": "POST",
            "headers": headers,
            "body": body,
            "timeout": TIMEOUT_MS,
            "buffer": 3
        }
        resp = self.net.req(self.siteUrl + path, options)
        if resp.get("error"):
            raise ValueError("haokan net error")
        code = resp.get("code", 0)
        if code < 200 or code >= 300:
            raise ValueError("haokan http %s" % code)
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
        text = raw.decode("utf-8", errors="ignore")
        if not text.strip():
            raise ValueError("haokan empty response")
        try:
            parsed = json.loads(text)
        except Exception:
            raise ValueError("haokan bad json")
        return parsed if isinstance(parsed, dict) else {}

    def _appui(self, key, inner, has_data):
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        body = key + "=" + quote(inner, safe="")
        j = self._api_post("/appui/api?osbranch=a0", body, False)
        data = ((j.get(key) or {}).get("data")) or {}
        if not has_data(data):
            j = self._api_post("/appui/api?osbranch=a0", body, True)
            data = ((j.get(key) or {}).get("data")) or {}
        return data

    def _feed_item(self, b):
        if not isinstance(b, dict):
            return None
        pid = str(b.get("playlet_id") or "")
        if not pid:
            return None
        meta = str(b.get("episodes_num_text") or "").strip()
        return {
            "vod_id": pid,
            "vod_name": str(b.get("playlet_title") or pid),
            "vod_pic": str(b.get("playlet_poster") or ""),
            "vod_remarks": format_remarks(self.brandName, meta),
            "style": {"type": "rect", "ratio": 0.75}
        }

    def _feed_items(self, lst):
        out = []
        for b in (lst if isinstance(lst, list) else []):
            item = self._feed_item(b)
            if item:
                out.append(item)
        return out

    def _tag_feed_page(self, tag_id, page):
        body = "tag_id=" + quote(str(tag_id), safe="") + "&rn=" + str(PAGE_SIZE) + "&pn=" + str(page)
        j = self._api_post("/haokan/ui-feed/playletTagsFeed?osbranch=a0", body, False)
        return j.get("data") or {}

    def _load_tags(self):
        try:
            j = self._api_post("/haokan/ui-feed/playletShelfFeed?osbranch=a0", "", False)
            d = j.get("data") or {}
            tags = []
            for t in (d.get("playlet_tags") if isinstance(d.get("playlet_tags"), list) else []):
                if isinstance(t, dict) and t.get("tag_id") is not None and t.get("name"):
                    tags.append((str(t["tag_id"]), str(t["name"])))
            return (tags if tags else list(self.STATIC_TAGS)), d
        except Exception:
            return list(self.STATIC_TAGS), None

    def homeContent(self, filter):
        classes = []
        for tid, name in self.STATIC_TAGS:
            classes.append({"type_id": tid, "type_name": name})
        return {"class": classes}

    def homeVideoContent(self):
        tags, shelf = self._load_tags()
        items = []
        seen = set()

        def merge(lst):
            for it in self._feed_items(lst):
                if it["vod_id"] not in seen:
                    seen.add(it["vod_id"])
                    items.append(it)

        if shelf:
            merge(shelf.get("playlet_banner"))
            merge((shelf.get("playlet_hot_rank") or {}).get("list"))
            merge((shelf.get("playlet_feed_tags") or {}).get("list"))
        if not items and tags:
            try:
                d = self._tag_feed_page(tags[0][0], 1)
                merge(d.get("list"))
            except Exception:
                pass
        return {"list": items}

    def _page_num(self, pg):
        try:
            page = int(pg)
        except Exception:
            page = 1
        return page if page >= 1 else 1

    def _empty(self, page, page_size=PAGE_SIZE):
        return {"list": [], "page": page, "pagecount": 1, "limit": page_size, "total": 0}

    def categoryContent(self, tid, pg, filter, extend):
        page = self._page_num(pg)
        try:
            d = self._tag_feed_page(str(tid or "1"), page)
        except Exception:
            return self._empty(page)
        items = self._feed_items(d.get("list"))
        if not items:
            return self._empty(page)
        pagecount = page + 1 if d.get("has_more") else page
        return {"list": items, "page": page, "pagecount": pagecount, "limit": PAGE_SIZE, "total": 0}

    def searchContent(self, key, quick, pg="1"):
        page = self._page_num(pg)
        keyword = str(key or "").strip()
        if not keyword or page > 1:
            return self._empty(page, SEARCH_PAGE_SIZE)
        tags, shelf = self._load_tags()
        pool = []
        seen = set()

        def merge(lst):
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            for it in self._feed_items(lst):
                if it["vod_id"] not in seen:
                    seen.add(it["vod_id"])
                    pool.append(it)

        if shelf:
            merge(shelf.get("playlet_banner"))
            merge((shelf.get("playlet_hot_rank") or {}).get("list"))
        for tag_id, _name in tags:
            for p in range(1, self.SEARCH_SCAN_PAGES + 1):
                try:
                    d = self._tag_feed_page(tag_id, p)
                    merge(d.get("list"))
                except Exception:
                    pass
        exact = [it for it in pool if it["vod_name"] == keyword]
        partial = [it for it in pool if it["vod_name"] != keyword and keyword in it["vod_name"]]
        combined = (exact + partial)[:SEARCH_PAGE_SIZE]
        if not combined:
            return self._empty(page, SEARCH_PAGE_SIZE)
        return {"list": combined, "page": page, "pagecount": 1, "limit": SEARCH_PAGE_SIZE, "total": 0}

    def _count_hit(self, text):
        if re.search(r"共\s*\d+\s*(集|首|部|个|条|话|片段)", text):
            return True
        if "解析汇聚" in text:
            return True
        return False

    def _bad_line(self, text):
        if "导演" in text:
            return True
        return self._count_hit(text)

    def _clean_field(self, value):
        text = re.sub(r"<[^>]+>", "", str(value or ""))
        text = text.replace("导演", "导·演")
        text = re.sub(r"\s+", " ", text).strip()
        return text

    def _brand_block(self):
        rule = ""
        for _ in range(28):
            rule += "━"
        return [
            "🦋 蝴蝶影视交流群: @tvshare23",
            "当前主站: %s" % self.siteUrl,
            rule
        ]

    def _summary_body(self, intro, title, pid, related_names):
        kept = []
        for line in str(intro or "").splitlines():
            plain = re.sub(r"<[^>]+>", "", line).strip()
            if not plain:
                continue
            if self._bad_line(plain):
                continue
            kept.append(plain)
        joined = re.sub(r"\s+", " ", " ".join(kept)).strip()
        if joined and not self._bad_line(joined):
            return joined
        segments = []
        clean_title = self._clean_field(title)
        if clean_title:
            segments.append("标题：%s" % clean_title)
        segments.append("分类：短剧")
        segments.append("片源：%s" % self.lineName)
        segments.append("编号：%s" % pid)
        clean_related = []
        for name in related_names:
            cleaned = self._clean_field(name)
            if cleaned:
                clean_related.append(cleaned)
        if clean_related:
            segments.append("相关推荐：%s" % "、".join(clean_related))
        while segments and self._bad_line(" · ".join(segments)):
            segments.pop()
        if not segments:
            return ""
        return " · ".join(segments)

    def _detail(self, video_id):
        pid = str(video_id or "")
        if not pid:
            raise ValueError("empty video id")
        cid = str(int(time.time() * 1000))
        inner = ("enable_enter_playlet=0&seek_time=0&hotspot=0&auto_show_hot_point_panel=0&type=playlet&commonlist_id=" + cid +
                 "&scene=&vid=&enable_atlas=0&mark_pn=&uk=&ctime=0&from=playlet_new&id=" + pid + "&rn=20&pn=1&direction=3")
        cdata = self._appui("video/commonlist", inner, lambda d: isinstance(d.get("results"), list) and len(d.get("results")) > 0)
        results = cdata.get("results") if isinstance(cdata.get("results"), list) else []
        first = results[0] if results and isinstance(results[0], dict) else {}
        first_vid = str(first.get("vid") or ((first.get("content") or {}).get("vid")) or "")
        d = {}
        if first_vid:
            try:
                jd = self._api_post("/haokan/ui-video/playlet/rec/detail?osbranch=a0",
                                    "vid=" + quote(first_vid, safe="") + "&playlet_id=" + quote(pid, safe=""), True)
                d = jd.get("data") or {}
            except Exception:
                d = {}
        vids = []
        if isinstance(d.get("vid_list"), list) and d.get("vid_list"):
            for v in d["vid_list"]:
                if v:
                    vids.append(str(v))
        if not vids and isinstance(d.get("results"), list):
            for x in d["results"]:
                if isinstance(x, dict):
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                    vx = str(x.get("vid") or ((x.get("content") or {}).get("vid")) or "")
                    if vx:
                        vids.append(vx)
        if not vids:
            for rx in results:
                if isinstance(rx, dict):
                    vr = str(rx.get("vid") or ((rx.get("content") or {}).get("vid")) or "")
                    if vr:
                        vids.append(vr)
        if not vids:
            raise ValueError("未找到该短剧或暂无剧集")
        parts = []
        for i, v in enumerate(vids):
            value = json.dumps({"pid": pid, "vid": v}, separators=(",", ":"))
            parts.append("第%s集$%s" % (i + 1, value))
        c0 = first.get("content") or {}
        try:
            total_eps = int(d.get("episodes_num") or 0)
        except Exception:
            total_eps = 0
        if not total_eps:
            total_eps = len(parts)
        meta_parts = []
        if d.get("hot_value"):
            meta_parts.append("%s播放" % d["hot_value"])
        if total_eps > 0:
            meta_parts.append("%s集" % total_eps)
        title = str(d.get("playlet_title") or c0.get("title") or pid)
        poster = str(d.get("playlet_poster") or c0.get("poster") or c0.get("cover_src") or "")
        related_names = []
        seen_related = set()
        for item in (d.get("playlet_list") if isinstance(d.get("playlet_list"), list) else []):
            if not isinstance(item, dict):
                continue
            rid = str(item.get("playlet_id") or "")
            rtitle = str(item.get("playlet_title") or "").strip()
            if not rtitle or rid == pid or rid in seen_related:
                continue
            seen_related.add(rid)
            related_names.append(rtitle)
            if len(related_names) >= 6:
                break
        content_lines = self._brand_block()
        body = self._summary_body(str(d.get("description") or ""), title, pid, related_names)
        if body:
            content_lines.append(body)
        vod = {
            "vod_id": pid,
            "vod_name": title,
            "vod_pic": poster,
            "vod_bg": poster,
            "vod_background": poster,
            "vod_banner": poster,
            "vod_actor": self.brandActor,
            "vod_director": self.brandDirector,
            "vod_remarks": format_remarks(self.brandName, " · ".join(meta_parts)),
            "vod_content": "\n".join(content_lines),
            "vod_play_from": self.lineName,
            "vod_play_url": "#".join(parts),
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

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        text = str(id or "")
        pid = ""
        vid = ""
        try:
            parsed = json.loads(text)
            if isinstance(parsed, dict):
                pid = str(parsed.get("pid") or "")
                vid = str(parsed.get("vid") or "")
        except Exception:
            pass
        if not pid or not vid:
            return {"parse": 0, "url": "", "msg": "播放参数无效"}
        inner = ("method=post&vid=" + vid + "&immersive_mode=v4_5&tplname=feed_small_video&tag=playlet_talos&tab=detail" +
                 "&external_from=&is_dp_video=0&immersive_square_type=3&video_set_id=" + pid +
                 "&play_screen_type=1&play_volume_type=2&play_external_device_type=1")
        try:
            data = self._appui("video/relate", inner, lambda d: bool(d.get("cur_video")))
        except Exception:
            return {"parse": 0, "url": "", "msg": "播放请求失败"}
        cv = data.get("cur_video") or {}
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        cmap = {}
        clarity = cv.get("clarityUrl") if isinstance(cv.get("clarityUrl"), list) else []
        for c in clarity:
            if isinstance(c, dict) and c.get("title") and c.get("url"):
                cmap[str(c["title"])] = str(c["url"])
        vlist = cv.get("video_list")
        if isinstance(vlist, dict):
            for k, v in vlist.items():
                if v and k not in cmap:
                    cmap[k] = str(v)
        url = ""
        for q in self.QUALITY_ORDER:
            if cmap.get(q):
                url = cmap[q]
                break
        if not url:
            for k, v in cmap.items():
                if v:
                    url = v
                    break
        if not url:
            return {"parse": 0, "url": "", "msg": "未找到播放地址"}
        if url.startswith("http://"):
            url = "https://" + url[7:]
        result = {"parse": 0, "url": url, "header": {"User-Agent": self.UA_APP, "Referer": "https://haokan.baidu.com/"}}
        path = urlsplit(url).path.lower()
        if not path.endswith((".m3u8", ".mp4", ".flv", ".ts")):
            result["format"] = "hls"
        return result

    def action(self, action):
        return {"msg": "ok"}

    def liveContent(self, url=""):
        return ""

    def proxy(self, params):
        return [404, "text/plain; charset=utf-8", "Proxy not configured"]

# --- System Signature ---
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
