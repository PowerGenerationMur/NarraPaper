"""Seals a file with the repository's secret SIGNING_KEY, or opens it: the owner's own recording must not lie open in a public repository.
Usage: seal.py close|open FROM TO"""
import hashlib, hmac, os, subprocess, sys

def run(how, a, b):
    key = hmac.new(os.environ['SIGNING_KEY'].strip().encode(), b'NarraPaper voice 1', hashlib.sha256).hexdigest()
    subprocess.run(['openssl', 'enc', '-aes-256-cbc', '-pbkdf2', '-md', 'sha256', *(['-d'] if how == 'open' else []), '-in', a, '-out', b, '-pass', 'env:SEAL'], env={**os.environ, 'SEAL': key}, check=True)

if __name__ == '__main__':
    run(*sys.argv[1:])
