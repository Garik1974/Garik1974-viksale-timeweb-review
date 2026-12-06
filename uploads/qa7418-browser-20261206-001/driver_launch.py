#!/usr/bin/python3 -I
"""QA7418 driver exec adapter: only the diagnostic log destination changes.

Chrome flags, explicit child environment, process group and cwd remain those of
the pinned QA7417 Browser constructor. This is diagnostic harness, not product.
"""
import os
from pathlib import Path
import re
import sys

args = sys.argv[1:]
private = Path.cwd()
allowed = (
    len(args) == 4
    and re.fullmatch(r'--port=[0-9]{1,5}', args[0]) is not None
    and args[1:] == ['--allowed-ips=127.0.0.1', '--log-level=OFF', '--log-path=/dev/null']
    and re.fullmatch(r'/tmp/qa743-shop-qa7417-owned-[A-Za-z0-9_-]{8}/runtime/qa7417-runtime-[A-Za-z0-9_-]{8}/browser-customer', str(private)) is not None
    and private.stat().st_uid == os.geteuid()
    and private.stat().st_mode & 0o777 == 0o700
)
if not allowed:
    raise SystemExit(73)
os.execv('/usr/bin/chromedriver', [
    '/usr/bin/chromedriver', *args[:2], '--log-level=ALL',
    '--log-path=' + str(private / 'chromedriver-diagnostic.log'),
])
