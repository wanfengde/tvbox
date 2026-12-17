# 爱站动漫 Python蜘蛛 v1.1.0 作者：未知 2026-12-03
# -*- coding: utf-8 -*-

import base64
import json
import re
import urllib.parse

TIMEOUT_MS = 8000

try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        pass


BRAND_NAME = "蝴蝶影视"
BRAND_ACTOR = "🦋 TG群: @tvshare23"
BRAND_DIRECTOR = "🦋 蝴蝶影视"
TG_GROUP = "https://t.me/tvshare23"
LINE_NAME = "蝴蝶专线"
HOST = "https://bg.girigirilove.com"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
GENRES = [
    "剧情",
    "动作",
    "冒险",
    "喜剧",
    "爱情",
    "科幻",
    "奇幻",
    "恐怖",
    "悬疑",
    "战争",
    "日常",
    "机甲",
    "校园",
    "热血",
    "后宫",
    "百合",
    "乙女",
    "异世界",
    "魔法少女",
    "运动",
    "音乐",
    "职场",
    "萌",
    "爱抖露"
]
MONTHS = [
    "一月",
    "四月",
    "七月",
    "十月"
]
LANGS = [
    "国语",
    "日语"
]


def _format_remarks(brand, meta):
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(
        r"[\r\n\t]+",
        " ",
        clean_meta
    ).strip()
    if clean_meta:
        return "%s | %s" % (brand, clean_meta)
    return brand


