# 看看鸭 Python蜘蛛 v1.1.0 作者：未知 日期：2026-12-03
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
import base64
import json
import random
import re
import time
import urllib.parse

try:
    from base.spider import Spider as BaseSpider
except ImportError:
    class BaseSpider:
        pass

BRAND_NAME = "蝴蝶影视"
BRAND_ACTOR = "🦋 TG群: @tvshare23"
BRAND_DIRECTOR = "🦋 蝴蝶影视"
TG_GROUP = "https://t.me/tvshare23"
BASE = "https://www.kankanya.me"
HOST = "www.kankanya.me"
UA = "Mozilla/5.0 (iPhone; CPU iPhone OS 16_1_2 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.1 Mobile/15E148 Safari/604.1"
VERIFY_CHARS = "PXhw7UT1B0a9kQDKZsjIASmOezxYG4CHo5Jyfg2b8FLpEvRr3WtVnlqMidu6cN"
PAGE_SIZE = 40
SEARCH_PAGE_SIZE = 16
TIMEOUT_MS = 8000

CLASSES = [
    {
        "type_id": "dianying",
        "type_name": "电影"
    },
    {
        "type_id": "juji",
        "type_name": "剧集"
    },
    {
        "type_id": "zongyi",
        "type_name": "综艺"
    },
    {
        "type_id": "dongman",
        "type_name": "动漫"
    },
]

FILTER_DATA = {
    "dianying": {
        "area": [
            "大陆",
            "香港",
            "台湾",
            "美国",
            "日本",
            "韩国",
            "英国",
            "法国",
            "德国",
            "泰国",
            "印度",
            "意大利",
            "西班牙",
            "加拿大",
            "其他"
        ],
        "class": [
            "剧情",
            "喜剧",
            "动作",
            "爱情",
            "科幻",
            "悬疑",
            "惊悚",
            "恐怖",
            "犯罪",
            "古装",
            "武侠",
            "战争",
            "历史",
            "奇幻",
            "动画",
            "冒险",
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            "儿童",
            "文艺",
            "青春",
            "运动",
            "农村",
            "警匪",
            "枪战",
            "网络电影",
            "微电影",
            "经典"
        ],
        "lang": [
            "国语",
            "粤语",
            "英语",
            "日语",
            "韩语",
            "法语",
            "德语",
            "闽南语",
            "其它"
        ],
        "year": [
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
            "2015",
            "2014",
            "2013",
            "2012",
            "2011",
            "2010"
        ],
    },
    "juji": {
        "area": [
            "内地",
            "香港",
            "台湾",
            "日本",
            "韩国",
            "美国",
            "英国",
            "泰国",
            "新加坡",
            "其他"
        ],
        "class": [
            "剧情",
            "喜剧",
            "古装",
            "动作",
            "奇幻",
            "犯罪",
            "家庭",
            "战争",
            "历史",
            "商战",
            "情景",
            "乡村",
            "网剧",
            "青春偶像",
            "经典",
            "其他"
        ],
        "lang": [
            "国语",
            "粤语",
            "英语",
            "日语",
            "韩语",
            "闽南语",
            "其它"
        ],
        "year": [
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
            "2015",
            "2014",
            "2013",
            "2012",
            "2011",
            "2010",
            "2009",
            "2008",
            "2006",
            "2005",
            "2004"
        ],
    },
    "zongyi": {
        "area": [
            "内地",
            "港台",
            "日韩",
            "欧美"
        ],
        "class": [
            "音乐",
            "选秀",
            "访谈",
            "纪实",
            "美食",
            "旅游",
            "生活",
            "游戏互动",
            "求职",
            "情感",
            "财经",
            "曲艺",
            "播报"
        ],
        "lang": [
            "国语",
            "粤语",
            "英语",
            "日语",
            "韩语",
            "闽南语",
            "其它"
        ],
        "year": [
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
            "2015",
            "2014",
            "2013",
            "2012",
            "2011",
            "2010",
            "2009",
            "2008",
            "2007",
            "2006",
            "2005",
            "2004"
        ],
    },
    "dongman": {
        "area": [
            "国产",
            "日本",
            "欧美",
            "其他"
        ],
        "class": [
            "热血",
            "科幻",
            "搞笑",
            "校园",
            "少年",
            "少女",
            "冒险",
            "动作",
            "推理",
            "机战",
            "战争",
            "情感",
            "励志",
            "亲子",
            "益智",
            "运动",
            "社会",
            "原创",
            "萝莉",
            "其他"
        ],
        "lang": [
            "国语",
            "粤语",
            "英语",
            "日语",
            "韩语",
            "闽南语",
            "其它"
        ],
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        "year": [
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
            "2015",
            "2014",
            "2013",
            "2012",
            "2011",
            "2010",
            "2009",
            "2008",
            "2007",
            "2006",
            "2005",
            "2004"
        ],
    },
}

