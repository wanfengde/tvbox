# 饭搭子影视 FongMi 爬虫 v1.1.0（Rocky，2026-12-02）
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
import re
import json
import gzip
import zlib
import urllib.parse

from base.spider import Spider as BaseSpider

TIMEOUT_MS = 8000
PAGE_SIZE = 12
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
        self.siteName = "饭搭子影视"
        self.siteUrl = "https://fdzys.com"
        self.brandName = "蝴蝶影视"
        self.brandActor = "🦋 TG群: @tvshare23"
        self.brandDirector = "🦋 蝴蝶影视"
        self.lineName = "🦋 蝴蝶专线"
        self.posterRatio = 0.67
        self._ua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
        self.options = {}
        self.typeNames = {
            "movie": "电影",
            "tv": "电视剧",
            "dongman": "动漫",
            "zongyi": "综艺",
            "tiyu": "体育",
            "duanju": "短剧",
            "meiju": "美剧"
        }
        self.categories = [
            ("1", "电影"),
            ("2", "电视剧"),
            ("3", "动漫"),
            ("4", "综艺"),
            ("5", "体育"),
            ("43", "美剧"),
            ("46", "短剧")
        ]
        self.subs = {
            "1": [
                ("6", "动作"),
                ("7", "喜剧"),
                ("8", "爱情"),
                ("9", "科幻"),
                ("10", "恐怖片"),
                ("11", "剧情"),
                ("12", "战争")
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            ],
            "2": [
                ("13", "国产剧"),
                ("14", "欧美剧"),
                ("15", "日本剧"),
                ("16", "韩国剧")
            ],
            "3": [
                ("20", "国漫"),
                ("21", "日韩"),
                ("22", "欧美"),
                ("23", "港台"),
                ("24", "海外")
            ],
            "4": [
                ("25", "大陆"),
                ("26", "港台"),
                ("27", "日韩"),
                ("28", "欧美")
            ],
            "5": [
                ("29", "足球"),
                ("30", "篮球"),
                ("31", "网球"),
                ("32", "斯诺克")
            ]
        }
        self.blockRe = re.compile(r'<div class="myui-vodbox-content">([\s\S]*?)</div>\s*</div>')
        self.vidRe = re.compile(r"^/(movie|tv|dongman|zongyi|tiyu|duanju|meiju)/([^/]+)$")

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
        path = urllib.parse.urlsplit(str(url or "")).path.lower()
        return path.endswith((".m3u8", ".mp4", ".flv", ".ts", ".mkv", ".mpd"))

    def manualVideoCheck(self):
        return False

    def destroy(self):
        self.options = {}
        return None

    def _unwrap(self, raw):
        if not raw:
            return ""
        t = str(raw).strip()
        if len(t) >= 2 and t[0] == '"' and t[-1] == '"':
            try:
                dec = json.loads(t)
                if isinstance(dec, str) and dec:
                    return dec
            except Exception:
                t = t[1:-1]
        return t.replace('\\"', '"').replace("\\/", "/").replace("\\r\\n", "\n").replace("\\n", "\n").replace("\\t", " ")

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
        try:
            return raw.decode("utf-8")
        except Exception:
            return raw.decode("utf-8", errors="ignore")

    def _fetch_once(self, url, referer):
        headers = {"User-Agent": self._ua}
        if referer:
            headers["Referer"] = referer
        try:
            resp = self.net.req(url, {"headers": headers, "timeout": TIMEOUT_MS, "buffer": 3})
        except Exception:
            return 0, None
        if resp.get("error"):
            return 0, None
        code = int(resp.get("code") or 0)
        if code == 200:
            data = self._decode_body(resp)
            if data:
                return code, self._unwrap(data)
        return code, None

    def _fetch2(self, url, referer=None):
        full = url if str(url).startswith("http") else self.siteUrl + "/" + str(url).lstrip("/")
        ref = referer if referer is not None else (self.siteUrl + "/")
        code, text = self._fetch_once(full, ref)
        if text is None and full.startswith("https://"):
            fb_ref = ref
            if fb_ref and fb_ref.startswith("https://"):
                fb_ref = "http://" + fb_ref[8:]
            code, text = self._fetch_once("http://" + full[8:], fb_ref)
        return code, (text if text is not None else "")

    def _fetch(self, url, referer=None):
        return self._fetch2(url, referer)[1]

    def _decode_url_entities(self, s):
        return str(s or "").replace("&amp;", "&")

    def _decode_text_entities(self, s):
        t = str(s or "")
        t = t.replace("&amp;", "&").replace("&quot;", '"').replace("&#39;", "'").replace("&lt;", "<").replace("&gt;", ">")
        return t

    def _to_path(self, href):
        p = str(href or "").strip()
        if p.startswith("http://") or p.startswith("https://"):
            i = p.find("/", 8)
            p = p[i:] if i >= 0 else "/"
        return p

    def _abs(self, url):
        u = str(url or "").strip()
        if not u:
            return ""
        if u.startswith("http://") or u.startswith("https://"):
            return u
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        if u.startswith("//"):
            return "https:" + u
        if u.startswith("/"):
            return self.siteUrl + u
        return self.siteUrl + "/" + u

    def _path_info(self, path):
        p = str(path or "")
        q = p.find("?")
        if q >= 0:
            p = p[:q]
        if len(p) > 1 and p.endswith("/"):
            p = p[:-1]
        m = self.vidRe.match(p)
        if not m:
            return None
        return {"vid": m.group(1) + "/" + m.group(2), "type": m.group(1)}

    def _parse_cards(self, html_text):
        items = []
        seen = set()
        for m in self.blockRe.finditer(str(html_text or "")):
            block = m.group(1)
            hm = re.search(r'<a[^>]+href="([^"]+)"', block)
            if not hm:
                continue
            path = self._decode_url_entities(self._to_path(hm.group(1)))
            info = self._path_info(path)
            if not info:
                continue
            vid = info["vid"]
            if vid in seen:
                continue
            pic_m = re.search(r'data-src="([^"]+)"', block) or re.search(r'data-original="([^"]+)"', block) or re.search(r'src="([^"]+)"', block)
            title_m = re.search(r'(?:alt|title)="([^"]+)"', block)
            if not pic_m or not title_m:
                continue
            pic = self._abs(self._decode_url_entities(pic_m.group(1)))
            title = self._decode_text_entities(title_m.group(1)).strip()
            if not title or not pic:
                continue
            tag_m = re.search(r'<div class="tag text-overflow">([^<]*)</div>', block)
            tag = tag_m.group(1).strip() if tag_m else ""
            year_m = re.search(r'<div class="right">\s*(20\d\d)\s*</div>', block)
            year = year_m.group(1) if year_m else ""
            seen.add(vid)
            items.append({
                "vod_id": vid,
                "vod_name": title,
                "vod_pic": pic,
                "vod_remarks": format_remarks(self.brandName, tag),
                "vod_year": year,
                "style": {"type": "rect", "ratio": self.posterRatio}
            })
        return items

    def _page_num(self, pg):
        try:
            page = int(pg)
        except Exception:
            page = 1
        return page if page >= 1 else 1

    def _empty(self, page):
        return {"list": [], "page": page, "pagecount": 1, "limit": PAGE_SIZE, "total": 0}

    def _list_result(self, items, page):
        if not items:
            return self._empty(page)
        pagecount = page + 1 if len(items) >= PAGE_SIZE else page
        return {"list": items, "page": page, "pagecount": pagecount, "limit": PAGE_SIZE, "total": 0}

    def homeContent(self, filter=False):
        classes = [{"type_id": cid, "type_name": name} for cid, name in self.categories]
        result = {"class": classes}
        if filter:
            filters = {}
            for cid, _name in self.categories:
                subs = self.subs.get(cid)
                if subs:
                    opts = [{"n": "全部", "v": ""}] + [{"n": n, "v": v} for v, n in subs]
                    filters[cid] = [{"key": "sub", "name": "分类", "init": "", "value": opts}]
            result["filters"] = filters
        return result

    def homeVideoContent(self):
        html_text = self._fetch(self.siteUrl + "/label/list_new/type_id/1/page/1")
        items = self._parse_cards(html_text)
        if not items:
            html2 = self._fetch(self.siteUrl + "/")
            items = self._parse_cards(html2)
        return {"list": items}

    def categoryContent(self, tid, pg, filter, extend):
        page = self._page_num(pg)
        ext = extend if isinstance(extend, dict) else {}
        label = str(tid or "1").strip()
        sub = ext.get("sub")
        if sub is not None:
            sub_s = str(sub).strip()
            if sub_s != "":
                label = sub_s
        if not re.fullmatch(r"\d+", label):
            label = "1"
        url = self.siteUrl + "/label/list_new/type_id/" + label + "/page/" + str(page)
        html_text = self._fetch(url)
        items = self._parse_cards(html_text)
        return self._list_result(items, page)

    def searchContent(self, key, quick, pg="1"):
        page = self._page_num(pg)
        keyword = str(key or "").strip()
        if not keyword:
            return self._empty(page)
        url = self.siteUrl + "/yu-" + urllib.parse.quote(keyword, safe="") + "-xianguan-de-yingpian-shippin-zhibo"
        if page > 1:
            url += "/page/" + str(page)
        html_text = self._fetch(url)
        items = self._parse_cards(html_text)
        return self._list_result(items, page)

    def _parse_jsonld(self, html_text):
        out = {"name": "", "desc": "", "poster": "", "actors": [], "year": "", "numericId": ""}
        for m in re.finditer(r'<script type="application/ld\+json">([\s\S]*?)</script>', html_text):
            try:
                data = json.loads(m.group(1))
            except Exception:
                data = None
            if not isinstance(data, dict) or data.get("@type") != "VideoObject":
                continue
            if data.get("name"):
                out["name"] = str(data["name"]).strip()
            if data.get("description"):
                out["desc"] = str(data["description"]).strip()
            if data.get("thumbnailUrl"):
                out["poster"] = str(data["thumbnailUrl"]).strip()
            a = data.get("actor")
            if a:
                lst = a if isinstance(a, list) else [a]
                for entry in lst:
                    if isinstance(entry, dict) and entry.get("name"):
                        n = str(entry["name"]).strip()
                        if n:
                            out["actors"].append(n)
            ident = str(data.get("identifier") or "")
            dash = ident.rfind("-")
            if dash >= 0:
                out["numericId"] = ident[dash + 1:]
            if data.get("uploadDate"):
                try:
                    num = float(data["uploadDate"])
                    if num > 0:
                        import datetime
                        out["year"] = str(datetime.datetime.utcfromtimestamp(num).year)
                except Exception:
                    pass
            break
        return out

    def _head_segment(self, html_text):
        ppos = html_text.find('id="playlist1"')
        return html_text[:ppos] if ppos > 0 else html_text[:120000]

    def _parse_head_genres(self, html_text):
        head = self._head_segment(html_text)
        tags = []
        for m in re.finditer(r'<a class="tag"[^>]*>([^<]+)</a>', head):
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            t = m.group(1).strip()
            if t and t not in tags:
                tags.append(t)
        return tags

    def _parse_head_status(self, html_text):
        head = self._head_segment(html_text)
        m = re.search(r">\s*(已完结|全集|连载中|更新至第?\d+集)\s*<", head)
        return m.group(1) if m else ""

    def _parse_playlists(self, html_text, vid):
        tabs = {}
        for m in re.finditer(r'<a[^>]+href="#(playlist\d+)"[^>]*>([^<]{1,30})', html_text):
            pid = m.group(1)
            name = m.group(2).strip()
            if not name:
                continue
            if not re.search(r"[\w一-鿿]", name):
                continue
            if "span" in name or "{" in name or "}" in name or "active-route" in name:
                continue
            tabs[pid] = name
        keys = sorted(tabs.keys(), key=lambda k: int(k.replace("playlist", "")))
        lines = []
        seen_lines = set()
        for pid in keys:
            start = html_text.find('id="' + pid + '"')
            if start < 0:
                continue
            nxt = html_text.find('id="playlist', start + 10)
            end = nxt if nxt > 0 else start + 120000
            seg = html_text[start:end]
            eps = []
            seen = set()
            for em in re.finditer(r'<a[^>]+href="([^"]+)"[^>]*>([^<]{1,30})</a>', seg):
                href = self._decode_url_entities(self._to_path(em.group(1)))
                ename = em.group(2).strip()
                if not ename:
                    continue
                if not href.startswith("/" + vid + "/"):
                    continue
                if href in seen:
                    continue
                seen.add(href)
                ename = ename.replace("$", "").replace("#", "").strip()
                if not ename:
                    ename = "正片"
                eps.append({"name": ename, "path": href})
            if eps:
                key = "".join(e["path"] + "|" for e in eps)
                if key in seen_lines:
                    continue
                seen_lines.add(key)
                lines.append({"name": tabs[pid], "episodes": eps})
        return lines

    def _parse_related(self, html_text, self_vid):
        start = html_text.find("同演员推荐")
        if start < 0:
            return []
        end = html_text.find("今日播放飙升", start)
        if end < 0:
            end = start + 60000
        seg = html_text[start:end]
        related = []
        seen = set()
        for m in self.blockRe.finditer(seg):
            block = m.group(1)
            hm = re.search(r'<a[^>]+href="([^"]+)"', block)
            if not hm:
                continue
            path = self._decode_url_entities(self._to_path(hm.group(1)))
            info = self._path_info(path)
            if not info:
                continue
            if info["vid"] == self_vid or info["vid"] in seen:
                continue
            tm = re.search(r'(?:alt|title)="([^"]+)"', block)
            title = self._decode_text_entities(tm.group(1)).strip() if tm else ""
            if not title:
                continue
            seen.add(info["vid"])
            related.append({"url": self._abs(hm.group(1)), "title": title, "vid": info["vid"]})
        return related[:12]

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

    def _detail(self, video_id):
        vid = str(video_id or "").strip().strip("/")
        if not vid or "/" not in vid:
            raise ValueError("未找到该视频")
        detail_url = self.siteUrl + "/" + vid
        code, html_text = self._fetch2(detail_url)
        title_m = re.search(r"<title>([\s\S]*?)</title>", html_text or "", re.I)
        page_title = title_m.group(1).strip() if title_m else ""
        if code == 404 or "404页面" in page_title:
            raise ValueError("未找到该视频")
        if not html_text:
            raise RuntimeError("饭搭子影视详情请求失败")
        meta = self._parse_jsonld(html_text)
        if not meta["name"]:
            hm = re.search(r"<h1[^>]*>([\s\S]*?)</h1>", html_text, re.I)
            if hm:
                meta["name"] = re.sub(r"<[^>]+>", "", hm.group(1)).strip()
        if not meta["name"]:
            raise RuntimeError("饭搭子影视详情页无标题，接口异常")
        if not meta["poster"]:
            pm = re.search(r'data-src="([^"]+)"', html_text) or re.search(r'data-original="([^"]+)"', html_text) or re.search(r'src="([^"]+)"', html_text)
            if pm:
                meta["poster"] = pm.group(1)
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        poster = self._abs(meta["poster"])
        vtype = vid.split("/")[0]
        type_name = self.typeNames.get(vtype, "")
        genres = self._parse_head_genres(html_text)
        if not genres and type_name:
            genres = [type_name]
        status_text = self._parse_head_status(html_text)
        lines = self._parse_playlists(html_text, vid)
        related = self._parse_related(html_text, vid)
        froms = []
        play_urls = []
        play_froms = []
        for i, line in enumerate(lines):
            eps = []
            for ep in line["episodes"]:
                clean = ep["name"].replace("$", "").replace("#", "").strip() or "正片"
                eps.append(clean + "$" + json.dumps({"kind": "play", "path": ep["path"]}, ensure_ascii=False))
            if eps:
                lname = self.lineName if i == 0 else "🦋 备用线路" + str(i + 1)
                froms.append(lname)
                play_froms.append(lname)
                play_urls.append("#".join(eps))
        if not play_urls:
            raise RuntimeError("饭搭子影视详情页无选集，接口异常")
        related_titles = [r["title"] for r in related]
        if related:
            rel_eps = []
            for rit in related:
                clean = rit["title"].replace("$", "").replace("#", "").strip()
                if clean:
                    rel_eps.append(clean + "$" + json.dumps({"kind": "related", "url": rit["url"], "title": rit["title"]}, ensure_ascii=False))
            if rel_eps:
                froms.append("相关推荐")
                play_urls.append("#".join(rel_eps))
        parts = ["标题：%s" % meta["name"]]
        if type_name:
            parts.append("分类：%s" % type_name)
        parts.append("片源：%s" % ("、".join(play_froms) if play_froms else self.lineName))
        parts.append("编号：%s" % (meta["numericId"] or vid))
        if related_titles:
            names = [self._summary_field(t) for t in related_titles[:6]]
            names = [n for n in names if n]
            if names:
                parts.append("相关推荐：%s" % "、".join(names))
        vod = {
            "vod_id": vid,
            "vod_name": meta["name"],
            "vod_pic": poster,
            "vod_bg": poster,
            "vod_background": poster,
            "vod_banner": poster,
            "vod_remarks": format_remarks(self.brandName, status_text),
            "vod_year": meta["year"] or "",
            "vod_class": "、".join(genres),
            "vod_actor": self.brandActor,
            "vod_director": self.brandDirector,
            "vod_content": self._content(meta["desc"], parts),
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

    def _brace_json(self, html_text, start):
        i = start
        depth = 0
        in_str = False
        esc = False
        while i < len(html_text):
            ch = html_text[i]
            if in_str:
                if esc:
                    esc = False
                elif ch == "\\":
                    esc = True
                elif ch == '"':
                    in_str = False
            else:
                if ch == '"':
                    in_str = True
                elif ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
                    if depth == 0:
                        return html_text[start:i + 1]
            i += 1
        return None

    def _detail_url_from_play_path(self, play_path):
        p = play_path[1:] if play_path.startswith("/") else play_path
        slash1 = p.find("/")
        if slash1 < 0:
            return self.siteUrl + "/" + p
        vtype = p[:slash1]
        rest = p[slash1 + 1:]
        slash2 = rest.find("/")
        slug = rest[:slash2] if slash2 >= 0 else rest
        return self.siteUrl + "/" + vtype + "/" + slug

    def _play_result(self, url, headers):
        path = urllib.parse.urlsplit(str(url or "")).path.lower()
        result = {"parse": 0, "url": url, "header": headers}
        if not path.endswith((".m3u8", ".mp4", ".flv", ".ts")):
            result["format"] = "hls"
        return result

    def _resolve_play_url(self, url, play_page_url):
        headers = {"User-Agent": self._ua, "Referer": play_page_url}
        path = urllib.parse.urlsplit(str(url or "")).path.lower()
        if path.endswith((".m3u8", ".mp4", ".flv", ".ts")):
            return self._play_result(url, headers)
        if "/share/" in url:
            share_html = self._fetch(url, referer=play_page_url)
            if share_html:
                mm = re.search(r'var\s+main\s*=\s*"([^"]+\.m3u8[^"]*)"', share_html)
                if mm:
                    media = self._decode_url_entities(mm.group(1).replace("\\/", "/"))
                    if not media.startswith("http"):
                        media = urllib.parse.urljoin(url, media)
                    return self._play_result(media, headers)
            return {"parse": 1, "playUrl": "", "url": url, "header": headers}
        return {"parse": 1, "playUrl": "", "url": url, "header": headers}

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        kind = ""
        play_path = ""
        related_url = ""
        try:
            data = json.loads(id)
            if isinstance(data, dict):
                kind = str(data.get("kind") or "")
                play_path = str(data.get("path") or "")
                related_url = str(data.get("url") or "")
        except Exception:
            pass
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        headers = {"User-Agent": self._ua, "Referer": self.siteUrl + "/"}
        if kind == "related":
            if not related_url:
                return {"parse": 1, "playUrl": "", "url": self.siteUrl + "/", "header": headers}
            rhtml = self._fetch(related_url)
            if not rhtml:
                return {"parse": 1, "playUrl": "", "url": related_url, "header": headers}
            rvid = related_url[len(self.siteUrl):] if related_url.startswith(self.siteUrl) else related_url
            rvid = rvid.lstrip("/")
            q = rvid.find("?")
            if q >= 0:
                rvid = rvid[:q]
            rlines = self._parse_playlists(rhtml, rvid)
            if not rlines or not rlines[0]["episodes"]:
                return {"parse": 1, "playUrl": "", "url": related_url, "header": headers}
            play_path = rlines[0]["episodes"][0]["path"]
        else:
            play_path = self._decode_url_entities(self._to_path(str(play_path or id or "")))
        if not play_path:
            return {"parse": 1, "playUrl": "", "url": self.siteUrl + "/", "header": headers}
        if not play_path.startswith("/"):
            play_path = "/" + play_path
        play_page_url = self.siteUrl + play_path
        ref_detail = self._detail_url_from_play_path(play_path)
        html_text = self._fetch(play_page_url, referer=ref_detail)
        if not html_text:
            return {"parse": 1, "playUrl": "", "url": play_page_url, "header": {"User-Agent": self._ua, "Referer": play_page_url}}
        idx = html_text.find('{"flag":"play"')
        if idx < 0:
            return {"parse": 1, "playUrl": "", "url": play_page_url, "header": {"User-Agent": self._ua, "Referer": play_page_url}}
        raw = self._brace_json(html_text, idx)
        data2 = None
        if raw:
            try:
                data2 = json.loads(raw)
            except Exception:
                data2 = None
        if not data2:
            return {"parse": 1, "playUrl": "", "url": play_page_url, "header": {"User-Agent": self._ua, "Referer": play_page_url}}
        url = str(data2.get("url") or "").strip()
        if not url:
            return {"parse": 1, "playUrl": "", "url": play_page_url, "header": {"User-Agent": self._ua, "Referer": play_page_url}}
        url = self._decode_url_entities(url)
        encrypt = data2.get("encrypt")
        if encrypt is None:
            encrypt = 0
        path = urllib.parse.urlsplit(url).path.lower()
        if str(encrypt) != "0" and not path.endswith((".m3u8", ".mp4")):
            return {"parse": 1, "playUrl": "", "url": play_page_url, "header": {"User-Agent": self._ua, "Referer": play_page_url}}
        return self._resolve_play_url(url, play_page_url)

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