class Spider(BaseSpider):
    def __init__(self):
        super(Spider, self).__init__()
        self.siteUrl = HOST
        self.tgGroup = TG_GROUP
        self.brandActor = BRAND_ACTOR
        self.brandDirector = BRAND_DIRECTOR
        self._ua = UA
        self.options = {}
        self.classes = [
            {
                "type_id": "2",
                "type_name": "日番"
            },
            {
                "type_id": "3",
                "type_name": "美番"
            },
            {
                "type_id": "21",
                "type_name": "劇場版"
            },
            {
                "type_id": "20",
                "type_name": "真人番劇"
            },
            {
                "type_id": "24",
                "type_name": "BD副音軌"
            }
        ]
        self.filters = self._build_filters()

    def _build_filters(self):
        filters = {}
        for c in self.classes:
            tid = c["type_id"]
            month_opts = [
                {
                    "n": "全部",
                    "v": ""
                }
            ]
            for item in MONTHS:
                month_opts.append(
                    {
                        "n": item,
                        "v": item
                    }
                )
            genre_opts = [
                {
                    "n": "全部",
                    "v": ""
                }
            ]
            for item in GENRES:
                genre_opts.append(
                    {
                        "n": item,
                        "v": item
                    }
                )
            lang_opts = [
                {
                    "n": "全部",
                    "v": ""
                }
            ]
            for item in LANGS:
                lang_opts.append(
                    {
                        "n": item,
                        "v": item
                    }
                )
            filters[tid] = [
                {
                    "key": "month",
                    "name": "月份",
                    "value": month_opts
                },
                {
                    "key": "genre",
                    "name": "类型",
                    "value": genre_opts
                },
                {
                    "key": "lang",
                    "name": "语言",
                    "value": lang_opts
                }
            ]
        return filters

    def init(self, extend=""):
        if isinstance(extend, dict):
            self.options = extend
        elif isinstance(extend, str) and extend.strip():
            try:
                self.options = json.loads(extend.strip())
            except Exception:
                self.options = {}
        return None

    def getDependence(self):
        return []

    def isVideoFormat(self, url):
        if not url:
            return False
        low = str(url).lower()
        return ".m3u8" in low or ".mp4" in low

    def manualVideoCheck(self):
        return False

    def destroy(self):
        self.options = {}

    def _fetch(self, url, params=None):
        headers = {
            "User-Agent": UA,
            "Referer": HOST + "/",
            "Accept": "*/*",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Connection": "keep-alive"
        }
        options = {
            "headers": headers,
            "timeout": TIMEOUT_MS
        }
        if params:
            options["params"] = params
        last_err = ""
        for attempt in range(2):
            try:
                resp = self.net.req(url, options)
            except Exception as exc:
                last_err = str(exc)
                if attempt == 0:
                    continue
                raise RuntimeError(last_err)
            if resp.get("error"):
                last_err = str(resp.get("error"))
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                if attempt == 0:
                    continue
                raise RuntimeError(last_err)
            code = resp.get("code", 0)
            if not 200 <= code < 300:
                if code in (451, 403, 429) and attempt == 0:
                    continue
                raise RuntimeError("HTTP %s" % code)
            text = resp.get("content", "")
            if isinstance(text, bytes):
                text = text.decode("utf-8", errors="ignore")
            if text:
                return text
            last_err = "HTTP %s empty body" % code
            if attempt == 0:
                continue
            raise RuntimeError(last_err)
        raise RuntimeError(last_err or "fetch failed")

    def _abs(self, url):
        if not url:
            return ""
        if url.startswith("http"):
            return url
        if url.startswith("/"):
            return HOST + url
        return HOST + "/" + url

    def _poster_url(self, raw_url):
        if not raw_url:
            return ""
        return self.proxyUrl(
            {
                "type": "img",
                "url": raw_url
            }
        )

    def _image_mime(self, raw):
        if raw.startswith(b"\xff\xd8\xff"):
            return "image/jpeg"
        if raw.startswith(b"\x89PNG\r\n\x1a\n"):
            return "image/png"
        if raw.startswith(b"GIF8"):
            return "image/gif"
        if raw.startswith(b"RIFF") and len(raw) >= 12:
            if raw[8:12] == b"WEBP":
                return "image/webp"
        return ""

    def proxy(self, params):
        target = ""
        if isinstance(params, dict):
            target = str(params.get("url") or "")
        if not target:
            return [
                404,
                "text/plain",
                b"missing url"
            ]
        headers = {
            "User-Agent": UA,
            "Referer": HOST + "/",
            "Accept": "image/*,*/*"
        }
        try:
            resp = self.net.req(
                target,
                {
                    "headers": headers,
                    "timeout": TIMEOUT_MS,
                    "buffer": 3
                }
            )
        except Exception as exc:
            return [
                502,
                "text/plain",
                ("proxy fetch failed: %s" % str(exc)).encode("utf-8")
            ]
        if resp.get("error"):
            return [
                502,
                "text/plain",
                ("proxy fetch failed: %s" % str(resp.get("error"))).encode("utf-8")
            ]
        code = resp.get("code", 0)
        if not 200 <= code < 300:
            return [
                502,
                "text/plain",
                ("proxy upstream HTTP %s" % code).encode("utf-8")
            ]
        raw = resp.get("content", b"")
        if isinstance(raw, str):
            raw = raw.encode("utf-8")
        if len(raw) > 20971520:
            return [
                502,
                "text/plain",
                b"proxy body over 20 MiB"
            ]
        mime = self._image_mime(raw)
        if not mime:
            return [
                502,
                "text/plain",
                b"proxy unknown image magic"
            ]
        return [
            200,
            mime,
            raw
        ]

    def _cards(self, html_text):
        videos = []
        seen = set()
        pattern = re.compile(
            r'class="public-list-exp" href="/GV(\d+)/" title="([^"]*)"><img[^>]*data-src="([^"]+)"[^>]*>(.*?)</a>',
            re.S
        )
        for m in pattern.finditer(html_text):
            vid, name, pic, inner = m.groups()
            if vid in seen:
                continue
            seen.add(vid)
            rm = re.search(r"public-list-prb[^>]*>([^<]*)<", inner)
            remarks = ""
            if rm:
                remarks = rm.group(1).strip()
            videos.append(
                {
                    "vod_id": vid,
                    "vod_name": name,
                    "vod_pic": self._poster_url(self._abs(pic)),
                    "vod_remarks": _format_remarks(BRAND_NAME, remarks),
                    "style": {
                        "type": "rect",
                        "ratio": 0.75
                    }
                }
            )
        return videos

    def _show_url(self, tid, pg, extend):
        extend = extend or {}
        segs = [
            str(tid),
            extend.get("month") or "",
            "",
            extend.get("genre") or "",
            extend.get("lang") or "",
            "",
            "",
            "",
            str(pg),
            "",
            "",
            ""
        ]
        return HOST + "/show/" + "-".join(segs) + "/"

    def homeContent(self, filter):
        result = {
            "class": self.classes
        }
        if filter:
            result["filters"] = self.filters
        return result

    def homeVideoContent(self):
        html_text = self._fetch(HOST + "/")
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        return {"list": self._cards(html_text)[:48]}

    def categoryContent(self, tid, pg, filter, extend):
        try:
            page = int(pg)
        except Exception:
            page = 1
        if page < 1:
            page = 1
        html_text = self._fetch(self._show_url(tid, page, extend))
        videos = self._cards(html_text)
        if not videos:
            return {
                "list": [],
                "page": page,
                "pagecount": 1,
                "limit": 48,
                "total": 0
            }
        pm = re.search(r"(\d+)\s*/\s*(\d+)页", html_text)
        if pm:
            pagecount = int(pm.group(2))
        else:
            pagecount = page
        if pagecount < 1:
            pagecount = 1
        if len(videos) < 48 and page == pagecount:
            total = (page - 1) * 48 + len(videos)
        else:
            total = 0
        return {
            "list": videos,
            "page": page,
            "pagecount": pagecount,
            "limit": 48,
            "total": total
        }

    def _text(self, html_text):
        t = re.sub(
            r"<script.*?</script>|<style.*?</style>",
            " ",
            html_text,
            flags=re.S
        )
        t = re.sub(r"<[^>]+>", " ", t)
        t = t.replace("&nbsp;", " ")
        return re.sub(r"\s+", " ", t).strip()

    def _grab(self, pat, text):
        m = re.search(pat, text)
        if m:
            return m.group(1).strip()
        return ""

    def _build_content(self, name, genre, did, related, intro):
        brand_lines = [
            "🦋 蝴蝶影视官方交流群：@tvshare23",
            "当前主站：" + HOST,
            "━" * 28,
            "━" * 7
        ]
        lines = list(brand_lines)
        if intro:
            lines.append(intro)
            return "\n".join(lines)
        lines.append("标题：" + name)
        lines.append("分类：" + genre)
        lines.append("片源：" + HOST)
        lines.append("编号：" + did)
        for rel_id, rel_title in related[:6]:
            lines.append(rel_title)
        return "\n".join(lines)

    def _detail(self, video_id):
        did = str(video_id)
        html_text = self._fetch(HOST + "/GV" + did + "/")
        tm = re.search(r"<title>([^_<]+)", html_text)
        name = ""
        if tm:
            name = tm.group(1).strip()
        if not name:
            raise RuntimeError("detail empty: " + did)
        pm = re.search(
            r'class="detail-pic"><img[^>]*data-src="([^"]+)"',
            html_text
        )
        pic = ""
        if pm:
            pic = self._abs(pm.group(1))
        text = self._text(html_text)
        status = self._grab(r"(更新至\d+集)", text)
        actor_raw = self._grab(r"演员\s*:\s*(.*?)\s*类型\s*:", text)
        director = self._grab(r"导演\s*:\s*([^,，]+)", text)
        year = self._grab(r"(\d{4})\s*·", text)
        genre_raw = self._grab(r"类型\s*:\s*(.*?)\s*\d{4}\s*·", text)
        genre = genre_raw.replace(",", " ")
        genre = genre.replace("，", " ")
        genre = re.sub(r"\s+", " ", genre).strip()
        area = ""
        intro = ""
        im = re.search(r"简介\s*角色(.*?)(?:展开|角色表)", text)
        if im:
            intro = re.sub(r"#\S+", "", im.group(1))
            intro = re.sub(r"\s+", " ", intro).strip()
        actors = []
        if actor_raw:
            cleaned = actor_raw.replace(",", " ")
            cleaned = cleaned.replace("，", " ")
            for part in cleaned.split():
                if part:
                    actors.append(part)
        eps_by_sid = {}
        order = []
        for m in re.finditer(
            r'href="/playGV(\d+)-(\d+)-(\d+)/"[^>]*>([^<]*)</a>',
            html_text
        ):
            vid2, sid, nid, label = m.groups()
            if vid2 != did:
                continue
            if sid not in eps_by_sid:
                eps_by_sid[sid] = []
                order.append(sid)
            label = label.strip()
            if not label or label.isdigit():
                label = "第%02d集" % int(nid)
            eps_by_sid[sid].append((int(nid), label))
        labels = re.findall(
            r'swiper-slide"[^>]*>\s*(?:<i[^>]*></i>)?\s*(?:&nbsp;)?\s*([^<]+?)\s*<span class="badge">(\d+)</span>',
            html_text
        )
        label_map = {}
        counts = {}
        for sid in order:
            counts[sid] = len(eps_by_sid[sid])
        used = set()
        for lab, cnt in labels:
            for sid in order:
                if sid not in used and counts.get(sid) == int(cnt):
                    label_map[sid] = lab.strip()
                    used.add(sid)
                    break
        if len(label_map) < len(order) and len(labels) == len(order):
            for sid, pair in zip(order, labels):
                if sid not in label_map:
                    label_map[sid] = pair[0].strip()
        froms = []
        urls = []
        for sid in order:
            eps = sorted(eps_by_sid[sid])
            lab = label_map.get(sid) or ("线路" + sid)
            if len(order) == 1:
                froms.append(LINE_NAME)
            else:
                froms.append(LINE_NAME + "-" + lab)
            ep_parts = []
            for nid, label2 in eps:
                clean_label = label2.replace("$", "")
                clean_label = clean_label.replace("#", "")
                ep_parts.append(
                    "%s$%s-%s-%s" % (clean_label, did, sid, nid)
                )
            urls.append("#".join(ep_parts))
        related = []
        seen_rel = set()
        rel_idx = html_text.find("相关作品")
        if rel_idx >= 0:
            rel_html = html_text[rel_idx:]
            for rel_id, rel_title in re.findall(
                r'class="public-list-exp" href="/GV(\d+)/" title="([^"]*)"',
                rel_html
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            ):
                if rel_id == did:
                    continue
                if rel_id in seen_rel:
                    continue
                seen_rel.add(rel_id)
                related.append((rel_id, rel_title))
        if related:
            froms.append(LINE_NAME + "-相关作品")
            rel_parts = []
            for rel_id, rel_title in related:
                rel_url = HOST + "/GV" + rel_id + "/"
                rel_name = rel_title.replace("$", "")
                rel_name = rel_name.replace("#", "")
                rel_parts.append("%s@@@%s" % (rel_url, rel_name))
            urls.append("#".join(rel_parts))
        if not froms:
            raise RuntimeError("no episodes: " + did)
        vod = {
            "vod_id": did,
            "vod_name": name,
            "vod_pic": self._poster_url(pic),
            "vod_bg": pic,
            "vod_background": pic,
            "vod_banner": pic,
            "vod_year": year,
            "vod_area": area,
            "vod_remarks": _format_remarks(BRAND_NAME, status),
            "vod_actor": BRAND_ACTOR,
            "vod_director": BRAND_DIRECTOR,
            "vod_content": self._build_content(
                name,
                genre,
                did,
                related,
                intro
            ),
            "type_name": genre,
            "vod_play_from": "$$$".join(froms),
            "vod_play_url": "$$$".join(urls)
        }
        return {"list": [vod]}

    def detailContent(self, ids):
        if not ids:
            return {"list": []}
        try:
            responses = []
            for video_id in ids:
                responses.append(self._detail(video_id))
        except Exception as exc:
            msg = str(exc)
            if not msg:
                msg = "detail failed"
            return {
                "list": [],
                "msg": msg
            }
        merged = []
        for response in responses:
            merged.extend(response.get("list", []))
        return {"list": merged}

    def _extract_play_url(self, html_text):
        m = re.search(
            r"player_aaaa\s*=\s*(\{.*?\})\s*</script>",
            html_text,
            re.S
        )
        if not m:
            return ""
        try:
            data = json.loads(m.group(1))
        except Exception:
            return ""
        raw = data.get("url") or ""
        try:
            enc = int(data.get("encrypt") or 0)
        except Exception:
            enc = 0
        try:
            if enc == 2:
                raw = raw + "=" * (-len(raw) % 4)
                url = urllib.parse.unquote(
                    base64.b64decode(raw).decode("utf-8", "ignore")
                )
            elif enc == 1:
                url = urllib.parse.unquote(raw)
            else:
                url = raw
        except Exception:
            return ""
        return url

    def _resolve_first_episode(self, detail_url):
        try:
            html_text = self._fetch(detail_url)
        except Exception:
            return ""
        first = None
        for m in re.finditer(
            r'href="/playGV(\d+)-(\d+)-(\d+)/"',
            html_text
        ):
            first = m.groups()
            break
        if not first:
            return ""
        vid2, sid, nid = first
        play_page = HOST + "/playGV" + vid2 + "-" + sid + "-" + nid + "/"
        try:
            play_html = self._fetch(play_page)
        except Exception:
            return ""
        return self._extract_play_url(play_html)

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        raw_target = str(id).strip()
        header = {
            "User-Agent": UA,
            "Referer": HOST + "/"
        }
        if "@@@" in raw_target:
            detail_url = raw_target.split("@@@", 1)[0].strip()
            play_url = self._resolve_first_episode(detail_url)
            if play_url:
                return {
                    "parse": 0,
                    "playUrl": "",
                    "url": play_url,
                    "header": header
                }
            return {
                "parse": 1,
                "playUrl": "",
                "url": detail_url,
                "header": header
            }
        html_text = self._fetch(HOST + "/playGV" + raw_target + "/")
        url = self._extract_play_url(html_text)
        if url and (".m3u8" in url or ".mp4" in url):
            return {
                "parse": 0,
                "playUrl": "",
                "url": url,
                "header": header
            }
        if url:
            return {
                "parse": 1,
                "playUrl": "",
                "url": url,
                "header": header
            }
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        return {
            "parse": 1,
            "playUrl": "",
            "url": HOST + "/playGV" + raw_target + "/",
            "header": header
        }

    def searchContent(self, key, quick, pg="1"):
        try:
            page = int(pg)
        except Exception:
            page = 1
        if page < 1:
            page = 1
        if page > 1:
            return {
                "list": [],
                "page": page,
                "pagecount": 1,
                "limit": 50,
                "total": 0
            }
        data = json.loads(
            self._fetch(
                HOST + "/index.php/ajax/suggest",
                {
                    "mid": 1,
                    "wd": key,
                    "limit": 50
                }
            )
        )
        videos = []
        for item in data.get("list") or []:
            videos.append(
                {
                    "vod_id": str(item.get("id")),
                    "vod_name": item.get("name") or "",
                    "vod_pic": self._poster_url(
                        self._abs(item.get("pic") or "")
                    ),
                    "vod_remarks": _format_remarks(BRAND_NAME, ""),
                    "style": {
                        "type": "rect",
                        "ratio": 0.75
                    }
                }
            )
        total = data.get("total")
        if not isinstance(total, int):
            total = len(videos)
        return {
            "list": videos,
            "page": page,
            "pagecount": 1,
            "limit": 50,
            "total": total
        }

    def liveContent(self, url=""):
        return {"list": []}

# --- System Signature ---
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
