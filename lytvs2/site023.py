# 绅士影视 FongMi 爬虫 v1.1.0（Rocky，2026-12-02）
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
import gzip
import json
import re
import zlib
from urllib.parse import quote, urlsplit

from base.spider import Spider as BaseSpider

TIMEOUT_MS = 8000
PAGE_SIZE = 20

COUNT_PATTERN = re.compile(
    r"(共\s*\d+\s*(集|首|部|个|条|话|片段)|全\s*\d+\s*(集|部)|解析汇聚)"
)


def format_remarks(brand="蝴蝶影视", meta=""):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    if clean_meta:
        return "%s | %s" % (brand, clean_meta)
    return brand


class Spider(BaseSpider):
    SOURCES = [
        {"name": "非凡", "q": "HD", "kind": "direct", "parser": "", "token": "",
         "api": "https://api.ffzyapi.com/api.php/provide/vod/from/ffm3u8?ac=detail&pg=[Page]&wd=[Query]",
         "api2": "https://api.ffzyapi.com/api.php/provide/vod/from/ffm3u8?ac=detail&ids=[ID]"},
        {"name": "极速", "q": "HD", "kind": "direct", "parser": "", "token": "",
         "api": "https://jszyapi.com/api.php/provide/vod/from/jsm3u8?ac=detail&pg=[Page]&wd=[Query]",
         "api2": "https://jszyapi.com/api.php/provide/vod/from/jsm3u8?ac=detail&ids=[ID]"},
        {"name": "豪华", "q": "HD", "kind": "direct", "parser": "", "token": "",
         "api": "https://hhzyapi.com/api.php/provide/vod/from/hhm3u8?ac=detail&pg=[Page]&wd=[Query]",
         "api2": "https://hhzyapi.com/api.php/provide/vod/from/hhm3u8?ac=detail&ids=[ID]"},
        {"name": "速播", "q": "HD", "kind": "direct", "parser": "", "token": "",
         "api": "https://subocaiji.com/api.php/provide/vod/from/subm3u8?ac=detail&pg=[Page]&wd=[Query]",
         "api2": "https://subocaiji.com/api.php/provide/vod/from/subm3u8?ac=detail&ids=[ID]"},
        {"name": "天堂", "q": "HD", "kind": "direct", "parser": "", "token": "",
         "api": "http://caiji.dyttzyapi.com/api.php/provide/vod/from/dyttm3u8?ac=detail&pg=[Page]&wd=[Query]",
         "api2": "http://caiji.dyttzyapi.com/api.php/provide/vod/from/dyttm3u8?ac=detail&ids=[ID]"},
        {"name": "极影4K", "q": "4K", "kind": "parse", "parser": "175.24.181.180", "token": "JYY",
         "api": "http://101.201.171.207:802/api.php/provide/vod/?ac=detail&pg=[Page]&wd=[Query]",
         "api2": "http://101.201.171.207:802/api.php/provide/vod/?ac=detail&ids=[ID]"},
        {"name": "绅4K·P", "q": "4K", "kind": "parse", "parser": "jx.meilinvps.com", "token": "",
         "api": "https://cms.meilinvps.com/api.php/provide/vod/?ac=detail&pg=[Page]&wd=[Query]",
         "api2": "https://cms.meilinvps.com/api.php/provide/vod/?ac=detail&ids=[ID]"},
        {"name": "绅4K·C", "q": "4K", "kind": "parse", "parser": "123jx.vip", "token": "zijian",
         "api": "https://cms.123jx.vip/api.php/provide/vod/?ac=detail&pg=[Page]&wd=[Query]",
         "api2": "https://cms.123jx.vip/api.php/provide/vod/?ac=detail&ids=[ID]"},
        {"name": "绅2K·P", "q": "2K", "kind": "parse", "parser": "tvapp.eu.org", "token": "co",
         "api": "http://down-hk1.1ljx.com:10800/c_api/co_cj/?ac=detail&pg=[Page]&wd=[Query]",
         "api2": "http://down-hk1.1ljx.com:10800/c_api/co_cj/?ac=detail&ids=[ID]"},
        {"name": "绅4K·E", "q": "4K", "kind": "parse", "parser": "175.24.181.180", "token": "CO4K",
         "api": "https://co4k.1ljx.com:32010/c_api/co4k_cj?ac=detail&pg=[Page]&wd=[Query]",
         "api2": "https://co4k.1ljx.com:32010/c_api/co4k_cj?ac=detail&ids=[ID]"},
        {"name": "灵虎", "q": "HD", "kind": "parse", "parser": "", "token": "",
         "api": "https://app7.555618.xyz/api.php/getappapi.index/searchList",
         "api2": ""}
    ]
    PARSERS = [
        {"name": "组豪富英", "api": "https://coffee-5c93e1f751eb.edge.tvapp.eu.org:31000/api/?key=6f8622b2-8402-43c9-ae29-0adaa292bc71&url="},
        {"name": "组4K·P", "api": "https://jx.meilinvps.com/api/?key=7dba17e4cc9b887faf7afaf9a20fd391&url="},
        {"name": "组4K·C", "api": "https://vip1.123jx.vip/api/?key=f60311e9bc7c1eac9dcaf5e336647b65&url="},
        {"name": "组C4K·E", "api": "http://175.24.181.180:5000/api/jiexi/common?Key=Dg3tqWmzSgcKGlZY2c&url="}
    ]
    RANK = {"4K": 5, "2K": 4, "1080P": 3, "720P": 2, "HD": 1, "": 0}
    TABS = [("movie", "电影"), ("tv", "电视剧"), ("va", "综艺"), ("ct", "动漫"), ("short", "短剧"), ("doc", "纪录片")]
    SUB_CLASSES = {
        "movie": ["全部", "动作片", "喜剧片", "爱情片", "科幻片", "恐怖片", "剧情片", "战争片", "惊悚片", "犯罪片", "悬疑片", "动画片"],
        "tv": ["全部", "国产剧", "香港剧", "台湾剧", "韩国剧", "日本剧", "欧美剧", "泰国剧", "海外剧"],
        "va": ["全部", "大陆综艺", "港台综艺", "日韩综艺", "欧美综艺", "真人秀", "脱口秀"],
        "ct": ["全部", "国产动漫", "日本动漫", "欧美动漫", "海外动漫", "热血", "科幻", "恋爱"],
        "short": ["全部", "微短剧", "爽剧", "古装短剧", "都市短剧", "反转短剧"],
        "doc": ["全部", "历史", "自然", "地理", "人物", "军事", "探索"]
    }
    AREAS = ["", "大陆", "香港", "台湾", "美国", "韩国", "日本", "泰国", "英国", "法国", "其它"]
    YEARS = ["", "2026", "2025", "2024", "2023", "2022", "2021", "2020", "2019", "2018", "2017", "2010-2016", "更早"]
    SORTS = [("按更新", "time"), ("按热度", "hits"), ("按评分", "score")]
    SRC_RATIO = {"非凡": 0.7, "极速": 0.72, "豪华": 0.72, "速播": 0.72, "天堂": 0.73,
                 "极影4K": 0.56, "绅4K·P": 0.72, "绅4K·C": 0.71, "绅2K·P": 0.75, "绅4K·E": 0.75, "灵虎": 0.72}
    NO_COVER = "https://dummyimage.com/600x338/222222/ffffff.png&text=NO_COVER"
    TOKEN_PARSERS = [
        ("CO4K", "175.24.181.180"),
        ("co_egg", "tvapp.eu.org"),
        ("co_", "tvapp.eu.org"),
        ("zijian", "123jx.vip"),
        ("JYY", "175.24.181.180")
    ]
    CLASS_SNAPSHOT = {
 "非凡": {
  "subMap": {
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
   "电影片": "1",
   "连续剧": "2",
   "综艺片": "3",
   "动漫片": "4",
   "动作片": "6",
   "喜剧片": "7",
   "爱情片": "8",
   "科幻片": "9",
   "恐怖片": "10",
   "剧情片": "11",
   "战争片": "12",
   "国产剧": "13",
   "香港剧": "14",
   "韩国剧": "15",
   "欧美剧": "16",
   "记录片": "20",
   "台湾剧": "21",
   "日本剧": "22",
   "海外剧": "23",
   "泰国剧": "24",
   "大陆综艺": "25",
   "港台综艺": "26",
   "日韩综艺": "27",
   "欧美综艺": "28",
   "国产动漫": "29",
   "日韩动漫": "30",
   "欧美动漫": "31",
   "港台动漫": "32",
   "海外动漫": "33",
   "伦理片": "34",
   "短剧": "36"
  },
  "tabToTid": {
   "movie": "1",
   "tv": "2",
   "va": "3",
   "ct": "4",
   "short": "36",
   "doc": "20"
  },
  "tabToFirstSub": {
   "movie": "6",
   "tv": "13",
   "va": "25",
   "ct": "29"
  }
 },
 "极速": {
  "subMap": {
   "电视剧": "1",
   "电影": "2",
   "欧美剧": "3",
   "香港剧": "4",
   "韩剧": "5",
   "日剧": "6",
   "马泰剧": "7",
   "伦理片": "8",
   "动作片": "9",
   "爱情片": "10",
   "喜剧片": "11",
   "科幻片": "12",
   "恐怖片": "13",
   "剧情片": "14",
   "战争片": "15",
   "记录片": "16",
   "动漫": "17",
   "内地剧": "20",
   "动画片": "23",
   "中国动漫": "24",
   "日本动漫": "25",
   "欧美动漫": "26",
   "综艺": "27",
   "台湾剧": "28",
   "体育赛事": "29",
   "大陆综艺": "30",
   "日韩综艺": "31",
   "港台综艺": "32",
   "欧美综艺": "33",
   "灾难片": "34",
   "悬疑片": "35",
   "犯罪片": "36",
   "奇幻片": "37",
   "短剧": "38",
   "预告片": "39",
   "足球": "40",
   "篮球": "41",
   "台球": "42",
   "其他赛事": "43",
   "古装仙侠": "45",
   "现代都市": "46",
   "穿越年代": "47",
   "言情总裁": "48",
   "重生民国": "49",
   "反转爽剧": "50",
   "脑洞悬疑": "52",
   "擦边短剧": "53",
   "AI漫剧": "54"
  },
  "tabToTid": {
   "movie": "2",
   "tv": "1",
   "va": "27",
   "ct": "17",
   "short": "38",
   "doc": "16"
  },
  "tabToFirstSub": {
   "movie": "9",
   "tv": "3",
   "va": "30",
   "ct": "25"
  }
 },
 "豪华": {
  "subMap": {
   "电视剧": "1",
   "电影": "2",
   "欧美剧": "3",
   "香港剧": "4",
   "韩剧": "5",
   "日剧": "6",
   "马泰剧": "7",
   "伦理片": "8",
   "动作片": "9",
   "爱情片": "10",
   "喜剧片": "11",
   "科幻片": "12",
   "恐怖片": "13",
   "剧情片": "14",
   "战争片": "15",
   "记录片": "16",
   "动漫": "17",
   "内地剧": "20",
   "动画片": "23",
   "中国动漫": "24",
   "日本动漫": "25",
   "欧美动漫": "26",
   "综艺": "27",
   "台湾剧": "28",
   "大陆综艺": "30",
   "日韩综艺": "31",
   "港台综艺": "32",
   "欧美综艺": "33",
   "灾难片": "34",
   "悬疑片": "35",
   "犯罪片": "36",
   "奇幻片": "37",
   "短剧": "38",
   "预告片": "39",
   "体育赛事": "40",
   "足球": "41",
   "篮球": "42",
   "台球": "43",
   "其他赛事": "44",
   "古装仙侠": "45",
   "现代都市": "46",
   "穿越年代": "47",
   "言情总裁": "48",
   "重生民国": "49",
   "反转爽剧": "50",
   "脑洞悬疑": "51",
   "擦边短剧": "52",
   "AI漫剧": "53"
  },
  "tabToTid": {
   "movie": "2",
   "tv": "1",
   "va": "27",
   "ct": "17",
   "short": "38",
   "doc": "16"
  },
  "tabToFirstSub": {
   "movie": "9",
   "tv": "3",
   "va": "30",
   "ct": "25"
  }
 },
 "速播": {
  "subMap": {
   "电影": "1",
   "电视剧": "2",
   "动漫": "3",
   "综艺": "4",
   "纪录片": "5",
   "动作片": "6",
   "爱情片": "7",
   "科幻片": "8",
   "战争片": "9",
   "剧情片": "10",
   "恐怖片": "11",
   "喜剧片": "12",
   "动漫电影": "13",
   "大陆剧": "14",
   "台湾剧": "15",
   "韩剧": "16",
   "美剧": "17",
   "港澳剧": "18",
   "日剧": "20",
   "泰剧": "21",
   "伦理片": "22",
   "体育赛事": "23",
   "中国动漫": "24",
   "日本动漫": "25",
   "欧美动漫": "26",
   "短剧": "27",
   "预告片": "28",
   "足球": "29",
   "篮球": "30",
   "台球": "31",
   "其他赛事": "32",
   "大陆综艺": "33",
   "日韩综艺": "34",
   "港台综艺": "35",
   "欧美综艺": "36",
   "古装仙侠": "37",
   "现代都市": "38",
   "穿越年代": "39",
   "言情总裁": "40",
   "重生民国": "41",
   "反转爽剧": "42",
   "脑洞悬疑": "43",
   "擦边短剧": "44",
   "AI漫剧": "45"
  },
  "tabToTid": {
   "movie": "1",
   "tv": "2",
   "va": "4",
   "ct": "3",
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
   "short": "27",
   "doc": "5"
  },
  "tabToFirstSub": {
   "movie": "6",
   "va": "33",
   "ct": "25"
  }
 },
 "天堂": {
  "subMap": {
   "电影片": "1",
   "连续剧": "2",
   "综艺片": "3",
   "动漫片": "4",
   "动作片": "6",
   "喜剧片": "7",
   "爱情片": "8",
   "科幻片": "9",
   "恐怖片": "10",
   "剧情片": "11",
   "战争片": "12",
   "国产剧": "13",
   "香港剧": "14",
   "韩国剧": "15",
   "欧美剧": "16",
   "记录片": "20",
   "台湾剧": "21",
   "日本剧": "22",
   "海外剧": "23",
   "泰国剧": "24",
   "大陆综艺": "25",
   "港台综艺": "26",
   "日韩综艺": "27",
   "欧美综艺": "28",
   "国产动漫": "29",
   "日韩动漫": "30",
   "欧美动漫": "31",
   "港台动漫": "32",
   "海外动漫": "33",
   "伦理片": "34",
   "短剧": "36",
   "动画片": "37"
  },
  "tabToTid": {
   "movie": "1",
   "tv": "2",
   "va": "3",
   "ct": "4",
   "short": "36",
   "doc": "20"
  },
  "tabToFirstSub": {
   "movie": "6",
   "tv": "13",
   "va": "25",
   "ct": "29"
  }
 },
 "极影4K": {
  "subMap": {
   "01": "20",
   "02": "21",
   "03": "22",
   "04": "23",
   "测试6": "24",
   "测试5": "25",
   "测试4": "26",
   "❤️新4k综艺❤️": "27",
   "4k怀旧经典影片❤️": "28",
   "❤️4k欧美.韩.剧集": "29",
   "❤️邵氏经典4k修复臻彩": "30",
   "❤️新4k国外臻彩大片": "31",
   "❤️新4k动漫": "32",
   "❤️新4k电影": "33",
   "❤️新4k电视剧": "34"
  },
  "tabToTid": {},
  "tabToFirstSub": {}
 },
 "绅4K·P": {
  "subMap": {},
  "tabToTid": {},
  "tabToFirstSub": {}
 },
 "绅4K·C": {
  "subMap": {
   "动漫": "20",
   "国产剧": "21",
   "海外剧": "22",
   "纪录片": "23",
   "综艺": "24",
   "电影": "25",
   "漫剧": "26",
   "少儿": "27",
   "海外电影": "29",
   "番剧": "30",
   "短剧": "31",
   "真人剧": "32",
   "ai剧": "34",
   "小说": "35",
   "漫画": "37"
  },
  "tabToTid": {
   "movie": "25",
   "va": "24",
   "ct": "20",
   "short": "31",
   "doc": "23",
   "tv": "21"
  },
  "tabToFirstSub": {
   "tv": "21",
   "ct": "30"
  }
 },
 "绅2K·P": {
  "subMap": {
   "电视剧": "1",
   "电影": "2",
   "动漫": "3",
   "综艺": "4",
   "少儿": "5",
   "纪录片": "6",
   "短剧": "14",
   "番剧": "15"
  },
  "tabToTid": {
   "movie": "2",
   "tv": "1",
   "va": "4",
   "ct": "3",
   "short": "14",
   "doc": "6"
  },
  "tabToFirstSub": {
   "ct": "15"
  }
 },
 "绅4K·E": {
  "subMap": {
   "电视剧": "1",
   "电影": "2",
   "动漫": "3",
   "综艺": "4",
   "少儿": "5",
   "纪录片": "6",
   "4K": "7",
   "系统通知": "8",
   "短剧": "9",
   "Netflix": "10",
   "番剧": "11",
   "哔哩": "12",
   "动漫演员": "13"
  },
  "tabToTid": {
   "movie": "2",
   "tv": "1",
   "va": "4",
   "ct": "3",
   "short": "9",
   "doc": "6"
  },
  "tabToFirstSub": {
   "ct": "11"
  }
 }
}


    def __init__(self):
        super(Spider, self).__init__()
        self.siteName = "绅士影视"
        self.siteUrl = "https://api.ffzyapi.com"
        self.brandName = "蝴蝶影视"
        self.brandActor = "🦋 TG群: @tvshare23"
        self.brandDirector = "🦋 蝴蝶影视"
        self.ua = "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Mobile Safari/537.36"
        self.options = {}
        self.srcMap = {}
        for src in self.SOURCES:
            self.srcMap[src["name"]] = src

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

    def _decode(self, raw, headers):
        if isinstance(raw, str):
            raw = raw.encode("utf-8", "ignore")
        raw = raw or b""
        enc = ""
        if isinstance(headers, dict):
            enc = headers.get("Content-Encoding") or headers.get("content-encoding") or ""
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
        return raw.decode("utf-8", errors="ignore")

    def _fetch_text(self, url):
        h = {
            "User-Agent": self.ua,
            "Accept": "application/json, text/plain, */*",
            "Accept-Encoding": "gzip, deflate"
        }
        try:
            resp = self.net.req(url, {
                "headers": h,
                "timeout": TIMEOUT_MS,
                "buffer": 3,
            })
        except Exception:
            return ""
        if not isinstance(resp, dict) or resp.get("error"):
            return ""
        if int(resp.get("code") or 0) != 200:
            return ""
        return self._decode(resp.get("content"), resp.get("headers"))
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍

    def _fetch_json(self, url):
        for attempt in range(2):
            text = self._fetch_text(url)
            if not text:
                continue
            try:
                data = json.loads(text)
                if isinstance(data, (dict, list)):
                    return data
            except Exception:
                pass
            m = re.search(r"\{[\s\S]*\}", text)
            if m:
                try:
                    return json.loads(m.group(0))
                except Exception:
                    pass
        return None

    def _swap_origin(self, url, host):
        s = str(url or "")
        p = s.find("://")
        if p < 0:
            return s
        slash = s.find("/", p + 3)
        if slash < 0:
            return host
        return host + s[slash:]

    def _origin(self, url):
        s = str(url or "")
        p = s.find("://")
        if p < 0:
            return s
        slash = s.find("/", p + 3)
        if slash < 0:
            return s
        return s[:slash]

    def _src_api(self, src):
        if src["name"] == self.SOURCES[0]["name"]:
            return self._swap_origin(src["api"], self.siteUrl)
        return src["api"]

    def _src_api2(self, src):
        if not src.get("api2"):
            return ""
        if src["name"] == self.SOURCES[0]["name"]:
            return self._swap_origin(src["api2"], self.siteUrl)
        return src["api2"]

    def _fill(self, tpl, page, query, tid=""):
        u = str(tpl or "").replace("[Page]", str(page))
        u = u.replace("[Query]", query or "")
        u = u.replace("[ID]", str(tid or ""))
        if "[Query]" not in str(tpl or "") and query:
            u += "&wd=" + query
        return u

    def _fix_pic(self, pic):
        p = str(pic or "").strip()
        if not p:
            return self.NO_COVER
        return p

    def _card(self, row, src):
        if not isinstance(row, dict):
            return None
        vid = row.get("vod_id")
        if vid is None or str(vid) == "":
            return None
        name = str(row.get("vod_name") or "").strip()
        if not name:
            return None
        year = str(row.get("vod_year") or "").strip()
        remarks = str(row.get("vod_remarks") or "")
        meta = (year + " " + remarks).strip()
        return {
            "vod_id": src["name"] + "@" + str(vid),
            "vod_name": name,
            "vod_pic": self._fix_pic(row.get("vod_pic") or row.get("vod_pic_thumb") or ""),
            "vod_remarks": format_remarks(self.brandName, meta),
            "style": {"type": "rect", "ratio": self.SRC_RATIO.get(src["name"], 0.72)}
        }

    def _cards(self, data, src):
        out = []
        if isinstance(data, dict) and isinstance(data.get("list"), list):
            for row in data["list"]:
                card = self._card(row, src)
                if card:
                    out.append(card)
        return out

    def _page_fields(self, data, page, cards):
        total = 0
        pagecount = 0
        if isinstance(data, dict):
            try:
                total = int(data.get("total") or 0)
            except Exception:
                total = 0
            try:
                pagecount = int(data.get("pagecount") or 0)
            except Exception:
                pagecount = 0
        if not cards:
            return 1, 0
        if pagecount >= 1:
            return pagecount, total
        if len(cards) >= PAGE_SIZE:
            return page + 1, total
        return page, total

    def homeContent(self, filter):
        classes = []
        for tab_id, tab_name in self.TABS:
            classes.append({"type_id": tab_id, "type_name": tab_name})
        result = {"class": classes}
        if filter:
            result["filters"] = {}
            for tab_id, tab_name in self.TABS:
                rows = []
                sub_values = []
                for sub in self.SUB_CLASSES.get(tab_id, ["全部"]):
                    sub_values.append({"n": sub, "v": "" if sub == "全部" else sub})
                rows.append({"key": "sub", "name": "剧情", "init": "", "value": sub_values})
                site_values = [{"n": "默认最优", "v": ""}]
                for src in self.SOURCES:
                    site_values.append({"n": src["name"], "v": src["name"]})
                rows.append({"key": "site", "name": "线路", "init": "", "value": site_values})
                area_values = []
                for a in self.AREAS:
                    area_values.append({"n": a if a else "全部", "v": a})
                rows.append({"key": "area", "name": "地区", "init": "", "value": area_values})
                year_values = []
                for y in self.YEARS:
                    year_values.append({"n": y if y else "全部", "v": y})
                rows.append({"key": "year", "name": "年份", "init": "", "value": year_values})
                sort_values = []
                for n, v in self.SORTS:
                    sort_values.append({"n": n, "v": v})
                rows.append({"key": "by", "name": "排序", "init": "time", "value": sort_values})
                result["filters"][tab_id] = rows
        return result

    def homeVideoContent(self):
        for src in self.SOURCES:
            data = self._fetch_json(self._fill(self._src_api(src), 1, ""))
            cards = self._cards(data, src)
            if cards:
                return {"list": cards[:20]}
        return {"list": []}

    def _page_num(self, pg):
        try:
            page = int(pg)
        except Exception:
            page = 1
        return page if page >= 1 else 1

    def _empty(self, page):
        return {"list": [], "page": page, "pagecount": 1, "limit": PAGE_SIZE, "total": 0}

    def _fetch_category_page(self, src, page, target_t, sub_name, filters):
        u = self._fill(self._src_api(src), page, "")
        if target_t:
            u += "&t=" + str(target_t)
        elif sub_name:
            u += "&class=" + quote(sub_name)
        if filters.get("area"):
            u += "&area=" + quote(str(filters["area"]))
        if filters.get("year"):
            u += "&year=" + quote(str(filters["year"]))
        if filters.get("by"):
            u += "&by=" + quote(str(filters["by"]))
        return self._fetch_json(u)

    def categoryContent(self, tid, pg, filter, extend):
        page = self._page_num(pg)
        tab_id = str(tid or "")
        filters = extend if isinstance(extend, dict) else {}
        src = self.SOURCES[0]
        want_site = str(filters.get("site") or "")
        if want_site and want_site in self.srcMap:
            src = self.srcMap[want_site]
        maps = self.CLASS_SNAPSHOT.get(src["name"]) or {"subMap": {}, "tabToTid": {}, "tabToFirstSub": {}}
        sub_map = maps.get("subMap") or {}
        sub_name = str(filters.get("sub") or "")
        real_t = ""
        if sub_name:
            if sub_name in sub_map:
                real_t = sub_map[sub_name]
            else:
                for k, v in sub_map.items():
                    if sub_name in k or k in sub_name:
                        real_t = v
                        break
        else:
            real_t = (maps.get("tabToTid") or {}).get(tab_id, "")
        data = self._fetch_category_page(src, page, real_t, sub_name, filters)
        cards = self._cards(data, src)
        if not cards:
            fb = (maps.get("tabToFirstSub") or {}).get(tab_id, "")
            if fb and fb != real_t:
                data = self._fetch_category_page(src, page, fb, sub_name, filters)
                cards = self._cards(data, src)
        if not cards:
            data = self._fetch_json(self._fill(self._src_api(src), page, ""))
            cards = self._cards(data, src)
        if not cards:
            return self._empty(page)
        pagecount, total = self._page_fields(data, page, cards)
        return {"list": cards, "page": page, "pagecount": pagecount, "limit": PAGE_SIZE, "total": total}

    def searchContent(self, key, quick, pg="1"):
        page = self._page_num(pg)
        keyword = str(key or "").strip()
        if not keyword:
            return self._empty(page)
        targets = []
        for src in self.SOURCES:
            if src.get("api") and src.get("kind") == "direct" and len(targets) < 4:
                targets.append(src)
        out = []
        seen = set()
        for src in targets:
            data = self._fetch_json(self._fill(self._src_api(src), page, quote(keyword)))
            if isinstance(data, dict) and isinstance(data.get("list"), list):
                for row in data["list"]:
                    card = self._card(row, src)
                    if not card:
                        continue
                    dedupe_key = card["vod_name"] + "|" + str(row.get("vod_year") or "")
                    if dedupe_key in seen:
                        continue
                    seen.add(dedupe_key)
                    out.append(card)
        if not out:
            return self._empty(page)
        return {"list": out, "page": page, "pagecount": page + 1, "limit": PAGE_SIZE, "total": 0}

    def _split_groups(self, from_s, url_s):
        fs = [x.strip() for x in str(from_s or "").split("$$$")]
        us = str(url_s or "").split("$$$")
        out = []
        for j, u in enumerate(us):
            if not (u or "").strip():
                continue
            out.append((fs[j] if j < len(fs) else "", u.strip()))
        if not out:
            out.append(("", str(url_s or "")))
        return out
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍

    def _is_direct(self, s):
        path = urlsplit(str(s or "")).path.lower()
        return path.endswith((".m3u8", ".mp4", ".flv", ".ts", ".mkv"))

    def _tier_of(self, src, note, sample):
        best = src.get("q") or "HD"
        hay = ((note or "") + " " + (sample or "") + " " + (src.get("name") or "")).upper()
        checks = [("4K", "4K"), ("2160P", "4K"), ("2K", "2K"), ("1440P", "2K"), ("1080P", "1080P"), ("720P", "720P"), ("FHD", "1080P"), ("HD", "HD")]
        for marker, tier in checks:
            if marker in hay and self.RANK.get(tier, 0) > self.RANK.get(best, 0):
                best = tier
        return best

    def _mk_lines(self, src, item, score):
        lines = []
        groups = self._split_groups(item.get("vod_play_from") or "", item.get("vod_play_url") or "")
        for note, grp in groups:
            m = re.search(r"\$([^$#]+)", grp)
            sample = m.group(1) if m else ""
            tier = self._tier_of(src, note, sample)
            lines.append({
                "name": tier + "·" + src["name"],
                "grp": grp,
                "tier": tier,
                "direct": self._is_direct(sample),
                "score": score,
                "src_name": src["name"]
            })
        return lines

    def _norm_text(self, t):
        return re.sub(r"[\s\-_\u00b7:\uff1a,\uff0c.\u3002()\uff08\uff09\[\]!\uff01?\uff1f'\x22]+", "", str(t or "")).lower()

    def _score_match(self, want, got, wy, gy):
        a = self._norm_text(want)
        b = self._norm_text(got)
        if not a or not b:
            return -1
        if a == b:
            s = 100
        elif b.startswith(a) or a.startswith(b):
            s = 85
        elif b in a or a in b:
            s = 70
        else:
            return -1
        if wy and gy:
            try:
                iw = int(str(wy)[:4])
                ig = int(str(gy)[:4])
                dy = abs(iw - ig)
                if dy == 0:
                    s += 8
                elif dy <= 1:
                    s += 4
                else:
                    s -= 25
            except Exception:
                pass
        return s

    def _cross_source(self, src, name, year):
        try:
            r = self._fetch_json(self._fill(self._src_api(src), 1, quote(name)))
            if not isinstance(r, dict) or not isinstance(r.get("list"), list) or not r["list"]:
                return None
            best = None
            bs = 0
            for it in r["list"][:5]:
                sc = self._score_match(name, it.get("vod_name") or "", year, str(it.get("vod_year") or ""))
                if sc > bs:
                    bs = sc
                    best = it
            if not best or bs < 75:
                return None
            api2 = self._src_api2(src)
            if not api2:
                return None
            det = self._fetch_json(api2.replace("[ID]", str(best.get("vod_id"))))
            if not isinstance(det, dict) or not isinstance(det.get("list"), list) or not det["list"]:
                return None
            item0 = det["list"][0]
            if not item0.get("vod_play_url"):
                return None
            return {"score": bs, "src": src, "item": item0}
        except Exception:
            return None

    def _clean(self, value):
        text = str(value if value is not None else "")
        text = re.sub(r"<[^>]+>", "", text)
        return re.sub(r"\s+", " ", text).strip()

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
        kept = []
        for line in str(raw or "").split("\n"):
            text = re.sub(r"\s+", " ", line).strip()
            if not text:
                continue
            if "导演" in text:
                continue
            if COUNT_PATTERN.search(text):
                continue
            kept.append(text)
        body = " ".join(kept).strip()
        if not body:
            return ""
        if "导演" in body or COUNT_PATTERN.search(body):
            return ""
        return body

    def _structured_body(self, title, category, source_name, number, related_names):
        segments = []
        segments.append("标题：" + self._summary_field(title))
        if category:
            segments.append("分类：" + self._summary_field(category))
        segments.append("片源：" + self._summary_field(source_name))
        segments.append("编号：" + self._summary_field(number))
        if related_names:
            names = [self._summary_field(name) for name in related_names[:6]]
            names = [name for name in names if name]
            if names:
                segments.append("相关推荐：" + "、".join(names))
        kept = []
        for seg in segments:
            if COUNT_PATTERN.search(seg):
                continue
            kept.append(seg)
        body = " · ".join(kept)
        if "导演" in body or COUNT_PATTERN.search(body):
            return ""
        return body

    def _detail(self, video_id):
        vod_id = str(video_id or "")
        if not vod_id:
            raise ValueError("empty video id")
        src = self.SOURCES[0]
        vid = vod_id
        if "@" in vod_id:
            nm, rest = vod_id.split("@", 1)
            if nm in self.srcMap:
                src = self.srcMap[nm]
            vid = rest
        api2 = self._src_api2(src)
        if not api2:
            raise RuntimeError("该线路无详情接口")
        data = self._fetch_json(api2.replace("[ID]", vid))
        if data is None:
            raise RuntimeError("详情接口异常")
        if not isinstance(data, dict) or not isinstance(data.get("list"), list) or not data["list"]:
            raise ValueError("未找到该视频")
        main = data["list"][0]
        name = str(main.get("vod_name") or "")
        year = str(main.get("vod_year") or "")
        lines = self._mk_lines(src, main, 100)
        cands = []
        for s0 in self.SOURCES:
            if s0["name"] != src["name"] and s0.get("api2") and s0.get("kind") == "direct" and len(cands) < 3:
                cands.append(s0)
        for cand in cands:
            got = self._cross_source(cand, name, year)
            if got:
                lines.extend(self._mk_lines(got["src"], got["item"], got["score"]))
        lines.sort(key=lambda x: (-self.RANK.get(x["tier"], 0), 0 if x["direct"] else 1, -x["score"]))
        lines = lines[:6]
        play_from = []
        play_url = []
        for line in lines:
            eps = []
            for seg in str(line["grp"] or "").split("#"):
                seg = seg.strip()
                if not seg:
                    continue
                t = "正片"
                u = seg
                di = seg.find("$")
                if di >= 0:
                    t = seg[:di]
                    u = seg[di + 1:]
                u = (u or "").strip()
                if not u:
                    continue
                u = u.replace("#", "%23").replace("$", "%24")
                ep_name = (t or "").strip().replace("$", "").replace("#", "") or "正片"
                eps.append("%s$%s" % (ep_name, u))
            if eps:
                play_from.append(line["name"])
                play_url.append("#".join(eps))
        if not play_from:
            raise RuntimeError("详情无播放线路，接口异常")
        remarks = str(main.get("vod_remarks") or "")
        meta = (year + " " + remarks).strip()
        type_name = str(main.get("type_name") or "").strip()
        if not type_name:
            tags = [t.strip() for t in re.split(r"[,，、]", str(main.get("vod_class") or "")) if t.strip()]
            type_name = tags[0] if tags else ""
        cover = self._fix_pic(main.get("vod_pic") or "")
        content_lines = self._brand_block()
        body = self._clean_intro(self._clean(main.get("vod_content") or ""))
        if not body:
            body = self._structured_body(name, type_name, src["name"], vid, [])
        if body:
            content_lines.append(body)
        vod = {
            "vod_id": vod_id,
            "vod_name": name,
            "vod_pic": cover,
            "vod_bg": cover,
            "vod_background": cover,
            "vod_banner": cover,
            "vod_year": year,
            "vod_actor": self.brandActor,
            "vod_director": self.brandDirector,
            "vod_remarks": format_remarks(self.brandName, meta),
            "vod_content": "\n".join(content_lines),
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            "vod_play_from": "$$$".join(play_from),
            "vod_play_url": "$$$".join(play_url),
            "type_name": type_name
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

    def _parse_url(self, token_url, prefer):
        if not token_url:
            return ""
        cands = []
        if prefer:
            for p in self.PARSERS:
                if prefer in p["api"]:
                    cands.append(p)
        for p in self.PARSERS:
            if p not in cands:
                cands.append(p)
        for p in cands:
            txt = self._fetch_text(p["api"] + token_url)
            if not txt:
                continue
            found = ""
            for m in re.finditer(r'"(url|Url|URL|play_url|data)"\s*:\s*"([^"]+)"', txt):
                v = m.group(2).replace("\\/", "/")
                if re.search(r"\.(m3u8|mp4)", v, re.I):
                    found = v
                    break
            if found:
                return found
            flat = txt.replace("\\/", "/")
            m2 = re.search(r"https?://[^\"'\s<>]+?\.(m3u8|mp4)[^\"'\s<>]*", flat)
            if m2:
                return m2.group(0)
        return ""

    def _play_result(self, url, headers):
        path = urlsplit(str(url or "")).path.lower()
        result = {"parse": 0, "url": url, "header": headers}
        if not path.endswith((".m3u8", ".mp4", ".flv", ".ts", ".mkv")):
            result["format"] = "hls"
        return result

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        raw = str(id or "")
        src_name = ""
        flag_text = str(flag or "")
        if "·" in flag_text:
            src_name = flag_text.split("·", 1)[1]
        headers = {"User-Agent": self.ua}
        if raw:
            headers["Referer"] = self._origin(raw) + "/"
        if self._is_direct(raw):
            return self._play_result(raw, headers)
        prefer = ""
        src = self.srcMap.get(src_name)
        if src and src.get("parser"):
            prefer = src["parser"]
        if not prefer:
            for prefix, parser_host in self.TOKEN_PARSERS:
                if raw.startswith(prefix):
                    prefer = parser_host
                    break
        real = self._parse_url(raw, prefer)
        if real:
            return self._play_result(real, headers)
        return {"parse": 1, "playUrl": "", "url": raw, "header": headers}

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
