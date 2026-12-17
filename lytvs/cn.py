# CN影院 FongMi 爬虫 v1.0.0（Rocky，2026-12-09）
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
import re
import json
import gzip
import zlib
import html as html_lib
import urllib.parse

TIMEOUT_MS = 8000
PAGE_SIZE = 10
UA = (
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
    "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
)

CATS = [
    ("1", "电影"),
    ("2", "电视剧"),
    ("3", "综艺"),
    ("4", "动漫"),
    ("39", "短剧"),
]

SUBTYPES = {
    "1": [
        ("6", "剧情片"), ("7", "动作片"), ("9", "喜剧片"), ("11", "恐怖片"),
        ("20", "爱情片"), ("21", "科幻片"), ("22", "动画片"), ("23", "战争片"),
    ],
    "2": [
        ("13", "国产剧"), ("14", "欧美剧"), ("15", "日本剧"),
        ("16", "韩国剧"), ("24", "海外剧"),
    ],
    "3": [
        ("25", "大陆综艺"), ("26", "欧美综艺"), ("27", "日韩综艺"),
    ],
    "4": [
        ("28", "国产动漫"), ("29", "日韩动漫"), ("30", "欧美动漫"), ("31", "海外动漫"),
    ],
    "39": [
        ("47", "穿越短剧"), ("44", "神豪短剧"), ("45", "重生短剧"), ("46", "复仇短剧"),
    ],
}

AREAS = ["中国大陆", "香港", "台湾", "美国", "日本", "韩国", "英国", "法国", "泰国", "印度", "加拿大", "德国", "澳大利亚", "其它"]
YEARS = ["2026", "2025", "2024", "2023", "2022", "2021", "2020", "2019", "2018", "2017", "2016", "2015", "2014", "2013", "2012", "2011", "2010"]
LANGS = ["国语", "普通话", "汉语普通话", "粤语", "英语", "日语", "韩语", "其它"]
MOVIE_CLASS = {
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
    "6": "剧情", "7": "动作", "9": "喜剧", "11": "恐怖",
    "20": "爱情", "21": "科幻", "22": "动画", "23": "战争",
}

try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        pass


class NotFoundError(Exception):
    pass


