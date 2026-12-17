import html as html_lib
import json
import re
import time
from urllib.parse import quote
import requests
from base.spider import Spider

# 已剔除未成年指向分类（萝莉少女/国产学生/绝美少女等）与非自愿主题分类，
# 且列表/详情标题再过一遍关键词过滤。
BLOCK_WORDS = ("萝莉", "学生", "少女", "未成年", "幼女", "萝", "初中", "高中",
               "校服", "强奸", "乱伦", "迷奸", "偷拍")


class Spider(Spider):
    _CACHE = {}

    def getName(self):
        return "XXOO"

    def init(self, extend=""):
        self.name = "XXOO"
        self.host = "https://hexi-bqal-xleq.xxxooav-108.com"
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9",
            "Referer": self.host + "/",
        }
        self.session = requests.Session()
        self.session.headers.update(self.headers)
        self.classes = [
            {"type_id": "17", "type_name": "国产精品"},
            {"type_id": "18", "type_name": "国产剧情"},
            {"type_id": "47", "type_name": "国产视频"},
            {"type_id": "48", "type_name": "国产自拍"},
            {"type_id": "38", "type_name": "麻豆合集"},
            {"type_id": "247", "type_name": "AI短剧"},
            {"type_id": "1", "type_name": "日本有码"},
            {"type_id": "5", "type_name": "日本无码"},
            {"type_id": "13", "type_name": "中文字幕"},
            {"type_id": "70", "type_name": "人妻熟女"},
            {"type_id": "74", "type_name": "国产OL"},
            {"type_id": "7", "type_name": "日本巨乳"},
            {"type_id": "36", "type_name": "丝袜美腿"},
            {"type_id": "16", "type_name": "日本素人"},
        ]

    def _get(self, path):
        cached = type(self)._CACHE.get(path)
        if cached and time.time() - cached[0] < 300:
            return cached[1]
        for attempt in range(3):
            try:
                r = self.session.get(self.host + path, headers=self.headers, timeout=(3, 8),
                                     proxies=self.session.proxies or None)
                if r.status_code == 200 and len(r.text) > 3000:
                    type(self)._CACHE[path] = (time.time(), r.text)
                    return r.text
            except Exception:
                pass
            time.sleep(0.5)
        return ""

    def _blocked(self, title):
        return any(w in title for w in BLOCK_WORDS)

    def _proxy_pic(self, pic):
        # 图床响应头不规范（octet-stream/attachment 等）壳不显示，走 localProxy 转发改头；
        # 路径里任意域名后的双斜杠压成单斜杠（不动 https:// 和查询串）
        pic = (pic or "").strip()
        m = re.match(r"^(https?://[^/?#]+)([^?#]*)(.*)$", pic, re.S)
        if m:
            pic = m.group(1) + re.sub(r"/+", "/", m.group(2)) + m.group(3)
        if not pic.startswith("http"):
            return pic
        try:
            proxy = self.getProxyUrl()
        except Exception:
            proxy = ""
        if proxy:
            return proxy + "&type=img&url=" + quote(pic, safe="")
        return pic

    @staticmethod
    def _img_ctype(content):
        if content[:3] == b"\xff\xd8\xff":
            return "image/jpeg"
        if content[:8] == b"\x89PNG\r\n\x1a\n":
            return "image/png"
        if content[:4] == b"GIF8":
            return "image/gif"
        if content[:4] == b"RIFF" and content[8:12] == b"WEBP":
            return "image/webp"
        return "image/jpeg"

    def _parse_list(self, page_html):
        items = []
        seen = set()
        pattern = re.compile(
            r'<a[^>]+href="/voddetail/(\d+)/"[^>]*title="([^"]*)"[^>]*>(.*?)</a>', re.S)
        for vid, title, inner in pattern.findall(page_html):
            title = html_lib.unescape(title).strip()
            if vid in seen or not title or self._blocked(title):
                continue
            pic = ""
            m = re.search(r'<img[^>]+src="(https?://[^"]+)"', inner)
            if m:
                pic = html_lib.unescape(m.group(1))
            remarks = ""
            m = re.search(r"<small>([^<]+)</small>", inner)
            if m:
                remarks = html_lib.unescape(m.group(1)).strip()
            seen.add(vid)
            items.append({"vod_id": vid, "vod_name": title,
                          "vod_pic": self._proxy_pic(pic), "vod_remarks": remarks})
        return items

    def homeContent(self, filter):
        return {"class": self.classes, "list": [], "filters": {}}

    def homeVideoContent(self):
        return {"list": self._parse_list(self._get("/t/17/"))[:30]}

    def categoryContent(self, tid, pg, filter, extend):
        pg = int(pg) if str(pg).isdigit() else 1
        path = "/t/%s/" % tid if pg == 1 else "/t/%s-%d/" % (tid, pg)
        items = self._parse_list(self._get(path))
        return {"page": pg, "pagecount": pg + 1 if items else pg,
                "limit": len(items) or 30, "total": 0, "list": items}

    def detailContent(self, ids):
        vid = str(ids[0] if isinstance(ids, list) else ids).strip("/")
        page_html = self._get("/voddetail/%s/" % vid)
        title = ""
        m = re.search(r"<title>在线播放(.+?)\s*\|", page_html)
        if m:
            title = html_lib.unescape(m.group(1)).strip()
        if not title or self._blocked(title):
            return {"list": []}
        pic = ""
        m = re.search(r'<meta[^>]+property="og:image"[^>]+content="([^"]+)"', page_html)
        if m:
            pic = html_lib.unescape(m.group(1))
        lines = []
        seen = set()
        for line in re.findall(r'href="(/v/%s-\d+-\d+/)"' % vid, page_html):
            if line not in seen:
                seen.add(line)
                lines.append(line)
        play_urls = []
        for idx, line in enumerate(lines[:4], 1):
            play_html = self._get(line)
            m = re.search(r'player_aaaa=\{.*?"url"\s*:\s*"([^"]+)"', play_html, re.S)
            if m:
                url = m.group(1).replace("\\/", "/")
                if url.startswith("http"):
                    play_urls.append("线路%d$%s" % (idx, url))
        if not play_urls:
            return {"list": []}
        vod = {"vod_id": vid, "vod_name": title, "vod_pic": self._proxy_pic(pic),
               "vod_play_from": "XXOO", "vod_play_url": "#".join(play_urls)}
        return {"list": [vod]}

    def searchContent(self, key, quick, pg="1"):
        if self._blocked(str(key)):
            pg = int(pg) if str(pg).isdigit() else 1
            return {"page": pg, "pagecount": pg, "limit": 0, "total": 0, "list": []}
        pg = int(pg) if str(pg).isdigit() else 1
        path = "/s/wd/%s/" % quote(str(key)) if pg == 1 else "/s/wd/%s-%d/" % (quote(str(key)), pg)
        items = self._parse_list(self._get(path))
        return {"page": pg, "pagecount": pg + 1 if items else pg,
                "limit": len(items) or 30, "total": 0, "list": items}

    def _probe_media(self, url):
        if not str(url).startswith("http"):
            return False
        try:
            r = self.session.get(url, headers={**self.headers, "Range": "bytes=0-4095"},
                                 timeout=10, stream=True,
                                 proxies=self.session.proxies or None)
            data = next(r.iter_content(4096), b"")
            return bool(r.ok and b"#EXTM3U" in data)
        except Exception:
            return False

    def playerContent(self, flag, id, vipFlags):
        ok = self._probe_media(id)
        return {"parse": 0 if ok else 1, "url": id, "header": json.dumps(self.headers)}

    def localProxy(self, params):
        try:
            if (params or {}).get("type") != "img":
                return [404, "text/plain", "", {}]
            url = (params or {}).get("url", "")
            if not url.startswith("http"):
                return [404, "text/plain", "", {}]
            headers = {"User-Agent": self.headers.get("User-Agent", ""),
                       "Referer": self.host + "/",
                       "Accept": "image/avif,image/webp,image/*,*/*;q=0.8"}
            rsp = self.session.get(url, headers=headers, timeout=(5, 15),
                                   proxies=self.session.proxies or None)
            content = rsp.content or b""
            if not rsp.ok or not content:
                return [404, "text/plain", "", {}]
            return [200, self._img_ctype(content), content, {}]
        except Exception:
            return [404, "text/plain", "", {}]

    def isVideoFormat(self, url):
        return any(x in str(url).lower() for x in (".m3u8", ".mp4", ".ts"))
