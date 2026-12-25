from pathlib import Path
import requests,concurrent.futures
out=Path("data/raw")
out.mkdir(exist_ok=True)
urls={"nse.csv":"https://nsearchives.nseindia.com/content/equities/EQUITY_L.csv","sme.csv":"https://nsearchives.nseindia.com/emerge/corporates/content/SME_EQUITY_L.csv","500.csv":"https://www.niftyindices.com/IndexConstituent/ind_nifty500list.csv","total.csv":"https://www.niftyindices.com/IndexConstituent/ind_niftytotalmarket_list.csv"}
urls.update({
    "susp0.xlsx":"https://nsearchives.nseindia.in//web/mediaattachment/2026-12/Suspension_list_SOP_16.12.2026_20261216183452.xlsx",
    "susp1.xlsx":"https://nsearchives.nseindia.in//web/mediaattachment/2026-12/Suspension_List__20261211122353.xlsx",
})
urls["emerge.csv"]="https://www.niftyindices.com/IndexConstituent/ind_niftysmelist.csv"
urls["master.csv"]="https://raw.githubusercontent.com/rupak-sarkar/screener_view/main/BSE%20NSE%20MasterEquity%20list.csv"
for status in ["Active","Suspended"]:
    urls[status+".json"]="https://api.bseindia.com/BseIndiaAPI/api/ListofScripData/w?Group=&Scripcode=&industry=&segment=Equity&status="+status
def get(item):
    key,url=item
    try:
        r=requests.get(url,headers={"User-Agent":"Mozilla/5.0","Referer":"https://www.bseindia.com/"},timeout=25)
        print(key,r.status_code,len(r.content),r.content[:75],flush=True)
        if r.ok:(out/key).write_bytes(r.content)
    except Exception as e:print(key,str(e)[:200])
if __name__=="__main__":
    with concurrent.futures.ThreadPoolExecutor(4) as pool:list(pool.map(get,urls.items()))

