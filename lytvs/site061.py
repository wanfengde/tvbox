# 短剧大全 FongMi 爬虫 v1.1.0（Rocky，2026-12-02）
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
COUNT_RE = re.compile(r"共\s*\d+\s*(?:集|首|部|个|条|话|片段)|解析汇聚")


def format_remarks(brand="蝴蝶影视", meta=""):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    if clean_meta:
        return "%s | %s" % (brand, clean_meta)
    return brand


class Spider(BaseSpider):
    SITES = [
        ("lz", "量子", "https://cj.lziapi.com/api.php/provide/vod/"),
        ("ff", "非凡", "https://api.ffzyapi.com/api.php/provide/vod/"),
        ("bf", "暴风", "https://bfzyapi.com/api.php/provide/vod/"),
        ("dy", "天堂", "https://caiji.dyttzyapi.com/api.php/provide/vod/"),
        ("wj", "无尽", "https://api.wujinapi.me/api.php/provide/vod/"),
        ("gs", "光速", "https://api.guangsuapi.com/api.php/provide/vod/"),
        ("bd", "百度", "https://api.apibdzy.com/api.php/provide/vod/")
    ]
    AGG_SOURCES = ["lz", "ff", "bf", "dy"]
    BLACKLIST = ["预告", "花絮", "片花"]
    SHORT_TID = {
        "lz": "46",
        "ff": "36",
        "bf": "58",
        "dy": "36",
        "wj": "41",
        "gs": "31",
        "bd": "54"
    }
    THEME_OPTIONS = {
        "lz": [
            {"v": "52", "n": "AI漫剧"}
        ],
        "ff": [
            {"v": "古装言情", "n": "古装言情"},
            {"v": "都市狂飙", "n": "都市狂飙"},
            {"v": "战神归来", "n": "战神归来"},
            {"v": "甜宠虐恋", "n": "甜宠虐恋"}
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        ],
        "bf": [
            {"v": "59", "n": "重生民国"},
            {"v": "60", "n": "穿越年代"},
            {"v": "61", "n": "现代言情"},
            {"v": "62", "n": "反转爽文"},
            {"v": "63", "n": "女恋总裁"},
            {"v": "64", "n": "闪婚离婚"},
            {"v": "65", "n": "都市脑洞"},
            {"v": "66", "n": "古装仙侠"},
            {"v": "68", "n": "AI漫剧"}
        ],
        "dy": [
            {"v": "都市脑洞", "n": "都市脑洞"},
            {"v": "穿越年代", "n": "穿越年代"},
            {"v": "逆袭爽剧", "n": "逆袭爽剧"}
        ],
        "wj": [
            {"v": "55", "n": "反转爽剧"},
            {"v": "57", "n": "年代穿越"},
            {"v": "58", "n": "古装仙侠"},
            {"v": "62", "n": "擦边短剧"}
        ],
        "gs": [
            {"v": "44", "n": "古装仙侠"},
            {"v": "46", "n": "穿越年代"},
            {"v": "47", "n": "言情总裁"},
            {"v": "48", "n": "重生民国"},
            {"v": "49", "n": "反转爽剧"},
            {"v": "51", "n": "擦边短剧"},
            {"v": "52", "n": "AI漫剧"}
        ],
        "bd": [
            {"v": "54", "n": "ai短剧"},
            {"v": "65", "n": "反转爽剧"},
            {"v": "66", "n": "古装仙侠"},
            {"v": "67", "n": "年代穿越"}
        ]
    }

    def __init__(self):
        super(Spider, self).__init__()
        self.siteName = "短剧大全"
        self.siteUrl = "https://cj.lziapi.com"
        self.brandName = "蝴蝶影视"
        self.brandActor = "🦋 TG群: @tvshare23"
        self.brandDirector = "🦋 蝴蝶影视"
        self.posterRatio = 0.75
        self.ua = "Mozilla/5.0 (Linux; Android 14; Pixel 8 Pro) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36"
        self.options = {}
        self.siteMap = {}
        for key, name, api in self.SITES:
            self.siteMap[key] = (name, api)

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

    def _fetch_once(self, url):
        headers = {
            "User-Agent": self.ua,
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "zh-CN,zh;q=0.9",
            "Accept-Encoding": "gzip, deflate"
        }
        try:
            resp = self.net.req(url, {"headers": headers, "timeout": TIMEOUT_MS, "buffer": 3})
        except Exception:
            return 0, ""
        if resp.get("error"):
            return 0, ""
        code = resp.get("code", 0)
        if code != 200:
            return code, ""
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
        return code, raw.decode("utf-8", errors="ignore")

    def _fetch_site(self, site_key, params):
        name, api = self.siteMap[site_key]
        url = api + "?" + urllib.parse.urlencode(params)
        text = ""
        try:
            code, text = self._fetch_once(url)
            if code != 200:
                text = ""
        except Exception:
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            text = ""
        if not text and url.startswith("https://"):
            try:
                code, text = self._fetch_once("http://" + url[8:])
                if code != 200:
                    text = ""
            except Exception:
                text = ""
        if not text:
            return None
        try:
            data = json.loads(text)
            if isinstance(data, dict):
                return data
        except Exception:
            pass
        m = re.search(r"\{[\s\S]*\}", text)
        if m:
            try:
                data = json.loads(m.group(0))
                if isinstance(data, dict):
                    return data
            except Exception:
                pass
        return None

    def _clean(self, value):
        text = str(value if value is not None else "")
        text = re.sub(r"<script[\s\S]*?</script>", "", text, flags=re.I)
        text = re.sub(r"<style[\s\S]*?</style>", "", text, flags=re.I)
        text = re.sub(r"<[^>]+>", "", text)
        text = text.replace("&nbsp;", " ")
        text = text.replace("&amp;", "&")
        text = text.replace("&quot;", '"')
        text = text.replace("&#39;", "'")
        text = text.replace("&lt;", "<")
        text = text.replace("&gt;", ">")
        return re.sub(r"\s+", " ", text).strip()

    def _clean_lines(self, value):
        text = str(value if value is not None else "")
        text = re.sub(r"<script[\s\S]*?</script>", "", text, flags=re.I)
        text = re.sub(r"<style[\s\S]*?</style>", "", text, flags=re.I)
        text = re.sub(r"<br[^>]*>", "\n", text, flags=re.I)
        text = re.sub(r"</p\s*>", "\n", text, flags=re.I)
        text = re.sub(r"</div\s*>", "\n", text, flags=re.I)
        text = re.sub(r"<[^>]+>", "", text)
        text = text.replace("&nbsp;", " ")
        text = text.replace("&amp;", "&")
        text = text.replace("&quot;", '"')
        text = text.replace("&#39;", "'")
        text = text.replace("&lt;", "<")
        text = text.replace("&gt;", ">")
        lines = []
        for part in text.split("\n"):
            line = re.sub(r"\s+", " ", part).strip()
            if line:
                lines.append(line)
        return lines

    def _pass_filter(self, title):
        clean_name = re.sub(r"\s+", "", str(title or ""))
        if not clean_name:
            return True
        for bad in self.BLACKLIST:
            if bad in clean_name:
                return False
        return True

    def _fix_pic(self, pic, site_key):
        if not pic:
            return ""
        p = str(pic).strip()
        if p.startswith("//"):
            return "https:" + p
        if p.startswith("http"):
            return p
        if p.startswith("/"):
            name, api = self.siteMap[site_key]
            m = re.match(r"^(https?://[^/]+)", api)
            if m:
                return m.group(1) + p
        return p

    def _card(self, row, site_key):
        if not isinstance(row, dict):
            return None
        raw_id = str(row.get("vod_id") or "") or str(row.get("vod_name") or "0")
        title = str(row.get("vod_name") or "").strip()
        if not title or not self._pass_filter(title):
            return None
        site_name = self.siteMap[site_key][0]
        remarks = str(row.get("vod_remarks") or "").strip()
        return {
            "vod_id": site_key + ":" + raw_id,
            "vod_name": title,
            "vod_pic": self._fix_pic(row.get("vod_pic"), site_key),
            "vod_remarks": format_remarks(site_name, remarks) if remarks else site_name,
            "style": {"type": "rect", "ratio": self.posterRatio}
        }

    def _merge_cards(self, buckets):
        out = []
        seen = {}
        for bucket in buckets:
            for card in bucket:
                clean_name = re.sub(r"\s+", "", card["vod_name"])
                if clean_name and clean_name in seen:
                    seen[clean_name]["vod_id"] += "|" + card["vod_id"]
                else:
                    if clean_name:
                        seen[clean_name] = card
                    out.append(card)
        return out

    def _site_shortplay_cards(self, site_key, pg, per_site):
        tid = self.SHORT_TID.get(site_key)
        params = {"ac": "detail", "pg": pg}
        if tid:
            params["t"] = tid
        else:
            params["wd"] = "短剧"
        data = self._fetch_site(site_key, params)
        out = []
        if data and isinstance(data.get("list"), list):
            for row in data["list"]:
                card = self._card(row, site_key)
                if card:
                    out.append(card)
                    if len(out) >= per_site:
                        break
        return out

    def _aggregate(self, pg, per_site):
        buckets = []
        for key in self.AGG_SOURCES:
            buckets.append(self._site_shortplay_cards(key, pg, per_site))
        out = []
        seen = {}
        idx = 0
        while len(out) < 40:
            added = False
            for bucket in buckets:
                if idx < len(bucket):
                    card = bucket[idx]
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                    clean_name = re.sub(r"\s+", "", card["vod_name"])
                    if clean_name and clean_name in seen:
                        seen[clean_name]["vod_id"] += "|" + card["vod_id"]
                    else:
                        if clean_name:
                            seen[clean_name] = card
                        out.append(card)
                    added = True
            if not added:
                break
            idx += 1
        return out

    def homeContent(self, filter):
        classes = [{"type_id": "agg", "type_name": "🔥 短剧精选"}]
        for key, name, api in self.SITES:
            classes.append({"type_id": key, "type_name": name + "·短剧"})
        result = {"class": classes}
        if filter:
            result["filters"] = {}
            for key, name, api in self.SITES:
                values = [{"n": "全部短剧", "v": ""}]
                for opt in self.THEME_OPTIONS.get(key, []):
                    values.append({"n": opt["n"], "v": opt["v"]})
                result["filters"][key] = [{"key": "sub", "name": "题材分类", "init": "", "value": values}]
        return result

    def homeVideoContent(self):
        return {"list": self._aggregate(1, 12)}

    def _page_num(self, pg):
        try:
            page = int(pg)
        except Exception:
            page = 1
        return page if page >= 1 else 1

    def _empty(self, page):
        return {"list": [], "page": page, "pagecount": 1, "limit": PAGE_SIZE, "total": 0}

    def categoryContent(self, tid, pg, filter, extend):
        page = self._page_num(pg)
        tid = str(tid or "agg")
        if tid == "agg":
            items = self._aggregate(page, 12 if page == 1 else 10)
            if not items:
                return self._empty(page)
            return {"list": items, "page": page, "pagecount": page + 1, "limit": PAGE_SIZE, "total": 0}
        if tid not in self.siteMap:
            return self._empty(page)
        sub = ""
        if isinstance(extend, dict):
            sub = str(extend.get("sub") or "").strip()
        params = {"ac": "detail", "pg": page}
        if sub:
            if re.match(r"^\d+$", sub):
                params["t"] = sub
            else:
                params["wd"] = sub
        else:
            short_tid = self.SHORT_TID.get(tid)
            if short_tid:
                params["t"] = short_tid
            else:
                params["wd"] = "短剧"
        data = self._fetch_site(tid, params)
        if not data:
            return self._empty(page)
        cards = []
        for row in data.get("list") or []:
            card = self._card(row, tid)
            if card:
                cards.append(card)
        if not cards:
            return self._empty(page)
        try:
            pagecount = int(data.get("pagecount") or 0)
        except Exception:
            pagecount = 0
        try:
            total = int(data.get("total") or 0)
        except Exception:
            total = 0
        if pagecount < page:
            pagecount = page
        if total < 0:
            total = 0
        return {"list": cards, "page": page, "pagecount": pagecount, "limit": PAGE_SIZE, "total": total}

    def searchContent(self, key, quick, pg="1"):
        page = self._page_num(pg)
        keyword = str(key or "").strip()
        if not keyword:
            return self._empty(page)
        buckets = []
        for site_key, name, api in self.SITES:
            data = self._fetch_site(site_key, {"ac": "detail", "wd": keyword, "pg": page})
            bucket = []
            if data and isinstance(data.get("list"), list):
                for row in data["list"]:
                    card = self._card(row, site_key)
                    if card:
                        bucket.append(card)
                        if len(bucket) >= 25:
                            break
            buckets.append(bucket)
        items = self._merge_cards(buckets)
        if not items:
            return self._empty(page)
        return {"list": items, "page": page, "pagecount": page + 1, "limit": PAGE_SIZE, "total": 0}

    def _parse_groups(self, from_str, url_str):
        if not url_str:
            return []
        froms = []
        for part in str(from_str or "").split("$$$"):
            part = part.strip()
            if part:
                froms.append(part)
        out = []
        groups = str(url_str).split("$$$")
        for gi, group in enumerate(groups):
            eps = []
            for seg in group.split("#"):
                seg = seg.strip()
                if not seg or "$" not in seg:
                    continue
                ep_name, ep_link = seg.split("$", 1)
                ep_name = ep_name.strip().replace("$", "").replace("#", "").strip()
                ep_link = ep_link.strip()
                if not ep_link:
                    continue
                eps.append((ep_name or ("第%s集" % (len(eps) + 1)), ep_link))
            if not eps:
                continue
            gname = froms[gi] if gi < len(froms) else ("线路%s" % (gi + 1))
            out.append((gname, eps))
        return out

    def _pick_best_group(self, groups):
        if not groups:
            return None
        for name, eps in groups:
            low = name.lower()
            if "m3u8" in low or "hls" in low:
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                return (name, eps)
        for name, eps in groups:
            for ep_name, ep_link in eps:
                if ".m3u8" in ep_link.lower():
                    return (name, eps)
        best = groups[0]
        for group in groups[1:]:
            if len(group[1]) > len(best[1]):
                best = group
        return best

    def _detail_one(self, site_key, sid):
        data = self._fetch_site(site_key, {"ac": "detail", "ids": sid})
        if data is None:
            return "error", "详情请求失败"
        items = data.get("list")
        if not isinstance(items, list):
            return "error", "详情请求失败"
        if not items:
            try:
                code = int(data.get("code") or 0)
            except Exception:
                code = 0
            if code == 1:
                return "notfound", ""
            return "error", "详情请求失败"
        v = items[0]
        if not isinstance(v, dict):
            return "error", "详情请求失败"
        groups = self._parse_groups(v.get("vod_play_from"), v.get("vod_play_url"))
        best = self._pick_best_group(groups)
        if not best or not best[1]:
            return "error", "该视频暂无可播放线路"
        info = {
            "site_key": site_key,
            "site_name": self.siteMap[site_key][0],
            "title": str(v.get("vod_name") or "").strip(),
            "pic": self._fix_pic(v.get("vod_pic"), site_key),
            "remarks": str(v.get("vod_remarks") or "").strip(),
            "content": str(v.get("vod_content") or v.get("vod_blurb") or ""),
            "episodes": best[1]
        }
        return "ok", info

    def _brand_block(self):
        rule = ""
        for _ in range(28):
            rule += "━"
        return [
            "🦋 蝴蝶影视交流群: @tvshare23",
            "当前主站: %s" % self.siteUrl,
            rule
        ]

    def _summary_body(self, info, play_from_first, vod_id):
        lines = self._clean_lines(info.get("content") or "")
        kept = []
        for line in lines:
            if "导演" in line:
                continue
            if COUNT_RE.search(line):
                continue
            kept.append(line)
        folded = re.sub(r"\s+", " ", " ".join(kept)).strip()
        placeholders = ("暂无剧情简介", "暂无简介", "暂无简介，敬请期待")
        if folded and folded not in placeholders:
            if "导演" not in folded and not COUNT_RE.search(folded):
                return folded
        raw_parts = [
            ("标题", info.get("title") or ""),
            ("分类", "短剧"),
            ("片源", play_from_first),
            ("编号", vod_id)
        ]
        parts = []
        for label, value in raw_parts:
            clean_value = re.sub(r"\s+", " ", str(value or "")).strip()
            clean_value = clean_value.replace("导演", "导·演")
            if clean_value:
                parts.append("%s：%s" % (label, clean_value))
        segments = parts
        while segments:
            joined = " · ".join(segments)
            if "导演" not in joined and not COUNT_RE.search(joined):
                return joined
            filtered = [seg for seg in segments if "导演" not in seg and not COUNT_RE.search(seg)]
            if len(filtered) == len(segments):
                return ""
            segments = filtered
        return ""

    def _detail(self, video_id):
        vod_id = str(video_id or "")
        pairs = []
        for part in vod_id.split("|"):
            part = part.strip()
            if ":" in part:
                key, sid = part.split(":", 1)
                if key in self.siteMap and sid:
                    pairs.append((key, sid))
        if not pairs:
            raise ValueError("未找到该视频")
        infos = []
        errors = []
        for site_key, sid in pairs:
            status, payload = self._detail_one(site_key, sid)
            if status == "ok":
                if self._pass_filter(payload["title"]):
                    infos.append(payload)
            elif status == "error":
                errors.append(payload)
        if not infos:
            if errors:
                raise RuntimeError(errors[0])
            raise ValueError("未找到该视频")
        base = infos[0]
        play_from = []
        play_url = []
        for info in infos:
            play_from.append("🦋 " + info["site_name"] + "专线")
            parts = []
            for ep_name, ep_link in info["episodes"]:
                parts.append("%s$%s" % (ep_name, ep_link))
            play_url.append("#".join(parts))
        content_lines = self._brand_block()
        body = self._summary_body(base, play_from[0], vod_id)
        if body:
            content_lines.append(body)
        vod = {
            "vod_id": vod_id,
            "vod_name": base["title"],
            "vod_pic": base["pic"],
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            "vod_bg": base["pic"],
            "vod_background": base["pic"],
            "vod_banner": base["pic"],
            "vod_actor": self.brandActor,
            "vod_director": self.brandDirector,
            "vod_remarks": format_remarks(base["site_name"], base["remarks"]) if base["remarks"] else base["site_name"],
            "vod_content": "\n".join(content_lines),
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

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        url = str(id or "").strip()
        headers = {
            "User-Agent": self.ua,
            "Referer": "https://www.baidu.com/"
        }
        if url.startswith("http"):
            result = {"parse": 0, "url": url, "header": headers}
            path = urlsplit(url).path.lower()
            if not path.endswith((".m3u8", ".mp4", ".flv", ".ts")):
                result["format"] = "hls"
            return result
        return {"parse": 0, "url": "", "header": headers, "msg": "播放地址无效"}

    def action(self, action):
        return {"msg": "ok"}

    def liveContent(self, url=""):
        return ""

    def proxy(self, params):
        return [404, "text/plain; charset=utf-8", "Proxy not configured"]

# --- System Signature ---
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
