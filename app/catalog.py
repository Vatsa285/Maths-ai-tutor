"""Expose only public sample metadata and match seeded fixtures by their literal input."""
import json
from app.config import ROOT
from app.errors import Problem

def catalog():
    paths=sorted((ROOT/"demo_cache/curated").glob("*.json"))
    samples=[]
    for path in paths:
        g=json.loads((ROOT/"samples"/(path.stem+".expected.json")).read_text("utf-8"))
        samples.append({"id":path.stem,"title":g["title"],"question":g["question"]})
    return sorted(samples,key=lambda s: ({"quadratic":0,"expansion":1,"linear":2}.get(s["id"],3),s["title"]))

def source(sample):
    if sample not in {v["id"] for v in catalog()}: raise Problem("sample","Choose a notebook from the sample shelf.",404)
    return ((ROOT/"samples"/(sample+".jpg")).read_bytes(),json.loads((ROOT/"demo_cache/curated"/(sample+".json")).read_text("utf-8")))

