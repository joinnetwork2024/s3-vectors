#!/usr/bin/env python3
import json
import os
import sys
import urllib.request

import boto3

BUCKET = "my-vectors-bucket"
INDEX = "my-index"
REGION = "us-east-1"
PINECONE_HOST = os.environ.get("PINECONE_HOST", "")
PINECONE_API_KEY = os.environ.get("PINECONE_API_KEY", "")
OLLAMA_BASE_URL = "http://localhost:11434"   # <-- your Ollama address here
EMBED_MODEL = "nomic-embed-text"            # must match the stored vectors
TOP_K = 4
TOLERANCE = 0.05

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


def pinecone_query(vector):
    if not PINECONE_API_KEY or not PINECONE_HOST:
        print("ERROR: set PINECONE_HOST and PINECONE_API_KEY first.")
        sys.exit(1)
    payload = json.dumps({
        "vector": vector, "topK": TOP_K, "includeMetadata": True,
        "namespace": "",
        "filter": {"status": {"$ne": "superseded"}},
    }).encode()
    req = urllib.request.Request(
        f"https://{PINECONE_HOST}/query",
        data=payload, method="POST",
        headers={"Content-Type": "application/json",
                 "Accept": "application/json",
                 "Api-Key": PINECONE_API_KEY},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r).get("matches", [])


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
        vec = embed(q)  # one embedding, both stores
        pm = pinecone_query(vec)
        sm = s3_query(client, vec)
        if not pm or not sm:
            print(f"  Pinecone matches: {len(pm)}, S3 matches: {len(sm)}")
            continue
        p = pm[0]
        s = sm[0]
        p_score = p["score"]
        s_score = 1 - s["distance"]  # cosine distance -> similarity
        print(f"  Pinecone  {p_score:.3f}  [{p['metadata'].get('category', '?')}] "
              f"{snippet(p['metadata'], 'text')}")
        print(f"  S3        {s_score:.3f}  [{s['metadata'].get('category', '?')}] "
              f"{snippet(s['metadata'], 'source_text')}")
        # Full top-4 comparison, not just the top-1. The chunk ids are
        # printed for both stores, so "4/4 same" is visible, not just
        # claimed (ids truncated to 8 chars for readability), with each
        # chunk's own score next to its id — the top score is the #1
        # chunk's score, never an average.
        p_ids = [m["id"] for m in pm]
        s_ids = [m["key"] for m in sm]
        overlap = len(set(p_ids) & set(s_ids))
        same_order = p_ids == s_ids
        p_top4 = ", ".join(f"{m['id'][:8]} {m['score']:.3f}" for m in pm)
        s_top4 = ", ".join(f"{m['key'][:8]} {1 - m['distance']:.3f}" for m in sm)
        print(f"  top-4 Pinecone: {p_top4}")
        print(f"  top-4 S3:       {s_top4}")
        print(f"  top-4: {overlap}/{TOP_K} same chunks, "
              f"same order: {'yes' if same_order else 'no'}")
        same_chunk = p["id"] == s["key"]
        if same_chunk and abs(p_score - s_score) < TOLERANCE and overlap == TOP_K:
            flag = "MATCH"
        elif same_chunk and abs(p_score - s_score) < TOLERANCE:
            flag = f"MATCH (top-1 same, top-4 overlap {overlap}/{TOP_K})"
        else:
            flag = "DIFFERS"
        extra = "" if same_chunk else " (different top chunk)"
        print(f"  -> Pinecone {p_score:.3f} vs S3 {s_score:.3f} [{flag}]{extra}")


if __name__ == "__main__":
    main()