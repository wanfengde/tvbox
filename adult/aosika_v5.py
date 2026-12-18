# -*- coding: utf-8 -*-
# 奥斯卡 MacCMS py包装: type1的ac=list无封面,改videolist带vod_pic适配OK影视
import json, re, time
import requests
from base.spider import Spider
BLOCK=("萝莉","学生","少女","未成年","幼女","萝","初中","高中","校服","强奸","乱伦","迷奸","偷拍")
class Spider(Spider):
    def getName(self): return "奥斯卡"
    def init(self, extend=""):
        self.api="https://aosikazy.com/api.php/provide/vod/"
        self.classes=[[20, "国产视频"], [21, "中文字幕"], [22, "国产传媒"], [23, "日本有码"], [24, "日本无码"], [25, "欧美无码"], [27, "制服诱惑"], [28, "国产主播"], [29, "激情动漫"], [32, "女优明星"], [35, "网曝黑料"], [37, "伦理三级"], [38, "AV解说"], [39, "SM调教"], [41, "极品媚黑"], [42, "女同性恋"], [43, "网红头条"], [45, "人妖系列"], [46, "韩国主播"], [47, "VR视角"]]
        self.headers={"User-Agent":"Mozilla/5.0 (Linux; Android 13) Chrome/120.0 Mobile Safari/537.36"}
        self._cache={}
    def _get(self, params):
        key=json.dumps(params,sort_keys=True)
        now=time.time()
        if key in self._cache and now-self._cache[key][0]<300: return self._cache[key][1]
        try:
            r=requests.get(self.api,params=params,headers=self.headers,timeout=(2,6),verify=False)
            j=r.json()
        except Exception:
            return {}
        self._cache[key]=(now,j); return j
    def _items(self, lst):
        out=[]
        for v in lst or []:
            name=str(v.get("vod_name") or "")
            if any(b in name for b in BLOCK): continue
            out.append({"vod_id":str(v.get("vod_id") or ""),"vod_name":name,
                        "vod_pic":str(v.get("vod_pic") or ""),"vod_remarks":str(v.get("vod_remarks") or "")})
        return out
    def homeContent(self, filter):
        return {"class":[{"type_id":str(i),"type_name":c} for i,c in self.classes],"filters":{},"list":[]}
    def homeVideoContent(self):
        j=self._get({"ac":"videolist","pg":1})
        return {"list":self._items(j.get("list"))[:30]}
    def categoryContent(self, tid, pg, filter, extend):
        try: pg=max(1,int(pg))
        except Exception: pg=1
        # tid为分类名时映射序号: 先查class列表
        t=str(tid)
        if not t.isdigit():
            j0=self._get({"ac":"list"})
            for c in j0.get("class") or []:
                if c.get("type_name")==t: t=str(c.get("type_id")); break
        j=self._get({"ac":"videolist","t":t,"pg":pg})
        lst=self._items(j.get("list"))
        return {"page":pg,"pagecount":int(j.get("pagecount") or 1),"limit":len(lst) or 30,
                "total":int(j.get("total") or len(lst)),"list":lst}
    def detailContent(self, ids):
        vid=ids[0] if isinstance(ids,list) and ids else str(ids)
        j=self._get({"ac":"detail","ids":vid})
        lst=j.get("list") or []
        if not lst: return {"list":[]}
        v=lst[0]
        return {"list":[{"vod_id":str(v.get("vod_id") or vid),"vod_name":str(v.get("vod_name") or ""),
            "vod_pic":str(v.get("vod_pic") or ""),"type_name":str(v.get("type_name") or ""),
            "vod_content":re.sub(r"<[^>]+>","",str(v.get("vod_content") or "")),
            "vod_play_from":str(v.get("vod_play_from") or "播放"),
            "vod_play_url":str(v.get("vod_play_url") or "")}]}
    def searchContent(self, key, quick, pg="1"):
        try: pg=max(1,int(pg))
        except Exception: pg=1
        j=self._get({"ac":"videolist","wd":key,"pg":pg})
        lst=self._items(j.get("list"))
        return {"page":pg,"pagecount":int(j.get("pagecount") or 1),"limit":len(lst) or 30,
                "total":int(j.get("total") or len(lst)),"list":lst}
    def playerContent(self, flag, id, vipFlags):
        url=str(id or "").strip()
        return {"parse":0,"playUrl":"","url":url,"header":{"User-Agent":self.headers["User-Agent"]}}
    def localProxy(self, param):
        return [404,"text/plain","",{}]
