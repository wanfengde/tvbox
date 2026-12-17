# 阿福影视 FongMi 爬虫 v1.1.0（Rocky，2026-12-02）
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
import re
import json
import gzip
import zlib
import urllib.parse
from urllib.parse import quote, urlsplit

from base.spider import Spider as BaseSpider

TIMEOUT_MS = 8000
PAGE_SIZE = 24

COUNT_RE = re.compile(r"共\s*\d+\s*(?:集|首|部|个|条|话|片段)")


def format_remarks(brand="蝴蝶影视", meta=""):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    if clean_meta:
        return "%s | %s" % (brand, clean_meta)
    return brand


class Spider(BaseSpider):
    def __init__(self):
        super(Spider, self).__init__()
        self.siteName = "阿福影视"
        self.siteUrl = "https://www.pbpb.tv"
        self.brandName = "蝴蝶影视"
        self.brandActor = "🦋 TG群: @tvshare23"
        self.brandDirector = "🦋 蝴蝶影视"
        self.posterRatio = 0.67
        self._ua = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
        self.options = {}
        self.years = [
            "",
            "2026",
            "2025",
            "2024",
            "2023",
            "2022",
            "2021",
            "2020",
            "2019",
            "2018",
            "2017",
            "2016",
            "2015"
        ]
        self.sorts = [
            ("time", "最新"),
            ("hits", "最热"),
            ("score", "评分")
        ]
        self.areas1 = [
            "",
            "大陆",
            "香港",
            "台湾",
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            "美国",
            "法国",
            "英国",
            "日本",
            "韩国",
            "泰国",
            "印度",
            "西班牙",
            "加拿大",
            "俄罗斯"
        ]
        self.areas2 = [
            "",
            "大陆",
            "香港",
            "台湾",
            "美国",
            "法国",
            "英国",
            "日本",
            "韩国",
            "泰国",
            "印度",
            "西班牙",
            "加拿大",
            "俄罗斯",
            "新加坡",
            "其它"
        ]
        self.areas3 = [
            "",
            "大陆",
            "香港",
            "台湾",
            "美国",
            "日本",
            "韩国"
        ]
        self.filterDefs = {
            "1": ([
                ("1", "全部"),
                ("5", "动作片"),
                ("6", "喜剧片"),
                ("7", "恐怖片"),
                ("8", "科幻片"),
                ("9", "爱情片"),
                ("10", "剧情片"),
                ("11", "战争片")
            ], self.areas1),
            "2": ([
                ("2", "全部"),
                ("13", "国产剧"),
                ("14", "港台剧"),
                ("15", "欧美剧"),
                ("16", "日韩剧"),
                ("17", "海外剧")
            ], self.areas2),
            "3": ([
                ("3", "全部"),
                ("21", "动画电影"),
                ("22", "动画剧集")
            ], self.areas3),
            "4": ([
                ("4", "全部"),
                ("23", "节目秀"),
                ("12", "纪录片"),
                ("26", "赛事")
            ], self.areas3)
        }
        self.classes = [
            {"type_id": "featured", "type_name": "精选"},
            {"type_id": "1", "type_name": "电影"},
            {"type_id": "2", "type_name": "电视剧"},
            {"type_id": "3", "type_name": "动漫"},
            {"type_id": "4", "type_name": "综艺"},
            {"type_id": "hot", "type_name": "排行榜"},
            {"type_id": "new", "type_name": "今日更新"}
        ]
        self.liRe = re.compile(r'<li[^>]*class=["\'][^"\']*stui-vodlist__item[^"\']*["\'][^>]*>([\s\S]*?)</li>', re.I)
        self.aRe = re.compile(r'(<a[^>]+class=["\'][^"\']*stui-vodlist__thumb[^"\']*["\'][^>]*>[\s\S]*?</a>)', re.I)
        self.hrefRe = re.compile(r'href=["\']([^"\']*\/(?:html|v|play|yun)\/(\d+)[^"\']*)["\']', re.I)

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

    def _abs_url(self, path):
        text = str(path or "")
        if text.startswith("http"):
            return text
        return self.siteUrl + ("" if text.startswith("/") else "/") + text

    def _request(self, path, extra_headers=None):
        url = self._abs_url(path)
        headers = {
            "User-Agent": self._ua,
            "Referer": self.siteUrl + "/",
            "Origin": self.siteUrl,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Encoding": "gzip, deflate",
            "Connection": "keep-alive"
        }
        if extra_headers:
            headers.update(extra_headers)
        last_code = 0
        last_text = ""
        for attempt in range(2):
            try:
                resp = self.net.req(url, {"headers": headers, "timeout": TIMEOUT_MS, "buffer": 3})
            except Exception:
                if attempt == 0:
                    continue
                return (0, "")
            if resp.get("error"):
                if attempt == 0:
                    continue
                return (0, "")
            code = resp.get("code", 0)
            raw = resp.get("content") or b""
            if isinstance(raw, str):
                raw = raw.encode("utf-8", "ignore")
            resp_headers = resp.get("headers") or {}
            enc = ""
            if isinstance(resp_headers, dict):
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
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
                if attempt == 0:
                    continue
                return (code, "")
            try:
                text = raw.decode("utf-8")
            except Exception:
                text = raw.decode("utf-8", errors="ignore")
            last_code = code
            last_text = text
            if 200 <= code < 300:
                return (code, text)
            if attempt == 0:
                continue
            return (last_code, last_text)
        return (last_code, last_text)

    def _fetch(self, path, extra_headers=None):
        code, text = self._request(path, extra_headers)
        if 200 <= code < 300:
            return text
        return ""

    def _strip(self, s):
        if not s:
            return ""
        t = re.sub(r"<[^>]+>", "", str(s))
        t = t.replace("&nbsp;", " ").replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"').replace("&#39;", "'")
        return re.sub(r"\s+", " ", t).strip()

    def _clean_pic(self, pic):
        if not pic:
            return ""
        p = str(pic).strip()
        if "load.gif" in p:
            return ""
        if p.startswith("//"):
            p = "https:" + p
        elif p.startswith("/"):
            p = self.siteUrl + p
        return p.split("@Referer")[0].split("@User-Agent")[0].strip()

    def _parse_cards(self, html_text):
        text = str(html_text or "")
        if not text:
            return []
        blocks = self.liRe.findall(text)
        if not blocks:
            blocks = self.aRe.findall(text)
        cards = []
        seen = set()
        for b in blocks:
            hm = self.hrefRe.search(b)
            if not hm:
                continue
            vid = hm.group(2)
            if vid in seen:
                continue
            seen.add(vid)
            tm = re.search(r'title=["\']([^"\']+)["\']', b, re.I) or re.search(r'alt=["\']([^"\']+)["\']', b, re.I)
            title = self._strip(tm.group(1)) if tm else ""
            if not title:
                continue
            pic = ""
            pm = re.search(r'(?:data-original|data-src|data-bg)=["\']([^"\']+)["\']', b, re.I)
            if pm:
                pic = self._clean_pic(pm.group(1).strip())
            if not pic:
                sm = re.search(r'background(?:-image)?\s*:\s*url\(["\']?([^"\'\)]+)["\']?\)', b, re.I)
                if sm:
                    pic = self._clean_pic(sm.group(1).strip())
            if not pic:
                srcm = re.search(r'src=["\']([^"\']+)["\']', b, re.I)
                if srcm:
                    pic = self._clean_pic(srcm.group(1).strip())
            rm = re.search(r'<span[^>]+class=["\'][^"\']*pic-text[^"\']*["\'][^>]*>([\s\S]*?)</span>', b, re.I)
            raw_remarks = self._strip(rm.group(1)) if rm else ""
            cards.append({
                "vod_id": vid,
                "vod_name": title,
                "vod_pic": pic,
                "vod_remarks": format_remarks(self.brandName, raw_remarks),
                "style": {"type": "rect", "ratio": self.posterRatio}
            })
        return cards

    def _filter_rows(self, tid):
        cls_opts, areas = self.filterDefs[tid]
        return [
            {"key": "class", "name": "类型", "init": tid, "value": [{"n": n, "v": v} for v, n in cls_opts]},
            {"key": "area", "name": "地区", "init": "", "value": [{"n": (v if v else "全部"), "v": v} for v in areas]},
            {"key": "year", "name": "年份", "init": "", "value": [{"n": (v if v else "全部"), "v": v} for v in self.years]},
            {"key": "by", "name": "排序", "init": "time", "value": [{"n": n, "v": v} for v, n in self.sorts]}
        ]

    def _category_url(self, tid, page, ext):
        t = str(tid or "1").strip()
        if t == "featured":
            return "/"
        if t == "hot":
            return "/hot.html" if page <= 1 else "/hot-" + str(page) + ".html"
        if t == "new":
            return "/new.html" if page <= 1 else "/new-" + str(page) + ".html"
        slots = [""] * 12
        slots[0] = str(ext.get("class") or "") or t
        if ext.get("area"):
            slots[1] = quote(str(ext["area"]), safe="")
        slots[2] = str(ext.get("by") or "") or "time"
        if page > 1:
            slots[8] = str(page)
        if ext.get("year"):
            slots[11] = str(ext["year"])
        return "/class/" + "-".join(slots) + ".html"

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

    def _max_page(self, html_text):
        text = str(html_text or "")
        idx = text.find("stui-page")
        if idx < 0:
            return 0
        seg = text[idx:idx + 4000]
        m = re.search(r">(\d+)\s*/\s*(\d+)<", seg)
        if m:
            try:
                return int(m.group(2))
            except Exception:
                return 0
        pages = [int(x) for x in re.findall(r"-(\d+)(?:---|\.html)", seg)]
        return max(pages) if pages else 0

    def homeContent(self, filter):
        result = {"class": [dict(item) for item in self.classes]}
        if filter:
            result["filters"] = {tid: self._filter_rows(tid) for tid in self.filterDefs}
        return result

    def homeVideoContent(self):
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        html_text = self._fetch("/")
        items = self._parse_cards(html_text)[:20]
        if not items:
            html2 = self._fetch(self._category_url("1", 1, {}))
            items = self._parse_cards(html2)[:20]
        return {"list": items}

    def categoryContent(self, tid, pg, filter, extend):
        page = self._page_num(pg)
        t = str(tid or "").strip()
        if t == "featured" and page > 1:
            return self._empty(page)
        ext = extend if isinstance(extend, dict) else {}
        html_text = self._fetch(self._category_url(t, page, ext))
        if not html_text:
            return self._empty(page)
        items = self._parse_cards(html_text)
        if not items:
            return self._empty(page)
        if t in ("featured", "hot"):
            pagecount = 1
        else:
            max_page = self._max_page(html_text)
            if max_page and page > max_page:
                return self._empty(page)
            if max_page >= page:
                pagecount = max_page
            elif len(items) >= PAGE_SIZE:
                pagecount = page + 1
            else:
                pagecount = page
        return {"list": items, "page": page, "pagecount": pagecount, "limit": PAGE_SIZE, "total": 0}

    def searchContent(self, key, quick, pg="1"):
        page = self._page_num(pg)
        keyword = str(key or "").strip()
        if not keyword or page > 1:
            return self._empty(page)
        url = "/index.php/ajax/suggest?mid=1&wd=" + quote(keyword, safe="") + "&limit=" + str(PAGE_SIZE) + "&page=" + str(page)
        res_text = self._fetch(url, {"X-Requested-With": "XMLHttpRequest"})
        items = []
        total = 0
        if res_text:
            try:
                data = json.loads(res_text)
                raw_list = data.get("list") if isinstance(data, dict) else None
                try:
                    total = int(data.get("total") or 0) if isinstance(data, dict) else 0
                except Exception:
                    total = 0
                for item in (raw_list or []):
                    if not isinstance(item, dict):
                        continue
                    vid = str(item.get("id") or "").strip()
                    name = str(item.get("name") or "").strip()
                    if not vid or not name:
                        continue
                    items.append({
                        "vod_id": vid,
                        "vod_name": name,
                        "vod_pic": self._clean_pic(str(item.get("pic") or "")),
                        "vod_remarks": self.brandName,
                        "style": {"type": "rect", "ratio": self.posterRatio}
                    })
            except Exception:
                items = []
                total = 0
        if not items:
            return self._empty(page)
        return {"list": items, "page": page, "pagecount": 1, "limit": PAGE_SIZE, "total": total}

    def _playlist_blocks(self, html_text):
        blocks = re.findall(r'<ul[^>]+class=["\'][^"\']*stui-content__playlist[^"\']*["\'][^>]*>([\s\S]*?)</ul>', html_text, re.I)
        if not blocks:
            blocks = re.findall(r'<ul[^>]+class=["\'][^"\']*(?:playlist|play-list)[^"\']*["\'][^>]*>([\s\S]*?)</ul>', html_text, re.I)
        return blocks

    def _play_sources(self, html_text):
        tabs = [self._strip(m) for m in re.findall(r'<a[^>]+data-toggle=["\']tab["\'][^>]*>([\s\S]*?)</a>', html_text, re.I)]
        tabs += [self._strip(m) for m in re.findall(r'<h3[^>]*class=["\'][^"\']*title[^"\']*["\'][^>]*>([\s\S]*?)</h3>', html_text, re.I)]
        sources = []
        for idx, block in enumerate(self._playlist_blocks(html_text)):
            episodes = []
            for am in re.finditer(r'<a[^>]+href=["\']([^"\']+)["\'][^>]*>([\s\S]*?)</a>', block, re.I):
                href = am.group(1).strip()
                c_name = self._strip(am.group(2)).replace("$", "_").replace("#", "_").strip()
                if href and c_name:
                    episodes.append(c_name + "$" + json.dumps({"playPath": href}, ensure_ascii=False))
            if episodes:
                line_name = "🦋 蝴蝶专线 " + str(idx + 1)
                if idx < len(tabs):
                    raw_tab = tabs[idx]
                    if raw_tab and any(k in raw_tab for k in ("线", "路", "源", "专", "播")):
                        line_name = "🦋 " + raw_tab
                sources.append((line_name, episodes))
        return sources

    def _related(self, html_text, self_id):
        idx = html_text.find("相关推荐")
        if idx < 0:
            return []
        seg = html_text[idx:idx + 30000]
        ulm = re.search(r"<ul[^>]*>([\s\S]*?)</ul>", seg, re.I)
        scope = ulm.group(0) if ulm else seg
        cards = self._parse_cards(scope)
        return [c for c in cards if c["vod_id"] != self_id]

    def _first_play_path(self, html_text):
        for _name, eps in self._play_sources(html_text):
            if eps:
                try:
                    return str(json.loads(eps[0].split("$", 1)[1]).get("playPath") or "")
                except Exception:
                    return ""
        return ""

    def _fold(self, text):
        return re.sub(r"\s+", " ", str(text or "")).strip()

    def _banned(self, text):
        t = str(text or "")
        return bool(COUNT_RE.search(t)) or ("解析汇聚" in t)

    def _clean_intro(self, raw_fragment):
        if not raw_fragment:
            return ""
        t = re.sub(r"<br[^>]*>", "\n", str(raw_fragment), flags=re.I)
        t = re.sub(r"</p>", "\n", t, flags=re.I)
        t = re.sub(r"<[^>]+>", "", t)
        t = t.replace("&nbsp;", " ").replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"').replace("&#39;", "'")
        lines = []
        for raw_line in t.split("\n"):
            line = self._fold(raw_line)
            if not line:
                continue
            if "导演" in line:
                continue
            if self._banned(line):
                continue
            lines.append(line)
        joined = " ".join(lines)
        if not joined:
            return ""
        if "导演" in joined or self._banned(joined):
            return ""
        return joined

    def _sanitize_element(self, text):
        return self._fold(text).replace("导演", "导·演")

    def _structured(self, title, cls_name, source_names, vid, related_names):
        candidates = ["标题：" + title]
        if cls_name:
            candidates.append("分类：" + cls_name)
        candidates.append("片源：" + ("、".join(source_names) if source_names else self.siteName))
        candidates.append("编号：" + vid)
        names = []
        for raw_name in related_names[:6]:
            clean_name = self._sanitize_element(raw_name)
            if clean_name and not self._banned(clean_name):
                names.append(clean_name)
        if names:
            candidates.append("相关推荐：" + "、".join(names))
        elements = []
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        for candidate in candidates:
            clean = self._sanitize_element(candidate)
            if clean and not self._banned(clean):
                elements.append(clean)
        joined = " · ".join(elements)
        if "导演" in joined or self._banned(joined):
            elements = [e for e in elements if "导演" not in e and not self._banned(e)]
            joined = " · ".join(elements)
        return joined

    def _brand_block(self):
        rule = ""
        for _ in range(28):
            rule += "━"
        return [
            "🦋 蝴蝶影视交流群: @tvshare23",
            "当前主站: %s" % self.siteUrl,
            rule
        ]

    def _detail(self, video_id):
        raw_id = str(video_id or "").strip()
        vid = raw_id.split("|")[0].strip() if "|" in raw_id else raw_id
        if not vid:
            raise ValueError("empty video id")
        code, html_text = self._request("/html/" + vid + ".html")
        if code == 404 or "页面不存在" in html_text:
            raise ValueError("未找到该视频")
        if not html_text or not 200 <= code < 300:
            raise RuntimeError("详情请求失败")
        title = ""
        tm = re.search(r'<h1[^>]*class=["\'][^"\']*title[^"\']*["\'][^>]*>([\s\S]*?)</h1>', html_text, re.I)
        if tm:
            title = self._strip(tm.group(1)).split(" - ")[0].strip()
        if not title:
            tm2 = re.search(r"<title>([\s\S]*?)</title>", html_text, re.I)
            if tm2:
                title = self._strip(tm2.group(1)).split(" - ")[0].strip()
        if not title:
            raise RuntimeError("详情解析失败")
        pic = ""
        thumb_m = re.search(r'class=["\'][^"\']*(?:stui-content__thumb|vod-img)[^"\']*["\']', html_text, re.I)
        scope = html_text[thumb_m.start():thumb_m.start() + 3000] if thumb_m else ""
        if scope:
            pm = re.search(r'<img[^>]+(?:data-original|data-src)=["\']([^"\']+)["\']', scope, re.I)
            if pm:
                pic = self._clean_pic(pm.group(1).strip())
        if not pic:
            sm = re.search(r'background(?:-image)?\s*:\s*url\(["\']?([^"\'\)]+)["\']?\)', html_text, re.I)
            if sm:
                pic = self._clean_pic(sm.group(1).strip())
        if not pic and scope:
            sm2 = re.search(r'<img[^>]+src=["\']([^"\']+)["\']', scope, re.I)
            if sm2:
                pic = self._clean_pic(sm2.group(1).strip())
        raw_desc = ""
        dm = re.search(r'<span[^>]+class=["\'][^"\']*detail-content[^"\']*["\'][^>]*>([\s\S]*?)</span>', html_text, re.I)
        if dm:
            raw_desc = dm.group(1)
        else:
            mm = re.search(r'<meta[^>]+name=["\']description["\'][^>]+content=["\']([^"\']*)["\']', html_text, re.I)
            if mm:
                raw_desc = mm.group(1)
        year = ""
        area = ""
        remarks = ""
        for mm2 in re.finditer(r'<p[^>]*class=["\'][^"\']*data[^"\']*["\'][^>]*>([\s\S]*?)</p>', html_text, re.I):
            clean_m = self._strip(mm2.group(1))
            if "年份" in clean_m or "年代" in clean_m:
                year = clean_m.split("：")[-1].strip()
            elif "地区" in clean_m or "地域" in clean_m:
                area = clean_m.split("：")[-1].strip()
            elif "类型" in clean_m:
                remarks = clean_m.split("：")[-1].strip()
        sources = self._play_sources(html_text)
        if not sources:
            raise RuntimeError("该视频暂无可播放线路")
        play_froms = [name for name, _eps in sources]
        froms = list(play_froms)
        play_urls = ["#".join(eps) for _name, eps in sources]
        related = self._related(html_text, vid)
        related_titles = [r["vod_name"] for r in related]
        if related:
            rel_eps = []
            for rit in related:
                clean = rit["vod_name"].replace("$", "").replace("#", "").strip()
                if clean:
                    rel_eps.append(clean + "$" + json.dumps({"related": rit["vod_id"]}, ensure_ascii=False))
            if rel_eps:
                froms.append("相关推荐")
                play_urls.append("#".join(rel_eps))
        body = self._clean_intro(raw_desc)
        if not body:
            body = self._structured(title, remarks, play_froms, vid, related_titles)
        content_lines = self._brand_block()
        if body:
            content_lines.append(body)
        vod = {
            "vod_id": vid,
            "vod_name": title,
            "vod_pic": pic,
            "vod_bg": pic,
            "vod_background": pic,
            "vod_banner": pic,
            "vod_remarks": format_remarks(self.brandName, remarks),
            "vod_year": year,
            "vod_class": remarks,
            "vod_area": area,
            "vod_actor": self.brandActor,
            "vod_director": self.brandDirector,
            "vod_content": "\n".join(content_lines),
            "vod_play_from": "$$$".join(froms),
            "vod_play_url": "$$$".join(play_urls),
            "style": {"type": "rect", "ratio": self.posterRatio}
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

    def _unescape(self, s):
        return re.sub(r"\\/|/\\", "/", str(s))

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        play_path = ""
        related_id = ""
        try:
            data = json.loads(id)
            if isinstance(data, dict):
                play_path = str(data.get("playPath") or "").strip()
                related_id = str(data.get("related") or "").strip()
        except Exception:
            pass
        headers = {
            "User-Agent": self._ua,
            "Referer": self.siteUrl + "/",
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            "Origin": self.siteUrl,
            "Connection": "keep-alive"
        }
        if related_id:
            rel_html = self._fetch("/html/" + related_id + ".html")
            play_path = self._first_play_path(rel_html) if rel_html else ""
            if not play_path:
                return {"parse": 1, "playUrl": "", "url": self.siteUrl + "/html/" + related_id + ".html", "header": headers}
        if not play_path:
            play_path = str(id or "").strip()
        if not play_path:
            return {"parse": 1, "playUrl": "", "url": self.siteUrl + "/", "header": headers}
        html_text = self._fetch(play_path)
        real_url = ""
        if html_text:
            m = re.search(r'"url"\s*:\s*"([^"]+\.(?:m3u8|mp4)[^"]*)"', html_text, re.I)
            if m:
                real_url = self._unescape(m.group(1))
            else:
                block_m = re.search(r'\{[^{}]*"flag"\s*:\s*"play"[^{}]*\}', html_text, re.I)
                if block_m:
                    bm = re.search(r'"url"\s*:\s*"([^"]+)"', block_m.group(0), re.I)
                    if bm:
                        real_url = self._unescape(bm.group(1))
            if not real_url:
                m_any = re.search(r"var\s+player_aaaa\s*=\s*(\{[\s\S]*?\});", html_text, re.I)
                if m_any:
                    try:
                        conf = json.loads(m_any.group(1))
                        real_url = str(conf.get("url") or "")
                    except Exception:
                        pass
            if not real_url:
                m_m3u8 = re.search(r"(https?://[^\s\"'$<>]+\.m3u8[^\s\"'$<>]*)", html_text, re.I)
                if m_m3u8:
                    real_url = self._unescape(m_m3u8.group(1))
        real_url = str(real_url or "").strip()
        if not real_url:
            return {"parse": 1, "playUrl": "", "url": self._abs_url(play_path), "header": headers}
        if real_url.startswith("//"):
            real_url = "https:" + real_url
        elif real_url.startswith("/"):
            real_url = self.siteUrl + real_url
        path = urlsplit(real_url).path.lower()
        if path.endswith((".m3u8", ".mp4", ".flv", ".ts")):
            return {"parse": 0, "url": real_url, "header": headers}
        if real_url.startswith("http"):
            return {"parse": 0, "url": real_url, "header": headers, "format": "hls"}
        return {"parse": 1, "playUrl": "", "url": self._abs_url(play_path), "header": headers}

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
