import json

import httpx

d = httpx.get(
    "https://hn.algolia.com/api/v1/search",
    params={"tags": "story", "hitsPerPage": 5},
    timeout=15,
).json()

print("顶层字段：", list(d.keys()))
print("总数 nbHits：", d["nbHits"])
print("hit 字段：", list(d["hits"][0].keys()))
print()
print(json.dumps(d["hits"][0], ensure_ascii=False, indent=2))

# 看前 5 条里哪些字段出现过空值（决定哪些字段要设成 str | None）
for i, hit in enumerate(d["hits"]):
    nulls = [k for k, v in hit.items() if v is None]
    print(f"hit[{i}] 的 null 字段：", nulls)
