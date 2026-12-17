# 好片严选 FongMi 爬虫 v1.0.0（Ember，2026-12-10）
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
import re
import json
import gzip
import zlib
import urllib.parse

from lxml import etree

TIMEOUT_MS = 8000
PAGE_SIZE = 36
DESKTOP_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)

CATS = [
    ("rank", "热榜"),
    ("1", "电影"),
    ("2", "剧集"),
    ("3", "综艺"),
    ("4", "动漫"),
    ("5", "短剧"),
    ("6", "纪录片"),
]

SUBS = {
    "1": [
        ("7", "动作片"),
        ("8", "喜剧片"),
        ("9", "爱情片"),
        ("10", "科幻片"),
        ("11", "恐怖惊悚"),
        ("12", "剧情片"),
        ("13", "战争犯罪"),
        ("14", "奇幻冒险"),
    ],
    "2": [
        ("15", "大陆剧"),
        ("16", "港台剧"),
        ("17", "日韩剧"),
        ("18", "欧美剧"),
        ("19", "海外剧"),
    ],
    "3": [
        ("20", "大陆综艺"),
        ("21", "港台综艺"),
        ("22", "日韩综艺"),
        ("23", "欧美综艺"),
    ],
    "4": [
        ("24", "国产动漫"),
        ("25", "日本动漫"),
        ("26", "欧美动漫"),
    ],
}

AREAS = {
    "1": ["大陆", "香港", "台湾", "美国", "韩国", "日本", "英国", "法国", "泰国"],
    "2": ["大陆", "香港", "台湾", "美国", "韩国", "日本", "英国", "法国", "泰国"],
    "3": ["大陆", "香港", "台湾", "美国", "韩国", "日本", "英国", "法国", "泰国"],
    "4": ["大陆", "香港", "台湾", "美国", "韩国", "日本", "英国", "法国"],
    "5": ["大陆", "美国", "韩国", "日本", "英国", "泰国"],
    "6": ["大陆", "香港", "台湾", "美国", "韩国", "日本", "英国", "法国", "泰国"],
}

YEARS = {
    "1": ["2026", "2025", "2024", "2023", "2022", "2021", "2020"],
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
    "2": ["2026", "2025", "2024", "2023", "2022", "2021", "2020"],
    "3": ["2026", "2025", "2024", "2023", "2022", "2021", "2020"],
    "4": ["2026", "2025", "2024", "2023", "2022", "2021", "2020"],
    "5": ["2026", "2025", "2024", "2023", "2022", "2021"],
    "6": ["2026", "2025", "2024", "2023", "2022", "2021", "2020"],
}

BY_OPTS = [
    ("", "最新上线"),
    ("hits", "人气热度"),
    ("score", "口碑评分"),
]

RANK_OPTS = [
    ("", "全部"),
    ("douban", "豆瓣口碑 TOP 36"),
    ("imdb", "IMDb 全球 TOP 36"),
    ("top250", "IMDb TOP 250"),
    ("live", "全站实时 TOP 20"),
]

BRAND_REMARKS = "蝴蝶影视"
BRAND_DIRECTOR = "🦋 蝴蝶影视"
BRAND_ACTOR = "🦋 TG群: @tvshare23"


try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        pass


def format_remarks(*parts):
    out = []
    for part in parts:
        if not part:
            continue
        text = str(part).strip()
        if not text:
            continue
        out.append(text)
    if not out:
        return BRAND_REMARKS
    if BRAND_REMARKS not in out[0]:
        out.insert(0, BRAND_REMARKS)
    return " | ".join(out)


