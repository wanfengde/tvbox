# 魔都动漫 FongMi 爬虫 v1.1.0（Rocky，2026-12-02）
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
import re
import json
import gzip
import zlib
import urllib.parse
from urllib.parse import quote, urlsplit

from base.spider import Spider as BaseSpider

TIMEOUT_MS = 8000
PAGE_SIZE = 20
COUNT_RE = re.compile(r"共\s*\d+\s*(?:集|首|部|个|条|话|片段)|解析汇聚")


def format_remarks(brand="蝴蝶影视", meta=""):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    if clean_meta:
        return "%s | %s" % (brand, clean_meta)
    return brand


class Spider(BaseSpider):
    def __init__(self):
        super(Spider, self).__init__()
        self.siteName = "魔都动漫"
        self.siteUrl = "https://caiji.moduapi.cc"
        self.apiPath = "/api.php/provide/vod/"
        self.brandName = "蝴蝶影视"
        self.brandActor = "🦋 TG群: @tvshare23"
        self.brandDirector = "🦋 蝴蝶影视"
        self.lineName = "🦋 蝴蝶专线"
        self._ua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"
        self.options = {}
        self.classes = [
            ("1", "国产动漫"),
            ("2", "日韩动漫"),
            ("3", "欧美动漫"),
            ("4", "港台动漫"),
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            ("5", "动漫电影"),
            ("6", "里番动漫"),
            ("10", "动作片"),
            ("11", "喜剧片"),
            ("12", "爱情片"),
            ("13", "科幻片"),
            ("14", "恐怖片"),
            ("15", "剧情片"),
            ("16", "战争片"),
            ("17", "惊悚片"),
            ("18", "家庭片"),
            ("19", "古装片"),
            ("20", "历史片"),
            ("21", "悬疑片"),
            ("22", "犯罪片"),
            ("23", "灾难片"),
            ("24", "记录片"),
            ("25", "短片"),
            ("26", "国产剧"),
            ("27", "香港剧"),
            ("28", "韩国剧"),
            ("29", "欧美剧"),
            ("30", "台湾剧"),
            ("31", "日本剧"),
            ("32", "海外剧"),
            ("33", "泰国剧"),
            ("34", "大陆综艺"),
            ("35", "港台综艺"),
            ("36", "日韩综艺"),
            ("37", "欧美综艺"),
            ("38", "短剧"),
            ("39", "伦理片"),
            ("41", "足球"),
            ("42", "AI漫剧")
        ]
        self.years = [str(y) for y in range(2026, 1989, -1)]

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

    def _enc(self, value):
        return quote(str(value if value is not None else ""), safe="")

    def _decode_body(self, resp):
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
        return raw.decode("utf-8", errors="ignore")

    def _fetch(self, url):
        headers = {
            "User-Agent": self._ua,
            "Referer": self.siteUrl + "/",
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            "Accept": "application/json",
            "Accept-Encoding": "gzip, deflate",
            "Connection": "keep-alive"
        }
        last_code = 0
        last_text = ""
        for i in range(2):
            try:
                resp = self.net.req(url, {"headers": headers, "timeout": TIMEOUT_MS, "buffer": 3, "cookie": True})
            except Exception:
                resp = None
            if resp is not None and not resp.get("error"):
                code = int(resp.get("code") or 0)
                text = self._decode_body(resp)
                if code != 429 and code < 500:
                    return code, text
                last_code = code
                last_text = text
            if i < 1:
                try:
                    self.net.sleep(500)
                except Exception:
                    pass
        return last_code, last_text

    def _api(self, query):
        url = self.siteUrl + self.apiPath + query
        code, text = self._fetch(url)
        if code != 200:
            raise ValueError("HTTP %s" % code)
        data = json.loads(text)
        if not isinstance(data, dict):
            raise ValueError("bad json")
        if data.get("code") is not None and int(data.get("code")) != 1:
            raise ValueError("api code %s" % data.get("code"))
        return data

    def _clean(self, value):
        text = str(value if value is not None else "")
        text = re.sub(r"<[^>]+>", "", text)
        text = re.sub(r"^\u2569\d{2}:\d{2}:\d{2}", "", text)
        text = text.replace("&amp;", "&").replace("&quot;", '"').replace("&lt;", "<").replace("&gt;", ">")
        return re.sub(r"\s+", " ", text).strip()

    def _clean_desc(self, value):
        text = self._clean(value)
        if text == "暂无剧情简介":
            return ""
        return text

    def _card(self, row):
        if not isinstance(row, dict):
            return None
        vid = str(row.get("vod_id") or "")
        title = self._clean(row.get("vod_name") or "")
        if not vid or not title:
            return None
        remarks = self._clean(row.get("vod_remarks") or "")
        return {
            "vod_id": vid,
            "vod_name": title,
            "vod_pic": row.get("vod_pic") if isinstance(row.get("vod_pic"), str) else "",
            "vod_remarks": format_remarks(self.brandName, remarks),
            "style": {"type": "rect", "ratio": 0.71}
        }

    def _cards(self, rows):
        out = []
        seen = set()
        for row in rows or []:
            card = self._card(row)
            if card and card["vod_id"] not in seen:
                seen.add(card["vod_id"])
                out.append(card)
        return out

    def _page_num(self, pg):
        try:
            page = int(pg)
        except Exception:
            page = 1
        return page if page >= 1 else 1

    def _empty(self, page):
        return {"list": [], "page": page, "pagecount": 1, "limit": PAGE_SIZE, "total": 0}

    def _result(self, data, page):
        cards = self._cards(data.get("list") or [])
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
        return {"list": cards, "page": page, "pagecount": pagecount, "limit": PAGE_SIZE, "total": total}

    def homeContent(self, filter):
        classes = [{"type_id": tid, "type_name": name} for tid, name in self.classes]
        result = {"class": classes}
        if filter:
            year_values = [{"n": "全部", "v": ""}] + [{"n": y, "v": y} for y in self.years]
            result["filters"] = {}
            for tid, name in self.classes:
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                result["filters"][tid] = [{"key": "year", "name": "按年份", "init": "", "value": year_values}]
        return result

    def homeVideoContent(self):
        try:
            data = self._api("?ac=videolist&pg=1")
        except Exception:
            return {"list": []}
        return {"list": self._cards(data.get("list") or [])}

    def categoryContent(self, tid, pg, filter, extend):
        page = self._page_num(pg)
        valid = [t for t, n in self.classes]
        if str(tid) not in valid:
            return self._empty(page)
        year = ""
        if isinstance(extend, dict):
            cand = str(extend.get("year") or "")
            if cand in self.years:
                year = cand
        query = "?ac=videolist&t=" + self._enc(tid) + "&pg=" + str(page)
        if year:
            query += "&year=" + year
        try:
            data = self._api(query)
        except Exception:
            return self._empty(page)
        return self._result(data, page)

    def searchContent(self, key, quick, pg="1"):
        page = self._page_num(pg)
        keyword = self._clean(key or "")
        if not keyword:
            return self._empty(page)
        try:
            data = self._api("?ac=videolist&wd=" + self._enc(keyword) + "&pg=" + str(page))
        except Exception:
            return self._empty(page)
        return self._result(data, page)

    def _parse_play(self, play_url, play_from):
        sources = []
        if not play_url:
            return sources
        line_texts = str(play_url).split("$$$")
        from_names = str(play_from or "").split("$$$")
        for li, line_text in enumerate(line_texts):
            eps = []
            for seg in line_text.split("#"):
                if not seg:
                    continue
                at = seg.find("$")
                if at == -1:
                    name, url = "第%s集" % (len(eps) + 1), seg
                else:
                    name, url = seg[:at] or ("第%s集" % (len(eps) + 1)), seg[at + 1:]
                if not url or not url.startswith("http"):
                    continue
                name = name.replace("$", "").replace("#", "").strip() or ("第%s集" % (len(eps) + 1))
                eps.append((name, url))
            if not eps:
                continue
            if len(line_texts) > 1:
                fn = self._clean(from_names[li] if li < len(from_names) else "")
                sname = "🦋 蝴蝶专线·" + (fn if fn else str(li + 1))
            else:
                sname = self.lineName
            sources.append((sname, eps))
        return sources

    def _brand_block(self):
        rule = ""
        for _ in range(28):
            rule += "━"
        return [
            "🦋 蝴蝶影视交流群: @tvshare23",
            "当前主站: %s" % self.siteUrl,
            rule
        ]

    def _summary_field(self, value):
        text = re.sub(r"\s+", " ", str(value or "")).strip()
        return text.replace("导演", "导·演")

    def _clean_intro(self, raw):
        lines = []
        for line in str(raw or "").splitlines():
            t = re.sub(r"\s+", " ", line).strip()
            if not t:
                continue
            if "导演" in t:
                continue
            if COUNT_RE.search(t):
                continue
            lines.append(t)
        body = re.sub(r"\s+", " ", " ".join(lines)).strip()
        if not body:
            return ""
        if "导演" in body or COUNT_RE.search(body):
            return ""
        return body

    def _structured_body(self, parts):
        clean = []
        for p in parts:
            t = self._summary_field(p)
            if t:
                clean.append(t)
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        body = " · ".join(clean)
        while body and ("导演" in body or COUNT_RE.search(body)):
            segs = body.split(" · ")
            kept = [s for s in segs if "导演" not in s and not COUNT_RE.search(s)]
            if len(kept) == len(segs):
                break
            body = " · ".join(kept)
        if "导演" in body or COUNT_RE.search(body):
            return ""
        return body

    def _content(self, intro_raw, parts):
        lines = self._brand_block()
        body = self._clean_intro(intro_raw)
        if not body:
            body = self._structured_body(parts)
        if body:
            lines.append(body)
        return "\n".join(lines)

    def _detail_row(self, vid):
        data = self._api("?ac=videolist&ids=" + self._enc(vid))
        rows = data.get("list") or []
        if not rows:
            raise ValueError("未找到该视频")
        return rows[0]

    def _detail(self, video_id):
        vid = str(video_id or "")
        if not vid:
            raise ValueError("未找到该视频")
        x = self._detail_row(vid)
        title = self._clean(x.get("vod_name") or "")
        if not title:
            raise RuntimeError("魔都动漫详情无标题，接口异常")
        sources = self._parse_play(x.get("vod_play_url") or "", x.get("vod_play_from") or "")
        if not sources:
            raise RuntimeError("魔都动漫详情无播放线路，接口异常")
        play_from = []
        play_url = []
        for li, (sname, eps) in enumerate(sources):
            play_from.append(sname)
            parts = []
            for idx, (name, url) in enumerate(eps):
                value = json.dumps({"vid": vid, "li": li, "idx": idx}, separators=(",", ":"))
                parts.append("%s$%s" % (name, value))
            play_url.append("#".join(parts))
        cat_name = self._clean(x.get("type_name") or "")
        desc = self._clean_desc(x.get("vod_content") or "")
        parts = ["标题：%s" % title]
        if cat_name:
            parts.append("分类：%s" % cat_name)
        parts.append("片源：%s" % play_from[0])
        parts.append("编号：%s" % vid)
        remarks = self._clean(x.get("vod_remarks") or "")
        poster = x.get("vod_pic") if isinstance(x.get("vod_pic"), str) else ""
        vod = {
            "vod_id": vid,
            "vod_name": title,
            "vod_pic": poster,
            "vod_bg": poster,
            "vod_background": poster,
            "vod_banner": poster,
            "vod_actor": self.brandActor,
            "vod_director": self.brandDirector,
            "vod_remarks": format_remarks(self.brandName, remarks),
            "vod_content": self._content(desc, parts),
            "vod_play_from": "$$$".join(play_from),
            "vod_play_url": "$$$".join(play_url)
        }
        if cat_name:
            vod["type_name"] = cat_name
        if x.get("vod_year"):
            vod["vod_year"] = str(x["vod_year"])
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

    def _play_result(self, url, headers):
        path = urlsplit(str(url or "")).path.lower()
        result = {"parse": 0, "url": url, "header": headers}
        if not path.endswith((".m3u8", ".mp4", ".flv", ".ts")):
            result["format"] = "hls"
        return result

    def playerContent(self, flag, id, vipFlags):
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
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
        vid = str(ref.get("vid") or "")
        headers = {"User-Agent": self._ua, "Referer": self.siteUrl + "/"}
        if not vid:
            if text and not text.startswith("{"):
                return self._play_result(text, headers)
            return {"parse": 0, "url": "", "header": headers, "msg": "播放参数无效"}
        try:
            li = int(ref.get("li") or 0)
            idx = int(ref.get("idx"))
        except Exception:
            return {"parse": 0, "url": "", "header": headers, "msg": "播放参数无效"}
        try:
            x = self._detail_row(vid)
            sources = self._parse_play(x.get("vod_play_url") or "", x.get("vod_play_from") or "")
            url = sources[li][1][idx][1]
        except Exception:
            return {"parse": 0, "url": "", "header": headers, "msg": "播放地址解析失败"}
        return self._play_result(url, headers)

    def action(self, action):
        return {"msg": "ok"}

    def liveContent(self, url=""):
        return ""

    def proxy(self, params):
        return [404, "text/plain; charset=utf-8", "Proxy not configured"]

# --- System Signature ---
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
