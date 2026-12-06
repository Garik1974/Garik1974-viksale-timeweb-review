#!/usr/bin/python3 -I
"""QA7419 driver exec adapter: only the diagnostic log destination changes.

Chrome flags, explicit child environment, process group and cwd remain those of
the pinned QA7417 Browser constructor. This is diagnostic harness, not product.
"""
import os
from pathlib import Path
import re
import stat
import sys

args = sys.argv[1:]
private = Path.cwd()
allowed = (
    len(args) == 4
    and re.fullmatch(r'--port=[0-9]{1,5}', args[0]) is not None
    and args[1:] == ['--allowed-ips=127.0.0.1', '--log-level=OFF', '--log-path=/dev/null']
    and re.fullmatch(r'/tmp/q19-[A-Za-z0-9_-]{8}/r/w-[A-Za-z0-9_-]{8}/b', str(private)) is not None
    and os.environ.get('TMPDIR') == str(private)
    and len(os.fsencode(private)) <= 32
    and len(os.fsencode(private / 'profile')) <= 40
    and private.resolve(strict=True) == private
    and not (private / 'profile').exists() and not (private / 'profile').is_symlink()
)
if not allowed:
    raise SystemExit(73)
for path in (private, private.parent, private.parent.parent, private.parent.parent.parent):
    value = path.lstat()
    if not (stat.S_ISDIR(value.st_mode) and not stat.S_ISLNK(value.st_mode)
            and value.st_uid == os.geteuid() and value.st_mode & 0o777 == 0o700):
        raise SystemExit(73)
os.execv('/usr/bin/chromedriver', [
    '/usr/bin/chromedriver', *args[:2], '--log-level=ALL',
    '--log-path=' + str(private / 'chromedriver-diagnostic.log'),
])
