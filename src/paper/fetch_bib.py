"""Fetch BibTeX for the manuscript's DOIs from doi.org (content negotiation) into draft/refs_doi.bib.
Each entry is stored under the key given here; entries already fetched are kept (cache in draft/bib_cache/)."""
import os, re, sys, time, urllib.request
KEYS = {
 "yates2021aoi": "10.1109/jsac.2021.3065072",
 "hatami2021aoi": "10.1109/tcomm.2021.3114681",
 "arafa2019age": "10.1109/tit.2019.2938969",
 "li2016power": "10.1109/tac.2016.2553128",
 "zakeri2024semantic": "10.1109/tcomm.2024.3511935",
 "pan2026tail": "10.1109/tmc.2026.3753248",
 "okafor2024peat": "10.1109/jiot.2024.3454241",
 "centenaro2021satiot": "10.1109/comst.2021.3078433",
 "fraire2019dts": "10.1007/978-3-030-31831-4_17",
 "elijah2021lora": "10.1109/access.2021.3080317",
 "arshad2019flood": "10.3390/s19225012",
 "sun2019wiener": "10.1109/tit.2019.2937336",
 "huang2017eh": "10.1109/tac.2017.2685460",
 "thapliyal2019state": "10.1049/iet-cta.2018.5425",
 "remote2020stochastic": "10.1109/tac.2020.3004328",
 "liang2026silent": "10.1109/tcyb.2025.3641593",
 "zhao2025silent": "10.1016/j.dsp.2025.105395",
 "song2026hmm": "10.1016/j.automatica.2026.112925",
 "wang2021usage": "10.1016/j.automatica.2020.109342",
 "allik2016tobit": "10.1109/tcst.2015.2432155",
 "ramachandra2026gauge": "10.20944/preprints202610.2714.v1",
 "yi2026conformal": "10.5705/ss.202025.0156",
 "mcclean2026calibrated": "10.1093/biomet/asag001",
 "yoon2025dual": "10.3390/s25082559",
 "windmann2026fault": "10.48550/arxiv.2605.10822",
 "ruiz2025wakeup": "10.48550/arxiv.2508.13825",
 "dos2024status": "10.48550/arxiv.2403.04489",
 "tan2006distributional": "10.1198/016214506000000023",
 "zhao2019sensitivity": "10.1111/rssb.12327",
 "beutler1985constraint": "10.1016/0022-247x(85)90021-3",
 "clopper1934": "10.1093/biomet/26.4.404",
 "esary1967association": "10.1214/aoms/1177698701",
 "chow1970reject": "10.1109/tit.1970.1054406",
 "adumanu2018ehwsn": "10.1145/3183338",
 "ulukus2015eh": "10.1109/jsac.2015.2391531",
 "kansal2007power": "10.1145/1274858.1274870",
 "rubin1976inference": "10.1093/biomet/63.3.581",
}
out, cache = sys.argv[1], sys.argv[2]
os.makedirs(cache, exist_ok=True)
bad = []
for k, d in KEYS.items():
    p = os.path.join(cache, k + ".bib")
    if not os.path.exists(p):
        req = urllib.request.Request("https://doi.org/" + d, headers={"Accept": "application/x-bibtex; charset=utf-8", "User-Agent": "bib-fetch/1.0"})
        try:
            b = urllib.request.urlopen(req, timeout=40).read().decode("utf-8")
            open(p, "w", encoding="utf-8").write(b)
        except Exception as e:
            bad.append((k, d, str(e)[:80])); continue
        time.sleep(1)
with open(out, "w", encoding="utf-8") as f:
    for k in KEYS:
        p = os.path.join(cache, k + ".bib")
        if os.path.exists(p):
            b = open(p, encoding="utf-8").read().strip()
            b = re.sub(r"^@(\w+)\{[^,]*,", lambda m: "@" + m.group(1).lower() + "{" + k + ",", b, count=1)
            f.write(b + "\n\n")
print("failed:", bad)
