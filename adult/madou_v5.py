# -*- coding: utf-8 -*-
# 麻豆视频 MacCMS py包装: type1的ac=list无封面,改videolist带vod_pic适配OK影视
import json, re, time
import requests
from base.spider import Spider
BLOCK=("萝莉","学生","少女","未成年","幼女","萝","初中","高中","校服","强奸","乱伦","迷奸","偷拍")
class Spider(Spider):
    def getName(self): return "麻豆视频"
    def init(self, extend=""):
        self.api="https://91md.me/api.php/provide/vod/"
        self.classes=[[1, "麻豆视频"], [2, "91制片厂"], [3, "天美传媒"], [4, "蜜桃传媒"], [5, "皇家华人"], [6, "星空传媒"], [7, "精东影业"], [8, "海角社区"], [9, "成人头条"], [10, "乌鸦传媒"], [20, "兔子先生"], [21, "杏吧原创"], [22, "玩偶姐姐"], [23, "mini传媒"], [24, "大象传媒"], [25, "91视频"], [26, "PsychoPorn"], [27, "糖心Vlog"], [30, "性视界"]]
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
