# 电影人生 FongMi 爬虫 v1.1.0（Rocky，2026-12-02）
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
    def __init__(self):
        super(Spider, self).__init__()
        self.siteName = "电影人生"
        self.siteUrl = "https://dyrsvip.net"
        self.boxHost = "https://box.dyrs.com.de"
        self.brandName = "蝴蝶影视"
        self.brandActor = "🦋 TG群: @tvshare23"
        self.brandDirector = "🦋 蝴蝶影视"
        self.posterRatio = 0.67
        self._ua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        self.options = {}
        self.cats = [
            ("dianying", "电影", "/dianying.html", [
                "剧情", "喜剧", "动作", "爱情",
                "惊悚", "犯罪", "恐怖", "悬疑",
                "冒险", "奇幻", "科幻", "院线",
                "家庭", "历史", "战争", "纪录片",
                "古装", "音乐", "动画", "传记",
                "武侠", "运动", "西部", "短片"
            ]),
            ("dianshiju", "电视剧", "/dianshiju.html", [
                "剧情", "喜剧", "爱情", "犯罪",
                "悬疑", "家庭", "古装", "惊悚",
                "动作", "奇幻", "科幻", "都市",
                "历史", "战争", "冒险", "武侠",
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                "恐怖", "青春", "传记", "谍战",
                "情感", "纪录", "军旅", "时装"
            ]),
            ("zongyi", "综艺", "/zongyi.html", [
                "真人秀", "脱口秀", "国产综艺", "喜剧",
                "晚会", "综艺", "音乐", "纪录",
                "游戏", "生活", "港台综艺", "日韩综艺",
                "剧情", "文化", "相声", "情感",
                "悬疑", "欧美综艺", "美食", "竞技",
                "爱情", "犯罪", "家庭", "历史"
            ]),
            ("dongman", "动漫", "/dongman.html", [
                "动画", "冒险", "喜剧", "奇幻",
                "剧情", "科幻", "动作", "儿童",
                "悬疑", "都市", "家庭", "国漫",
                "日常", "爱情", "玄幻", "日漫",
                "音乐", "治愈", "短片", "古风",
                "犯罪", "武侠", "运动", "校园"
            ]),
            ("duanju", "短剧", "/duanju.html", [
                "AI漫剧", "短剧", "剧情", "爱情",
                "爽文", "古装", "短片", "悬疑",
                "喜剧", "奇幻", "都市", "玄幻",
                "犯罪", "家庭", "穿越", "惊悚",
                "武侠", "科幻", "动作", "冒险",
                "恐怖", "青春", "历史", "动画",
                "战争"
            ])
        ]
        self.sortOpts = [
            ("", "默认"),
            ("play_hot", "热度"),
            ("group_douban", "豆瓣评分")
        ]
        self.yearOpts = [
            "2026", "2025", "2024", "2023",
            "2022", "2021", "2020", "2020年代",
            "2010年代", "2000年代", "90年代", "80年代",
            "70年代", "60年代", "50年代", "更早"
        ]
        self.cardRe = re.compile(r'<a[^>]*title="([^"]+)"[^>]*data-url="\/(tv|movie)\/([0-9a-f]+)\/(\d+)\.html"[^>]*>([\s\S]*?)</a>')
        self.apiRe = re.compile(r"\\/api\\/m3u8\?origin=([^\\]+)\\u0026url=([0-9a-f]{24})")
        self.tabRe = re.compile(r'data-origin="([^"]+)" id="[^"]*Tab">\s*[^<]*?<span[^>]*>(\d+)</span>')
        self.btnRe = re.compile(r'<a[^>]*href="(\/[^"]*?origin=([^"&]+)&amp;p=(\d+))"[^>]*>\s*<button[^>]*>\s*([^<]+?)\s*</button>')
        self.countRe = re.compile(r"共\s*\d+\s*(集|首|部|个|条|话|片段)")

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
        return False

    def manualVideoCheck(self):
        return False

    def destroy(self):
        self.options = {}
        return None

    def _domain(self):
        h = re.sub(r"^https?://", "", self.siteUrl)
        return h.split("/")[0]

    def _decode_entities(self, s):
        t = str(s or "")
        return t.replace("&amp;", "&").replace("&quot;", '"').replace("&#39;", "'").replace("&lt;", "<").replace("&gt;", ">").replace("&nbsp;", " ")

    def _clean(self, s):
        return re.sub(r"\s+", " ", self._decode_entities(s)).strip()

    def _poster_url(self, hash_):
        return self.siteUrl + "/img/id/" + hash_ + ".jpg?host=" + self._domain()

    def _box_url(self, origin, url_hash):
        return self.boxHost + "/api/super?id=" + url_hash + "&origin=" + urllib.parse.quote(str(origin), safe="")

    def _decode_body(self, resp):
        raw = resp.get("content") or b""
        if isinstance(raw, str):
            return raw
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
                return None
        elif enc == "deflate":
            try:
                raw = zlib.decompress(raw)
            except Exception:
                try:
                    raw = zlib.decompress(raw, -zlib.MAX_WBITS)
                except Exception:
                    return None
        return raw.decode("utf-8", "replace")

    def _fetch(self, path):
        url = path if str(path).startswith("http") else self.siteUrl + ("" if str(path).startswith("/") else "/") + str(path)
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        headers = {
            "User-Agent": self._ua,
            "Referer": self.siteUrl + "/",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9"
        }
        for _i in range(8):
            try:
                resp = self.net.req(url, {"headers": headers, "timeout": TIMEOUT_MS, "buffer": 3})
            except Exception:
                continue
            if resp.get("error"):
                continue
            try:
                code = int(resp.get("code", 0))
            except Exception:
                continue
            text = self._decode_body(resp)
            if text is None:
                continue
            if code == 429 or "正在检测" in text:
                continue
            if code >= 400:
                return ""
            return text
        return ""

    def _parse_cards(self, html_text):
        items = []
        seen = set()
        for m in self.cardRe.finditer(str(html_text or "")):
            title = self._clean(m.group(1))
            kind = m.group(2)
            hash_ = m.group(3)
            num_id = m.group(4)
            block = m.group(5)
            if not title or num_id in seen:
                continue
            seen.add(num_id)
            pm = re.search(r'data-src="\/img\/id\/([0-9a-f]+)\.jpg[^"]*"', block)
            poster = self._poster_url(pm.group(1)) if pm else self._poster_url(hash_)
            bm = re.search(r"bg-\[#409EFF\]\/90[^>]*>\s*([^<]*?)\s*</div>", block)
            status = self._clean(bm.group(1)) if bm else ""
            items.append({
                "vod_id": kind + "/" + hash_ + "/" + num_id,
                "vod_name": title,
                "vod_pic": poster,
                "vod_remarks": format_remarks(self.brandName, status),
                "style": {"type": "rect", "ratio": self.posterRatio}
            })
        return items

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

    def _list_result(self, items, page):
        if not items:
            return self._empty(page)
        return {"list": items, "page": page, "pagecount": page + 1, "limit": PAGE_SIZE, "total": 0}

    def homeContent(self, filter):
        classes = [{"type_id": cid, "type_name": name} for cid, name, _p, _c in self.cats]
        result = {"class": classes}
        if filter:
            filters = {}
            for cid, _name, _p, classes_list in self.cats:
                class_opts = [{"n": "全部", "v": ""}] + [{"n": c, "v": c} for c in classes_list]
                sort_opts = [{"n": n, "v": v} for v, n in self.sortOpts]
                year_opts = [{"n": "全部", "v": ""}] + [{"n": y, "v": y} for y in self.yearOpts]
                filters[cid] = [
                    {"key": "class", "name": "类型", "init": "", "value": class_opts},
                    {"key": "sort", "name": "排序", "init": "", "value": sort_opts},
                    {"key": "year", "name": "年代", "init": "", "value": year_opts}
                ]
            result["filters"] = filters
        return result

    def homeVideoContent(self):
        domain = self._domain()
        html_text = self._fetch("/?host=" + domain)
        items = self._parse_cards(html_text)
        if not items:
            html2 = self._fetch("/dianying.html?host=" + domain)
            items = self._parse_cards(html2)
        return {"list": items[:30]}

    def categoryContent(self, tid, pg, filter, extend):
        page = self._page_num(pg)
        cat = None
        for c in self.cats:
            if c[0] == tid:
                cat = c
                break
        if cat is None:
            cat = self.cats[0]
        ext = extend if isinstance(extend, dict) else {}
        q = "?host=" + self._domain() + "&page=" + str(page - 1)
        if ext.get("class"):
            q += "&class=" + urllib.parse.quote(str(ext["class"]), safe="")
        if ext.get("sort"):
            q += "&sort_field=" + urllib.parse.quote(str(ext["sort"]), safe="")
        if ext.get("year"):
            q += "&year=" + urllib.parse.quote(str(ext["year"]), safe="")
        html_text = self._fetch(cat[2] + q)
        items = self._parse_cards(html_text)
        return self._list_result(items, page)

    def searchContent(self, key, quick, pg="1"):
        page = self._page_num(pg)
        keyword = str(key or "")
        if not keyword:
            return self._empty(page)
        url = "/s.html?host=" + self._domain() + "&name=" + urllib.parse.quote(keyword, safe="") + "&page=" + str(page - 1)
        html_text = self._fetch(url)
        items = self._parse_cards(html_text)
        return self._list_result(items, page)

    def _parse_jsonld(self, html_text):
        m = re.search(r'<script type="application/ld\+json">([\s\S]*?)</script>', html_text)
        if not m:
            return {}
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        try:
            data = json.loads(m.group(1))
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    def _parse_episodes(self, html_text):
        titles = [self._clean(m.group(1)) for m in re.finditer(r'data-title="([^"]+)"', html_text)]
        urls = []
        for m in self.apiRe.finditer(html_text):
            org = urllib.parse.unquote(m.group(1))
            urls.append({"origin": org, "url": m.group(2), "play": ""})
        if not titles:
            seen_idx = set()
            for m in self.btnRe.finditer(html_text):
                idx = int(m.group(3))
                if idx in seen_idx:
                    continue
                seen_idx.add(idx)
                bo = urllib.parse.unquote(m.group(2))
                titles.append(self._clean(m.group(4)))
                urls.append({"origin": bo, "url": "", "play": m.group(1).replace("&amp;", "&")})
        eps = []
        n = min(len(titles), len(urls))
        for i in range(n):
            eps.append({"name": titles[i], "origin": urls[i]["origin"], "url": urls[i]["url"], "play": urls[i]["play"]})
        return eps

    def _brand_block(self):
        rule = ""
        for _ in range(28):
            rule += "━"
        return [
            "🦋 蝴蝶影视交流群: @tvshare23",
            "当前主站: %s" % self.siteUrl,
            rule
        ]

    def _summary_banned(self, text):
        t = str(text or "")
        if "导演" in t:
            return True
        if "解析汇聚" in t:
            return True
        if self.countRe.search(t):
            return True
        return False

    def _purify_intro(self, desc):
        kept = []
        for raw_line in str(desc or "").splitlines():
            text = self._decode_entities(str(raw_line or ""))
            text = re.sub(r"<[^>]+>", " ", text)
            clean = re.sub(r"\s+", " ", text).strip()
            if clean and not self._summary_banned(clean):
                kept.append(clean)
        body = re.sub(r"\s+", " ", " ".join(kept)).strip()
        if body and self._summary_banned(body):
            return ""
        return body

    def _summary_field(self, value):
        text = re.sub(r"\s+", " ", str(value or "")).strip()
        return text.replace("导演", "导·演")

    def _structured_body(self, title, genres, froms, item_id, related_names):
        parts = []
        title_f = self._summary_field(title)
        if title_f:
            parts.append("标题：" + title_f)
        if genres:
            cat_f = self._summary_field("、".join(genres))
            if cat_f:
                parts.append("分类：" + cat_f)
        src_f = self._summary_field("、".join(froms))
        if src_f:
            parts.append("片源：" + src_f)
        code_f = self._summary_field(item_id)
        if code_f:
            parts.append("编号：" + code_f)
        names = []
        for rn in related_names or []:
            nf = self._summary_field(rn)
            if nf and not self._summary_banned(nf):
                names.append(nf)
            if len(names) >= 6:
                break
        if names:
            parts.append("相关推荐：" + "、".join(names))
        while parts and self._summary_banned(" · ".join(parts)):
            removed = False
            for i in range(len(parts)):
                if self._summary_banned(parts[i]):
                    del parts[i]
                    removed = True
                    break
            if not removed:
                parts.pop()
        return " · ".join(parts)

    def _build_content(self, desc, title, genres, froms, item_id, related_names):
        lines = self._brand_block()
        body = self._purify_intro(desc)
        if not body:
            body = self._structured_body(title, genres, froms, item_id, related_names)
        if body:
            lines.append(body)
        return "\n".join(lines)

    def _detail(self, video_id):
        vid = str(video_id or "").strip().strip("/")
        parts = vid.split("/")
        if len(parts) != 3:
            raise ValueError("影片标识无效")
        kind, hash_, item_id = parts
        if kind not in ("tv", "movie") or not hash_ or not item_id:
            raise ValueError("影片标识无效")
        domain = self._domain()
        path = "/" + kind + "/" + hash_ + "-" + item_id + ".html?host=" + domain
        html_text = self._fetch(path)
        if not html_text:
            raise RuntimeError("详情页加载失败，请稍后重试")
        ld = self._parse_jsonld(html_text)
        title = self._clean(ld.get("name") or "")
        media_type = "movie" if ld.get("@type") == "Movie" else "tv"
        genres = []
        g = ld.get("genre")
        if g:
            garr = g if isinstance(g, list) else [g]
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            genres = [str(x) for x in garr]
        tabs = []
        for m in self.tabRe.finditer(html_text):
            tabs.append({"origin": m.group(1), "count": int(m.group(2))})
        if not tabs:
            tabs = [{"origin": "超级线路", "count": 0}]
        eps = self._parse_episodes(html_text)
        default_count = len(eps)
        sources = []
        for tab in tabs:
            org = tab["origin"]
            lst = None
            if tab["count"] == default_count:
                lst = [{"name": e["name"], "origin": org, "url": e["url"], "play": e["play"]} for e in eps]
            else:
                vpath = "/" + kind + "/" + hash_ + "-" + item_id + ".html?host=" + domain + "&origin=" + urllib.parse.quote(org, safe="")
                vhtml = self._fetch(vpath)
                if vhtml:
                    v = self._parse_episodes(vhtml)
                    if v:
                        lst = v
            if not lst:
                continue
            sources.append((org, lst))
        if not title:
            raise ValueError("未找到该视频")
        if not sources:
            raise RuntimeError("未找到播放线路")
        related = []
        ridx = html_text.find("其他人还喜欢")
        if ridx >= 0:
            related = self._parse_cards(html_text[ridx:])
        froms = []
        play_urls = []
        related_titles = []
        for si, (org, lst) in enumerate(sources):
            eps_out = []
            for ei, e in enumerate(lst):
                clean = e["name"].replace("$", "").replace("#", "").strip()
                if not clean:
                    clean = "第%s集" % (ei + 1)
                ref = {"origin": org, "url": e["url"]}
                if e["play"]:
                    ref["play"] = e["play"]
                eps_out.append(clean + "$" + json.dumps(ref, ensure_ascii=False))
            if si == 0:
                for r in related:
                    rk, rh, rid = r["vod_id"].split("/")
                    dpath = "/" + rk + "/" + rh + "-" + rid + ".html"
                    clean = r["vod_name"].replace("$", "").replace("#", "").strip()
                    if not clean:
                        continue
                    eps_out.append(clean + "$" + json.dumps({"detail": dpath}, ensure_ascii=False))
                    related_titles.append(r["vod_name"])
            froms.append(org)
            play_urls.append("#".join(eps_out))
        if media_type == "movie":
            status = eps[0]["name"] if eps else ""
        else:
            status = str(default_count) + "集"
        desc_raw = ld.get("description")
        desc_text = desc_raw if isinstance(desc_raw, str) else (str(desc_raw) if desc_raw else "")
        poster = self._poster_url(hash_)
        vod = {
            "vod_id": vid,
            "vod_name": title,
            "vod_pic": poster,
            "vod_bg": poster,
            "vod_background": poster,
            "vod_banner": poster,
            "vod_remarks": format_remarks(self.brandName, status),
            "vod_year": str(ld.get("year") or ""),
            "vod_class": "、".join(genres),
            "vod_actor": self.brandActor,
            "vod_director": self.brandDirector,
            "vod_content": self._build_content(desc_text, title, genres, froms, item_id, related_titles),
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

    def _direct_result(self, url, headers):
        result = {"parse": 0, "playUrl": "", "url": url, "header": headers}
        path = urlsplit(str(url or "")).path.lower()
        if not path.endswith((".m3u8", ".mp4", ".flv", ".ts")):
            result["format"] = "hls"
        return result

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        data = {}
        try:
            parsed = json.loads(id)
            if isinstance(parsed, dict):
                data = parsed
        except Exception:
            data = {}
        ua_only = {"User-Agent": self._ua}
        ua_ref = {"User-Agent": self._ua, "Referer": self.siteUrl + "/"}
        domain = self._domain()
        if data.get("detail"):
            dpath = str(data["detail"])
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            html_text = self._fetch(dpath + "?host=" + domain)
            if html_text:
                m = self.apiRe.search(html_text)
                if m:
                    org = urllib.parse.unquote(m.group(1))
                    return self._direct_result(self._box_url(org, m.group(2)), ua_only)
                pm = re.search(r'<link rel="preload" href="(https?://[^"]+\.m3u8)"', html_text)
                if pm:
                    return self._direct_result(pm.group(1), ua_ref)
            return {"parse": 1, "playUrl": "", "url": self.siteUrl + dpath, "header": ua_ref}
        if data.get("origin") and data.get("url"):
            return self._direct_result(self._box_url(str(data["origin"]), str(data["url"])), ua_only)
        if data.get("play"):
            ppath = str(data["play"])
            phtml = self._fetch(ppath)
            if phtml:
                pm = re.search(r"video_player_doc\s*=\s*\{[\s\S]*?aa:\s*JSON\.parse\('((?:[^'\\]|\\.)*)'\)", phtml)
                if pm:
                    doc = None
                    try:
                        raw = pm.group(1).replace("\\\\u0026", "\\u0026").replace("\\u0022", '"').replace("\\/", "/")
                        doc = json.loads(raw)
                    except Exception:
                        doc = None
                    if doc and doc.get("url"):
                        durl = str(doc["url"])
                        if durl.startswith("http"):
                            return self._direct_result(durl, ua_ref)
                        am = re.search(r"/api/m3u8\?origin=([^&]+)&url=([0-9a-f]{24})", durl)
                        if am:
                            aorg = urllib.parse.unquote(am.group(1))
                            return self._direct_result(self._box_url(aorg, am.group(2)), ua_only)
                pm2 = re.search(r'<link rel="preload" href="(https?://[^"]+\.m3u8)"', phtml)
                if pm2:
                    return self._direct_result(pm2.group(1), ua_ref)
            return {"parse": 1, "playUrl": "", "url": self.siteUrl + ppath, "header": ua_ref}
        return {"parse": 0, "playUrl": "", "url": "", "msg": "播放参数无效"}

    def action(self, action):
        return {"msg": "ok"}

    def liveContent(self, url=""):
        return ""

    def proxy(self, params):
        return [404, "text/plain; charset=utf-8", "Proxy not configured"]

# --- System Signature ---
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
