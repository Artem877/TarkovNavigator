"""Opt-in public GitHub release lookup. No token, installation, or polling."""
import re
def parse_repo(value):
    s=value.strip().rstrip('/')
    if s.startswith('https://github.com/'):s=s[len('https://github.com/'):]
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,99}/[A-Za-z0-9][A-Za-z0-9_.-]{0,99}',s):raise ValueError('owner/repository')
    return s
def version_key(value):
    m=re.fullmatch(r'v?(\d+)\.(\d+)\.(\d+)',str(value),re.I)
    if not m:raise ValueError('Expected vX.Y.Z')
    return tuple(map(int,m.groups()))

def latest_tag(releases):
    """Include published beta releases; skip drafts and unrecognised tags."""
    tags=[]
    for release in releases:
        if not isinstance(release,dict) or release.get('draft'):continue
        tag=release.get('tag_name','')
        try:tags.append((version_key(tag),tag))
        except ValueError:continue
    if not tags:raise ValueError('No published version tags')
    return max(tags)[1]
