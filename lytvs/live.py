# Live直播 FongMi 爬虫 v1.1.0（Kavi，2026-12-03）
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
import json
import re
import urllib.parse

try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        pass

BRAND_NAME = "蝴蝶影视"
BRAND_ACTOR = "🦋 TG群: @tvshare23"
BRAND_DIRECTOR = "🦋 蝴蝶影视"
LINE_NAME = "🦋 蝴蝶专线"

BASE = "https://live.yang-1989.eu.org"
DEFAULT_URL = "https://live.yang-1989.eu.org/Live.m3u"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
PAGE_SIZE = 100
CACHE_TTL_MS = 600000
TIMEOUT_MS = 8000
POSTER_RATIO = 1.0
VIDEO_EXTS = (
    ".m3u8",
    ".mp4",
    ".flv",
    ".ts",
    ".mpd",
)
REDIRECT_CODES = (
    301,
    302,
    303,
    307,
    308,
)
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍


def format_remarks(brand="蝴蝶影视", meta=""):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    if clean_meta:
        return "%s | %s" % (brand, clean_meta)
    return brand


def _header_value(headers, name):
    if not isinstance(headers, dict):
        return ""
    value = headers.get(name, "")
    if not value:
        value = headers.get(name.lower(), "")
    if isinstance(value, list):
        return value[0] if value else ""
    return value or ""


def _parse_m3u(text):
    groups = []
    channels = []
    current = None
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("#EXTINF"):
            meta, _, name = line.partition(",")
            gm = re.search(r'group-title="([^"]*)"', meta)
            lm = re.search(r'tvg-logo="([^"]*)"', meta)
            group = gm.group(1) if gm else "未分组"
            if group not in groups:
                groups.append(group)
            current = {
                "name": name.strip(),
                "group": group,
                "logo": lm.group(1) if lm else "",
                "url": "",
            }
        elif line.startswith("http") and current is not None:
            current["url"] = line
            channels.append(current)
            current = None
    return groups, channels


