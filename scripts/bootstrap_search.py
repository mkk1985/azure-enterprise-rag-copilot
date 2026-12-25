"""Create/reuse a designated DEMO index and upsert the bundled synthetic documents.
Requires Azure roles for index administration and document contribution.
"""
import os
import json
from urllib.request import Request, build_opener
from urllib.parse import quote
from urllib.error import HTTPError
from rag_copilot.azure_adapters import credential, endpoint, NoRedirect
from rag_copilot.core import bundled_docs, Document
from dataclasses import asdict

def main():
    base = endpoint(os.environ["AZURE_SEARCH_ENDPOINT"], ".search.windows.net")
    index = os.getenv("AZURE_SEARCH_INDEX", "portfolio-synthetic-rag")
    if index != "portfolio-synthetic-rag":
        raise ValueError("Bootstrap only supports the designated synthetic demo index name")
    cred = credential()
    schema = {"name": index, "fields": [
        {"name": "id", "type": "Edm.String", "key": True, "filterable": True},
        {"name": "title", "type": "Edm.String", "searchable": True},
        {"name": "content", "type": "Edm.String", "searchable": True},
        {"name": "groups", "type": "Collection(Edm.String)", "filterable": True},
    ]}
    version = "?api-version=2024-07-01"
    def request(path, data, method):
        req = Request(base + path + version, json.dumps(data).encode(), {
            "Authorization": "Bearer " + cred.get_token("https://search.azure.com/.default").token,
            "Content-Type": "application/json"
        }, method=method)
        with build_opener(NoRedirect).open(req, timeout=30) as response:
            return json.load(response)
    try:
        request("/indexes/" + quote(index), schema, "PUT")
        result = request("/indexes/" + quote(index) + "/docs/index", {"value": [
            {"@search.action": "mergeOrUpload", **asdict(d), "groups": list(d.groups)}
            for d in bundled_docs()
        ]}, "POST")
        if not all(x.get("status") for x in result["value"]):
            raise RuntimeError("One or more synthetic documents failed indexing")
        print(f"Indexed {len(result['value'])} synthetic documents in {index}")
    except HTTPError as exc:
        raise SystemExit(f"Azure Search bootstrap failed (HTTP {exc.code})") from None

if __name__ == "__main__":
    if os.getenv("CONFIRM_SYNTHETIC_INDEX") != "YES":
        raise SystemExit("Set CONFIRM_SYNTHETIC_INDEX=YES only in a dedicated sandbox Search service.")
    main()
