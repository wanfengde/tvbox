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
