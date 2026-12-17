# 4K-AV FongMi 爬虫 v1.1.0（Rocky，2026-12-02）
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
import html as html_lib
import json
import re
import gzip
import zlib
import urllib.parse

from base.spider import Spider as BaseSpider

TIMEOUT_MS = 8000


def format_remarks(brand="蝴蝶影视", meta=""):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    if clean_meta:
        return "%s | %s" % (brand, clean_meta)
    return brand


class Spider(BaseSpider):
    DEFAULT_HOST = "https://4k-av.com"
    UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    CLASSES = [
        ("home", "4K精选"),
        ("tv", "电视剧"),
        ("movie", "电影"),
        ("tag_guocanju", "国产剧"),
        ("tag_hanju", "韩剧"),
        ("tag_dongzuo", "动作"),
        ("tag_juqing", "剧情"),
        ("tag_kehuan", "科幻"),
        ("tag_xiju", "喜剧"),
        ("tag_kongbu", "恐怖"),
        ("tag_zhanzheng", "战争"),
        ("tag_maoxian", "冒险"),
        ("tag_donghua", "动画"),
        ("tag_fanzui", "犯罪"),
        ("tag_jilupian", "纪录片"),
    ]
    TAG_MAP = {
        "home": "/",
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        "tv": "/tv/",
        "movie": "/movie/",
        "tag_guocanju": "/tag/%E5%89%A7%E6%83%85/",
        "tag_hanju": "/tag/%E9%9F%A9%E5%89%A7/",
        "tag_dongzuo": "/tag/%E5%8A%A8%E4%BD%9C/",
        "tag_juqing": "/tag/%E5%89%A7%E6%83%85/",
        "tag_kehuan": "/tag/%E7%A7%91%E5%B9%BB/",
        "tag_xiju": "/tag/%E5%96%9C%E5%89%A7/",
        "tag_kongbu": "/tag/%E6%81%90%E6%80%96/",
        "tag_zhanzheng": "/tag/%E6%88%98%E4%BA%89/",
        "tag_maoxian": "/tag/%E5%86%92%E9%99%A9/",
        "tag_donghua": "/tag/%E5%8A%A8%E7%94%BB/",
        "tag_fanzui": "/tag/%E7%8A%AF%E7%BD%AA/",
        "tag_jilupian": "/tag/%E7%BA%AA%E5%BD%95%E7%89%87/",
    }
    LINK_RE = re.compile(r'<a[^>]*href=["\']((?:/tv/|/movie/)[^"\']+)["\'][^>]*>([\s\S]*?)</a>', re.I)
    A_TAG_RE = re.compile(r'<a[^>]*href=["\']((?:/tv/|/movie/)[^"\']+)["\'][^>]*>', re.I)
    SCREENSHOT_RE = re.compile(r'<div[^>]*class=["\'][^"\']*screenshot[^"\']*["\'][^>]*>([\s\S]*?)</div>', re.I)
    ALL_LINK_RE = re.compile(r'<a[^>]*href=["\']([^"\']+)["\'][^>]*>([\s\S]*?)</a>', re.I)
    IMG_PATTERNS = [
        re.compile(r'data-src=["\']([^"\']+)["\']', re.I),
        re.compile(r'data-original=["\']([^"\']+)["\']', re.I),
        re.compile(r'data-lazy=["\']([^"\']+)["\']', re.I),
        re.compile(r'<img[^>]*src=["\']([^"\']+)["\']', re.I),
        re.compile(r'background(?:-image)?:\s*url\(["\']?([^"\'()]+)["\']?\)', re.I),
    ]

    def __init__(self):
        super(Spider, self).__init__()
        self.host = self.DEFAULT_HOST
        self.siteUrl = self.DEFAULT_HOST
        self.pageSize = 20
        self.options = {}

    def init(self, extend=""):
        self.host = self.DEFAULT_HOST
        if isinstance(extend, dict):
            self.options = extend
        elif isinstance(extend, str) and extend.strip():
            text = extend.strip()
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
            self.host = host.rstrip("/")
        self.siteUrl = self.host
        return None

    def _fetch(self, url):
        if not url.startswith("http"):
            url = self.host + ("" if url.startswith("/") else "/") + url
        headers = {
            "User-Agent": self.UA,
            "Referer": self.host + "/",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Accept-Encoding": "gzip, deflate",
        }
        for _ in range(2):
            try:
                resp = self.net.req(url, {"headers": headers, "timeout": TIMEOUT_MS, "buffer": 3})
            except Exception:
                continue
            if resp.get("error"):
                continue
            if not 200 <= resp.get("code", 0) < 300:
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
            return raw.decode("utf-8", "replace") if raw else ""
        return ""
    def _clean(self, text):
        if not text:
            return ""
        t = re.sub(r"<[^>]+>", "", str(text))
        t = html_lib.unescape(t)
        return re.sub(r"[\r\n\t]+", " ", t).strip()

    def _extract_image(self, block_html, href):
        for pat in self.IMG_PATTERNS:
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            m = pat.search(block_html or "")
            if m:
                img = m.group(1).strip()
                if img and not img.startswith("data:image"):
                    if img.startswith("//"):
                        return "https:" + img
                    if img.startswith("/"):
                        return self.host + img
                    return img
        if href and (href.startswith("/tv/") or href.startswith("/movie/")):
            return self.host + href.rstrip("/") + "/poster_nail.jpg"
        return ""

    def _slug_name(self, href):
        slug = href.rstrip("/").split("/")[-1]
        parts = slug.split("-")
        return "-".join(parts[1:]) if len(parts) > 1 else slug

    def _parse_cards(self, html_text):
        cards = {}
        order = []
        idx = html_text.find('id="recomm"')
        scope = html_text[idx:] if idx >= 0 else html_text
        for m in self.LINK_RE.finditer(scope):
            full = m.group(0)
            href, inner = m.group(1), m.group(2)
            if href in ("/tv/", "/movie/", "/av/") or re.search(r"page-\d+\.html", href):
                continue
            if href not in cards:
                cards[href] = {"vod_id": href, "vod_name": "", "vod_pic": "", "vod_remarks": "蝴蝶影视 | 4K超清"}
                order.append(href)
            card = cards[href]
            pic = self._extract_image(inner, href)
            if pic and not card["vod_pic"]:
                card["vod_pic"] = pic
            tm = re.search(r'<img[^>]*alt=["\']([^"\']+)["\']', inner, re.I)
            if not tm:
                tm = self.A_TAG_RE.search(full)
                tm = re.search(r'title=["\']([^"\']+)["\']', full, re.I) if tm else None
            if tm and not card["vod_name"]:
                cand = self._clean(tm.group(1))
                cand = re.sub(r"\s*(?:电影海报|电视剧海报|海报)$", "", cand).strip()
                if cand:
                    card["vod_name"] = cand
            if not card["vod_name"]:
                h2 = re.search(r"<h2[^>]*>([\s\S]*?)</h2>", inner, re.I)
                if h2:
                    card["vod_name"] = self._clean(h2.group(1))
        items = []
        for href in order:
            card = cards[href]
            if not card["vod_name"]:
                card["vod_name"] = self._slug_name(href)
            if not card["vod_pic"]:
                card["vod_pic"] = self.host + href.rstrip("/") + "/poster_nail.jpg"
            items.append(card)
        return items

    def _core_slug(self, vod_id):
        slug = vod_id.rstrip("/").split("/")[-1]
        raw = re.sub(r"^\d+-", "", slug)
        core = re.sub(r"-(?:s\d+)?(?:e\d+|ep\d+|p\d+).*$", "", raw, flags=re.I)
        return core.strip("-")

    def _extract_episodes(self, html_text, vod_id):
        core = self._core_slug(vod_id)
        eps = {}
        order = []
        for block in self.SCREENSHOT_RE.findall(html_text):
            hm = re.search(r'href=["\']([^"\']+)["\']', block, re.I)
            if not hm:
                continue
            href = hm.group(1).strip()
            if not href.startswith("/tv/"):
                continue
            target_slug = href.rstrip("/").split("/")[-1]
            if core and core not in target_slug:
                continue
            tm = re.search(r'title=["\']([^"\']+)["\']', block, re.I) or re.search(r'alt=["\']([^"\']+)["\']', block, re.I)
            raw_title = self._clean(tm.group(1)) if tm else ""
            em = re.search(r'<span[^>]*class=["\'][^"\']*stitle["\'][^>]*>([\s\S]*?)</span>', block, re.I) or re.search(r"<span[^>]*>([\s\S]*?)</span>", block, re.I)
            raw_tag = self._clean(em.group(1)) if em else ""
            ep_num = 0
            mm = re.search(r"ep(\d+)", target_slug, re.I)
            if mm:
                ep_num = int(mm.group(1))
            else:
                mt = re.search(r"(\d+)", raw_tag)
                if mt:
                    ep_num = int(mt.group(1))
            sub_title = ""
            if raw_title:
                sub_clean = re.sub(r"^.*?第\s*\d+\s*集\s*", "", raw_title).strip()
                if sub_clean and sub_clean != raw_title:
                    sub_title = sub_clean
            label = ("第" + str(ep_num).zfill(2) + "集") if ep_num > 0 else (raw_tag or "正片")
            if sub_title:
                label += " · " + sub_title
            label = label.replace("$", "").replace("#", "")
            if href not in eps:
                eps[href] = {"order": ep_num, "label": label, "href": href}
                order.append(href)
        if not eps:
            for m in self.ALL_LINK_RE.finditer(html_text):
                href = m.group(1).strip()
                if not href.startswith("/tv/") or href in ("/tv/", "/tv/page-1.html") or "page-" in href:
                    continue
                target_slug = href.rstrip("/").split("/")[-1]
                if core and core in target_slug:
                    ep_num = 0
                    mm = re.search(r"ep(\d+)", target_slug, re.I)
                    if mm:
                        ep_num = int(mm.group(1))
                    label = ("第" + str(ep_num).zfill(2) + "集") if ep_num > 0 else "正片"
                    if href not in eps:
                        eps[href] = {"order": ep_num, "label": label, "href": href}
                        order.append(href)
        if vod_id not in eps:
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            slug = vod_id.rstrip("/").split("/")[-1]
            ms = re.search(r"(?:s(\d+))?e(?:p)?(\d+)", slug, re.I)
            self_order = int(ms.group(2)) if ms else 1
            eps[vod_id] = {"order": self_order, "label": "第" + str(self_order).zfill(2) + "集", "href": vod_id}
            order.insert(0, vod_id)
        return sorted(eps.values(), key=lambda x: x["order"])

    def _extract_recommendations(self, html_text, vod_id):
        recs = []
        seen = {vod_id, vod_id.rstrip("/")}
        scope = ""
        sb = re.search(r'<div[^>]+id=["\']MainContent_sidebar["\'][^>]*>([\s\S]*?)(?:<div id="copyright"|</div>\s*</div>\s*</div>)', html_text, re.I)
        if sb:
            scope = sb.group(1)
        else:
            ul = re.search(r'<ul[^>]+id=["\']recommlist["\'][^>]*>([\s\S]*?)</ul>', html_text, re.I)
            if ul:
                scope = ul.group(1)
        if not scope:
            return recs
        blocks = re.findall(r'<div[^>]+class=["\']RTMitem["\'][^>]*>([\s\S]*?)</div>\s*</li>', scope, re.I)
        if not blocks:
            blocks = re.findall(r'<div[^>]+class=["\']RTMitem["\'][^>]*>([\s\S]*?)</div>\s*</div>', scope, re.I)
        idx = 1
        for block in blocks:
            tm = re.search(r'<div[^>]+class=["\']title["\'][^>]*>[\s\S]*?<a[^>]+href=["\']([^"\']+)["\'][^>]*>[\s\S]*?<h2[^>]*>([\s\S]*?)</h2>', block, re.I)
            if not tm:
                tm = re.search(r'<a[^>]+href=["\']([^"\']+)["\'][^>]*title=["\']([^"\']+)["\']', block, re.I)
            if not tm:
                continue
            href = tm.group(1).strip()
            raw_title = self._clean(tm.group(2))
            if href in seen or not raw_title:
                continue
            tag_m = re.search(r'<div[^>]+class=["\']poster["\'][^>]*>[\s\S]*?<span[^>]*>([\s\S]*?)</span>', block, re.I)
            raw_tag = self._clean(tag_m.group(1)) if tag_m else ""
            clean_title = raw_title.replace("$", "_").replace("#", "_")
            if raw_tag:
                clean_title += " (" + raw_tag + ")"
            clean_title = clean_title[:24]
            recs.append({"name": "▶推荐" + str(idx).zfill(2) + " · " + clean_title, "href": href})
            seen.add(href)
            idx += 1
            if idx > 24:
                break
        return recs

    def homeContent(self, filter=False):
        return {"class": [{"type_id": cid, "type_name": name} for cid, name in self.CLASSES]}

    def homeVideoContent(self):
        html_text = self._fetch("/")
        return {"list": self._parse_cards(html_text)[:20]}

    def categoryContent(self, tid, pg, filter, extend):
        try:
            page = int(pg)
        except Exception:
            page = 1
        if page < 1:
            page = 1
        base_path = self.TAG_MAP.get(str(tid or "home"), "/tv/")
        if base_path == "/":
            url = self.host if page <= 1 else self.host + "/page-" + str(page) + ".html"
        else:
            clean_base = base_path.rstrip("/")
            url = (self.host + base_path) if page <= 1 else (self.host + clean_base + "/page-" + str(page) + ".html")
        html_text = self._fetch(url)
        items = self._parse_cards(html_text)
        return {"list": items, "page": page, "pagecount": page + 1 if items else 1, "limit": self.pageSize, "total": 0}

    def searchContent(self, key, quick, pg="1"):
        try:
            page = int(pg)
        except Exception:
            page = 1
        keyword = str(key or "").strip()
        if not keyword or page > 1:
            return {"list": [], "page": page, "pagecount": 1, "limit": self.pageSize, "total": 0}
        html_text = self._fetch(self.host + "/s?y=" + urllib.parse.quote(keyword, safe=""))
        items = self._parse_cards(html_text)
        return {"list": items, "page": page, "pagecount": 1, "limit": self.pageSize, "total": 0}

    def _banned(self, text):
        if "导演" in text:
            return True
        if "已为您解析汇聚" in text:
            return True
        if re.search(r"共\s*\d+\s*(集|首|部|个片段)", text):
            return True
        return False

    def _clean_desc(self, value):
        raw = str(value if value is not None else "")
        kept = []
        for line in re.split(r"[\r\n]+", raw):
            text = self._clean(line)
            if text and not self._banned(text):
                kept.append(text)
        text = re.sub(r"\s+", " ", " ".join(kept)).strip()
        if text == "暂无剧情介绍":
            return ""
        if self._banned(text):
            return ""
        return text

    def _summary_field(self, value):
        text = self._clean(value)
        text = text.replace("导演", "导·演")
        return re.sub(r"\s+", " ", text).strip()

    def _structured_body(self, parts):
        clean_parts = []
        for part in parts:
            text = self._summary_field(part)
            if text:
                clean_parts.append(text)
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        while clean_parts:
            body = " · ".join(clean_parts)
            if not self._banned(body):
                return body
            clean_parts = clean_parts[:-1]
        return ""

    def _brand_block(self):
        rule = ""
        for _ in range(28):
            rule += "━"
        return [
            "🦋 蝴蝶影视交流群: @tvshare23",
            "当前主站: %s" % self.host,
            rule
        ]

    def _detail(self, video_id):
        vod_id = str(video_id or "").split("@@@")[0].strip()
        if not vod_id:
            raise ValueError("empty video id")
        url = vod_id if vod_id.startswith("http") else self.host + ("" if vod_id.startswith("/") else "/") + vod_id
        html_text = self._fetch(url)
        if not html_text:
            raise RuntimeError("详情请求失败")
        h1 = re.search(r"<h1[^>]*>([\s\S]*?)</h1>", html_text, re.I)
        vod_name = self._clean(h1.group(1)) if h1 else self._slug_name(vod_id)
        dm = re.search(r'<div[^>]*id=["\'](?:poster|cover|pic)["\'][^>]*>([\s\S]*?)</div>', html_text, re.I)
        vod_pic = self._extract_image(dm.group(1) if dm else html_text[:3000], vod_id)
        if not vod_pic:
            vod_pic = self.host + vod_id.rstrip("/") + "/poster_nail.jpg"
        desc_m = re.search(r'<meta[^>]*name=["\']description["\'][^>]*content=["\']([^"\']+)["\']', html_text, re.I)
        desc = self._clean_desc(desc_m.group(1) if desc_m else "")
        episodes = self._extract_episodes(html_text, vod_id)
        recs = self._extract_recommendations(html_text, vod_id)
        froms = []
        play_urls = []
        if episodes:
            froms.append("4K专线")
            play_urls.append("#".join(ep["label"] + "$" + json.dumps({"playPath": ep["href"]}, ensure_ascii=False) for ep in episodes))
        if recs:
            froms.append("相关推荐")
            play_urls.append("#".join(rec["name"] + "$" + json.dumps({"playPath": rec["href"]}, ensure_ascii=False) for rec in recs))
        lines = self._brand_block()
        if desc:
            lines.append(desc)
        else:
            parts = ["标题：%s" % vod_name]
            parts.append("分类：超清4K")
            parts.append("片源：4K专线")
            parts.append("编号：%s" % vod_id)
            rec_names = []
            for rec in recs[:6]:
                name = re.sub(r"^▶推荐\d+\s*·\s*", "", rec["name"])
                name = re.sub(r"\s*\([^)]*\)$", "", name).strip()
                if name:
                    rec_names.append(name)
            if rec_names:
                parts.append("相关推荐：%s" % "、".join(rec_names))
            body = self._structured_body(parts)
            if body:
                lines.append(body)
        remark_meta = ("全" + str(len(episodes)) + "集") if len(episodes) > 1 else "4K超清"
        vod = {
            "vod_id": vod_id,
            "vod_name": vod_name,
            "vod_pic": vod_pic,
            "vod_bg": vod_pic,
            "vod_background": vod_pic,
            "vod_banner": vod_pic,
            "vod_remarks": format_remarks("蝴蝶影视", remark_meta),
            "vod_actor": "🦋 TG群: @tvshare23",
            "vod_director": "🦋 蝴蝶影视",
            "vod_content": "\n".join(lines),
            "vod_class": "超清4K",
        }
        if froms:
            vod["vod_play_from"] = "$$$".join(froms)
            vod["vod_play_url"] = "$$$".join(play_urls)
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
        raw = str(id or "").strip()
        if "@@@" in raw:
            raw = raw.split("@@@")[0].strip()
        play_path = raw
        try:
            data = json.loads(raw)
            if isinstance(data, dict):
                play_path = str(data.get("playPath") or "").strip()
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        except Exception:
            pass
        target = play_path if play_path.startswith("http") else self.host + ("" if play_path.startswith("/") else "/") + play_path
        headers = {"User-Agent": self.UA, "Referer": target}
        html_text = self._fetch(target)
        play_url = ""
        sm = re.search(r'<source[^>]*src=["\']([^"\']+\.m3u8)["\']', html_text, re.I)
        if sm:
            play_url = sm.group(1).strip()
        else:
            mm = re.search(r'["\'](https?://[^"\']+\.m3u8)["\']', html_text, re.I)
            if mm:
                play_url = mm.group(1).strip()
        if play_url.startswith("/"):
            play_url = self.host + play_url
        if not play_url:
            play_url = target
        result = {"parse": 0, "playUrl": "", "url": play_url, "header": headers}
        low = play_url.lower()
        if ".m3u8" not in low and ".mp4" not in low and ".flv" not in low and ".ts" not in low:
            result["format"] = "hls"
        return result

    def isVideoFormat(self, url):
        return False

    def manualVideoCheck(self):
        return False

    def destroy(self):
        self.options = {}
        return None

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
