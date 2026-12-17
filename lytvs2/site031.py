# 好片严选 FongMi 爬虫 v1.0.0（Ember，2026-12-10）
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
import re
import json
import gzip
import zlib
import urllib.parse

try:
    from lxml import etree
except Exception:
    etree = None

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
