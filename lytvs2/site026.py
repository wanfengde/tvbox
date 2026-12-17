# 咸鱼影视 FongMi 爬虫 v1.1.0（Rocky，2026-12-02）
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
import re
import json
import gzip
import zlib
import urllib.parse
from urllib.parse import quote, urlsplit

from base.spider import Spider as BaseSpider

TIMEOUT_MS = 8000
PAGE_SIZE = 21


def format_remarks(brand="蝴蝶影视", meta=""):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    if clean_meta:
        return "%s | %s" % (brand, clean_meta)
    return brand


class Spider(BaseSpider):
    def __init__(self):
        super(Spider, self).__init__()
        self.siteName = "咸鱼影视"
        self.siteUrl = "https://www.jxw888.cn"
        self.brandName = "蝴蝶影视"
        self.brandActor = "🦋 TG群: @tvshare23"
        self.brandDirector = "🦋 蝴蝶影视"
        self.lineName = "🦋 蝴蝶专线"
        self.posterRatio = 0.67
        self._ua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
        self.options = {}
        self.tops = [
            {"type_id": "1", "type_name": "电影片"},
            {"type_id": "2", "type_name": "连续剧"},
            {"type_id": "3", "type_name": "综艺片"},
            {"type_id": "4", "type_name": "动漫片"},
            {"type_id": "35", "type_name": "电影解说"},
            {"type_id": "36", "type_name": "体育"},
            {"type_id": "46", "type_name": "短剧"}
        ]
        self.subMap = {
            "1": [
                ("6", "动作片"),
                ("7", "喜剧片"),
                ("8", "爱情片"),
                ("9", "科幻片"),
                ("10", "恐怖片"),
                ("11", "剧情片"),
                ("12", "战争片"),
                ("20", "记录片"),
                ("45", "预告片")
            ],
            "2": [
                ("13", "国产剧"),
                ("14", "香港剧"),
                ("15", "韩国剧"),
                ("16", "欧美剧"),
                ("21", "台湾剧"),
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                ("22", "日本剧"),
                ("23", "海外剧"),
                ("24", "泰国剧")
            ],
            "3": [
                ("25", "大陆综艺"),
                ("26", "港台综艺"),
                ("27", "日韩综艺"),
                ("28", "欧美综艺")
            ],
            "4": [
                ("29", "国产动漫"),
                ("30", "日韩动漫"),
                ("31", "欧美动漫"),
                ("32", "港台动漫"),
                ("33", "海外动漫")
            ],
            "36": [
                ("37", "足球"),
                ("38", "篮球"),
                ("39", "网球"),
                ("40", "斯诺克")
            ]
        }
        self.allYears = [
            "2028", "2027", "2026", "2025", "2024", "2023",
            "2022", "2021", "2020", "2019", "2018", "2017",
            "2016", "2015", "2014", "2013", "2012", "2011",
            "2010", "2009", "2008", "2007", "2006", "2005",
            "2003", "2002", "2000", "1998", "1996", "1995",
            "1989", "1978", "1973", "1942"
        ]
        self.allAreas = [
            "中国大陆", "中国香港", "中国台湾", "美国", "日本", "韩国",
            "英国", "法国", "德国", "俄罗斯", "印度", "泰国",
            "加拿大", "澳大利亚", "意大利", "西班牙", "巴西", "新加坡"
        ]
        self.areaYearTids = ("1", "2", "3", "4", "35", "46")
        self.cardRe = re.compile(
            r'<a class="card" href="/detail/(\d+)\.html">[\s\S]*?<img[^>]+src="([^"]+)"'
            r'(?:[\s\S]*?<b>([^<]*)</b>)?[\s\S]*?<div class="nm">(.*?)</div>'
            r'[\s\S]*?<div class="rm">(.*?)</div>'
        )
        self.relRe = re.compile(
            r'<a class="relcard" href="/detail/(\d+)\.html"[^>]*>'
            r'[\s\S]*?<div class="t">(.*?)</div>'
        )
        self.countRe = re.compile(r"共\s*\d+\s*[集部首个话期]")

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

    def _fetch(self, target_url, referer=""):
        if not target_url:
            return ""
        full = str(target_url)
        if full.startswith("//"):
            full = "https:" + full
        elif not full.startswith("http"):
            full = self.siteUrl + "/" + full.lstrip("/")
        headers = {
            "User-Agent": self._ua,
            "Referer": referer if referer else (self.siteUrl + "/"),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Accept-Encoding": "gzip, deflate"
        }
        for attempt in range(2):
            try:
                resp = self.net.req(full, {"headers": headers, "timeout": TIMEOUT_MS, "buffer": 3})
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
            raw = resp.get("content") or b""
            if isinstance(raw, str):
                raw = raw.encode("utf-8", "ignore")
            resp_headers = resp.get("headers") or {}
            enc = ""
            if isinstance(resp_headers, dict):
                enc = resp_headers.get("Content-Encoding") or resp_headers.get("content-encoding") or ""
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
                return ""
            try:
                return raw.decode("utf-8")
            except Exception:
                return raw.decode("utf-8", errors="ignore")
        return ""

    def _decode_entities(self, value):
        if not value:
            return ""
        text = str(value)
        text = text.replace("&lt;", "<").replace("&gt;", ">")
        text = text.replace("&quot;", '"').replace("&#39;", "'")
        text = text.replace("&nbsp;", " ").replace("&amp;", "&")
        return text

    def _strip(self, value):
        if not value:
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            return ""
        text = re.sub(r"<[^>]*>", "", str(value))
        return re.sub(r"\s+", " ", self._decode_entities(text)).strip()

    def _decode_pic(self, src):
        if not src:
            return ""
        url = self._decode_entities(str(src)).strip()
        if "pic.php?" in url:
            matched = re.search(r"[?&]u=([^&]+)", url)
            if matched and matched.group(1):
                try:
                    url = urllib.parse.unquote(matched.group(1))
                except Exception:
                    url = matched.group(1)
            else:
                return ""
        if url.startswith("//"):
            return "https:" + url
        if url.startswith("/"):
            return self.siteUrl + url
        return url

    def _extract_vod(self, html_text):
        if not html_text:
            return None
        key = "const VOD ="
        start = html_text.find(key)
        if start < 0:
            return None
        brace = html_text.find("{", start + len(key))
        if brace < 0:
            return None
        depth = 0
        in_str = False
        esc = False
        pos = brace
        while pos < len(html_text):
            ch = html_text[pos]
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
                        raw = html_text[brace:pos + 1]
                        try:
                            return json.loads(raw)
                        except Exception:
                            return None
            pos += 1
        return None

    def _parse_cards(self, html_text):
        cards = []
        seen = {}
        for matched in self.cardRe.finditer(str(html_text or "")):
            vid = matched.group(1)
            if not vid or vid in seen:
                continue
            name = self._strip(matched.group(4))
            if not name:
                continue
            pic = self._decode_pic(matched.group(2))
            status = self._decode_entities(matched.group(3) or "").strip()
            remark = self._strip(matched.group(5))
            meta = remark
            if status:
                meta = (remark + " · " + status) if remark else status
            seen[vid] = True
            cards.append({
                "vod_id": "vod/" + vid,
                "vod_name": name,
                "vod_pic": pic,
                "vod_remarks": format_remarks(self.brandName, meta),
                "style": {"type": "rect", "ratio": self.posterRatio}
            })
        return cards

    def _clean_ep_name(self, name):
        text = str(name or "").strip()
        text = text.replace("$", "").replace("#", "").strip()
        return text if text else "正片"

    def _parse_related(self, html_text, self_vid):
        related = []
        seen = {}
        for matched in self.relRe.finditer(str(html_text or "")):
            rid = matched.group(1)
            title = self._clean_ep_name(self._strip(matched.group(2)))
            if not rid or rid in seen or not title:
                continue
            seen[rid] = True
            related.append({
                "id": rid,
                "title": title,
                "playUrl": self.siteUrl + "/detail/" + rid + "-1-0.html"
            })
        return related

    def _primary_line_index(self, lines):
        best = 0
        best_count = -1
        for index, line in enumerate(lines):
            episodes = line.get("eps") or []
            if len(episodes) > best_count:
                best_count = len(episodes)
                best = index
        return best

    def _line_eps(self, vid, line_idx, line):
        episodes = line.get("eps") or []
        out = []
        single = len(episodes) <= 1
        for index, episode in enumerate(episodes):
            if single:
                ep_name = self._clean_ep_name(episode.get("t"))
            else:
                ep_name = "第" + str(index + 1) + "集"
            token = "play:" + vid + ":" + str(line_idx) + ":" + str(index + 1)
            out.append(ep_name + "$" + token)
        return out

    def _build_sources(self, vid, lines, related):
        sources = []
        if lines:
            primary = self._primary_line_index(lines)
            order = [primary] + [i for i in range(len(lines)) if i != primary]
            for pos, line_idx in enumerate(order):
                episodes = self._line_eps(vid, line_idx, lines[line_idx])
                if not episodes:
                    continue
                name = self.lineName if pos == 0 else "线路" + str(pos + 1)
                sources.append((name, episodes))
        if related:
            rep = []
            for item in related:
                clean = item["title"].replace("$", "").replace("#", "").strip()
                if clean:
                    rep.append(clean + "$" + item["playUrl"])
            if rep:
                sources.append(("相关推荐", rep))
        return sources

    def _option_rows(self, pairs):
        rows = [{"n": "全部", "v": ""}]
        for value, name in pairs:
            rows.append({"n": name, "v": value})
        return rows

    def _value_rows(self, values):
        rows = [{"n": "全部", "v": ""}]
        for value in values:
            rows.append({"n": value, "v": value})
        return rows

    def _filters_for(self, tid):
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        rows = []
        if tid in self.subMap:
            rows.append({
                "key": "sub",
                "name": "子分类",
                "init": "",
                "value": self._option_rows(self.subMap[tid])
            })
        if tid in self.areaYearTids:
            rows.append({
                "key": "area",
                "name": "地区",
                "init": "",
                "value": self._value_rows(self.allAreas)
            })
            rows.append({
                "key": "y",
                "name": "年份",
                "init": "",
                "value": self._value_rows(self.allYears)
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

    def _list_result(self, items, page):
        if not items:
            return self._empty(page)
        return {"list": items, "page": page, "pagecount": page + 1, "limit": PAGE_SIZE, "total": 0}

    def _has_count_copy(self, text):
        if self.countRe.search(str(text or "")):
            return True
        return "解析汇聚" in str(text or "")

    def _fold_field(self, value):
        return self._strip(value).replace("导演", "导·演")

    def _strip_count_segments(self, body):
        kept = []
        for segment in str(body or "").split(" · "):
            if self._has_count_copy(segment):
                continue
            kept.append(segment.replace("导演", "导·演"))
        return " · ".join(kept)

    def _clean_intro(self, raw):
        if not raw:
            return ""
        text = re.sub(r"(?i)<br\s*/?>", "\n", str(raw))
        text = re.sub(r"(?i)</p\s*>", "\n", text)
        text = re.sub(r"<[^>]*>", "", text)
        text = self._decode_entities(text)
        kept = []
        for line in text.split("\n"):
            folded = re.sub(r"\s+", " ", line).strip()
            if not folded:
                continue
            if "导演" in folded:
                continue
            if self._has_count_copy(folded):
                continue
            kept.append(folded)
        body = re.sub(r"\s+", " ", " ".join(kept)).strip()
        if body in ("暂无剧情简介", "暂无简介，敬请期待", "暂无简介"):
            return ""
        if self._has_count_copy(body):
            return ""
        return body.replace("导演", "导·演")

    def _structured_body(self, name, type_name, play_froms, vid, related):
        parts = []
        title = self._fold_field(name)
        if title:
            parts.append("标题：%s" % title)
        cat_name = self._fold_field(type_name)
        if cat_name:
            parts.append("分类：%s" % cat_name)
        source = self._fold_field("、".join(play_froms)) if play_froms else "蝴蝶专线"
        parts.append("片源：%s" % source)
        parts.append("编号：%s" % self._fold_field(vid))
        if related:
            names = []
            for item in related[:6]:
                folded = self._fold_field(item["title"])
                if folded:
                    names.append(folded)
            if names:
                parts.append("相关推荐：%s" % "、".join(names))
        return self._strip_count_segments(" · ".join(parts))

    def _brand_block(self):
        rule = ""
        for _ in range(28):
            rule += "━"
        return [
            "🦋 蝴蝶影视交流群: @tvshare23",
            "当前主站: %s" % self.siteUrl,
            rule
        ]

    def homeContent(self, filter):
        classes = [{"type_id": "latest", "type_name": "最新更新"}]
        for item in self.tops:
            classes.append(dict(item))
        result = {"class": classes}
        if filter:
            filters = {}
            for item in self.tops:
                rows = self._filters_for(item["type_id"])
                if rows:
                    filters[item["type_id"]] = rows
            result["filters"] = filters
        return result

    def homeVideoContent(self):
        html_text = self._fetch(self.siteUrl + "/?pg=1")
        return {"list": self._parse_cards(html_text)}

    def categoryContent(self, tid, pg, filter, extend):
        page = self._page_num(pg)
        ext = extend if isinstance(extend, dict) else {}
        cid = str(tid or "latest")
        real_tid = cid
        sub = str(ext.get("sub") or "").strip()
        if sub and sub != "全部":
            real_tid = sub
        year = str(ext.get("y") or "").strip()
        if year == "全部":
            year = ""
        area = str(ext.get("area") or "").strip()
        if area == "全部":
            area = ""
        if real_tid == "latest":
            url = self.siteUrl + "/?pg=" + str(page)
        else:
            query = ""
            if year:
                query += ("&" if query else "?") + "y=" + quote(year, safe="")
            if area:
                query += ("&" if query else "?") + "area=" + quote(area, safe="")
            if page == 1 and not query:
                url = self.siteUrl + "/list/" + real_tid + ".html"
            else:
                url = self.siteUrl + "/list/" + real_tid + "-" + str(page) + ".html" + query
        html_text = self._fetch(url)
        items = self._parse_cards(html_text)
        return self._list_result(items, page)

    def searchContent(self, key, quick, pg="1"):
        page = self._page_num(pg)
        keyword = str(key or "").strip()
        if not keyword or page > 1:
            return self._empty(page)
        html_text = self._fetch(self.siteUrl + "/?wd=" + quote(keyword, safe=""))
        items = self._parse_cards(html_text)
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        return self._list_result(items, page)

    def _detail(self, video_id):
        vid = str(video_id or "")
        if vid.startswith("vod/"):
            vid = vid[4:]
        vid = vid.strip()
        if not vid:
            raise ValueError("empty video id")
        detail_url = self.siteUrl + "/detail/" + vid + ".html"
        dhtml = self._fetch(detail_url)
        if not dhtml:
            raise RuntimeError("详情页加载失败，请稍后重试")
        related = self._parse_related(dhtml, vid)
        phtml = self._fetch(self.siteUrl + "/detail/" + vid + "-1-0.html", detail_url)
        vod = self._extract_vod(phtml) if phtml else None
        name = ""
        pic = ""
        remarks = ""
        desc = ""
        type_name = ""
        year = ""
        score = ""
        if vod:
            name = self._strip(vod.get("name") or "")
            pic = str(vod.get("pic") or "")
            remarks = self._strip(vod.get("remarks") or "")
            desc = str(vod.get("content") or "")
            type_name = self._strip(vod.get("type_name") or vod.get("class") or "")
            if vod.get("year"):
                year = str(vod["year"])
            if vod.get("score") is not None:
                try:
                    score_value = float(str(vod["score"]))
                    if 0 <= score_value <= 10:
                        score = str(vod["score"])
                except Exception:
                    score = ""
            sources = self._build_sources(vid, vod.get("lines") or [], related)
        else:
            hm = re.search(r"<h1[^>]*>([\s\S]*?)</h1>", dhtml)
            if hm:
                name = self._strip(hm.group(1))
            im = re.search(r'<img[^>]+src="([^"]+)"', dhtml)
            if im:
                pic = self._decode_pic(im.group(1))
            mm = re.search(r'<meta name="description" content="([^"]*)"', dhtml)
            if mm:
                full = self._decode_entities(mm.group(1))
                desc_index = full.find("剧情简介：")
                if desc_index >= 0:
                    desc = full[desc_index + 5:].strip()
            episodes = []
            seen_ep = {}
            ep_re = re.compile(r"/detail/" + re.escape(vid) + r"-(\d+)-0\.html")
            for ep_match in ep_re.finditer(dhtml):
                ep_no = int(ep_match.group(1))
                token = "play:" + vid + ":0:" + str(ep_no)
                if token in seen_ep:
                    continue
                seen_ep[token] = True
                episodes.append("第" + str(ep_no) + "集$" + token)
            sources = []
            if episodes:
                sources.append((self.lineName, episodes))
            if related:
                rep = []
                for item in related:
                    clean = item["title"].replace("$", "").replace("#", "").strip()
                    if clean:
                        rep.append(clean + "$" + item["playUrl"])
                if rep:
                    sources.append(("相关推荐", rep))
        if not pic:
            im2 = re.search(r'<img[^>]+src="([^"]+)"', dhtml)
            if im2:
                pic = self._decode_pic(im2.group(1))
        if not sources:
            raise ValueError("未找到该视频或暂无可播放线路")
        if not name:
            name = vid
        froms = [line_name for line_name, _eps in sources]
        play_froms = [line_name for line_name, _eps in sources if line_name != "相关推荐"]
        play_urls = ["#".join(eps) for _line_name, eps in sources]
        lines = self._brand_block()
        body = self._clean_intro(desc)
        if not body:
            body = self._structured_body(name, type_name, play_froms, vid, related)
        if body:
            lines.append(body)
        vod_out = {
            "vod_id": "vod/" + vid,
            "vod_name": name,
            "vod_pic": pic,
            "vod_bg": pic,
            "vod_background": pic,
            "vod_banner": pic,
            "vod_actor": self.brandActor,
            "vod_director": self.brandDirector,
            "vod_remarks": format_remarks(self.brandName, remarks),
            "vod_content": "\n".join(lines),
            "vod_play_from": "$$$".join(froms),
            "vod_play_url": "$$$".join(play_urls),
            "style": {"type": "rect", "ratio": self.posterRatio}
        }
        if year:
            vod_out["vod_year"] = year
        if type_name:
            vod_out["vod_class"] = type_name
        if score:
            vod_out["vod_score"] = score
        return {"list": [vod_out]}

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

    def _resolve_play_page(self, play_url):
        html_text = self._fetch(play_url, self.siteUrl + "/")
        vod = self._extract_vod(html_text) if html_text else None
        if not vod:
            return ""
        lines = vod.get("lines") or []
        if not lines:
            return ""
        primary = self._primary_line_index(lines)
        episodes = lines[primary].get("eps") or []
        if not episodes:
            return ""
        return str(episodes[0].get("u") or "")

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        value = str(id or "").strip()
        headers = {
            "User-Agent": self._ua,
            "Referer": self.siteUrl + "/"
        }
        url = ""
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        play_url = ""
        if value.startswith("play:"):
            parts = value.split(":")
            if len(parts) != 4:
                return {"parse": 0, "url": "", "msg": "播放参数无效"}
            vid = parts[1]
            try:
                line_idx = int(parts[2])
            except Exception:
                line_idx = 0
            try:
                ep_no = int(parts[3])
            except Exception:
                ep_no = 1
            if ep_no < 1:
                ep_no = 1
            play_url = self.siteUrl + "/detail/" + vid + "-" + str(ep_no) + "-" + str(line_idx) + ".html"
            html_text = self._fetch(play_url, self.siteUrl + "/detail/" + vid + ".html")
            vod = self._extract_vod(html_text) if html_text else None
            if vod:
                lines = vod.get("lines") or []
                if 0 <= line_idx < len(lines):
                    episodes = lines[line_idx].get("eps") or []
                    if 1 <= ep_no <= len(episodes):
                        url = str(episodes[ep_no - 1].get("u") or "")
        elif value.startswith("http"):
            if "/detail/" in value:
                play_url = value
                url = self._resolve_play_page(value)
            else:
                url = value
        else:
            return {"parse": 0, "url": "", "msg": "播放参数无效"}
        if url:
            if url.startswith("//"):
                url = "https:" + url
            elif url.startswith("/"):
                url = self.siteUrl + url
            low = url.lower()
            path = urlsplit(url).path.lower()
            if ".m3u8" in low or path.endswith((".mp4", ".flv", ".mkv", ".mpd", ".ts")):
                return {"parse": 0, "url": url, "header": headers}
            if ".html" in path:
                return {"parse": 1, "playUrl": "", "url": url, "header": headers}
            result = {"parse": 0, "url": url, "header": headers}
            result["format"] = "hls"
            return result
        if play_url:
            return {"parse": 1, "playUrl": "", "url": play_url, "header": headers}
        return {"parse": 0, "url": "", "msg": "播放参数无效"}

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
