#!/usr/bin/env python3
"""Send ten simultaneous identical booking requests to the running API."""
import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

parser = argparse.ArgumentParser()
parser.add_argument('--api', default='http://127.0.0.1:8000')
parser.add_argument('--token', required=True)
parser.add_argument('--mechanic', type=int, required=True)
parser.add_argument('--service', type=int, required=True)
parser.add_argument('--vehicle', type=int, required=True)
parser.add_argument('--start', required=True, help='ISO-8601 datetime with timezone')
args = parser.parse_args()
payload = json.dumps({'mechanic':args.mechanic,'service':args.service,'vehicle':args.vehicle,'start_at':args.start}).encode()
barrier = Barrier(10)

def send(_):
    barrier.wait(timeout=20)
    req = Request(args.api.rstrip('/')+'/api/bookings/', data=payload, headers={'Authorization':'Bearer '+args.token,'Content-Type':'application/json'}, method='POST')
    try:
        with urlopen(req, timeout=30) as response: return response.status
    except HTTPError as exc: return exc.code
    except URLError as exc: return f'network-error: {exc.reason}'

with ThreadPoolExecutor(max_workers=10) as pool:
    results = list(pool.map(send, range(10)))
print('HTTP results:', results)
print('201 created:', results.count(201))
print('409 conflict:', results.count(409))
if results.count(201) != 1 or results.count(409) != 9:
    raise SystemExit('FAIL: expected exactly one 201 and nine 409 responses')
print('PASS: mechanic time was booked exactly once')
