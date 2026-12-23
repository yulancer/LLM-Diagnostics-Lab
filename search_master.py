import base64
import json
from pathlib import Path
from urllib import request, parse


class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def query(path, body=None):
    account = json.loads(Path("C:/Projects/Paritet/.local-secrets/access.json").read_text(encoding="utf-8-sig"))["opensearch"]
    token = base64.b64encode((account["username"] + ":" + account["password"]).encode()).decode()
    url = "https://open.paritet.ru:34443" + path
    req = request.Request(url, json.dumps(body).encode() if body is not None else None,
                          {"Authorization": "Basic " + token, "osd-xsrf": "true", "Content-Type": "application/json"})
    with request.build_opener(NoRedirect).open(req, timeout=20) as res:
        return json.load(res)



def log_counts():
    path = parse.quote("pir.meeting.web-master-*/_search", safe="")
    data = query("/api/console/proxy?path=" + path + "&method=POST", {
        "size": 0, "track_total_hits": True,
        "query": {"range": {"@timestamp": {"gte": "now-24h", "lt": "now"}}},
        "aggs": {"levels": {"terms": {"field": "level.keyword", "size": 12}}}
    })
    if data["timed_out"] or data["_shards"]["failed"]:
        raise ValueError("Неполная выборка")
    levels = {b["key"].lower(): b["doc_count"] for b in data["aggregations"]["levels"]["buckets"]}
    return {"events": data["hits"]["total"]["value"],
            "errors": sum(levels.get(k, 0) for k in ("error", "fatal", "critical"))}


if __name__ == "__main__":
    try:
        print(log_counts())
    except Exception as exc:
        raise SystemExit(f"Сбой OpenSearch ({type(exc).__name__})") from None
