#!/usr/bin/env python3
import json
import os
import sys
import urllib.request

import boto3

BUCKET = "my-vectors-bucket"
INDEX = "my-index"
REGION = "us-east-1"
OLLAMA_BASE_URL = "http://localhost:11434"   # <-- your Ollama address here
EMBED_MODEL = "nomic-embed-text"            # must match the stored vectors
TOP_K = 4

QUESTIONS = [
    ("Q1 EVPN (focused)", "How are customer challenges redefining EVPN for the campus?"),
    ("Q2 Security Hub", "What is AWS Security Hub and how does it work with Google Cloud?"),
    ("Q3 Security", "GitHub Commit History Exposes 80,409 Espionage Commands From Chinese-Speaking Hackers"),
    ("Q4 Fortigate advpn (negative test)", "what do you think Fortigate advpn"),
    ("Q6 Security", "How Hackers Exploit MFA: Webinar Reveals Lessons From 6,000 Real-World Attacks"),
    ("Q7 F5 vs AWS LB (negative test)", "why f5 load balancer are better than aws loadbalancer"),
]


def embed(text):
    payload = json.dumps({"model": EMBED_MODEL, "prompt": text}).encode()
    req = urllib.request.Request(
        OLLAMA_BASE_URL.rstrip("/") + "/api/embeddings",
        data=payload, method="POST",
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        vec = json.load(r)["embedding"]
    if len(vec) != 768:
        print(f"ERROR: embedding dim is {len(vec)}, expected 768.")
        sys.exit(1)
    return vec


def s3_query(client, vector):
    res = client.query_vectors(
        vectorBucketName=BUCKET, indexName=INDEX,
        queryVector={"float32": vector}, topK=TOP_K,
        filter={"$and": [{"status": {"$ne": "superseded"}},
                         {"namespace": "default"}]},
        returnDistance=True, returnMetadata=True)
    return res.get("vectors", [])


def snippet(md, key):
    return (md.get(key) or "").replace("\n", " ")[:100]


def main():
    client = boto3.client("s3vectors", region_name=REGION)
    for label, q in QUESTIONS:
        print(f"\n{label}: {q}")
        vec = embed(q)
        sm = s3_query(client, vec)
        if not sm:
            print("  S3 matches: 0")
            continue
        s = sm[0]
        s_score = 1 - s["distance"]  # cosine distance -> similarity
        print(f"  S3        {s_score:.3f}  [{s['metadata'].get('category', '?')}] "
              f"{snippet(s['metadata'], 'source_text')}")
        # Full top-4 listing. The top score is the #1 chunk's score,
        # never an average.
        s_top4 = ", ".join(f"{m['key'][:8]} {1 - m['distance']:.3f}" for m in sm)
        print(f"  top-4 S3:       {s_top4}")


if __name__ == "__main__":
    main()