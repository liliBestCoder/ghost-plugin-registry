"""Stage exactly one append to the current registry. The pinned SDK verifies before commit."""
import hashlib
import json
import sys
from pathlib import Path

def stage(path, latest):
    target = path / 'registry.json'
    data = target.read_bytes()
    current = json.loads(data)
    candidate = latest['document'].encode('utf-8')
    new = json.loads(candidate)
    if latest['seq'] != new['seq']:
        raise ValueError('sequence mismatch')
    if new['seq'] == current['seq'] and candidate == data:
        return  # retry the Release after a successful commit
    if hashlib.sha256(data).hexdigest() != latest['parent_hash']:
        raise ValueError('branch changed since review')
    if current['seq'] + 1 != new['seq']:
        raise ValueError('out of order')
    entry = new['plugins'][-1]
    if set(entry) != {'id','repo','devKey','status','paid'} or entry['paid'] is not False or entry['status'] != 'listed':
        raise ValueError('unexpected entry')
    expected = dict(current, plugins=current['plugins']+[entry], updatedAt=new['updatedAt'], seq=current['seq']+1)
    if new != expected:
        raise ValueError('only a new listing may change')
    target.write_bytes(candidate)
    (path / 'registry.json.sig').write_bytes((latest['signature']+'\n').encode('ascii'))

if __name__ == '__main__':
    stage(Path.cwd(),json.loads(Path(sys.argv[1]).read_bytes())['latest'])
