#!/usr/bin/env python3
"""
Sisyphus CTF Challenge Solver

The bug: In Cipher.__init__, the default argument `iv = get_random_bytes(8)`
is evaluated ONCE at class definition time. This means ALL Cipher objects
use the SAME IV!

Key insight for p0=1, p1=1 case (25% probability):
- All three table entries encrypt out.zero
- The (1,1)->1 case is handled by decrypt_zeros -> out.one
- By XORing table entries, we can cancel terms and compute out.one directly!

Derivation:
Let E(k) = AES(k, block) where block = iv || 0

With p0=1, p1=1:
- table[(1,0)] uses keys (k0, k1d) - we can decrypt this!
- table[(0,1)] uses keys (k0d, k1)
- table[(1,1)] uses keys (k0, k1)

Where k0d = k0 XOR delta, k1 = k1d XOR delta

All encrypt out.zero, and decrypt_zeros produces out.one with keys (k0d, k1d).

From table[(0,1)] XOR table[(1,1)]:
= E(k0d) XOR E(k1) XOR E(k0) XOR E(k1) = E(k0d) XOR E(k0)

And out.one = E(k0d) XOR E(k1d) = (table[(0,1)] XOR table[(1,1)] XOR E(k0)) XOR E(k1d)
"""

import pexpect
import sys
from Crypto.Cipher import AES
from Crypto.Util.strxor import strxor

def xor(a, b):
    return strxor(a, b)

def aes_block(key, block):
    return AES.new(key, AES.MODE_ECB).encrypt(block)

def solve_remote():
    """Solve the remote challenge"""
    for attempt in range(100):
        try:
            print(f"\n[Attempt {attempt+1}]", end='', flush=True)

            # Connect to remote
            p = pexpect.spawn('nc chall.lac.tf 31182', timeout=10)

            p.expect('decide your fate: ')
            p.sendline('1')

            p.expect('wire 0: ')
            line0 = p.readline().decode().strip()
            parts = line0.split()
            k0 = bytes.fromhex(parts[0])
            p0 = int(parts[1])

            p.expect('wire 1: ')
            line1 = p.readline().decode().strip()
            parts = line1.split()
            k1d = bytes.fromhex(parts[0])
            p1_actual = int(parts[1])

            # Read table entries
            table = {}
            for pos in [(0,1), (1,0), (1,1)]:
                line = p.readline().decode().strip()
                parts = line.split()
                table[pos] = (bytes.fromhex(parts[0]), int(parts[1]))

            p.expect('iv: ')
            iv = bytes.fromhex(p.readline().decode().strip())

            p1 = 1 - p1_actual
            print(f" p0={p0}, p1={p1}", end='', flush=True)

            if p0 == 1 and p1 == 1:
                print(" - LUCKY!", flush=True)
                block = iv + b'\x00' * 8
                E_k0 = aes_block(k0, block)
                E_k1d = aes_block(k1d, block)

                entry_01 = table[(0, 1)][0]
                entry_11 = table[(1, 1)][0]

                out_one_key = xor(xor(xor(entry_01, entry_11), E_k0), E_k1d)
                print(f"[*] Computed out.one.key = {out_one_key.hex()}")

                p.expect('Show me the output')
                p.sendline(out_one_key.hex())

                try:
                    p.expect(pexpect.EOF, timeout=3)
                    result = p.before.decode() if p.before else ""
                    print(f"[*] Server response: {result}")

                    # Look for flag
                    import re
                    flag_match = re.search(r'lactf\{[^}]+\}', result)
                    if flag_match:
                        print(f"\n[+] FLAG: {flag_match.group(0)}")
                        p.close()
                        return flag_match.group(0)
                except Exception as e:
                    print(f"[!] Error reading response: {e}")

                p.close()
            else:
                p.close()

        except Exception as e:
            print(f" Error: {e}", flush=True)
            try:
                p.close()
            except:
                pass

    print("[-] Failed to find flag after many attempts")
    return None

def solve_local():
    """Solve locally for testing"""
    for attempt in range(50):
        try:
            p = pexpect.spawn('python3 server.py', timeout=5)

            p.expect('decide your fate: ')
            p.sendline('1')

            p.expect('wire 0: ')
            line0 = p.readline().decode().strip()
            parts = line0.split()
            k0 = bytes.fromhex(parts[0])
            p0 = int(parts[1])

            p.expect('wire 1: ')
            line1 = p.readline().decode().strip()
            parts = line1.split()
            k1d = bytes.fromhex(parts[0])
            p1_actual = int(parts[1])

            table = {}
            for pos in [(0,1), (1,0), (1,1)]:
                line = p.readline().decode().strip()
                parts = line.split()
                table[pos] = (bytes.fromhex(parts[0]), int(parts[1]))

            p.expect('iv: ')
            iv = bytes.fromhex(p.readline().decode().strip())

            p1 = 1 - p1_actual
            print(f"[{attempt+1}] p0={p0}, p1={p1}", end='')

            if p0 == 1 and p1 == 1:
                print(" - LUCKY!")
                block = iv + b'\x00' * 8
                E_k0 = aes_block(k0, block)
                E_k1d = aes_block(k1d, block)

                entry_01 = table[(0, 1)][0]
                entry_11 = table[(1, 1)][0]

                out_one_key = xor(xor(xor(entry_01, entry_11), E_k0), E_k1d)
                print(f"Computed: {out_one_key.hex()}")

                p.expect('Show me the output')
                p.sendline(out_one_key.hex())

                try:
                    p.expect(pexpect.EOF, timeout=2)
                    result = p.before.decode() if p.before else ""
                    print(f"Result: {result}")
                except:
                    pass

                p.close()
                return
            else:
                print()
                p.close()
        except Exception as e:
            print(f"Error: {e}")
            try:
                p.close()
            except:
                pass

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "local":
        solve_local()
    else:
        solve_remote()