SLOT_OF = {
    "area": 1,
    "by": 2,
    "class": 3,
    "lang": 4,
    "year": 11
}
FILTER_TITLES = {
    "class": "类型",
    "area": "地区",
    "lang": "语言",
    "year": "年份",
    "by": "排序"
}
BY_OPTIONS = [
    ("", "默认"),
    ("time", "最新"),
    ("hits", "人气"),
    ("score", "评分")
]


def _encrypt(text):
    out = []
    for ch in text:
        idx = VERIFY_CHARS.find(ch)
        code = VERIFY_CHARS[(idx + 3) % 62] if idx >= 0 else ch
        out.append(VERIFY_CHARS[random.randrange(62)] + code + VERIFY_CHARS[random.randrange(62)])
    return base64.b64encode("".join(out).encode("utf-8")).decode("utf-8")


def _clean(text):
    text = re.sub(r"<[^>]+>", " ", text or "")
    text = text.replace("&nbsp;", " ").replace("&amp;", "&").replace("&quot;", '"').replace("&#39;", "'")
    return re.sub(r"\s+", " ", text).strip()


def format_remarks(brand="蝴蝶影视", meta=""):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    if clean_meta:
        return "%s | %s" % (brand, clean_meta)
    return brand


def _brand_content(site_url, body):
    lines = [
        "🦋 蝴蝶影视官方交流群：@tvshare23",
        "当前主站：" + site_url,
        "━" * 28,
        "━" * 7,
    ]
    if body:
        lines.append(body)
    return "\n".join(lines)