class Spider(BaseSpider):
    def __init__(self):
        super(Spider, self).__init__()
        self.siteUrl = "https://haopianwang.com"
        self.siteName = "好片严选"
        self._ua = DESKTOP_UA
        self.brandRemarks = BRAND_REMARKS
        self.brandDirector = BRAND_DIRECTOR
        self.brandActor = BRAND_ACTOR
        self.options = {}

    def init(self, extend=""):
        if isinstance(extend, dict):
            self.options = extend
        elif isinstance(extend, str) and extend.strip():
            try:
                parsed = json.loads(extend)
                if isinstance(parsed, dict):
                    self.options = parsed
            except Exception:
                self.options = {}
        host = str(self.options.get("host", "")).strip().rstrip("/")
        if host.startswith("http://") or host.startswith("https://"):
            self.siteUrl = host
        return None

    def _full_url(self, url):
        if not url:
            return ""
        return urllib.parse.urljoin(self.siteUrl + "/", url)

    def _fetch(self, url, referer="", follow=True):
        target_url = str(url or "")
        if target_url.startswith("//"):
            target_url = "https:" + target_url
        elif target_url.startswith("/"):
            target_url = self.siteUrl + target_url
        headers = {
            "User-Agent": self._ua,
            "Accept": (
                "text/html,application/xhtml+xml,application/xml;q=0.9,"
                "image/avif,image/webp,*/*;q=0.8"
            ),
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Connection": "keep-alive",
        }
        if referer:
            headers["Referer"] = referer
        options = {
            "headers": headers,
            "timeout": TIMEOUT_MS,
            "buffer": 3,
        }
        if not follow:
            options["redirect"] = 0
        last_err = ""
        for attempt in range(2):
            try:
                resp = self.net.req(target_url, options)
            except Exception as e:
                last_err = str(e)
                if attempt == 0:
                    continue
                return {"code": -1, "text": "", "bytes": b"", "err": last_err}
            if resp.get("error"):
                last_err = str(resp.get("error"))
                if attempt == 0:
                    continue
                return {"code": -1, "text": "", "bytes": b"", "err": last_err}
            code = resp.get("code", 0)
            raw = resp.get("content", b"")
            if isinstance(raw, str):
                raw = raw.encode("utf-8")
            if code in (451, 403, 429) and attempt == 0:
                continue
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
            return {"code": code, "text": text, "bytes": raw, "err": err}
        return {"code": -1, "text": "", "bytes": b"", "err": last_err}

    def _pic_url(self, url):
        if not url:
            return ""
        try:
            return self.proxyUrl({"type": "img", "url": url})
        except Exception:
            return url

    def _page_result(self, items, page, pagecount=None, total=None):
        if not items:
            return {
                "list": [],
                "page": page,
                "pagecount": 1,
                "limit": PAGE_SIZE,
                "total": 0,
            }
        if not pagecount:
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            if len(items) >= PAGE_SIZE:
                pagecount = page + 1
            else:
                pagecount = page
        if not total:
            total = (page - 1) * PAGE_SIZE + len(items)
        return {
            "list": items,
            "page": page,
            "pagecount": pagecount,
            "limit": PAGE_SIZE,
            "total": total,
        }

    def _pagination(self, html_text):
        total = 0
        pagecount = 0
        text = html_text or ""
        m = re.search(r"共\s*(\d+)", text)
        if m:
            total = int(m.group(1))
        m = re.search(r"第\s*\d+\s*/\s*(\d+)\s*页", text)
        if m:
            pagecount = int(m.group(1))
        return total, pagecount

    def _card_from_node(self, node):
        anchors = node.xpath("./a[contains(@class, 'hp-card-poster')]")
        if not anchors:
            return None
        anchor = anchors[0]
        href = anchor.get("href") or ""
        m = re.search(r"/voddetail/(\d+)\.html", href)
        if not m:
            return None
        title = ""
        titles = node.xpath(".//*[contains(@class, 'hp-card-title')]/text()")
        if titles:
            title = titles[0].strip()
        if not title:
            title = (anchor.get("title") or "").strip()
        if not title or "[广告" in title or "[廣告" in title:
            return None
        img_src = ""
        fall = ""
        imgs = node.xpath(".//img[contains(@class, 'hp-card-img')]")
        if imgs:
            img_src = imgs[0].get("src") or ""
            fall = imgs[0].get("data-fallback") or ""
        pic_raw = fall if fall else img_src
        left = ""
        lefts = node.xpath(".//*[contains(@class, 'hp-card-badge-left')]/text()")
        if lefts:
            left = lefts[0].strip()
        right = ""
        rights = node.xpath(".//*[contains(@class, 'hp-card-badge-right')]/text()")
        if rights:
            right = rights[0].strip()
        meta = left
        if right:
            if meta:
                meta = meta + " · " + right
            else:
                meta = right
        return {
            "vod_id": m.group(1),
            "vod_name": title,
            "vod_pic": self._pic_url(self._full_url(pic_raw)),
            "vod_remarks": format_remarks(BRAND_REMARKS, meta),
            "style": {"type": "rect", "ratio": 0.67},
        }

    def _parse_cards(self, root):
        items = []
        if root is None:
            return items
        xpath_expr = (
            ".//div[contains(concat(' ', normalize-space(@class), ' '), ' hp-card ')]"
        )
        for node in root.xpath(xpath_expr):
            card = self._card_from_node(node)
            if card:
                items.append(card)
        return items

    def _parse_live(self, root):
        items = []
        if root is None:
            return items
        ols = root.xpath("//ol")
        if not ols:
            return items
        for li in ols[0].xpath("./li"):
            text = "".join(li.itertext()).strip()
            links = li.xpath(".//a/@href")
            if not links:
                continue
            m = re.search(r"/voddetail/(\d+)\.html", links[0])
            if not m:
                continue
            tm = re.search(r"《([^》]+)》", text)
            title = tm.group(1).strip() if tm else ""
            if not title:
                continue
            rm = re.search(r"TOP\s*(\d+)", text)
            rank_no = rm.group(1) if rm else ""
            sm = re.search(r"豆瓣\s*([\d.]+)\s*分", text)
            score = sm.group(1) if sm else ""
            status = ""
            bm = re.search(r"\[(.*?)\]", text)
            if bm:
                parts = [p.strip() for p in bm.group(1).split("·")]
                for p in parts:
                    if p in ("正片", "已完结", "抢先版"):
                        status = p
                        break
                    if re.match(r"第\d+集$", p):
                        status = p
                        break
                    if p.startswith("更新至"):
                        status = p
                        break
            meta_parts = []
            if status:
                meta_parts.append(status)
            if rank_no:
                meta_parts.append("TOP " + rank_no)
            if score:
                meta_parts.append("豆瓣 " + score)
            meta = " · ".join(meta_parts)
            items.append({
                "vod_id": m.group(1),
                "vod_name": title,
                "vod_pic": "",
                "vod_remarks": format_remarks(BRAND_REMARKS, meta),
                "style": {"type": "rect", "ratio": 0.67},
            })
        return items

    def _filter_rows(self, tid):
        rows = []
        if tid == "rank":
            rows.append({
                "key": "list",
                "name": "榜单",
                "init": "",
                "value": [
                    {"n": n, "v": v} for v, n in RANK_OPTS
                ],
            })
            return rows
        subs = SUBS.get(tid)
        if subs:
            rows.append({
                "key": "sub",
                "name": "子类",
                "init": "",
                "value": [{"n": "全部", "v": ""}] + [
                    {"n": n, "v": v} for v, n in subs
                ],
            })
        rows.append({
            "key": "area",
            "name": "地区",
            "init": "",
            "value": [{"n": "全部", "v": ""}] + [
                {"n": a, "v": a} for a in AREAS.get(tid, [])
            ],
        })
        rows.append({
            "key": "year",
            "name": "年份",
            "init": "",
            "value": [{"n": "全部", "v": ""}] + [
                {"n": y, "v": y} for y in YEARS.get(tid, [])
            ],
        })
        rows.append({
            "key": "by",
            "name": "排序",
            "init": "",
            "value": [
                {"n": n, "v": v} for v, n in BY_OPTS
            ],
        })
        return rows
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍

    def homeContent(self, filter):
        result = {
            "class": [
                {"type_id": cid, "type_name": name} for cid, name in CATS
            ],
        }
        if filter:
            filters = {}
            for cid, _name in CATS:
                filters[cid] = self._filter_rows(cid)
            result["filters"] = filters
        return result

    def homeVideoContent(self):
        items = self._list_vodshow("1", 1, {})
        return {"list": items["list"]}

    def categoryContent(self, tid, pg, filter, extend):
        try:
            page = int(pg)
        except Exception:
            page = 1
        if page < 1:
            page = 1
        ext = extend if isinstance(extend, dict) else {}
        tid = str(tid or "1")
        if tid == "rank":
            mode = str(ext.get("list") or "")
            return self._rank_items(mode, page)
        return self._list_vodshow(tid, page, ext)

    def searchContent(self, key, quick, pg="1"):
        try:
            page = int(pg)
        except Exception:
            page = 1
        if page < 1:
            page = 1
        keyword = str(key or "").strip()
        if not keyword:
            return self._page_result([], page)
        url = (
            self.siteUrl
            + "/vodsearch.html?wd="
            + urllib.parse.quote(keyword, safe="")
        )
        if page > 1:
            url += "&page=" + str(page)
        res = self._fetch(url)
        code = res.get("code", 0)
        if code == -1:
            raise RuntimeError("搜索请求失败：" + str(res.get("err") or "网络错误"))
        if not 200 <= code < 300:
            raise RuntimeError("搜索暂时不可用（HTTP %s）" % code)
        text = res.get("text", "")
        root = etree.HTML(text)
        items = self._parse_cards(root)
        total, pagecount = self._pagination(text)
        return self._page_result(items, page, pagecount=pagecount, total=total)

    def _list_vodshow(self, tid, page, ext):
        base = str(ext.get("sub") or tid)
        url = self.siteUrl + "/vodshow/" + base
        area = str(ext.get("area") or "")
        if area:
            url += "/area/" + urllib.parse.quote(area, safe="")
        year = str(ext.get("year") or "")
        if year:
            url += "/year/" + year
        by = str(ext.get("by") or "")
        if by:
            url += "/by/" + by
        if page > 1:
            url += "/page/" + str(page)
        url += ".html"
        res = self._fetch(url)
        code = res.get("code", 0)
        if code == -1:
            raise RuntimeError("列表请求失败：" + str(res.get("err") or "网络错误"))
        if not 200 <= code < 300:
            raise RuntimeError("列表暂时不可用（HTTP %s）" % code)
        text = res.get("text", "")
        root = etree.HTML(text)
        items = self._parse_cards(root)
        total, pagecount = self._pagination(text)
        return self._page_result(items, page, pagecount=pagecount, total=total)

    def _rank_items(self, mode, page):
        res = self._fetch(self.siteUrl + "/label/rank.html", referer=self.siteUrl + "/")
        code = res.get("code", 0)
        if code == -1:
            raise RuntimeError("榜单请求失败：" + str(res.get("err") or "网络错误"))
        if not 200 <= code < 300:
            raise RuntimeError("榜单暂时不可用（HTTP %s）" % code)
        root = etree.HTML(res.get("text", ""))
        if root is None:
            return self._page_result([], page)
        if mode == "top250":
            grids = root.xpath("//*[@id='hp-top250-grid']")
            cards = self._parse_cards(grids[0]) if grids else []
            start = (page - 1) * PAGE_SIZE
            items = cards[start:start + PAGE_SIZE]
            return self._page_result(items, page, pagecount=7, total=len(cards))
        if mode == "live":
            items = self._parse_live(root)
            if page > 1:
                items = []
            return self._page_result(items, page, pagecount=1, total=len(items))
        panel_id = "douban" if mode in ("", "douban") else "imdb"
        panels = root.xpath("//*[@data-rating-panel='%s']" % panel_id)
        cards = self._parse_cards(panels[0]) if panels else []
        if page > 1:
            cards = []
        return self._page_result(cards, page, pagecount=1, total=len(cards))

    def detailContent(self, ids):
        if not ids:
            return {"list": []}
        try:
            responses = [self._detail(video_id) for video_id in ids]
        except Exception as e:
            return {"list": [], "msg": str(e)}
        return {"list": [item for response in responses for item in response["list"]]}

    def _detail(self, video_id):
        vid = str(video_id or "").strip()
        if not vid:
            raise ValueError("未找到该影片")
        url = self.siteUrl + "/voddetail/" + vid + ".html"
        res = self._fetch(url)
        code = res.get("code", 0)
        if code == 404:
            raise ValueError("未找到该影片")
        if code == -1:
            raise RuntimeError("详情请求失败：" + str(res.get("err") or "网络错误"))
        if not 200 <= code < 300:
            raise RuntimeError("详情暂时不可用（HTTP %s）" % code)
        root = etree.HTML(res.get("text", ""))
        if root is None:
            raise ValueError("未找到该影片")
        titles = root.xpath("//h1[contains(@class, 'hp-detail-title')]/text()")
        title = titles[0].strip() if titles else ""
        if not title:
            raise ValueError("未找到该影片")
        poster = ""
        pimgs = root.xpath("//*[contains(@class, 'hp-detail-poster')]//img")
        if pimgs:
            poster = pimgs[0].get("data-fallback") or pimgs[0].get("src") or ""
        pic = self._pic_url(self._full_url(poster))
        year = ""
        area = ""
        sub_name = ""
        status = ""
        for a in root.xpath("//a[contains(@class, 'hp-detail-tag')]"):
            href = a.get("href") or ""
            text = "".join(a.itertext()).strip()
            ym = re.search(r"/year/(\d+)\.html", href)
            if ym:
                year = ym.group(1)
                continue
            am = re.search(r"/area/([^/]+)\.html", href)
            if am:
                area = urllib.parse.unquote(am.group(1))
                continue
            if re.search(r"/vodshow/\d+\.html$", href):
                sub_name = text
        spans = root.xpath("//span[contains(@class, 'hp-detail-tag')]/text()")
        if spans:
            status = spans[0].strip()
        lines_text = re.sub(
            r"\s+",
            " ",
            "".join(root.xpath("//*[contains(@class, 'hp-detail-lines')]//text()")),
        ).strip()
        actors = ""
        am = re.search(r"主演：\s*(.*?)\s*(?:类型：|更新：|$)", lines_text)
        if am:
            actors = am.group(1).strip()
        actor = self.brandActor
        if actors:
            actor = actors + " " + self.brandActor
        score = ""
        raw_scores = root.xpath("//*[@data-raw-score]/@data-raw-score")
        if raw_scores and raw_scores[0].strip():
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            score = raw_scores[0].strip()
        else:
            nums = root.xpath("//*[contains(@class, 'hp-score-num')]/text()")
            if nums:
                score = nums[0].strip()
        summary = ""
        sums = root.xpath("//p[contains(@class, 'hp-summary-text')]//text()")
        if sums:
            summary = re.sub(r"\s+", " ", "".join(sums)).strip()
        if len(summary) > 600:
            summary = summary[:600]
        if "导演" in summary:
            summary = ""
        raw_names = root.xpath(
            "//button[contains(@class, 'hp-source-tab')]/@data-line-raw-name"
        )
        groups = root.xpath("//*[contains(@class, 'hp-ep-group')]")
        play_from_parts = ["蝴蝶专线"]
        play_url_parts = []
        for idx, group in enumerate(groups):
            eps = []
            for btn in group.xpath(".//a[contains(@class, 'hp-ep-btn')]"):
                href = btn.get("href") or ""
                name = "".join(btn.itertext()).strip()
                name = name.replace("$", "").replace("#", "")
                m = re.search(r"/vodplay/([\d-]+)\.html", href)
                if not m or not name:
                    continue
                eps.append("%s$%s" % (name, m.group(1)))
            if not eps:
                continue
            if idx == 0:
                play_url_parts.append("#".join(eps))
            else:
                raw = ""
                if idx < len(raw_names):
                    raw = (raw_names[idx] or "").strip()
                if not raw:
                    raw = "线路%d" % (idx + 1)
                play_from_parts.append(raw)
                play_url_parts.append("#".join(eps))
        related = []
        for section in root.xpath("//section[contains(@class, 'hp-section')]"):
            heads = section.xpath(".//*[contains(@class, 'hp-section-title')]//text()")
            head = "".join(heads).strip()
            if head not in ("同系列与主创高分代表作", "同分类最新上线佳作"):
                continue
            xpath_expr = (
                ".//div[contains(concat(' ', normalize-space(@class), ' '), ' hp-card ')]"
            )
            for node in section.xpath(xpath_expr):
                card = self._card_from_node(node)
                if card:
                    related.append(card)
        if related:
            rel_eps = []
            for card in related:
                rel_eps.append(
                    "/vodplay/%s-1-1.html@@@%s" % (card["vod_id"], card["vod_name"])
                )
            play_from_parts.append("相关推荐")
            play_url_parts.append("#".join(rel_eps))
        if not play_url_parts:
            raise RuntimeError("该影片暂无播放线路")
        brand_lines = [
            "🦋 蝴蝶影视官方交流群：@tvshare23",
            "当前主站：" + self.siteUrl,
            "━" * 28,
            "━" * 7,
        ]
        body = summary
        if not body:
            parts = [title]
            if sub_name:
                parts.append("分类：" + sub_name)
            parts.append("片源：" + self.siteUrl)
            parts.append("编号：" + vid)
            for card in related[:6]:
                parts.append(card["vod_name"])
            body = "\n".join(parts)
        vod_content = "\n".join(brand_lines) + "\n" + body
        meta = status
        if score:
            if meta:
                meta = meta + " · 豆瓣 " + score
            else:
                meta = "豆瓣 " + score
        vod = {
            "vod_id": vid,
            "vod_name": title,
            "vod_pic": pic,
            "vod_bg": pic,
            "vod_background": pic,
            "vod_banner": pic,
            "vod_year": year,
            "vod_area": area,
            "vod_actor": actor,
            "vod_director": self.brandDirector,
            "vod_remarks": format_remarks(BRAND_REMARKS, meta),
            "vod_content": vod_content,
            "vod_play_from": "$$$".join(play_from_parts),
            "vod_play_url": "$$$".join(play_url_parts),
        }
        if sub_name:
            vod["vod_class"] = sub_name
        return {"list": [vod]}

    def _extract_json_object(self, text, marker):
        start = text.find(marker)
        if start < 0:
            return None
        brace = text.find("{", start)
        if brace < 0:
            return None
        depth = 0
        in_string = False
        escaped = False
        for i in range(brace, len(text)):
            ch = text[i]
            if in_string:
                if escaped:
                    escaped = False
                elif ch == "\\":
                    escaped = True
                elif ch == '"':
                    in_string = False
                continue
            if ch == '"':
                in_string = True
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    return text[brace:i + 1]
        return None

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        raw = str(id or "").strip()
        if not raw:
            return {"parse": 0, "url": "", "msg": "选集编号无效"}
        if "@@@" in raw:
            play_path = raw.split("@@@", 1)[0].strip()
        elif raw.startswith("/") or raw.startswith("http"):
            play_path = raw
        else:
            play_path = "/vodplay/" + raw + ".html"
        play_url = self._full_url(play_path)
        vid = ""
        m = re.search(r"/vodplay/(\d+)-", play_path)
        if m:
            vid = m.group(1)
        if vid:
            referer = self.siteUrl + "/voddetail/" + vid + ".html"
        else:
            referer = self.siteUrl + "/"
        res = self._fetch(play_url, referer=referer)
        code = res.get("code", 0)
        if code == -1:
            return {"parse": 0, "url": "", "msg": "播放页请求失败"}
        if not 200 <= code < 300:
            return {"parse": 0, "url": "", "msg": "播放页暂时不可用（HTTP %s）" % code}
        html = res.get("text", "")
        im = re.search(r'<iframe[^>]+src="([^"]+)"', html)
        if not im:
            return {"parse": 0, "url": "", "msg": "未找到播放器"}
        ec_url = self._full_url(im.group(1))
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        res2 = self._fetch(ec_url, referer=play_url)
        code2 = res2.get("code", 0)
        if code2 == -1:
            return {"parse": 0, "url": "", "msg": "播放配置请求失败"}
        if not 200 <= code2 < 300:
            return {"parse": 0, "url": "", "msg": "播放配置暂时不可用（HTTP %s）" % code2}
        cfg_text = self._extract_json_object(res2.get("text", ""), "HP_PLAYER_CONFIG")
        if not cfg_text:
            return {"parse": 0, "url": "", "msg": "未找到播放配置"}
        try:
            cfg = json.loads(cfg_text)
        except Exception:
            return {"parse": 0, "url": "", "msg": "播放配置解析失败"}
        url = str(cfg.get("url") or "").strip()
        if not url:
            return {"parse": 0, "url": "", "msg": "未找到播放地址"}
        url = self._full_url(url)
        headers = {
            "User-Agent": self._ua,
            "Referer": play_url,
            "Origin": self.siteUrl,
        }
        result = {"parse": 0, "url": url, "header": headers}
        if ".m3u8" not in url.lower():
            result["format"] = "hls"
        return result

    def proxy(self, params):
        ptype = str(params.get("type") or "")
        url = str(params.get("url") or "")
        if ptype != "img" or not url:
            return [404, "text/plain", b"not found"]
        res = self._fetch(url, referer=self.siteUrl + "/")
        raw = res.get("bytes", b"")
        if res.get("code", 0) != 200 or not raw:
            return [502, "text/plain", b"upstream error"]
        if len(raw) > 20 * 1024 * 1024:
            return [502, "text/plain", b"too large"]
        mime = ""
        if raw.startswith(b"\xff\xd8\xff"):
            mime = "image/jpeg"
        elif raw.startswith(b"\x89PNG"):
            mime = "image/png"
        elif raw.startswith(b"GIF8"):
            mime = "image/gif"
        elif raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
            mime = "image/webp"
        if not mime:
            return [502, "text/plain", b"bad image"]
        return [200, mime, raw]

    def isVideoFormat(self, url):
        lower = str(url or "").lower()
        for ext in (".m3u8", ".mp4", ".mkv", ".avi", ".flv", ".mov", ".ts"):
            if ext in lower:
                return True
        return False

    def manualVideoCheck(self):
        return False

    def liveContent(self, url):
        return {"list": []}

    def destroy(self):
        self.options = {}

# --- System Signature ---
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
