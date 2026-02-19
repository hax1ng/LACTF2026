#!/usr/bin/env python3
"""
NTRUSign Race Condition Exploit using multiprocessing for true parallelism
"""

import requests
import sys
import time
import os
from multiprocessing import Pool, Manager
from functools import partial

def forge_signature(r):
    return f"-----BEGIN NTRU SIGNATURE BLOCK-----\n0\n=={r}\n-----END NTRU SIGNATURE BLOCK-----\n"

def send_request(args):
    base_url, count, sig_idx = args
    sig = forge_signature(sig_idx)
    try:
        resp = requests.post(f"{base_url}/grow", json={"count": count, "sig": sig}, timeout=30)
        data = resp.json()
        if data.get("msg", "").startswith("Snake has grown"):
            return data.get("count", 0)
        return 0
    except:
        return 0

def main():
    if len(sys.argv) < 2:
        print("Usage: python solve2.py <server_url>")
        sys.exit(1)

    base_url = sys.argv[1].rstrip('/')
    session = requests.Session()

    # Wait for server
    print("[*] Waiting for server...")
    for _ in range(30):
        try:
            resp = session.get(f"{base_url}/status", timeout=10)
            if resp.json().get("status"):
                break
        except:
            pass
        time.sleep(2)
    print("[+] Server ready!")

    for attempt in range(20):
        print(f"\n=== Attempt {attempt + 1} ===")

        # Get count
        try:
            resp = session.get(f"{base_url}/current-count", timeout=10)
            count = resp.json()["count"]
        except:
            print("[!] Failed to get count")
            continue

        print(f"[*] Current count: {count}")

        if count >= 14:
            print("[+] Count >= 14! Getting flag...")
            resp = session.post(f"{base_url}/flag", timeout=30)
            print(f"[+] {resp.json()}")
            return

        if count >= 4:
            print("[*] Resetting server...")
            session.get(f"{base_url}/regenerate-keys", timeout=60)
            time.sleep(10)
            continue

        # Grow to 3 if needed
        if count < 3:
            print(f"[*] Growing to 3...")
            resp = session.get(f"{base_url}/zero-signature", timeout=10)
            sig = resp.json()["signature"]
            while count < 3:
                # Try forged signature
                forged = forge_signature(count * 100)
                resp = session.post(f"{base_url}/grow", json={"count": count, "sig": forged}, timeout=30)
                data = resp.json()
                if data.get("msg", "").startswith("Snake has grown"):
                    count = data.get("count", count)
                    print(f"  Grew to {count}")
                else:
                    # Try legitimate
                    resp = session.post(f"{base_url}/grow", json={"count": count, "sig": sig}, timeout=30)
                    data = resp.json()
                    if data.get("msg", "").startswith("Snake has grown"):
                        if "signature" in data and data["signature"] != "null":
                            sig = data["signature"]
                        count = data.get("count", count)
                        print(f"  Grew to {count}")
                    else:
                        print(f"  Failed: {data}")
                        break

        if count != 3:
            continue

        # Race using multiprocessing for true parallelism
        num_requests = 500
        print(f"[*] Racing {num_requests} requests using multiprocessing...")

        args = [(base_url, 3, i) for i in range(num_requests)]

        with Pool(processes=100) as pool:
            results = pool.map(send_request, args)

        successes = sum(1 for r in results if r > 0)
        highest = max(results) if results else 0
        print(f"[*] {successes} successes, highest count: {highest}")

        # Try flag immediately
        try:
            resp = session.post(f"{base_url}/flag", timeout=30)
            data = resp.json()
            print(f"[*] Flag attempt: {data}")
            if "lactf" in str(data).lower():
                print(f"\n[+] SUCCESS! {data}")
                return
        except Exception as e:
            print(f"[!] Error: {e}")

        time.sleep(1)

    print("\n[-] Exhausted attempts")

if __name__ == "__main__":
    main()