class Spider(BaseSpider):
    def __init__(self):
        super(Spider, self).__init__()
        self.url = DEFAULT_URL

    def init(self, extend=""):
        options = extend
        if isinstance(extend, str) and extend.strip() and not extend.strip().startswith("http"):
            try:
                options = json.loads(extend)
            except Exception:
                options = extend
        if isinstance(options, dict):
            url = str(options.get("url") or options.get("sub") or "")
            if url.startswith("http"):
                self.url = url
        elif isinstance(options, str) and options.startswith("http"):
            self.url = options.strip()
        return None

    def _fetch_subscription(self, url):
        try:
            resp = self.net.req(
                url,
                {
                    "headers": {
                        "User-Agent": UA,
                    },
                    "timeout": TIMEOUT_MS,
                    "buffer": 3,
                },
            )
        except Exception as e:
            raise RuntimeError(str(e))
        if resp.get("error"):
            raise RuntimeError(str(resp.get("error")))
        if resp.get("code") != 200:
            raise RuntimeError("HTTP %s" % resp.get("code"))
        raw = resp.get("content", b"")
        if isinstance(raw, str):
            text = raw
        else:
            text = bytes(raw).decode("utf-8", "replace")
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        groups, channels = _parse_m3u(text)
        if not channels:
            raise RuntimeError("订阅内容为空")
        fallback_logo = ""
        for ch in channels:
            if ch.get("logo"):
                fallback_logo = ch["logo"]
                break
        group_logos = {}
        for ch in channels:
            if ch.get("logo") and ch["group"] not in group_logos:
                group_logos[ch["group"]] = ch["logo"]
        for ch in channels:
            if not ch.get("logo"):
                ch["logo"] = group_logos.get(ch["group"], fallback_logo)
        return {
            "text": text,
            "groups": groups,
            "channels": channels,
        }

    def _subscription(self, url):
        return self.net.cached(
            "live_sub:" + url,
            {
                "ttl": CACHE_TTL_MS,
                "stale": False,
            },
            lambda: self._fetch_subscription(url),
        )

    def _load(self):
        data = self._subscription(self.url)
        return data["groups"], data["channels"]

    def _card(self, idx, ch):
        return {
            "vod_id": "idx@@%d" % idx,
            "vod_name": ch["name"],
            "vod_pic": ch["logo"],
            "vod_remarks": format_remarks(BRAND_NAME, ch["group"]),
            "style": {
                "type": "rect",
                "ratio": POSTER_RATIO,
            },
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
        try:
            groups, channels = self._load()
            classes = []
            for i, g in enumerate(groups):
                classes.append(
                    {
                        "type_id": "g%d" % i,
                        "type_name": g,
                    }
                )
            return {
                "class": classes,
                "filters": {},
            }
        except Exception:
            return {
                "class": [],
                "filters": {},
            }

    def homeVideoContent(self):
        try:
            groups, channels = self._load()
            cards = []
            for i, ch in enumerate(channels[:36]):
                cards.append(self._card(i, ch))
            return {"list": cards}
        except Exception as err:
            return {
                "list": [],
                "msg": "订阅加载失败：%s" % err,
            }

    def categoryContent(self, tid, pg, filter, extend):
        page = self._page_num(pg)
        try:
            groups, channels = self._load()
        except Exception as err:
            return {
                "list": [],
                "page": page,
                "pagecount": 1,
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                "limit": PAGE_SIZE,
                "total": 0,
                "msg": "订阅加载失败：%s" % err,
            }
        m = re.match(r"g(\d+)$", str(tid or ""))
        if not m or int(m.group(1)) >= len(groups):
            return {
                "list": [],
                "page": page,
                "pagecount": 1,
                "limit": PAGE_SIZE,
                "total": 0,
                "msg": "分组不存在",
            }
        group = groups[int(m.group(1))]
        picked = []
        for i, ch in enumerate(channels):
            if ch["group"] == group:
                picked.append((i, ch))
        total = len(picked)
        pagecount = (total + PAGE_SIZE - 1) // PAGE_SIZE
        if pagecount < 1:
            pagecount = 1
        start = (page - 1) * PAGE_SIZE
        items = []
        for i, ch in picked[start:start + PAGE_SIZE]:
            items.append(self._card(i, ch))
        return {
            "list": items,
            "page": page,
            "pagecount": pagecount,
            "limit": len(items) if items else PAGE_SIZE,
            "total": total,
        }

    def searchContent(self, key, quick, pg="1"):
        page = self._page_num(pg)
        keyword = str(key or "").strip().lower()
        if not keyword:
            return {
                "list": [],
                "page": page,
                "pagecount": 1,
                "limit": PAGE_SIZE,
                "total": 0,
            }
        try:
            groups, channels = self._load()
        except Exception as err:
            return {
                "list": [],
                "page": page,
                "pagecount": 1,
                "limit": PAGE_SIZE,
                "total": 0,
                "msg": "搜索失败：%s" % err,
            }
        matched = []
        for i, ch in enumerate(channels):
            if keyword in ch["name"].lower():
                matched.append((i, ch))
        matched = matched[:200]
        total = len(matched)
        pagecount = (total + PAGE_SIZE - 1) // PAGE_SIZE
        if pagecount < 1:
            pagecount = 1
        start = (page - 1) * PAGE_SIZE
        items = []
        for i, ch in matched[start:start + PAGE_SIZE]:
            items.append(self._card(i, ch))
        return {
            "list": items,
            "page": page,
            "pagecount": pagecount,
            "limit": len(items) if items else PAGE_SIZE,
            "total": total,
        }

    def _brand_content(self, ch, cid, channels):
        block = []
        block.append("🦋 蝴蝶影视官方交流群：@tvshare23")
        block.append("当前主站：" + BASE)
        block.append("━" * 28)
        block.append("━" * 7)
        rec_names = []
        for other in channels:
            if other["group"] == ch["group"] and other["name"] != ch["name"]:
                rec_names.append(other["name"])
            if len(rec_names) >= 6:
                break
        lines = []
        lines.append("标题：" + ch["name"])
        lines.append("分类：" + ch["group"])
        lines.append("片源：" + BASE)
        lines.append("编号：" + cid)
        lines.append("相关推荐：" + "、".join(rec_names[:6]))
        return "\n".join(block) + "\n" + "\n".join(lines)

    def _detail(self, video_id):
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        cid = str(video_id or "").strip()
        m = re.match(r"idx@@(\d+)$", cid)
        if not m:
            raise ValueError("内容标识无效")
        try:
            groups, channels = self._load()
        except Exception as err:
            raise RuntimeError("订阅加载失败：%s" % err)
        idx = int(m.group(1))
        if idx >= len(channels):
            raise ValueError("频道不存在或订阅已更新")
        ch = channels[idx]
        ep_name = ch["name"].replace("$", "").replace("#", "").strip()
        if not ep_name:
            ep_name = "直播"
        vod = {
            "vod_id": cid,
            "vod_name": ch["name"],
            "vod_pic": ch["logo"],
            "vod_bg": ch["logo"],
            "vod_background": ch["logo"],
            "vod_banner": ch["logo"],
            "vod_remarks": format_remarks(BRAND_NAME, ch["group"]),
            "type_name": ch["group"],
            "vod_actor": BRAND_ACTOR,
            "vod_director": BRAND_DIRECTOR,
            "vod_content": self._brand_content(ch, cid, channels),
            "vod_play_from": LINE_NAME,
            "vod_play_url": "%s$%s" % (ep_name, ch["url"]),
        }
        return {"list": [vod]}

    def detailContent(self, ids):
        if not ids:
            return {"list": []}
        try:
            responses = [self._detail(video_id) for video_id in ids]
        except Exception as e:
            return {
                "list": [],
                "msg": str(e),
            }
        for response in responses:
            if not response.get("list"):
                return {
                    "list": [],
                    "msg": "内容标识无效",
                }
        merged = []
        for response in responses:
            for item in response["list"]:
                merged.append(item)
        return {"list": merged}

    def _resolve_final(self, pid):
        url = pid
        for hop in range(6):
            try:
                resp = self.net.req(
                    url,
                    {
                        "headers": {
                            "User-Agent": UA,
                        },
                        "timeout": TIMEOUT_MS,
                        "buffer": 3,
                        "redirect": 0,
                    },
                )
            except Exception:
                return pid
            if resp.get("error"):
                return pid
            code = resp.get("code", 0)
            if code in REDIRECT_CODES:
                location = _header_value(resp.get("headers") or {}, "Location")
                if location and hop < 5:
                    url = urllib.parse.urljoin(url, location)
                    continue
                return pid
            if code == 200:
                return url
            return pid
        return pid

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        pid = str(id or "").strip()
        if not pid.startswith("http"):
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            return {
                "parse": 0,
                "url": "",
                "msg": "播放地址无效",
            }
        final = self._resolve_final(pid)
        result = {
            "parse": 0,
            "url": final,
            "header": {
                "User-Agent": UA,
                "Referer": BASE + "/",
            },
        }
        path = urllib.parse.urlsplit(final).path.lower()
        if not path.endswith(VIDEO_EXTS):
            result["format"] = "hls"
        return result

    def liveContent(self, url=""):
        target = str(url or "").strip()
        if not target.startswith("http"):
            target = self.url
        try:
            data = self._subscription(target)
            return data["text"]
        except Exception:
            return ""

    def proxy(self, params):
        return [
            404,
            "text/plain",
            b"Proxy not configured",
        ]

# --- System Signature ---
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
