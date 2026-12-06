"""QA7421 short browser paths only; no product, driver, flags or timeout change."""
from __future__ import annotations
import os
from pathlib import Path
import re
import shutil
import stat
import tempfile

def need(ok, reason):
    if not ok:
        raise RuntimeError(reason)

class ShortBrowserPaths:
    def __init__(self):
        self.root = Path(os.environ.get('QA7421_BROWSER_ROOT', ''))
        need(self.root.is_absolute() and self.root.name == 'r'
             and self.root.parent.parent == Path('/tmp')
             and re.fullmatch(r'q21-[A-Za-z0-9_-]{8}', self.root.parent.name) is not None,
             'SHORT_BROWSER_ROOT_NAMESPACE')
        self.rows = []
        self.root_identity = self._directory(self.root)
        self.outer_identity = self._directory(self.root.parent)
        need(not any(self.root.iterdir()), 'SHORT_BROWSER_ROOT_NOT_EMPTY')

    def _directory(self, path):
        path = Path(path)
        need(path == self.root.parent or path.is_relative_to(self.root.parent),
             'SHORT_BROWSER_DIRECTORY_SCOPE')
        chain = [self.root.parent]
        cursor = self.root.parent
        for part in path.relative_to(self.root.parent).parts:
            cursor = cursor / part
            chain.append(cursor)
        for p in chain:
            s = p.lstat()
            need(stat.S_ISDIR(s.st_mode) and not p.is_symlink() and p.resolve(strict=True) == p
                 and s.st_uid == os.geteuid() and stat.S_IMODE(s.st_mode) == 0o700,
                 'SHORT_BROWSER_DIRECTORY_OWNER_MODE_OR_SYMLINK')
        s = path.lstat()
        return [s.st_dev, s.st_ino, s.st_uid, s.st_gid, stat.S_IMODE(s.st_mode)]

    def _roots(self):
        need(self._directory(self.root) == self.root_identity
             and self._directory(self.root.parent) == self.outer_identity,
             'SHORT_BROWSER_ROOT_IDENTITY_CHANGED')

    def allocate(self, actor):
        self._roots()
        need(actor in ('customer', 'staff') and actor not in [x['actor'] for x in self.rows],
             'SHORT_BROWSER_ONE_PATH_PER_ACTOR')
        work = Path(tempfile.mkdtemp(prefix='w-', dir=self.root))
        work.chmod(0o700)
        need(re.fullmatch(r'w-[A-Za-z0-9_-]{8}', work.name) is not None,
             'SHORT_BROWSER_NONCE_FORMAT')
        identity = self._directory(work)
        private = work / 'b'
        need(not private.exists() and not private.is_symlink()
             and not (private / 'profile').exists() and not (private / 'profile').is_symlink(),
             'SHORT_BROWSER_FRESH_PROFILE_REQUIRED')
        need(len(os.fsencode(private)) <= 32 and len(os.fsencode(private / 'profile')) <= 40,
             'SHORT_BROWSER_PATH_BOUND')
        self.rows.append({'actor': actor, 'work': work, 'identity': identity, 'private': private})
        return private

    def inspect(self, actor, private):
        self._roots()
        row = next((x for x in self.rows if x['actor'] == actor), None)
        need(row is not None and Path(private) == row['private']
             and self._directory(row['work']) == row['identity'],
             'SHORT_BROWSER_ALLOCATION_IDENTITY')
        p, profile = row['private'], row['private'] / 'profile'
        self._directory(p)
        self._directory(profile)
        return {'actor': actor, 'private_path': str(p), 'profile_path': str(profile),
                'tmpdir_equals_private': True, 'tmpdir_bytes': len(os.fsencode(p)),
                'profile_bytes': len(os.fsencode(profile)), 'canonical': True,
                'directory_uid': os.geteuid(), 'directory_mode': '0700',
                'root_and_profile_symlink': False, 'separate_from_php_root': True}

    def close(self, browsers_closed):
        result = {'status': 'BLOCKED', 'actor_paths': len(self.rows),
                  'browsers_closed_before_removal': bool(browsers_closed), 'removed': 0}
        try:
            self._roots()
            need(browsers_closed, 'SHORT_BROWSER_PROCESSES_NOT_CONFIRMED_STOPPED')
            need(shutil.rmtree.avoids_symlink_attacks, 'FD_SAFE_RMTREE_REQUIRED')
            for row in self.rows:
                need(self._directory(row['work']) == row['identity'],
                     'SHORT_BROWSER_CLEANUP_IDENTITY')
                # fd-safe rmtree unlinks descendants; it never follows Chrome lock links.
                shutil.rmtree(row['work'])
                need(not row['work'].exists() and not row['work'].is_symlink(),
                     'SHORT_BROWSER_CLEANUP_RESIDUE')
                result['removed'] += 1
            result['remaining'] = len(list(self.root.iterdir()))
            need(result['remaining'] == 0, 'SHORT_BROWSER_UNKNOWN_PATH_RETAINED')
            result.update(status='PASS', fd_safe_rmtree=True, owned_root_retained_for_coordinator=True)
        except Exception as error:
            reason = str(error)
            result['reason'] = reason if re.fullmatch(r'[A-Z0-9_]{1,100}', reason) else 'SHORT_BROWSER_CLEANUP_FAILURE'
        return result