def clean_text(s):
    t = html_lib.unescape(str(s or ""))
    t = re.sub(r"<[^>]+>", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def is_clean_text(s):
    t = str(s or "")
    return bool(t) and "导演" not in t and "導演" not in t


class Spider(BaseSpider):
    def __init__(self):
        super(Spider, self).__init__()
        self.siteUrl = "https://www.csxyy.com"
        self.brandActor = "🦋 TG群: @tvshare23"
        self.brandDirector = "🦋 蝴蝶影视"
        self.options = {}

    def init(self, extend=""):
        if isinstance(extend, dict):
            self.options = extend
        elif extend:
            try:
                self.options = json.loads(extend)
            except Exception:
                self.options = {}
        host = str(self.options.get("host") or "").strip().rstrip("/")
        if host.startswith("http://") or host.startswith("https://"):
            self.siteUrl = host
        return None

    def isVideoFormat(self, url):
        low = (url or "").lower()
        return any(k in low for k in (".m3u8", ".mp4", ".flv", ".mkv", ".avi", ".ts", ".mpd"))

    def manualVideoCheck(self):
        return False

    def destroy(self):
        self.options = {}

    def _headers(self, referer=""):
        return {
            "User-Agent": UA,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Accept-Encoding": "gzip, deflate",
            "Referer": referer if referer else (self.siteUrl + "/"),
            "Connection": "keep-alive",
        }

    def _fetch(self, target_url, referer=""):
        if target_url.startswith("//"):
            target_url = "https:" + target_url
        elif target_url.startswith("/"):
            target_url = self.siteUrl + target_url
        options = {"headers": self._headers(referer), "timeout": TIMEOUT_MS, "buffer": 3}
        last_err = ""
        for attempt in range(2):
            try:
                resp = self.net.req(target_url, options)
            except Exception as e:
                last_err = str(e)
                if attempt == 0:
                    continue
                return {"code": -1, "text": "", "err": last_err}
            if resp.get("error"):
                last_err = str(resp.get("error"))
                if attempt == 0:
                    continue
                return {"code": -1, "text": "", "err": last_err}
            code = resp.get("code", 0)
            raw = resp.get("content", b"")
            if isinstance(raw, str):
                raw = raw.encode("utf-8")
            headers_out = resp.get("headers") or {}
            enc = ""
            if isinstance(headers_out, dict):
                enc = headers_out.get("Content-Encoding", "") or ""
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
                text = raw.decode("utf-8")
            except Exception:
                text = raw.decode("latin1", errors="ignore")
            err = "" if 200 <= code < 300 else "HTTP %s" % code
            return {"code": code, "text": text, "err": err}
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        return {"code": -1, "text": "", "err": last_err}

    def _fetch_text(self, url, referer=""):
        res = self._fetch(url, referer)
        code = res.get("code", 0)
        if code == -1:
            raise RuntimeError("请求失败：" + str(res.get("err") or "网络错误"))
        if not 200 <= code < 300:
            raise RuntimeError("请求暂时不可用（HTTP %s）" % code)
        return res.get("text", "")

    def _full_url(self, url):
        s = str(url or "").strip()
        if not s:
            return ""
        if s.startswith("//"):
            return "https:" + s
        if s.startswith("http://") or s.startswith("https://"):
            return s
        return urllib.parse.urljoin(self.siteUrl + "/", s)

    def _parse_cards(self, html_text):
        items = []
        seen = set()
        for m in re.finditer(r'<a([^>]*href="/movie/(\d+)"[^>]*)>([\s\S]*?)</a>', html_text or ""):
            attrs, vid, block = m.group(1), m.group(2), m.group(3)
            if "public-list-exp" not in attrs or vid in seen:
                continue
            title = ""
            tm = re.search(r'title="([^"]*)"', attrs)
            if tm:
                title = clean_text(tm.group(1))
            if not title:
                am = re.search(r'alt="([^"]*)"', block)
                if am:
                    title = clean_text(am.group(1))
                    if title.endswith("封面图"):
                        title = title[:-3]
            if not title:
                continue
            pm = re.search(r'data-src="([^"]+)"', block)
            poster = self._full_url(pm.group(1)) if pm else ""
            if not poster:
                continue
            nm = re.search(r'<span class="public-list-prb[^>]*>([\s\S]*?)</span>', block)
            remarks = clean_text(nm.group(1)) if nm else ""
            seen.add(vid)
            items.append({
                "vod_id": vid,
                "vod_name": title,
                "vod_pic": poster,
                "vod_remarks": remarks,
            })
        return items

    def _ajax_items(self, lst):
        items = []
        seen = set()
        for x in lst or []:
            if not isinstance(x, dict):
                continue
            vid = str(x.get("vod_id") or "").strip()
            title = clean_text(str(x.get("vod_name") or ""))
            raw_pic = str(x.get("vod_pic") or "").strip()
            poster = self._full_url(raw_pic) if len(raw_pic) > 8 else ""
            if not vid or not title or not poster or vid in seen:
                continue
            remarks = clean_text(str(x.get("vod_remarks") or ""))
            if not remarks:
                bits = [clean_text(str(x.get("vod_year") or "")), clean_text(str(x.get("vod_area") or ""))]
                remarks = " ".join([b for b in bits if b])
            seen.add(vid)
            items.append({
                "vod_id": vid,
                "vod_name": title,
                "vod_pic": poster,
                "vod_remarks": remarks,
                "vod_year": str(x.get("vod_year") or ""),
                "vod_area": str(x.get("vod_area") or ""),
            })
        return items

    def _filters(self):
        def opts(values):
            return [{"n": "全部", "v": ""}] + [{"n": v, "v": v} for v in values]
        filters = {}
        for tid, _name in CATS:
            sub_opts = [{"n": "全部", "v": ""}] + [{"n": n, "v": v} for v, n in SUBTYPES[tid]]
            filters[tid] = [
                {"key": "type", "name": "分类", "value": sub_opts},
                {"key": "area", "name": "地区", "value": opts(AREAS)},
                {"key": "year", "name": "年份", "value": opts(YEARS)},
                {"key": "lang", "name": "语言", "value": opts(LANGS)},
                {"key": "by", "name": "排序", "value": [
                    {"n": "最新", "v": ""}, {"n": "最热", "v": "hits"}, {"n": "评分", "v": "score"},
                ]},
            ]
        return filters

    def homeContent(self, filter):
        result = {"class": [{"type_id": tid, "type_name": name} for tid, name in CATS]}
        if filter:
            result["filters"] = self._filters()
        return result

    def homeVideoContent(self):
        text = self._fetch_text(self.siteUrl + "/")
        return {"list": self._parse_cards(text)}

    def _extend_dict(self, extend):
        if isinstance(extend, dict):
            return extend
        if extend:
            try:
                parsed = json.loads(extend)
                return parsed if isinstance(parsed, dict) else {}
            except Exception:
                return {}
        return {}

    def _search_page(self, segments, page):
        url = self.siteUrl + "/search/" + "/".join(segments)
        if page > 1:
            url += "/page/" + str(page)
        text = self._fetch_text(url)
        items = self._parse_cards(text)
        m = re.search(r"共(\d+)条数据,当前\d+/(\d+)页", text)
        if m:
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            total = int(m.group(1))
            pagecount = int(m.group(2))
            if page > pagecount:
                items = []
        elif page == 1:
            total = len(items)
            pagecount = 1
        else:
            total = 0
            pagecount = 1
            items = []
        return {"list": items, "page": page, "pagecount": pagecount, "limit": PAGE_SIZE, "total": total}

    def categoryContent(self, tid, pg, filter, extend):
        try:
            page = int(pg)
        except Exception:
            page = 1
        if page < 1:
            page = 1
        tid = str(tid or "").strip()
        if tid not in SUBTYPES:
            raise RuntimeError("Unknown category")
        ext = self._extend_dict(extend)
        wanted = str(ext.get("type") or "").strip()
        area = str(ext.get("area") or "").strip()
        year = str(ext.get("year") or "").strip()
        lang = str(ext.get("lang") or "").strip()
        by = str(ext.get("by") or "").strip()
        if area or year or lang or by:
            segments = []
            if tid == "1" and wanted in MOVIE_CLASS:
                segments.append("class/" + urllib.parse.quote(MOVIE_CLASS[wanted]))
            if area:
                segments.append("area/" + urllib.parse.quote(area))
            if year:
                segments.append("year/" + urllib.parse.quote(year))
            if lang:
                segments.append("lang/" + urllib.parse.quote(lang))
            if by:
                segments.append("by/" + urllib.parse.quote(by))
            return self._search_page(segments, page)
        use_tid = tid
        if wanted and any(v == wanted for v, _n in SUBTYPES[tid]):
            use_tid = wanted
        url = "%s/index.php/ajax/data?mid=1&tid=%s&page=%s&limit=10" % (self.siteUrl, use_tid, page)
        text = self._fetch_text(url)
        try:
            data = json.loads(text)
        except Exception:
            raise RuntimeError("列表数据解析失败")
        if not isinstance(data, dict) or int(data.get("code") or 0) != 1:
            raise RuntimeError("列表数据异常（code=%s）" % (data.get("code") if isinstance(data, dict) else "?"))
        pagecount = int(data.get("pagecount") or 0)
        total = int(data.get("total") or 0)
        items = self._ajax_items(data.get("list"))
        if pagecount > 0 and page > pagecount:
            items = []
        return {"list": items, "page": page, "pagecount": pagecount if pagecount > 0 else 1, "limit": PAGE_SIZE, "total": total}

    def searchContent(self, key, quick, pg="1"):
        try:
            page = int(pg)
        except Exception:
            page = 1
        if page < 1:
            page = 1
        keyword = str(key or "").strip()
        if not keyword:
            return {"list": [], "page": page, "pagecount": 1, "limit": PAGE_SIZE, "total": 0}
        if page == 1:
            url = self.siteUrl + "/search/wd/" + urllib.parse.quote(keyword)
        else:
            url = self.siteUrl + "/search/page/" + str(page) + "/wd/" + urllib.parse.quote(keyword)
        text = self._fetch_text(url)
        items = self._parse_cards(text)
        m = re.search(r"共(\d+)条数据,当前\d+/(\d+)页", text)
        if m:
            total = int(m.group(1))
            pagecount = int(m.group(2))
            if page > pagecount:
                items = []
        elif page == 1:
            total = len(items)
            pagecount = 1
        else:
            total = 0
            pagecount = 1
            items = []
        return {"list": items, "page": page, "pagecount": pagecount, "limit": PAGE_SIZE, "total": total}

    def _brand_block(self):
        return [
            "🦋 蝴蝶影视交流群: @tvshare23",
            "当前主站: " + self.siteUrl,
            "━" * 28,
        ]

    def _meta_li(self, html_text, label):
        m = re.search(r"<li[^>]*><em class=\"cor4\">" + label + r"：</em>([\s\S]*?)</li>", html_text or "")
        return clean_text(m.group(1)) if m else ""

    def _parse_sources(self, html_text, vid):
        tabs = []
        tab_idx = html_text.find("anthology-tab")
        tab_end = html_text.find("anthology-list", tab_idx) if tab_idx != -1 else -1
        tab_slice = ""
        if tab_idx != -1 and tab_end != -1:
            tab_slice = html_text[tab_idx:tab_end]
        elif tab_idx != -1:
            tab_slice = html_text[tab_idx:tab_idx + 3000]
        for tm in re.finditer(r'<a class="swiper-slide">([\s\S]*?)</a>', tab_slice):
            text = clean_text(tm.group(1))
            name = text
            oi = text.find("【")
            ci = text.find("】")
            if oi != -1 and ci > oi:
                name = text[oi + 1:ci]
            elif "badge" in tm.group(1):
                name = re.sub(r"[0-9]+$", "", name).strip()
            if name:
                tabs.append(name)
        boxes = []
        for bm in re.finditer(r'<div class="anthology-list-box[^"]*">([\s\S]*?)</ul>', html_text):
            episodes = []
            for em in re.finditer(r'data-play-sid="(\d+)"[^>]*href="/movie-play/(\d+)-(\d+)"[^>]*>([^<]*)<', bm.group(1)):
                sid, nid = em.group(1), em.group(3)
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                ep_name = clean_text(em.group(4)) or ("第" + nid + "集")
                episodes.append((ep_name, "%s-%s-%s" % (vid, sid, nid)))
            if episodes:
                boxes.append(episodes)
        sources = []
        for i, episodes in enumerate(boxes):
            name = tabs[i] if i < len(tabs) else ("线路" + str(i + 1))
            sources.append((name, episodes))
        return sources

    def _parse_related(self, html_text, self_vid):
        idx = html_text.find("相关影片")
        if idx == -1:
            return []
        end_idx = html_text.find('<div class="info-parameter', idx)
        if end_idx == -1:
            end_idx = html_text.find("<footer", idx)
        slice_text = html_text[idx:end_idx] if end_idx != -1 else html_text[idx:]
        related = []
        for c in self._parse_cards(slice_text):
            if c["vod_id"] != self_vid:
                related.append((c["vod_name"], c["vod_id"]))
        return related

    def _detail(self, video_id):
        vid = str(video_id or "").strip()
        if not vid:
            raise NotFoundError("未找到该影片")
        url = self.siteUrl + "/movie/" + vid
        res = self._fetch(url)
        status = res.get("code", 0)
        if status == -1:
            raise RuntimeError("详情请求失败：" + str(res.get("err") or "网络错误"))
        text = res.get("text", "")
        if status == 404:
            if "<title>" in text and not re.search(r"<h1[^>]*>[^<]+</h1>", text):
                raise NotFoundError("未找到该影片")
            raise RuntimeError("详情暂时不可用（HTTP 404）")
        if not 200 <= status < 300:
            raise RuntimeError("详情暂时不可用（HTTP %s）" % status)
        h1m = re.search(r"<h1[^>]*>([^<]*)</h1>", text)
        title = clean_text(h1m.group(1)) if h1m else ""
        sources = self._parse_sources(text, vid)
        if not title and not sources:
            raise NotFoundError("未找到该影片")
        if not title:
            tm = re.search(r"<title>([^<]*)</title>", text)
            if tm:
                raw = clean_text(tm.group(1))
                ob, cb = raw.find("《"), raw.find("》")
                if ob != -1 and cb > ob:
                    title = raw[ob + 1:cb]
        if not title:
            title = vid
        pm = re.search(r'data-src="([^"]+)"', text)
        poster = self._full_url(pm.group(1)) if pm else ""
        year = self._meta_li(text, "年份")
        area = self._meta_li(text, "地区")
        type_text = self._meta_li(text, "类型")
        lang = self._meta_li(text, "语言")
        status_text = self._meta_li(text, "状态")
        synopsis = self._meta_li(text, "简介")
        if not synopsis:
            dm = re.search(r'<meta name="description"[^>]*content="([^"]*)"', text)
            if dm:
                synopsis = clean_text(dm.group(1))
        actors = []
        for am in re.finditer(r'<a[^>]*href="/search/actor/[^"]*"[^>]*>([^<]+)</a>', text):
            an = clean_text(am.group(1))
            if an and an not in actors:
                actors.append(an)
        related = self._parse_related(text, vid)
        lines = self._brand_block()
        body = clean_text(synopsis)
        if not is_clean_text(body):
            parts = []
            if is_clean_text(title):
                parts.append("标题：" + title)
            if type_text and is_clean_text(type_text):
                parts.append("分类：" + type_text)
            if sources and is_clean_text(sources[0][0]):
                parts.append("片源：" + sources[0][0])
            parts.append("编号：" + vid)
            body = " · ".join(parts)
            rel_names = [n for n, _i in related if is_clean_text(n)][:6]
            if rel_names:
                body = body + " · 相关推荐：" + "、".join(rel_names)
            if "导演" in body or "導演" in body:
                body = " · ".join(parts)
        if body:
            lines.append(body)
        play_from = []
        play_url = []
        if sources and related:
            rel_eps = [(name, "rel-" + rid) for name, rid in related]
            if len(sources[0][1]) == 1:
                first_name, first_id = sources[0][1][0]
                sources[0] = (sources[0][0], [(title, first_id)] + rel_eps)
            else:
                sources.append(("相关推荐", rel_eps))
        for name, episodes in sources:
            play_from.append(name)
            play_url.append("#".join("%s$%s" % (n, i) for n, i in episodes))
        vod = {
            "vod_id": vid,
            "vod_name": title,
            "vod_pic": poster,
            "vod_year": year,
            "vod_area": area,
            "vod_lang": lang,
            "vod_actor": ",".join(actors + [self.brandActor]),
            "vod_director": self.brandDirector,
            "vod_remarks": status_text,
            "vod_content": "\n".join(lines),
            "vod_play_from": "$$$".join(play_from),
            "vod_play_url": "$$$".join(play_url),
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        }
        if type_text:
            vod["vod_class"] = type_text
        return vod

    def detailContent(self, ids):
        if not ids:
            return {"list": []}
        vods = []
        for video_id in ids:
            try:
                vods.append(self._detail(video_id))
            except NotFoundError:
                if len(ids) == 1:
                    return {"list": []}
                return {"list": [], "msg": "未找到该影片"}
            except Exception as e:
                return {"list": [], "msg": str(e)}
        return {"list": vods}

    def playerContent(self, flag, id, vipFlags):
        pid = str(id or "").strip()
        if pid.startswith("rel-"):
            vid = pid[4:]
            vod = self._detail(vid)
            first_url = (vod.get("vod_play_url") or "").split("$$$")[0]
            first_ep = first_url.split("#")[0] if first_url else ""
            if "$" not in first_ep:
                raise RuntimeError("未找到可播放线路")
            pid = first_ep.split("$", 1)[1]
        m = re.match(r"^(\d+)-(\d+)-(\d+)$", pid)
        if not m:
            raise RuntimeError("未找到可播放线路")
        vid, sid, nid = m.group(1), m.group(2), m.group(3)
        play_url = "%s/movie-play/%s-%s-%s" % (self.siteUrl, vid, sid, nid)
        text = self._fetch_text(play_url, self.siteUrl + "/movie/" + vid)
        um = re.search(r'player_aaaa=[\s\S]*?"url":"((?:\\.|[^"\\])*)"', text)
        if not um or not um.group(1):
            raise RuntimeError("未获取到有效播放地址")
        video_url = um.group(1).replace("\\/", "/")
        return {
            "parse": 0,
            "url": video_url,
            "header": {"User-Agent": UA, "Referer": play_url},
        }

# --- System Signature ---
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
