# 奇优影院 FongMi 爬虫 v1.1.0（Rocky，2026-12-02）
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
RELATED_CAP = 20


def format_remarks(brand="蝴蝶影视", meta=""):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    if clean_meta:
        return "%s | %s" % (brand, clean_meta)
    return brand


class Spider(BaseSpider):
    def __init__(self):
        super(Spider, self).__init__()
        self.siteName = "奇优影院"
        self.siteUrl = "https://www.qyvod.com"
        self.brandName = "蝴蝶影视"
        self.brandActor = "🦋 TG群: @tvshare23"
        self.brandDirector = "🦋 蝴蝶影视"
        self.lineName = "🦋 蝴蝶专线"
        self.posterRatio = 0.67
        self._ua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        self.options = {}
        self.meta_cache = {}
        self.fp_store = {}
        self.classTable = {
            "1": [
                ("", "全部"),
                ("动作", "动作片"),
                ("喜剧", "喜剧片"),
                ("爱情", "爱情片"),
                ("科幻", "科幻片"),
                ("恐怖", "恐怖片"),
                ("剧情", "剧情片"),
                ("战争", "战争片"),
                ("纪录", "纪录片"),
                ("动画", "动画片")
            ],
            "2": [
                ("", "全部"),
                ("国产", "国产剧"),
                ("香港", "香港剧"),
                ("台湾", "台湾剧"),
                ("日本", "日本剧"),
                ("韩国", "韩国剧"),
                ("欧美", "欧美剧"),
                ("海外", "海外剧"),
                ("短剧", "短剧")
            ],
            "3": [
                ("", "全部"),
                ("大陆", "大陆综艺"),
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                ("港台", "港台综艺"),
                ("日韩", "日韩综艺"),
                ("欧美", "欧美综艺")
            ],
            "4": [
                ("", "全部"),
                ("国产", "国产动漫"),
                ("日韩", "日韩动漫"),
                ("欧美", "欧美动漫"),
                ("港台", "港台动漫"),
                ("海外", "海外动漫")
            ],
            "5": [
                ("", "全部")
            ]
        }
        self.areas = [
            "",
            "大陆",
            "香港",
            "台湾",
            "美国",
            "韩国",
            "日本",
            "泰国",
            "新加坡",
            "印度",
            "英国",
            "法国",
            "加拿大",
            "西班牙",
            "俄罗斯",
            "其它"
        ]
        self.defs = [
            ("1", "电影"),
            ("2", "连续剧"),
            ("3", "综艺"),
            ("4", "动漫"),
            ("5", "理论片"),
            ("map", "最新更新"),
            ("rank", "热播排行")
        ]
        self.cardPrimaryRe = re.compile(r'<a[^>]+class=["\'][^"\']*(?:vodlist_thumb|ranklist_img|ranklist_thumb)[^"\']*["\'][\s\S]*?</a>', re.I)
        self.cardFallbackRe = re.compile(r'<a[^>]+href=["\']/qyvod/\d+\.html["\'][\s\S]*?</a>', re.I)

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
        self.meta_cache = {}
        self.fp_store = {}
        return None

    def isVideoFormat(self, url):
        path = urlsplit(str(url or "")).path.lower()
        return path.endswith((".m3u8", ".mpd", ".mp4", ".mkv", ".flv", ".ts", ".mp3", ".m4a", ".aac"))

    def manualVideoCheck(self):
        return False

    def destroy(self):
        self.options = {}
        self.meta_cache = {}
        self.fp_store = {}
        return None

    def _headers(self, referer=""):
        return {
            "User-Agent": self._ua,
            "Referer": referer if referer else (self.siteUrl + "/"),
            "Accept": "*/*",
            "Accept-Encoding": "gzip, deflate"
        }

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
                return ""
        elif enc == "deflate":
            try:
                raw = zlib.decompress(raw)
            except Exception:
                try:
                    raw = zlib.decompress(raw, -zlib.MAX_WBITS)
                except Exception:
                    return ""
        try:
            return raw.decode("utf-8")
        except Exception:
            return raw.decode("utf-8", errors="ignore")

    def _fetch(self, target_url, referer=""):
        if not target_url:
            return ""
        full = target_url if str(target_url).startswith("http") else self.siteUrl + "/" + str(target_url).lstrip("/")
        for attempt in range(2):
            try:
                resp = self.net.req(full, {"headers": self._headers(referer), "timeout": TIMEOUT_MS, "buffer": 3})
            except Exception:
                if attempt == 0:
                    continue
                return ""
            if resp.get("error"):
                if attempt == 0:
                    continue
                return ""
            if not 200 <= resp.get("code", 0) < 300:
                if attempt == 0:
                    continue
                return ""
            text = self._decode_body(resp)
            if not text and attempt == 0:
                continue
            return text
        return ""

    def _fetch_post_search(self, keyword):
        url = self.siteUrl + "/search.php"
        options = {
            "method": "POST",
            "postType": "form",
            "data": {"searchword": keyword},
            "headers": self._headers(),
            "timeout": TIMEOUT_MS,
            "buffer": 3
        }
        for attempt in range(2):
            try:
                resp = self.net.req(url, options)
            except Exception:
                if attempt == 0:
                    continue
                return ""
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            if resp.get("error"):
                if attempt == 0:
                    continue
                return ""
            if not 200 <= resp.get("code", 0) < 300:
                if attempt == 0:
                    continue
                return ""
            text = self._decode_body(resp)
            if not text and attempt == 0:
                continue
            return text
        return ""

    def _clean(self, raw):
        if not raw:
            return ""
        t = str(raw)
        t = re.sub(r"<[^>]+>", "", t)
        t = t.replace("&nbsp;", " ").replace("&amp;", "&").replace("&quot;", '"').replace("&#39;", "'").replace("&lt;", "<").replace("&gt;", ">")
        t = re.sub(r"[\r\n\t]+", " ", t)
        return re.sub(r"\s+", " ", t).strip()

    def _fix_pic(self, path):
        if not path:
            return ""
        p = str(path).strip()
        if p.startswith("//"):
            return "https:" + p
        if p.startswith("/"):
            return self.siteUrl + p
        return p

    def _parse_cards(self, html_text):
        text = str(html_text or "")
        blocks = self.cardPrimaryRe.findall(text)
        if not blocks:
            blocks = self.cardFallbackRe.findall(text)
        items = []
        seen = set()
        for blk in blocks:
            hm = re.search(r'href=["\'](/qyvod/\d+\.html)["\']', blk)
            if not hm:
                continue
            href = hm.group(1)
            if href in seen:
                continue
            seen.add(href)
            title = ""
            tm = re.search(r'title=["\']([^"\']+)["\']', blk)
            if tm:
                title = tm.group(1).strip()
            pic = ""
            pm = re.search(r'data-original=["\']([^"\']+)["\']', blk) or re.search(r'src=["\']([^"\']+)["\']', blk)
            if pm:
                pic = self._fix_pic(pm.group(1).strip())
            remark = ""
            rm = re.search(r'<span[^>]+class=["\'][^"\']*pic_text[^"\']*["\'][^>]*>([^<]+)</span>', blk)
            if rm:
                remark = rm.group(1).strip()
            if not title:
                pos = text.find(href)
                if pos >= 0:
                    sm = re.search(r'title=["\']([^"\']+)["\']', text[pos:pos + 200])
                    if sm:
                        title = sm.group(1).strip()
            if not title:
                continue
            items.append({
                "vod_id": href,
                "vod_name": title,
                "vod_pic": pic,
                "vod_remarks": format_remarks(self.brandName, remark),
                "style": {"type": "rect", "ratio": self.posterRatio}
            })
            self.meta_cache[href] = {"remark": remark}
        return items

    def _filter_rows(self, tid):
        rows = []
        cls = self.classTable.get(tid) or []
        if len(cls) > 1:
            rows.append({
                "key": "class",
                "name": "分类",
                "init": "",
                "value": [{"n": n, "v": v} for v, n in cls]
            })
        rows.append({
            "key": "area",
            "name": "地区",
            "init": "",
            "value": [{"n": (v if v else "全部"), "v": v} for v in self.areas]
        })
        years = [""] + [str(y) for y in range(2026, 2012, -1)]
        rows.append({
            "key": "year",
            "name": "年份",
            "init": "",
            "value": [{"n": (v if v else "全部"), "v": v} for v in years]
        })
        rows.append({
            "key": "by",
            "name": "排序",
            "init": "time",
            "value": [
                {"n": "按最新", "v": "time"},
                {"n": "按最热", "v": "hits"},
                {"n": "按评分", "v": "score"}
            ]
        })
        return rows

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

    def homeContent(self, filter):
        classes = [{"type_id": cid, "type_name": name} for cid, name in self.defs]
        result = {"class": classes}
        if filter:
            result["filters"] = {cid: self._filter_rows(cid) for cid, _name in self.defs if cid not in ("map", "rank")}
        return result

    def homeVideoContent(self):
        html_text = self._fetch(self.siteUrl + "/")
        items = self._parse_cards(html_text) if html_text else []
        return {"list": items[:PAGE_SIZE]}

    def categoryContent(self, tid, pg, filter, extend):
        page = self._page_num(pg)
        ext = extend if isinstance(extend, dict) else {}
        cls_val = str(ext.get("class") or "")
        area_val = str(ext.get("area") or "")
        year_val = str(ext.get("year") or "")
        by_val = str(ext.get("by") or "")
        cid = str(tid)
        if cid == "map":
            url = self.siteUrl + ("/qyshow/1--time---------.html" if page <= 1 else "/qyshow/1--time--------" + str(page) + "---.html")
        elif cid == "rank":
            url = self.siteUrl + ("/qyshow/1--hits---------.html" if page <= 1 else "/qyshow/1--hits--------" + str(page) + "---.html")
        else:
            has_sub = bool(cls_val or area_val or year_val or by_val or page > 1)
            if has_sub:
                url = self.siteUrl + "/qyshow/" + cid + "-" + quote(area_val, safe="") + "-" + by_val + "-" + quote(cls_val, safe="") + "-----" + str(page) + "---" + year_val + ".html"
            else:
                url = self.siteUrl + "/qylist/" + cid + ".html"
        html_text = self._fetch(url)
        items = self._parse_cards(html_text) if html_text else []
        cat_name = dict(self.defs).get(cid) or ""
        if cat_name:
            for it in items:
                entry = self.meta_cache.get(it["vod_id"]) or {}
                entry["catName"] = cat_name
                self.meta_cache[it["vod_id"]] = entry
        if not items:
            return self._empty(page)
        if page > 1:
            fp = items[0]["vod_id"] + "|" + items[-1]["vod_id"] + "|" + str(len(items))
            key = "qiyou_fp_" + cid + "_" + cls_val + "_" + area_val + "_" + year_val + "_" + by_val
            store = self.fp_store.setdefault(key, {})
            prev = store.get("p" + str(page - 1))
            mine = store.get("p" + str(page))
            if prev and prev == fp and mine != fp:
                return self._empty(page)
            store["p" + str(page)] = fp
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        return {"list": items, "page": page, "pagecount": page + 1, "limit": PAGE_SIZE, "total": 0}

    def searchContent(self, key, quick, pg="1"):
        page = self._page_num(pg)
        keyword = str(key or "")
        if page > 1 or not keyword:
            return self._empty(page)
        html_text = self._fetch_post_search(keyword)
        items = self._parse_cards(html_text) if html_text else []
        if not items:
            return self._empty(page)
        return {"list": items, "page": page, "pagecount": 1, "limit": PAGE_SIZE, "total": 0}

    def _row_anchors(self, html_text, label):
        values = []
        lm = re.search(re.escape(label) + r"[：:]\s*</span>", html_text)
        if not lm:
            return values
        start = lm.end()
        seg = html_text[start:start + 4000]
        cut = len(seg)
        for mark in ('<span class="split_line"', "</li>", '<li class="data"'):
            ix = seg.find(mark)
            if 0 <= ix < cut:
                cut = ix
        seg = seg[:cut]
        for am in re.finditer(r"<a[^>]*>([^<]+)</a>", seg, re.I):
            v = self._clean(am.group(1))
            if v:
                values.append(v)
        return values

    def _row_value(self, html_text, label):
        vals = self._row_anchors(html_text, label)
        return vals[0] if vals else ""

    def _synopsis(self, html_text):
        og = re.search(r'<meta[^>]+property=["\']og:description["\'][^>]+content=["\']([^"\']+)["\']', html_text)
        if og and og.group(1).strip():
            return self._clean(og.group(1))
        bm = re.search(r'<div[^>]+class=["\'][^"\']*content_desc[^"\']*["\'][^>]*>\s*<span>([\s\S]*?)</span>', html_text)
        if bm and bm.group(1).strip():
            return self._clean(bm.group(1))
        mm = re.search(r'<meta[^>]+name=["\']description["\'][^>]+content=["\']([^"\']+)["\']', html_text)
        if mm:
            raw = mm.group(1)
            marker = raw.find("剧情：")
            if marker < 0:
                marker = raw.find("剧情:")
            if marker >= 0:
                tail = self._clean(raw[marker + 3:])
                tail = re.sub(r"\.+$", "", tail)
                tail = re.sub(r"。+$", "。", tail)
                if tail:
                    return tail
        return ""

    def _banned(self, text):
        if "导演" in text:
            return True
        if "解析汇聚" in text:
            return True
        if re.search(r"共\s*\d+\s*(集|首|部|个|条|话|片段)", text):
            return True
        return False

    def _clean_desc(self, value):
        raw = re.sub(r"<br\s*/?>", "\n", str(value or ""), flags=re.I)
        kept = []
        for line in re.split(r"[\r\n]+", raw):
            text = self._clean(line)
            if text and not self._banned(text):
                kept.append(text)
        text = re.sub(r"\s+", " ", " ".join(kept)).strip()
        if text in ("暂无剧情简介", "暂无简介，敬请期待", "暂无简介"):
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
            if text and not self._banned(text):
                clean_parts.append(text)
        while clean_parts:
            body = " · ".join(clean_parts)
            if not self._banned(body):
                return body
            clean_parts = clean_parts[:-1]
        return ""

    def _brand_block(self):
        rule = ""
        for _i in range(28):
            rule += "━"
        return [
            "🦋 蝴蝶影视交流群: @tvshare23",
            "当前主站: %s" % self.siteUrl,
            rule
        ]

    def _play_sources(self, html_text, detail_path):
        sources = []
        blocks = re.findall(r'<ul[^>]+class=["\'][^"\']*(?:playlist|content_playlist)[^"\']*["\'][^>]*>([\s\S]*?)</ul>', html_text, re.I)
        if not blocks:
            blocks = re.findall(r'<ul[^>]+class=["\'][^"\']*clearfix[^"\']*["\'][^>]*>([\s\S]*?)</ul>', html_text, re.I)
        for b, body in enumerate(blocks):
            episodes = []
            for em in re.finditer(r'<a[^>]+href=["\']([^"\']*(?:qyplay|\.html)[^"\']*)["\'][^>]*>([\s\S]*?)</a>', body, re.I):
                ep_href = em.group(1)
                ep_name = self._clean(em.group(2))
                if not ep_name:
                    nm = re.search(r"-(\d+)-(\d+)\.html", ep_href)
                    ep_name = ("第" + nm.group(2) + "集") if nm else "正片"
                if "javascript" in ep_href or ep_href.startswith("#"):
                    continue
                if "qyplay" not in ep_href:
                    continue
                clean_name = ep_name.replace("$", "").replace("#", "").strip() or "正片"
                episodes.append(clean_name + "$" + json.dumps({"play": ep_href}, ensure_ascii=False))
            if episodes:
                sources.append(("播放线路 " + str(b + 1), episodes))
        if not sources:
            seen_qp = set()
            eps = []
            for qm in re.finditer(r'href=["\'](/qyplay/[^"\']+)["\']', html_text, re.I):
                qp = qm.group(1)
                if qp in seen_qp:
                    continue
                seen_qp.add(qp)
                eps.append("第" + str(len(eps) + 1) + "集$" + json.dumps({"play": qp}, ensure_ascii=False))
            if eps:
                sources.append(("默认线路", eps))
        if not sources:
            sources.append(("奇优播放", ["正片$" + json.dumps({"play": detail_path}, ensure_ascii=False)]))
        return sources

    def _related(self, html_text):
        idx = html_text.find("相关推荐")
        if idx < 0:
            idx = html_text.find("猜你喜欢")
        if idx < 0:
            return []
        seg = html_text[idx:idx + 30000]
        ulm = re.search(r"<ul[^>]*>([\s\S]*?)</ul>", seg, re.I)
        scope = ulm.group(0) if ulm else seg
        return self._parse_cards(scope)

    def _first_play_path(self, html_text):
        for _name, eps in self._play_sources(html_text, ""):
            for ep in eps:
                try:
                    val = json.loads(ep.split("$", 1)[1])
                except Exception:
                    continue
                play = str(val.get("play") or "")
                if "qyplay" in play:
                    return play
        return ""

    def _detail(self, video_id):
        path = str(video_id or "").strip()
        if not path:
            raise ValueError("empty video id")
        page_url = path if path.startswith("http") else self.siteUrl + "/" + path.lstrip("/")
        html_text = self._fetch(page_url)
        if not html_text:
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            raise RuntimeError("详情请求失败")
        title = ""
        h1 = re.search(r"<h1[^>]*>([^<]+)</h1>", html_text, re.I)
        if h1:
            title = self._clean(h1.group(1))
        if not title:
            tm = re.search(r"<title>《?(.*?)》?-", html_text, re.I)
            if tm:
                title = tm.group(1).strip()
        pic = ""
        ogp = re.search(r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']', html_text)
        if ogp:
            pic = ogp.group(1).strip()
        if not pic:
            dm = re.search(r'data-original=["\']([^"\']+)["\']', html_text) or re.search(r'src=["\']([^"\']+)["\']', html_text)
            if dm:
                pic = dm.group(1).strip()
        pic = self._fix_pic(pic)
        area = ""
        oga = re.search(r'<meta[^>]+property=["\']og:video:area["\'][^>]+content=["\']([^"\']+)["\']', html_text)
        if oga:
            area = oga.group(1).strip()
        if not area:
            area = self._row_value(html_text, "地区")
        year = ""
        ym = re.search(r"年份[：:]\s*</span>\s*(\d{4})", html_text)
        if not ym:
            ym = re.search(r"年份[：:]\s*</span>[\s\S]{0,160}?(\d{4})", html_text)
        if not ym:
            ym = re.search(r"(\d{4})", html_text)
        if ym:
            year = ym.group(1).strip()
        genres = self._row_anchors(html_text, "类型")
        cached = self.meta_cache.get(path) or {}
        status = ""
        sm = re.search(r"状态[：:]\s*</span>\s*<span[^>]*>([^<]+)</span>", html_text)
        if sm and sm.group(1).strip():
            status = format_remarks(self.brandName, sm.group(1))
        elif cached.get("remark"):
            status = format_remarks(self.brandName, cached["remark"])
        else:
            status = self.brandName
        desc = self._clean_desc(self._synopsis(html_text))
        sources = self._play_sources(html_text, path)
        related = self._related(html_text)
        related_titles = [r["vod_name"] for r in related]
        froms = []
        play_urls = []
        for idx, (_name, eps) in enumerate(sources):
            if idx == 0:
                froms.append(self.lineName)
            else:
                froms.append("线路%s" % (idx + 1))
            play_urls.append("#".join(eps))
        if related:
            rel_eps = []
            for rit in related[:RELATED_CAP]:
                clean = rit["vod_name"].replace("$", "").replace("#", "").strip()
                if clean:
                    rel_eps.append(clean + "$" + json.dumps({"related": rit["vod_id"]}, ensure_ascii=False))
            if rel_eps:
                froms.append("相关推荐")
                play_urls.append("#".join(rel_eps))
        content_lines = self._brand_block()
        if desc:
            content_lines.append(desc)
        else:
            parts = ["标题：%s" % title]
            cls_line = "、".join(genres) if genres else (cached.get("catName") or area)
            if cls_line:
                parts.append("分类：%s" % cls_line)
            parts.append("片源：%s" % self.siteName)
            idm = re.search(r"/qyvod/(\d+)\.html", path)
            if idm:
                parts.append("编号：%s" % idm.group(1))
            if related_titles:
                clean_names = []
                for rname in related_titles:
                    cname = self._summary_field(rname)
                    if cname and not self._banned(cname):
                        clean_names.append(cname)
                if clean_names:
                    parts.append("相关推荐：%s" % "、".join(clean_names[:6]))
            body = self._structured_body(parts)
            if body:
                content_lines.append(body)
        vod = {
            "vod_id": path,
            "vod_name": title,
            "vod_pic": pic,
            "vod_bg": pic,
            "vod_background": pic,
            "vod_banner": pic,
            "vod_remarks": status,
            "vod_year": year,
            "vod_class": "、".join(genres),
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

    def _resolve_url(self, raw, base):
        u = str(raw or "").strip()
        if not u:
            return ""
        if u.startswith("http://") or u.startswith("https://"):
            return u
        if u.startswith("//"):
            return "https:" + u
        om = re.match(r"^https?://[^/]+", str(base))
        origin = om.group(0) if om else ""
        if u.startswith("/"):
            return origin + u
        base_path = str(base)
        cut = base_path.rfind("/")
        if cut > 0:
            return base_path[:cut + 1] + u
        return origin + "/" + u

    def _direct_result(self, url, headers):
        path = urlsplit(str(url or "")).path.lower()
        if path.endswith((".m3u8", ".mp4", ".flv", ".ts", ".mkv", ".mpd")):
            return {"parse": 0, "url": url, "header": headers}
        if str(url).startswith("http") and not path.endswith(".html"):
            return {"parse": 0, "url": url, "header": headers, "format": "hls"}
        return None

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        play_path = ""
        related_path = ""
        try:
            data = json.loads(id)
            if isinstance(data, dict):
                play_path = str(data.get("play") or "").strip()
                related_path = str(data.get("related") or "").strip()
        except Exception:
            pass
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        if not play_path and not related_path:
            play_path = str(id or "").strip()
        site_headers = {
            "User-Agent": self._ua,
            "Referer": self.siteUrl + "/",
            "Origin": self.siteUrl
        }
        if related_path:
            rel_url = related_path if related_path.startswith("http") else self.siteUrl + "/" + related_path.lstrip("/")
            rel_html = self._fetch(rel_url)
            play_path = self._first_play_path(rel_html) if rel_html else ""
            if not play_path:
                return {"parse": 1, "playUrl": "", "url": rel_url, "header": site_headers}
        if not play_path:
            return {"parse": 1, "playUrl": "", "url": self.siteUrl + "/", "header": site_headers}
        full_url = play_path if play_path.startswith("http") else self.siteUrl + "/" + play_path.lstrip("/")
        om = re.match(r"^https?://[^/]+", full_url)
        origin = om.group(0) if om else self.siteUrl
        headers = {
            "User-Agent": self._ua,
            "Referer": full_url,
            "Origin": origin
        }
        html_text = self._fetch(full_url)
        if html_text:
            jm = re.search(r"var\s+player_aaaa\s*=\s*(\{[\s\S]*?\});?", html_text) or re.search(r"player_data\s*=\s*(\{[\s\S]*?\});?", html_text)
            if jm:
                try:
                    pobj = json.loads(jm.group(1))
                    real = str(pobj.get("url") or "")
                    if real:
                        direct = self._direct_result(real.replace("\\/", "/"), headers)
                        if direct is not None:
                            return direct
                except Exception:
                    pass
            m3 = re.search(r"https?://[^\s\"'<>]+\.m3u8[^\s\"'<>]*", html_text)
            if m3:
                direct = self._direct_result(m3.group(0), headers)
                if direct is not None:
                    return direct
            for im in re.finditer(r'<iframe[^>]+src=["\']([^"\']+)["\']', html_text, re.I):
                ifr_url = self._resolve_url(im.group(1), full_url)
                if not ifr_url:
                    continue
                ifr_html = self._fetch(ifr_url, referer=full_url)
                if ifr_html:
                    im3 = re.search(r"https?://[^\s\"'<>]+\.m3u8[^\s\"'<>]*", ifr_html)
                    if im3:
                        direct = self._direct_result(im3.group(0), headers)
                        if direct is not None:
                            return direct
        return {"parse": 1, "playUrl": "", "url": full_url, "header": headers}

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
