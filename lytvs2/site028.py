# 农民影视 FongMi 爬虫 v1.0.0（Rocky，2026-12-09）
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
import json
import re
import urllib.parse

try:
    from lxml import etree
except Exception:
    etree = None

try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        pass


class Spider(BaseSpider):
    def __init__(self):
        super(Spider, self).__init__()
        self.siteUrl = "https://vip.wwgz.cn:5200"
        self.ua = (
            "Mozilla/5.0 (iPhone; CPU iPhone OS 18_7 like Mac OS X) "
            "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/26.1 "
            "Mobile/15E148 Safari/604.1"
        )
        self.pageSize = 30
        self.tabs = [
            ("1", "电影"),
            ("2", "连续剧"),
            ("3", "综艺"),
            ("4", "动漫"),
            ("26", "短剧"),
        ]
        self.genres = {
            "1": [
                ("", "全部类型"),
                ("5", "动作片"),
                ("6", "喜剧片"),
                ("7", "爱情片"),
                ("8", "科幻片"),
                ("9", "恐怖片"),
                ("10", "剧情片"),
                ("11", "战争片"),
                ("16", "惊悚片"),
                ("17", "奇幻片"),
            ],
            "2": [
                ("", "全部类型"),
                ("12", "国产剧"),
                ("13", "港台泰"),
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                ("14", "日韩剧"),
                ("15", "欧美剧"),
            ],
            "4": [
                ("", "全部类型"),
                ("18", "动漫剧"),
            ],
        }
        self.areas = [
            ("", "全部地区"),
            ("大陆", "大陆"),
            ("香港", "香港"),
            ("台湾", "台湾"),
            ("美国", "美国"),
            ("韩国", "韩国"),
            ("日本", "日本"),
            ("泰国", "泰国"),
            ("新加坡", "新加坡"),
            ("马来西亚", "马来西亚"),
            ("印度", "印度"),
            ("英国", "英国"),
            ("法国", "法国"),
            ("加拿大", "加拿大"),
            ("西班牙", "西班牙"),
            ("俄罗斯", "俄罗斯"),
            ("其它", "其它"),
        ]
        self.sorts = [
            ("time", "时间"),
            ("hits", "人气"),
            ("score", "评分"),
        ]

    def init(self, extend=""):
        options = {}
        if isinstance(extend, dict):
            options = extend
        elif extend:
            try:
                options = json.loads(extend)
            except Exception:
                options = {}
        host = str(options.get("host") or "").strip().rstrip("/")
        if host:
            self.siteUrl = host
        return None

    def _headers(self, referer=""):
        return {
            "User-Agent": self.ua,
            "Referer": referer or (self.siteUrl + "/"),
            "Accept": "text/html,application/xhtml+xml,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9",
            "Connection": "keep-alive",
        }

    def _req(self, url, options=None):
        opts = {"headers": self._headers(), "timeout": 8000}
        if options:
            opts.update(options)
        last_err = None
        for attempt in range(2):
            try:
                resp = self.net.req(url, opts)
            except Exception as exc:
                last_err = exc
                continue
            if resp.get("error"):
                last_err = RuntimeError(str(resp.get("error")))
                continue
            return resp
        raise RuntimeError(str(last_err) if last_err else "网络请求失败")

    def _get_text(self, url):
        resp = self._req(url)
        code = int(resp.get("code") or 0)
        text = resp.get("content") or ""
        if isinstance(text, bytes):
            text = text.decode("utf-8", "ignore")
        if code < 200 or code >= 300:
            raise RuntimeError("页面暂时不可用（HTTP %s）" % code)
        return text

    def _abs(self, href):
        href = str(href or "").strip()
        if not href:
            return ""
        return urllib.parse.urljoin(self.siteUrl + "/", href)

    def _pic(self, url):
        url = self._abs(url)
        if not url:
            return ""
        try:
            return self.proxyUrl({"type": "img", "url": url})
        except Exception:
            return url

    def _remarks(self, meta):
        meta = re.sub(r"\s+", " ", str(meta or "")).strip()
        if meta:
            return "蝴蝶影视 | " + meta[:24]
        return "蝴蝶影视"

    def _card(self, vod_id, name, pic, remark):
        return {
            "vod_id": vod_id,
            "vod_name": name,
            "vod_pic": self._pic(pic),
            "vod_remarks": self._remarks(remark),
            "style": {"type": "rect", "ratio": 0.714},
        }

    def _parse_cards(self, html_text):
        root = etree.HTML(html_text or "")
        items = []
        if root is None:
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            return items
        nodes = root.xpath("//*[contains(@class,'globalPicList')]//li")
        for node in nodes:
            links = node.xpath(".//a[contains(@href,'vod-detail-id-')]")
            if not links:
                continue
            link = links[0]
            href = link.get("href") or ""
            match = re.search(r"vod-detail-id-(\d+)", href)
            if not match:
                continue
            title = (link.get("title") or "").strip()
            if not title:
                tit = node.xpath(".//*[contains(@class,'sTit')]")
                if tit:
                    title = "".join(tit[0].itertext()).strip()
            if not title:
                continue
            pic = ""
            imgs = node.xpath(".//img")
            if imgs:
                pic = imgs[0].get("data-echo") or imgs[0].get("src") or ""
            remark = ""
            bottom = node.xpath(".//*[contains(@class,'sBottom')]//span")
            if bottom:
                remark = "".join(bottom[0].itertext()).strip()
            items.append(self._card(match.group(1), title, pic, remark))
        return items

    def _page_result(self, items, page):
        limit = self.pageSize
        if not items:
            return {
                "list": [],
                "page": page,
                "pagecount": page,
                "limit": limit,
                "total": (page - 1) * limit,
            }
        full = len(items) >= limit
        pagecount = page + 1 if full else page
        total = pagecount * limit if full else (page - 1) * limit + len(items)
        return {
            "list": items,
            "page": page,
            "pagecount": pagecount,
            "limit": limit,
            "total": total,
        }

    def _filter_rows(self, tid):
        rows = []
        if tid in self.genres:
            rows.append({
                "key": "genre",
                "name": "类型",
                "init": "",
                "value": [{"n": name, "v": value} for value, name in self.genres[tid]],
            })
        rows.append({
            "key": "area",
            "name": "地区",
            "init": "",
            "value": [{"n": name, "v": value} for value, name in self.areas],
        })
        years = [{"n": "全部年份", "v": ""}]
        for year in range(2024, 1899, -1):
            years.append({"n": str(year), "v": str(year)})
        rows.append({
            "key": "year",
            "name": "年份",
            "init": "",
            "value": years,
        })
        rows.append({
            "key": "sort",
            "name": "排序",
            "init": "time",
            "value": [{"n": name, "v": value} for value, name in self.sorts],
        })
        return rows

    def homeContent(self, filter):
        result = {
            "class": [
                {"type_id": tid, "type_name": name} for tid, name in self.tabs
            ]
        }
        if filter:
            result["filters"] = {
                tid: self._filter_rows(tid) for tid, name in self.tabs
            }
        return result

    def homeVideoContent(self):
        return self.categoryContent("1", "1", False, {})

    def categoryContent(self, tid, pg, filter, extend):
        try:
            page = int(pg)
        except Exception:
            page = 1
        if page < 1:
            page = 1
        ext = extend if isinstance(extend, dict) else {}
        genre = str(ext.get("genre") or "")
        sort = str(ext.get("sort") or "time")
        if sort not in ("time", "hits", "score"):
            sort = "time"
        year = str(ext.get("year") or "0")
        area = str(ext.get("area") or "")
        list_id = genre if genre else str(tid)
        url = (
            self.siteUrl
            + "/vod-list-id-" + list_id
            + "-pg-" + str(page)
            + "-order--by-" + sort
            + "-class-0-year-" + year
            + "-letter--area-" + urllib.parse.quote(area)
            + "-lang-.html"
        )
        html_text = self._get_text(url)
        if "缺少文件" in html_text:
            raise RuntimeError("站方列表页暂时不可用")
        items = self._parse_cards(html_text)
        return self._page_result(items, page)

    def searchContent(self, key, quick, pg="1"):
        try:
            page = int(pg)
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        except Exception:
            page = 1
        if page < 1:
            page = 1
        keyword = str(key or "").strip()
        empty = {
            "list": [],
            "page": page,
            "pagecount": page,
            "limit": self.pageSize,
            "total": 0,
        }
        if not keyword:
            return empty
        resp = self._req(
            self.siteUrl + "/index.php?m=vod-search",
            {
                "method": "POST",
                "postType": "form",
                "data": {"wd": keyword},
            },
        )
        code = int(resp.get("code") or 0)
        text = resp.get("content") or ""
        if isinstance(text, bytes):
            text = text.decode("utf-8", "ignore")
        if "缺少文件" in text and "vod_search.html" in text:
            return empty
        if code < 200 or code >= 300:
            raise RuntimeError("搜索暂时不可用（HTTP %s）" % code)
        items = self._parse_cards(text)
        if page > 1:
            return empty
        return self._page_result(items, page)

    def _clean_body(self, text):
        lines = []
        for raw in str(text or "").splitlines():
            line = re.sub(r"\s+", " ", raw).strip()
            if not line:
                continue
            if "导演" in line:
                continue
            if re.search(r"共\s*\d+\s*集", line):
                continue
            lines.append(line)
        return " ".join(lines).strip()

    def _content(self, intro, structured_parts):
        head = [
            "🦋 蝴蝶影视交流群: @tvshare23",
            "当前主站: " + self.siteUrl,
            "━" * 28,
        ]
        body = self._clean_body(intro)
        if not body:
            parts = []
            for part in structured_parts:
                part = re.sub(r"\s+", " ", str(part or "")).strip()
                if part and "导演" not in part:
                    parts.append(part)
            body = " · ".join(parts)
        if body:
            head.append(body)
        return "\n".join(head)

    def _detail(self, video_id):
        vod_id = str(video_id or "").strip()
        if not re.fullmatch(r"\d+", vod_id):
            raise RuntimeError("无效的影片编号")
        html_text = self._get_text(self.siteUrl + "/vod-detail-id-" + vod_id + ".html")
        if "系统提示" in html_text and "numList" not in html_text:
            return None
        root = etree.HTML(html_text or "")
        if root is None:
            raise RuntimeError("详情解析失败")
        title = ""
        heads = root.xpath("//h1[contains(@class,'title')]//a")
        if heads:
            title = (heads[0].get("title") or "").strip()
            if not title:
                title = "".join(heads[0].itertext()).strip()
        if not title:
            return None
        genre = ""
        genres = root.xpath("//h1[contains(@class,'type-title')]")
        if genres:
            genre = "".join(genres[0].itertext()).strip()
        info_text = ""
        media = root.xpath("//*[contains(@class,'mod-media-page')]")
        if media:
            info_text = re.sub(r"\s+", " ", "".join(media[0].itertext()))
        def pick(label):
            pattern = label + r"[:：]\s*(.+?)(?=\s+(?:主演|导演|状态|更新日期|年代)[:：]|\s+立即播放|$)"
            match = re.search(pattern, info_text)
            return match.group(1).strip() if match else ""
        status = pick("状态")
        actors_raw = pick("主演")
        year = pick("年代")
        actors = []
        for name in re.split(r"\s+", actors_raw):
            name = name.strip()
            if name and name != "&nbsp;":
                actors.append(name)
        intro = ""
        cons = root.xpath("//*[contains(@class,'detail-con')]")
        if cons:
            text = re.sub(r"\s+", " ", "".join(cons[0].itertext()))
            match = re.search(r"简\s*介[:：]\s*(.+?)(?=;\(function|MAC\.Hits|$)", text)
            if match:
                intro = match.group(1).strip()
        poster = ""
        if media:
            imgs = media[0].xpath(".//img")
            if imgs:
                poster = self._abs(imgs[0].get("src") or "")
        play_match = re.search(
            r"/vod-play-id-" + vod_id + r"-src-(\d+)-num-1\.html", html_text
        )
        if not play_match:
            raise RuntimeError("未解析到播放线路")
        play_html = self._get_text(
            self.siteUrl + "/vod-play-id-" + vod_id + "-src-" + play_match.group(1) + "-num-1.html"
        )
        from_match = re.search(r"mac_from='([^']*)'", play_html)
        url_match = re.search(r"mac_url='([^']*)'", play_html)
        if not url_match:
            raise RuntimeError("未解析到播放线路")
        from_names = from_match.group(1).split("$$$") if from_match else []
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        url_groups = url_match.group(1).split("$$$")
        play_froms = []
        play_urls = []
        for index, group in enumerate(url_groups):
            episodes = []
            for chunk in group.split("#"):
                if "$" not in chunk:
                    continue
                ep_name, ep_value = chunk.split("$", 1)
                ep_name = re.sub(r"[$#\s]+", "", ep_name).strip()
                ep_value = ep_value.strip()
                if not ep_value:
                    continue
                if not ep_name:
                    ep_name = "第" + str(len(episodes) + 1) + "集"
                episodes.append(ep_name + "$" + ep_value)
            if not episodes:
                continue
            if len(url_groups) == 1:
                play_froms.append("蝴蝶专线")
            else:
                play_froms.append("蝴蝶专线" + str(index + 1))
            play_urls.append("#".join(episodes))
        if not play_urls:
            raise RuntimeError("未解析到播放线路")
        structured = [title]
        if genre:
            structured.append(genre)
        if year:
            structured.append(year + "年")
        if status:
            structured.append(status)
        if actors:
            structured.append("主演：" + "、".join(actors))
        actor_text = "🦋 TG群: @tvshare23"
        if actors:
            actor_text = "、".join(actors) + " 🦋 TG群: @tvshare23"
        vod = {
            "vod_id": vod_id,
            "vod_name": title,
            "vod_pic": self._pic(poster),
            "vod_bg": poster,
            "vod_background": poster,
            "vod_banner": poster,
            "vod_actor": actor_text,
            "vod_director": "🦋 蝴蝶影视",
            "vod_remarks": self._remarks(status),
            "vod_content": self._content(intro, structured),
            "vod_play_from": "$$$".join(play_froms),
            "vod_play_url": "$$$".join(play_urls),
        }
        if year:
            vod["vod_year"] = year
        return vod

    def detailContent(self, ids):
        if not ids:
            return {"list": []}
        vods = []
        for video_id in ids:
            try:
                vod = self._detail(video_id)
            except Exception as exc:
                return {"list": [], "msg": str(exc)}
            if vod is None:
                return {"list": [], "msg": "未找到该影片"}
            vods.append(vod)
        return {"list": vods}

    def _media_result(self, url):
        headers = {
            "User-Agent": self.ua,
            "Referer": self.siteUrl + "/",
            "Origin": self.siteUrl,
        }
        result = {"parse": 0, "url": url, "header": headers}
        path = urllib.parse.urlparse(url).path.lower()
        if not path.endswith((".m3u8", ".mp4", ".flv", ".mkv", ".ts", ".mpd")):
            result["format"] = "hls"
        return result

    def playerContent(self, flag, id, vipFlags):
        play = str(id or "").strip()
        if not play:
            return {"parse": 0, "url": "", "msg": "缺少播放地址"}
        is_media = bool(re.match(r"https?://\S+\.(m3u8|mp4)(\?|$)", play, re.I))
        last_err = None
        definitive = False
        try:
            resp = self._req(
                "https://api.nmvod.me:520/player/?url=" + urllib.parse.quote(play, safe=""),
                {
                    "headers": {
                        "User-Agent": self.ua,
                        "Referer": self.siteUrl + "/",
                        "sec-fetch-site": "cross-site",
                        "sec-fetch-mode": "navigate",
                        "sec-fetch-dest": "iframe",
                    }
                },
            )
            code = int(resp.get("code") or 0)
            text = resp.get("content") or ""
            if isinstance(text, bytes):
                text = text.decode("utf-8", "ignore")
            if 200 <= code < 300:
                match = re.search(r"var\s+config\s*=\s*(\{[\s\S]*?\})", text)
                url_match = None
                if match:
                    url_match = re.search(r"url\"\s*:\s*\"(.+?)\"", match.group(1))
                if url_match and re.match(r"https?://", url_match.group(1)):
                    return self._media_result(url_match.group(1))
                definitive = True
                last_err = RuntimeError("未解析到播放地址")
            else:
                last_err = RuntimeError("播放解析暂时不可用（HTTP %s）" % code)
        except Exception as exc:
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            last_err = exc
        if is_media:
            return self._media_result(play)
        if definitive:
            return {"parse": 0, "url": "", "msg": "未解析到播放地址"}
        return {"parse": 0, "url": "", "msg": str(last_err) if last_err else "未解析到播放地址"}

    def proxy(self, params):
        url = str((params or {}).get("url") or "")
        if not url:
            return [404, "text/plain", b"missing url"]
        try:
            resp = self._req(url, {"buffer": 3})
        except Exception as exc:
            return [502, "text/plain", str(exc).encode("utf-8")]
        code = int(resp.get("code") or 0)
        body = resp.get("content") or b""
        if isinstance(body, str):
            body = body.encode("utf-8")
        if code < 200 or code >= 300 or not body:
            return [502, "text/plain", b"image fetch failed"]
        if len(body) > 20 * 1024 * 1024:
            return [502, "text/plain", b"image too large"]
        mime = "image/jpeg"
        if body[:8] == b"\x89PNG\r\n\x1a\n":
            mime = "image/png"
        elif body[:4] == b"GIF8":
            mime = "image/gif"
        elif body[:4] == b"RIFF" and body[8:12] == b"WEBP":
            mime = "image/webp"
        elif body[:3] != b"\xff\xd8\xff":
            return [502, "text/plain", b"image magic mismatch"]
        return [200, mime, body]

    def isVideoFormat(self, url):
        low = str(url or "").lower()
        return any(k in low for k in (".m3u8", ".mp4", ".flv", ".mkv", ".ts", ".mpd"))

    def manualVideoCheck(self):
        return False

    def liveContent(self, url=""):
        return ""

    def destroy(self):
        return None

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