class Spider(BaseSpider):
    def __init__(self):
        super(Spider, self).__init__()
        self._cache = {}

    def init(self, extend=""):
        self.extend = extend
        return None

    def _cookie_header(self):
        try:
            return self.net.getCookie(BASE + "/")
        except Exception:
            return ""

    def _raw(self, url, data=None, referer=None):
        headers = {
            "User-Agent": UA,
            "Accept": "text/html,application/xhtml+xml,*/*"
        }
        if referer:
            headers["Referer"] = referer
        options = {
            "headers": headers,
            "timeout": TIMEOUT_MS,
            "cookie": True
        }
        if data is not None:
            options["method"] = "POST"
            options["postType"] = "form"
            options["data"] = data
        resp = self.net.req(url, options)
        if resp.get("error"):
            raise RuntimeError(str(resp.get("error")))
        code = resp.get("code", 0)
        content = resp.get("content", "")
        if isinstance(content, bytes):
            content = content.decode("utf-8", "replace")
        return code, url, content

    def _is_verify(self, text):
        return "robot.php" in text and bool(re.findall(r'encrypt\("([^"]+)"\)', text))

    def _cached(self, url, ttl):
        now = time.time()
        hit = self._cache.get(url)
        if hit and now - hit[1] < ttl:
            return hit[0], hit[2], hit[3]
        status, final, text = self._fetch(url)
        self._cache[url] = (status, now, final, text)
        return status, final, text

    def _fetch(self, url):
        try:
            status, final, text = self._raw(url)
        except Exception:
            status, final, text = self._raw(url)
        if self._is_verify(text):
            seeds = re.findall(r'encrypt\("([^"]+)"\)', text)
            payload = {
                "value": _encrypt(final),
                "token": _encrypt(seeds[-1])
            }
            self._raw(BASE + "/robot.php", data=payload, referer=final)
            status, final, text = self._raw(url)
            if self._is_verify(text):
                raise RuntimeError("站点人机验证未通过")
        return status, final, text

    def _parse_cards(self, text):
        items = []
        seen = set()
        for m in re.finditer(r'<a[^>]+href="(/detail/[^"]+\.html)"[^>]*>(.*?)</a>', text, re.S):
            path, block = m.group(1), m.group(2)
            if path in seen:
                continue
            img = re.search(r'data-original="([^"]+)"', block)
            if not img:
                continue
            seen.add(path)
            anchor = m.group(0)
            title = re.search(r'title="([^"]+)"', anchor)
            name = title.group(1) if title else ""
            if not name:
                alt = re.search(r'alt="([^"]+)"', block)
                name = alt.group(1) if alt else ""
            note = re.search(r'module-item-note">([^<]*)<', block)
            items.append({
                "vod_id": path,
                "vod_name": name,
                "vod_pic": img.group(1),
                "vod_remarks": format_remarks("蝴蝶影视", note.group(1).strip() if note else ""),
                "style": {
                    "type": "rect",
                    "ratio": 0.75
                }
            })
        return items

    def _filters_for(self, slug):
        data = FILTER_DATA.get(slug)
        if not data:
            return []
        groups = []
        for key in ("class", "area", "lang", "year"):
            values = [{"n": "全部", "v": ""}]
            for v in data[key]:
                values.append({"n": v, "v": v})
            groups.append({
                "key": key,
                "name": FILTER_TITLES[key],
                "value": values
            })
        by_values = [{"n": n, "v": v} for v, n in BY_OPTIONS]
        groups.append({
            "key": "by",
            "name": FILTER_TITLES["by"],
            "value": by_values
        })
        return groups

    def homeContent(self, filter):
        classes = [dict(c) for c in CLASSES]
        result = {"class": classes}
        if filter:
            filters = {}
            for cls in CLASSES:
                filters[cls["type_id"]] = self._filters_for(cls["type_id"])
            result["filters"] = filters
        return result

    def homeVideoContent(self):
        try:
            status, final, text = self._fetch(BASE + "/")
            return {"list": self._parse_cards(text)[:36]}
        except Exception as err:
            return {"list": [], "msg": "首页加载失败：%s" % err}
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍

    def _clean_filter(self, slug, filt):
        data = FILTER_DATA.get(slug) or {}
        allowed = {}
        for key in ("class", "area", "lang", "year"):
            allowed[key] = set(data.get(key) or [])
        allowed["by"] = set(v for v, n in BY_OPTIONS)
        name2value = {}
        for key, values in allowed.items():
            for v in values:
                name2value[(key, v)] = v
        for v, n in BY_OPTIONS:
            name2value[("by", n)] = v
        clean = {}
        for key, value in (filt or {}).items():
            value = str(value or "")
            if not value:
                continue
            if value in allowed.get(key, set()):
                clean[key] = value
            elif (key, value) in name2value:
                clean[key] = name2value[(key, value)]
        return clean

    def _show_url(self, slug, page, filt):
        parts = [slug] + [""] * 11
        for key, slot in SLOT_OF.items():
            value = str((filt or {}).get(key) or "")
            if value:
                parts[slot] = value
        if int(page or 1) > 1:
            parts[8] = str(page)
        return BASE + "/show/" + "-".join(urllib.parse.quote(p, safe="") for p in parts) + ".html"

    def _pagecount(self, text, slug):
        best = 1
        for href in re.findall(r'href="(/show/[^"]+)"', text):
            parts = urllib.parse.unquote(href)[len("/show/"):-len(".html")].split("-")
            if len(parts) == 12 and parts[0] == slug and parts[8].isdigit():
                best = max(best, int(parts[8]))
        return best

    def _search_pagecount(self, text, keyword):
        best = 1
        enc = urllib.parse.quote(str(keyword or ""))
        prefix = "/search/" + enc + "-"
        for href in re.findall(r'href="(/search/[^"]+)"', text):
            if not href.startswith(prefix):
                continue
            m = re.search(r"-(\d+)-+\.html$", href)
            if m:
                best = max(best, int(m.group(1)))
        return best

    def _page_result(self, items, page, page_size, pagecount=0):
        count = len(items)
        if count == 0:
            return {
                "list": [],
                "page": page,
                "pagecount": 1,
                "limit": page_size,
                "total": 0
            }
        known = pagecount if pagecount and pagecount >= 1 else 0
        if count >= page_size:
            if known:
                pc = known
                total = 0
            else:
                pc = page + 1
                total = 0
        else:
            if known and known >= page:
                pc = known
            else:
                pc = page
            if pc == page:
                total = (page - 1) * page_size + count
            else:
                total = 0
        return {
            "list": items,
            "page": page,
            "pagecount": pc,
            "limit": page_size,
            "total": total
        }

    def categoryContent(self, tid, pg, filter, extend):
        slug = str(tid or "")
        try:
            page = int(pg)
        except Exception:
            page = 1
        if page < 1:
            page = 1
        try:
            ext = extend if isinstance(extend, dict) else {}
            merged = dict(ext) if ext else (filter if isinstance(filter, dict) else {})
            status, final, text = self._cached(self._show_url(slug, page, self._clean_filter(slug, merged)), 300)
            items = self._parse_cards(text)
            pagecount = self._pagecount(text, slug)
            if page > pagecount:
                pagecount = page
            return self._page_result(items, page, PAGE_SIZE, pagecount)
        except Exception as err:
            return {
                "list": [],
                "page": page,
                "pagecount": 1,
                "limit": PAGE_SIZE,
                "total": 0,
                "msg": "分类加载失败：%s" % err
            }

    def searchContent(self, key, quick, pg="1"):
        keyword = str(key or "").strip()
        try:
            page = int(str(pg))
        except Exception:
            page = 1
        if page < 1:
            page = 1
        if not keyword:
            return {
                "list": [],
                "page": page,
                "pagecount": 1,
                "limit": SEARCH_PAGE_SIZE,
                "total": 0
            }
        try:
            url = BASE + "/search/" + urllib.parse.quote(keyword) + "-" * 10 + str(page) + "-" * 3 + ".html"
            status, final, text = self._fetch(url)
            items = self._parse_cards(text)
            pagecount = self._search_pagecount(text, keyword)
            if page > pagecount:
                pagecount = page
            return self._page_result(items, page, SEARCH_PAGE_SIZE, pagecount)
        except Exception as err:
            return {
                "list": [],
                "page": page,
                "pagecount": 1,
                "limit": SEARCH_PAGE_SIZE,
                "total": 0,
                "msg": "搜索失败：%s" % err
            }

    def _detail(self, video_id):
        cid = str(video_id or "").strip()
        if not cid:
            raise RuntimeError("内容标识无效")
        url = cid if cid.startswith("http") else BASE + (cid if cid.startswith("/") else "/" + cid)
        status, final, text = self._cached(url, 600)
        h1 = re.search(r"<h1[^>]*>([^<]+)</h1>", text)
        if h1:
            name = h1.group(1).strip()
        else:
            t = re.search(r"<title>([^<]+)</title>", text)
            name = re.split(r"详情介绍|在线观看|[-_]", t.group(1))[0].strip() if t else ""
        poster = ""
        pm = re.search(r'module-info-poster.*?<img[^>]+data-original="([^"]+)"', text, re.S)
        if pm:
            poster = pm.group(1)
        meta = {}
        for m in re.finditer(r'module-info-item-title">([^<]+)</span>\s*<div class="module-info-item-content">(.*?)</div>', text, re.S):
            meta[m.group(1).replace("：", "").strip()] = _clean(m.group(2)).rstrip("/").strip()
        synopsis = ""
        for m in re.finditer(r'<div class="module-info-content">(.*?)</div>', text, re.S):
            block = _clean(m.group(1))
            if len(block) > len(synopsis):
                synopsis = block
        groups = {}
        order = []
        for m in re.finditer(r'<a[^>]+href="(/play/[^"]+\.html)"[^>]*>(.*?)</a>', text, re.S):
            path, inner = m.group(1), m.group(2)
            seg = re.search(r'-(\d+)-(\d+)\.html$', path)
            if not seg:
                continue
            sid = seg.group(1)
            ep_name = _clean(inner) or ("第%s集" % seg.group(2))
            ep_name = re.sub(r"[$#]", "", ep_name).strip() or ("第%s集" % seg.group(2))
            if sid not in groups:
                groups[sid] = []
                order.append(sid)
            if not any(e["id"] == path for e in groups[sid]):
                groups[sid].append({"name": ep_name, "id": path})
        if not order:
            raise RuntimeError("详情页未找到播放地址")
        related = []
        rel_block = ""
        m = re.search(r'<h2 class="module-title">相关推荐</h2>(.*?)</div>\s*</div>\s*</div>', text, re.S)
        if m:
            rel_block = m.group(1)
        else:
            i = text.find("相关推荐")
            if i >= 0:
                rel_block = text[i:i + 6000]
        for path, title in re.findall(r'<a href="(/detail/[^"]+\.html)" title="([^"]+)"', rel_block):
            clean = re.sub(r"[$#]", "", title).strip()
            if not clean:
                clean = path.rsplit("/", 1)[-1]
            if not any(p == path for _t, p in related):
                related.append((clean, path))
        froms = []
        urls = []
        for sid in order:
            froms.append("蝴蝶专线")
            urls.append("#".join("%s$%s" % (e["name"], e["id"]) for e in groups[sid]))
        if related:
            froms.append("相关推荐")
            urls.append("#".join("%s$%s" % (title, path) for title, path in related))
        if synopsis:
            content = _brand_content(BASE, synopsis)
        else:
            body_lines = [
                "标题：" + name,
                "分类：" + str(meta.get("类型", "")),
                "片源：" + BASE,
                "编号：" + cid,
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            ]
            for title, _path in related[:6]:
                body_lines.append(title)
            content = _brand_content(BASE, "\n".join(body_lines))
        vod = {
            "vod_id": cid,
            "vod_name": name,
            "vod_pic": poster,
            "vod_bg": poster,
            "vod_background": poster,
            "vod_banner": poster,
            "vod_remarks": format_remarks("蝴蝶影视", meta.get("集数", "")),
            "type_name": meta.get("类型", ""),
            "vod_actor": BRAND_ACTOR,
            "vod_director": BRAND_DIRECTOR,
            "vod_content": content,
            "vod_play_from": "$$$".join(froms),
            "vod_play_url": "$$$".join(urls),
            "style": {
                "type": "rect",
                "ratio": 0.75
            }
        }
        return {"list": [vod]}

    def detailContent(self, ids):
        if not ids:
            return {"list": []}
        responses = []
        for video_id in ids:
            try:
                response = self._detail(video_id)
            except Exception as e:
                return {
                    "list": [],
                    "msg": str(e) or "详情获取失败"
                }
            responses.append(response)
        merged = []
        for response in responses:
            merged.extend(response.get("list") or [])
        return {**responses[0], "list": merged}

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        pid = str(id or "").strip()
        if not pid:
            return {"parse": 0, "url": "", "msg": "播放标识无效"}
        if "/detail/" in pid:
            try:
                durl = pid if pid.startswith("http") else BASE + (pid if pid.startswith("/") else "/" + pid)
                _st, _fin, dtext = self._fetch(durl)
            except Exception as err:
                return {"parse": 0, "url": "", "msg": "详情加载失败：%s" % err}
            first = re.search(r'href="(/play/[^"]+\.html)"', dtext)
            if not first:
                return {"parse": 0, "url": "", "msg": "未找到播放地址"}
            pid = first.group(1)
        url = pid if pid.startswith("http") else BASE + (pid if pid.startswith("/") else "/" + pid)
        try:
            status, final, text = self._fetch(url)
        except Exception as err:
            return {"parse": 0, "url": "", "msg": "播放页加载失败：%s" % err}
        m = re.search(r"player_aaaa\s*=\s*(\{.*?\})\s*</script>", text, re.S)
        if not m:
            return {"parse": 0, "url": "", "msg": "未找到播放数据"}
        try:
            data = json.loads(m.group(1))
        except Exception as err:
            return {"parse": 0, "url": "", "msg": "播放数据解析失败：%s" % err}
        raw = str(data.get("url") or "")
        if not raw:
            return {"parse": 0, "url": "", "msg": "播放地址为空"}
        if raw.startswith("http") and (".m3u8" in raw or ".mp4" in raw):
            return {"parse": 0, "url": raw, "header": {"User-Agent": UA, "Referer": BASE + "/"}}
        real = self._decode_vid(raw)
        if "baidu.com/404" in real or real.endswith("/404.mp4"):
            real = ""
        if real.startswith("http") and ".m3u8" not in real.lower():
            return {"parse": 0, "url": real, "header": {"User-Agent": UA, "Referer": BASE + "/"}}
        if real.startswith("http"):
            tok = self._b64url(real)
            return {
                "parse": 0,
                "url": self.proxyUrl({
                    "act": "pl",
                    "u": tok
                }),
                "header": {"User-Agent": UA}
            }
        relay = self._page_relay(raw)
        page_url = relay or (BASE + "/kkyplayer/index.php?vid=" + urllib.parse.quote(raw, safe=""))
        hdr = {"User-Agent": UA, "Referer": final}
        ck = self._cookie_header()
        if ck:
            hdr["Cookie"] = ck
        return {"parse": 1, "url": page_url, "header": hdr}

    def _page_relay(self, enc):
        return self.proxyUrl({
            "act": "kky",
            "vid": str(enc)
        })

    def _b64url(self, text):
        return base64.urlsafe_b64encode(str(text).encode("utf-8")).decode("ascii").rstrip("=")

    def _b64url_decode(self, token):
        pad = "=" * (-len(str(token)) % 4)
        return base64.urlsafe_b64decode(str(token) + pad).decode("utf-8", "replace")

    def proxy(self, params):
        if not isinstance(params, dict):
            params = {}
        act = str(params.get("act", "") or "")
        if act == "pl":
            return self._proxy_pl(str(params.get("u", "") or ""))
        if act == "sg":
            return self._proxy_sg(str(params.get("u", "") or ""))
        if act == "kky":
            return self._proxy_kky(str(params.get("vid", "") or ""))
        return [404, "text/plain", b""]

    def _proxy_pl(self, token):
        if not token:
            return [400, "text/plain", b"missing u"]
        try:
            target = self._b64url_decode(token)
        except Exception:
            return [400, "text/plain", b"bad u"]
        if not target.startswith("http"):
            return [400, "text/plain", b"bad u"]
        headers = {
            "User-Agent": UA,
            "Referer": BASE + "/"
        }
        try:
            resp = self.net.req(target, {
                "headers": headers,
                "timeout": TIMEOUT_MS,
                "cookie": True
            })
        except Exception:
            return [502, "text/plain", b"proxy fetch failed"]
        if resp.get("error"):
            return [502, "text/plain", b"proxy fetch failed"]
        if not 200 <= resp.get("code", 0) < 300:
            return [502, "text/plain", b"proxy upstream error"]
        text = resp.get("content", "")
        if isinstance(text, bytes):
            text = text.decode("utf-8", "replace")
        if "#EXTM3U" not in text:
            return [502, "text/plain", b"not m3u8"]
        if "#EXT-X-STREAM-INF" in text:
            uris = [x for x in text.splitlines() if x and not x.startswith("#")]
            if uris:
                child = urllib.parse.urljoin(target, uris[0])
                try:
                    resp2 = self.net.req(child, {
                        "headers": headers,
                        "timeout": TIMEOUT_MS,
                        "cookie": True
                    })
                    if resp2.get("code", 0) == 200 and not resp2.get("error"):
                        child_text = resp2.get("content", "")
                        if isinstance(child_text, bytes):
                            child_text = child_text.decode("utf-8", "replace")
                        if "#EXTM3U" in child_text:
                            text = child_text
                            target = child
                except Exception:
                    pass
        lines = []
        for ln in text.splitlines():
            if ln and not ln.startswith("#"):
                full = urllib.parse.urljoin(target, ln)
                tok = self._b64url(full)
                lines.append(self.proxyUrl({
                    "act": "sg",
                    "u": tok
                }))
            else:
                lines.append(ln)
        body = ("\n".join(lines) + "\n").encode("utf-8")
        return [200, "application/vnd.apple.mpegurl", body]

    def _proxy_sg(self, token):
        if not token:
            return [400, "text/plain", b"missing u"]
        try:
            target = self._b64url_decode(token)
        except Exception:
            return [400, "text/plain", b"bad u"]
        if not target.startswith("http"):
            return [400, "text/plain", b"bad u"]
        headers = {
            "User-Agent": UA,
            "Referer": BASE + "/"
        }
        try:
            resp = self.net.req(target, {
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                "headers": headers,
                "timeout": TIMEOUT_MS,
                "buffer": 3,
                "cookie": True
            })
        except Exception:
            return [502, "text/plain", b"proxy fetch failed"]
        if resp.get("error"):
            return [502, "text/plain", b"proxy fetch failed"]
        if not 200 <= resp.get("code", 0) < 300:
            return [502, "text/plain", b"proxy upstream error"]
        raw = resp.get("content", b"")
        if isinstance(raw, str):
            raw = raw.encode("utf-8")
        if len(raw) > 20 * 1024 * 1024:
            return [502, "text/plain", b"body over 20MiB"]
        ctype = "application/octet-stream"
        for key, value in (resp.get("headers") or {}).items():
            if str(key).lower() == "content-type":
                if isinstance(value, list):
                    ctype = value[0] if value else ctype
                else:
                    ctype = str(value)
                break
        return [200, ctype, raw]

    def _proxy_kky(self, enc):
        if not enc:
            return [404, "text/plain", b""]
        try:
            _st, _fin, html = self._fetch(BASE + "/kkyplayer/index.php?vid=" + urllib.parse.quote(enc, safe=""))
        except Exception:
            return [502, "text/plain", b"proxy fetch failed"]
        html = html.replace('src="/', 'src="%s/' % BASE).replace("src='/'", "")
        html = html.replace('href="/', 'href="%s/' % BASE)
        body = html.encode("utf-8")
        return [200, "text/html; charset=utf-8", body]

    def _decode_vid(self, enc):
        key = "vid:" + str(enc)
        hit = self._cache.get(key)
        if hit:
            return hit[0]
        for _attempt in range(2):
            real = self._decode_once(enc)
            if real.startswith("http"):
                self._cache[key] = (real, time.time(), real, real)
                return real
            self.net.sleep(250)
        return ""

    def _decode_once(self, enc):
        try:
            resp = self.net.req(BASE + "/kkyplayer/api.php", {
                "method": "POST",
                "postType": "form",
                "data": {"vid": enc},
                "headers": {
                    "User-Agent": UA,
                    "Referer": BASE + "/"
                },
                "timeout": TIMEOUT_MS,
                "cookie": True
            })
            if resp.get("error"):
                return ""
            data = json.loads(resp.get("content") or "")
            text = str((data.get("data") or {}).get("url") or "")
            if not text:
                return ""
            raw = base64.b64decode(text + "=" * (-len(text) % 4)).decode("utf-8", "replace")
            out = []
            for i in range(0, len(raw) - 2, 3):
                ch = raw[i + 1]
                idx = VERIFY_CHARS.find(ch)
                out.append(VERIFY_CHARS[(idx - 3) % 62] if idx >= 0 else ch)
            return "".join(out)
        except Exception:
            return ""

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
