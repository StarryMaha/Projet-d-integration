import json, urllib.request
r = json.loads(urllib.request.urlopen("http://localhost:9090/api/v1/alerts").read())
for a in r["data"]["alerts"]:
    print(a["labels"].get("alertname","?"), a["state"], a["labels"].get("severity","?"))
