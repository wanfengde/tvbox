# 兔岛影院 FongMi 爬虫 v1.1.0（Rocky，2026-12-02）
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
import base64
import gzip
import json
import re
import urllib.parse
import zlib

from base.spider import Spider as BaseSpider

TIMEOUT_MS = 8000


def format_remarks(brand="蝴蝶影视", meta=""):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    if clean_meta:
        return "%s | %s" % (brand, clean_meta)
    return brand


class Spider(BaseSpider):
    DEFAULT_HOST = "https://www.ct0592.com"
    UA = "Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36"
    POSTER_RATIO = 0.67
    PAGE_SIZE = 42
    SITE_NAME = "兔岛影院"
    CATS = [
        (
            '1',
            '电影',
            [
                (
                    '5',
                    '动作片',
                ),
                (
                    '6',
                    '爱情片',
                ),
                (
                    '7',
                    '科幻片',
                ),
                (
                    '8',
                    '恐怖片',
                ),
                (
                    '9',
                    '战争片',
                ),
                (
                    '10',
                    '喜剧片',
                ),
                (
                    '11',
                    '纪录片',
                ),
                (
                    '12',
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                    '剧情片',
                ),
                (
                    '28',
                    '悬疑片',
                ),
                (
                    '29',
                    '犯罪片',
                ),
            ],
        ),
        (
            '2',
            '电视剧',
            [
                (
                    '13',
                    '国产剧',
                ),
                (
                    '14',
                    '港剧',
                ),
                (
                    '15',
                    '欧美剧',
                ),
                (
                    '16',
                    '韩剧',
                ),
                (
                    '32',
                    '台湾剧',
                ),
                (
                    '33',
                    '日本剧',
                ),
                (
                    '34',
                    '海外剧',
                ),
                (
                    '42',
                    '泰剧',
                ),
                (
                    '60',
                    '亚洲剧',
                ),
            ],
        ),
        (
            '3',
            '综艺',
            [
                (
                    '45',
                    '国产综艺',
                ),
                (
                    '46',
                    '日韩综艺',
                ),
                (
                    '47',
                    '港台综艺',
                ),
                (
                    '48',
                    '欧美综艺',
                ),
            ],
        ),
        (
            '4',
            '动漫',
            [
                (
                    '49',
                    '国产动漫',
                ),
                (
                    '50',
                    '日韩动漫',
                ),
                (
                    '51',
                    '欧美动漫',
                ),
                (
                    '52',
                    '动漫电影',
                ),
                (
                    '53',
                    '港台动漫',
                ),
                (
                    '54',
                    '海外动漫',
                ),
            ],
        ),
        (
            '30',
            '短剧',
            [
                (
                    '61',
                    '有声动漫',
                ),
                (
                    '62',
                    '女频恋爱',
                ),
                (
                    '63',
                    '反转爽剧',
                ),
                (
                    '64',
                    '脑洞悬疑',
                ),
                (
                    '65',
                    '年代穿越',
                ),
                (
                    '66',
                    '古装仙侠',
                ),
                (
                    '67',
                    '现代都市',
                ),
                (
                    '69',
                    '爽文短剧',
                ),
            ],
        ),
        (
            '55',
            '预告',
            [],
        ),
    ]
    BAD_NAMES = [
        '猜你喜欢',
        '热播',
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        '排行',
        '推荐',
        '相关',
    ]
    THUMB_RE = re.compile(r'<a[^>]*class="[^"]*stui-vodlist__thumb[^"]*"[^>]*>[\s\S]*?</a>')
    FALLBACK_RE = re.compile(r'href="/ct0vod/(\d+)\.html"[^>]*title="([^"]*)"')
    EP_RE = re.compile(r'<a[^>]+href="(/ct0player/\d+-\d+-\d+\.html)"[^>]*>([\s\S]*?)</a>')

    def init(self, extend=""):
        self.host = self.DEFAULT_HOST
        if isinstance(extend, dict):
            host = str(extend.get("host") or "").strip()
            if host.startswith("http"):
                self.host = host.rstrip("/")
        elif isinstance(extend, str) and extend.strip().startswith("http"):
            self.host = extend.strip().rstrip("/")
        self.meta_cache = {}
        return None

    def _fetch_once(self, url, referer=None):
        headers = {
            "User-Agent": self.UA,
            "Referer": referer or (self.host + "/"),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9",
            "Accept-Encoding": "gzip, deflate",
        }
        try:
            resp = self.net.req(url, {"headers": headers, "timeout": TIMEOUT_MS, "buffer": 3})
        except Exception:
            return ""
        if resp.get("error"):
            return ""
        if resp.get("code", 0) >= 400:
            return ""
        raw = resp.get("content") or b""
        if isinstance(raw, str):
            raw = raw.encode("utf-8", "ignore")
        resp_headers = resp.get("headers") or {}
        enc = ""
        if isinstance(resp_headers, dict):
            enc = resp_headers.get("Content-Encoding") or resp_headers.get("content-encoding") or ""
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
        return raw.decode("utf-8", "replace")

    def _fetch(self, path, referer=None):
        url = path if str(path).startswith("http") else self.host + "/" + str(path).lstrip("/")
        text = self._fetch_once(url, referer)
        if not text:
            text = self._fetch_once(url, referer)
        return text

    def _strip(self, s):
        t = re.sub(r"<[^>]+>", "", str(s or ""))
        t = t.replace("&nbsp;", " ").replace("&amp;", "&")
        return re.sub(r"\s+", " ", t).strip()

    def _abs(self, href):
        if not href:
            return ""
        u = str(href).replace("&amp;", "&").strip()
        if u.startswith("http://") or u.startswith("https://"):
            return u
        if u.startswith("//"):
            return "https:" + u
        if u.startswith("/"):
            return self.host + u
        return self.host + "/" + u

    def _is_video(self, u):
        s = str(u or "").lower()
        return any(ext in s for ext in (".m3u8", ".mp4", ".flv", ".ts", ".mkv", ".avi"))

    def _parse_vodlist(self, html_text):
        text = str(html_text or "")
        items = []
        seen = set()
        for m in self.THUMB_RE.finditer(text):
            block = m.group(0)
            idm = re.search(r'href="/ct0vod/(\d+)\.html"', block)
            if not idm:
                continue
            vid = idm.group(1)
            if vid in seen:
                continue
            seen.add(vid)
            tm = re.search(r'title="([^"]*)"', block)
            title = self._strip(tm.group(1)) if tm else ""
            if not title:
                continue
            pm = re.search(r'data-original="([^"]*)"', block)
            pic = self._abs(pm.group(1)) if pm else ""
            rm = re.search(r'<span[^>]*class="pic-text[^"]*"[^>]*>([^<]+)</span>', block)
            remarks = self._strip(rm.group(1)) if rm else ""
            items.append({
                "vod_id": vid,
                "vod_name": title,
                "vod_pic": pic,
                "vod_remarks": format_remarks("蝴蝶影视", remarks),
                "style": {"type": "rect", "ratio": self.POSTER_RATIO},
            })
            self.meta_cache[vid] = {"remark": remarks}
        if not items:
            for m2 in self.FALLBACK_RE.finditer(text):
                if m2.group(1) in seen:
                    continue
                seen.add(m2.group(1))
                items.append({
                    "vod_id": m2.group(1),
                    "vod_name": self._strip(m2.group(2)),
                    "vod_pic": "",
                    "vod_remarks": format_remarks("蝴蝶影视", ""),
                    "style": {"type": "rect", "ratio": self.POSTER_RATIO},
                })
                self.meta_cache[m2.group(1)] = {"remark": ""}
        return items

    def homeContent(self, filter=False):
        classes = [{"type_id": cid, "type_name": name} for cid, name, _subs in self.CATS]
        result = {"class": classes}
        if filter:
            filters = {}
            for cid, _name, subs in self.CATS:
                if subs:
                    opts = [{"n": "全部", "v": ""}] + [{"n": n, "v": v} for v, n in subs]
                    filters[cid] = [{"key": "cate", "name": "分类", "init": "", "value": opts}]
            result["filters"] = filters
        return result

    def homeVideoContent(self):
        html_text = self._fetch("/")
        items = self._parse_vodlist(html_text) if html_text else []
        if not items:
            fb = self._fetch("/ct0list/1.html")
            items = self._parse_vodlist(fb) if fb else []
        return {"list": items[:30]}

    def categoryContent(self, tid, pg, filter, extend):
        try:
            page = int(pg)
        except Exception:
            page = 1
        if page < 1:
            page = 1
        ext = extend if isinstance(extend, dict) else {}
        req_tid = str(ext.get("cate") or "") or str(tid)
        path = "/ct0list/" + req_tid + ".html" if page == 1 else "/ct0list/" + req_tid + "-" + str(page) + ".html"
        html_text = self._fetch(path)
        items = self._parse_vodlist(html_text) if html_text else []
        if not items:
            return {"list": [], "page": page, "pagecount": 1, "limit": self.PAGE_SIZE, "total": 0}
        return {"list": items, "page": page, "pagecount": page + 1, "limit": self.PAGE_SIZE, "total": 0}

    def _path_encode(self, s):
        return urllib.parse.quote(str(s), safe="/!~*'()")

    def searchContent(self, key, quick, pg="1"):
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        try:
            page = int(pg)
        except Exception:
            page = 1
        if page < 1:
            page = 1
        empty = {"list": [], "page": page, "pagecount": 1, "limit": self.PAGE_SIZE, "total": 0}
        keyword = str(key or "").strip()
        if not keyword:
            return empty
        path = "/search.php?searchword=" + self._path_encode(keyword)
        if page > 1:
            path += "&page=" + str(page)
        html_text = self._fetch(path)
        if not html_text or "系统安全验证" in html_text:
            return empty
        items = self._parse_vodlist(html_text)
        if not items:
            return empty
        return {"list": items, "page": page, "pagecount": page + 1, "limit": self.PAGE_SIZE, "total": 0}

    def _info_value(self, block, keyword):
        m = re.search(r"<span[^>]*>" + re.escape(keyword) + r"[：:]</span>", block)
        if not m:
            return ""
        rest = block[m.end():]
        end = len(rest)
        ns = re.search(r'<span[^>]*class="[^"]*text-muted[^"]*"', rest)
        if ns and ns.start() < end:
            end = ns.start()
        pe = rest.find("</p>")
        if 0 <= pe < end:
            end = pe
        return self._strip(rest[:end])

    def _sort_episodes(self, eps):
        def sort_key(pair):
            idx, ep = pair
            nums = re.search(r"\d+", ep[0])
            if nums:
                return (0, int(nums.group(0)), idx)
            return (1, 0, idx)
        decorated = sorted(enumerate(eps), key=sort_key)
        return [ep for _idx, ep in decorated]

    def _play_sources(self, html_text):
        sources = []
        starts = [m.start() for m in re.finditer(r'<div[^>]*class="[^"]*stui-pannel stui-pannel-bg[^"]*"[^>]*>', html_text)]
        for pi, start in enumerate(starts):
            panel_end = starts[pi + 1] if pi + 1 < len(starts) else len(html_text)
            panel = html_text[start:panel_end]
            srcm = re.search(r'<h3[^>]*class="[^"]*title[^"]*"[^>]*>([\s\S]*?)</h3>', panel)
            if not srcm:
                continue
            src_name = self._strip(srcm.group(1))
            if not src_name:
                continue
            if any(bad in src_name for bad in self.BAD_NAMES):
                continue
            ulm = re.search(r'<ul[^>]*class="[^"]*stui-content__playlist[^"]*"[^>]*>([\s\S]*?)</ul>', panel)
            if not ulm:
                continue
            eps = []
            for em in self.EP_RE.finditer(ulm.group(1)):
                ep_name = self._strip(em.group(2)) or "正片"
                clean = ep_name.replace("$", "").replace("#", "").strip() or "正片"
                eps.append((clean, em.group(1)))
            if not eps:
                continue
            ordered = self._sort_episodes(eps)
            sources.append((src_name, [name + "$" + json.dumps({"playUrl": path}, ensure_ascii=False) for name, path in ordered]))
        if not sources:
            eps2 = []
            for em in self.EP_RE.finditer(html_text):
                ep_name = self._strip(em.group(2)) or "正片"
                clean = ep_name.replace("$", "").replace("#", "").strip() or "正片"
                eps2.append((clean, em.group(1)))
            if eps2:
                ordered = self._sort_episodes(eps2)
                sources.append(("默认线路", [name + "$" + json.dumps({"playUrl": path}, ensure_ascii=False) for name, path in ordered]))
        return sources

    def _related_cards(self, html_text, self_id):
        cards = []
        seen = set()
        starts = [m.start() for m in re.finditer(r'<div[^>]*class="[^"]*stui-pannel stui-pannel-bg[^"]*"[^>]*>', html_text)]
        for pi, start in enumerate(starts):
            panel_end = starts[pi + 1] if pi + 1 < len(starts) else len(html_text)
            panel = html_text[start:panel_end]
            srcm = re.search(r'<h3[^>]*class="[^"]*title[^"]*"[^>]*>([\s\S]*?)</h3>', panel)
            if not srcm:
                continue
            panel_name = self._strip(srcm.group(1))
            if "猜你喜欢" not in panel_name and "相关推荐" not in panel_name:
                continue
            for card in self._parse_vodlist(panel):
                if card["vod_id"] == self_id or card["vod_id"] in seen:
                    continue
                seen.add(card["vod_id"])
                cards.append(card)
        return cards

    def _detail(self, video_id):
        vid = str(video_id or "").strip()
        if not vid:
            raise ValueError("empty video id")
        html_text = self._fetch("/ct0vod/" + vid + ".html")
        if not html_text or len(html_text) < 500:
            raise RuntimeError("详情请求失败")
        title = ""
        hm = re.search(r"<h1[^>]*>([^<]+)", html_text)
        if hm:
            title = self._strip(hm.group(1))
        if not title:
            tm = re.search(r"<title>([^<]+)</title>", html_text)
            if tm:
                t = tm.group(1)
                bm = re.search(r"《([^》]+)》", t)
                if bm:
                    title = bm.group(1)
                else:
                    title = self._strip(re.split(r"在线观看|免费观看|高清", t)[0])
        poster = ""
        pm = re.search(r'<img[^>]+class="[^"]*(?:img-responsive|lazyload|pic)[^"]*"[^>]+(?:data-original|src)="([^"]+)"', html_text) or re.search(r'<img[^>]+(?:data-original|src)="([^"]+)"[^>]+class="[^"]*(?:img-responsive|lazyload|pic)[^"]*"', html_text)
        if pm:
            poster = self._abs(pm.group(1).strip())
        im = re.search(r'<div[^>]*class="[^"]*stui-content__detail[^"]*"[^>]*>([\s\S]*?)</div>\s*</div>', html_text)
        info_block = im.group(1) if im else html_text
        genre = self._info_value(info_block, "类型") or self._info_value(info_block, "分类")
        year = ""
        yv = self._info_value(info_block, "年份") or self._info_value(info_block, "年代")
        ym = re.search(r"(\d{4})", yv)
        if ym:
            year = ym.group(1)
        desc = ""
        sm = re.search(r'class="[^"]*detail-content[^"]*"[^>]*>([\s\S]*?)</span>', html_text)
        if sm:
            desc = self._strip(sm.group(1))
        if not desc:
            sk = re.search(r'class="[^"]*detail-sketch[^"]*"[^>]*>([\s\S]*?)</span>', html_text)
            if sk:
                desc = self._strip(sk.group(1))
        if not desc:
            sb = re.search(r"<strong>简介[：:]</strong>([\s\S]*?)</p>", html_text)
            if sb:
                desc = self._strip(sb.group(1))
        if len(desc) > 500:
            desc = desc[:500]
        sources = self._play_sources(html_text)
        froms = [name for name, _eps in sources]
        play_froms = list(froms)
        play_urls = ["#".join(eps) for _name, eps in sources]
        related = self._related_cards(html_text, vid)
        related_titles = [r["vod_name"] for r in related]
        if related:
            rel_eps = []
            for rit in related:
                clean = rit["vod_name"].replace("$", "").replace("#", "").strip()
                if clean:
                    rel_eps.append(clean + "$" + json.dumps({"related": rit["vod_id"]}, ensure_ascii=False))
            if rel_eps:
                froms.append("相关推荐")
                play_urls.append("#".join(rel_eps))
        cached = self.meta_cache.get(vid) or {}
        if not play_froms:
            raise ValueError("该视频暂无可播放线路")
        vod = {
            "vod_id": vid,
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            "vod_name": title,
            "vod_pic": poster,
            "vod_bg": poster,
            "vod_background": poster,
            "vod_banner": poster,
            "vod_remarks": format_remarks("蝴蝶影视", cached.get("remark") or ""),
            "vod_year": year,
            "vod_class": genre,
            "vod_actor": "🦋 TG群: @tvshare23",
            "vod_director": "🦋 蝴蝶影视",
            "vod_content": self._build_content(desc, title, genre, "、".join(play_froms) if play_froms else "兔岛影院", vid, related_titles),
            "vod_play_from": "$$$".join(froms),
            "vod_play_url": "$$$".join(play_urls),
            "style": {"type": "rect", "ratio": self.POSTER_RATIO},
        }
        return {"list": [vod]}

    def detailContent(self, ids):
        return self._detail_result(ids)

    def _extract_video_url(self, html_text):
        m = re.search(r'<iframe[^>]+src="([^"]+)"', html_text, re.I)
        if m:
            src = m.group(1).strip()
            if self._is_video(src):
                return src
            if "url=" in src:
                q = re.search(r"[?&]url=([^&]+)", src)
                if q:
                    try:
                        dec = urllib.parse.unquote(q.group(1))
                    except Exception:
                        dec = q.group(1)
                    if self._is_video(dec):
                        return dec
        v = re.search(r'<video[^>]+src="([^"]+)"', html_text, re.I)
        if v:
            return v.group(1).strip()
        parts = re.search(r"const\s+parts\s*=\s*\[([\s\S]*?)\];", html_text)
        if parts:
            b64 = re.findall(r'["\']([A-Za-z0-9+/=]{10,})["\']', parts.group(1))
            if b64:
                try:
                    decoded = base64.b64decode("".join(b64)).decode("utf-8", "replace")
                    if self._is_video(decoded):
                        return decoded
                except Exception:
                    pass
        now = re.search(r"var\s+now\s*=\s*['\"]([^'\"]+)['\"]", html_text)
        if now and self._is_video(now.group(1)):
            return now.group(1).strip()
        pj = re.search(r"var\s+player_[a-zA-Z0-9_]+\s*=\s*(\{[\s\S]*?\});", html_text)
        if pj:
            try:
                obj = json.loads(pj.group(1))
                if obj and obj.get("url") and self._is_video(str(obj["url"])):
                    return str(obj["url"])
            except Exception:
                pass
        mac = re.search(r"var\s+mac_url\s*=\s*['\"]([^'\"]+)['\"]", html_text)
        if mac and self._is_video(mac.group(1)):
            return mac.group(1).strip()
        uv = re.search(r"var\s+url\s*=\s*['\"]([^'\"]+)['\"]", html_text)
        if uv and self._is_video(uv.group(1)):
            return uv.group(1).strip()
        u8 = re.search(r'"url"\s*:\s*"([^"]+\.m3u8[^"]*)"', html_text)
        if u8:
            return u8.group(1)
        u4 = re.search(r'"url"\s*:\s*"([^"]+\.mp4[^"]*)"', html_text)
        if u4:
            return u4.group(1)
        ug = re.search(r'"url"\s*:\s*"([^"]+)"', html_text)
        if ug and self._is_video(ug.group(1)):
            return ug.group(1)
        any_m = re.search(r"(https?://[^\s\"'<>]+\.(?:m3u8|mp4)[^\s\"'<>]*)", html_text)
        if any_m:
            return any_m.group(1).strip()
        return ""

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        play_path = ""
        related_id = ""
        try:
            data = json.loads(id)
            if isinstance(data, dict):
                play_path = str(data.get("playUrl") or "").strip()
                related_id = str(data.get("related") or "").strip()
        except Exception:
            pass
        if related_id:
            rel_url = self.host + "/ct0vod/" + related_id + ".html"
            rel_html = self._fetch(rel_url)
            target_sources = self._play_sources(rel_html) if rel_html else []
            first_val = ""
            if target_sources and target_sources[0][1]:
                try:
                    first_val = str(json.loads(target_sources[0][1][0].split("$", 1)[1]).get("playUrl") or "")
                except Exception:
                    first_val = ""
            if not first_val:
                return {"parse": 1, "playUrl": "", "url": rel_url, "header": {"User-Agent": self.UA, "Referer": self.host + "/"}}
            play_path = first_val
        if not play_path:
            play_path = str(id or "").strip()
        if self._is_video(play_path):
            return {"parse": 0, "playUrl": "", "url": play_path, "header": {"User-Agent": self.UA, "Referer": self.host + "/"}}
        play_url = play_path if play_path.startswith("http") else self.host + "/" + play_path.lstrip("/")
        html_text = ""
        if any(seg in play_path for seg in ("/ct0play/", "/play/", "/vodplay/", "/ct0player/")):
            html_text = self._fetch(play_path, referer=self.host + "/")
        if html_text:
            real = self._extract_video_url(html_text)
            if real:
                return {"parse": 0, "playUrl": "", "url": real, "header": {"User-Agent": self.UA, "Referer": play_url}}
            return {"parse": 1, "playUrl": "", "url": play_url, "header": {"User-Agent": self.UA, "Referer": play_url}}
        return {"parse": 0, "playUrl": "", "url": play_url, "header": {"User-Agent": self.UA, "Referer": self.host + "/"}}


    def _brand_block(self):
        rule = ""
        for _ in range(28):
            rule += "━"
        return [
            "🦋 蝴蝶影视交流群: @tvshare23",
            "当前主站: %s" % self.host,
            rule
        ]

    def _summary_field(self, value):
        text = re.sub(r"\s+", " ", str(value or "")).strip()
        return text.replace("导演", "导·演")

    def _summary_banned(self, text):
        t = str(text or "")
        if "导演" in t:
            return True
        if "已为您解析汇聚" in t:
            return True
        if re.search(r"共\s*\d+\s*(集|部|首|个)", t):
            return True
        if re.search(r"已解析\s*\d+", t):
            return True
        if re.search(r"汇聚\s*\d+\s*个", t):
            return True
        return False

    def _build_content(self, desc, title, cat_name, source_name, vid, related_names):
        lines = self._brand_block()
        body = ""
        if desc:
            kept = []
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            for raw_line in str(desc).splitlines():
                clean = re.sub(r"\s+", " ", str(raw_line or "")).strip()
                if clean and not self._summary_banned(clean):
                    kept.append(clean)
            body = self._summary_field(" ".join(kept))
            if self._summary_banned(body):
                body = ""
        if not body:
            parts = []
            title_f = self._summary_field(title)
            if title_f:
                parts.append("标题：" + title_f)
            cat_f = self._summary_field(cat_name)
            if cat_f:
                parts.append("分类：" + cat_f)
            src_f = self._summary_field(source_name)
            if src_f:
                parts.append("片源：" + src_f)
            vid_f = self._summary_field(vid)
            if vid_f:
                parts.append("编号：" + vid_f)
            names = []
            for rn in (related_names or [])[:6]:
                nf = self._summary_field(rn)
                if nf:
                    names.append(nf)
            if names:
                parts.append("相关推荐：" + "、".join(names))
            while parts and self._summary_banned(" · ".join(parts)):
                parts.pop()
            body = " · ".join(parts)
        if body:
            lines.append(body)
        return "\n".join(lines)

    def _detail_result(self, ids):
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

    def isVideoFormat(self, url):
        return False

    def manualVideoCheck(self):
        return False

    def destroy(self):
        return None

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
