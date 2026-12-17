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
