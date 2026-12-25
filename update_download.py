"""Fetch only official release assets, stream to disk and verify hashes."""
import hashlib,re,urllib.request,urllib.parse,threading,shutil,tempfile,os
from pathlib import Path
from update_bundle import read_manifest,inspect_archive,can_apply,digest,MANIFEST
from update_check import version_key

HOSTS={'github.com','release-assets.githubusercontent.com','objects.githubusercontent.com','github-releases.githubusercontent.com'}
class SafeRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        parsed=urllib.parse.urlsplit(newurl)
        if parsed.scheme!='https' or parsed.hostname not in HOSTS or parsed.username or parsed.password:raise ValueError('Unexpected download redirect')
        return super().redirect_request(req,fp,code,msg,headers,newurl)

def fetch(url,path,limit,cancel,progress=lambda a,b:None):
    u=urllib.parse.urlsplit(url)
    if u.scheme!='https' or u.netloc!='github.com' or not u.path.startswith('/Artem877/TarkovNavigator/releases/download/'):raise ValueError('Not an official release URL')
    opener=urllib.request.build_opener(SafeRedirect());size=0
    with opener.open(urllib.request.Request(url,headers={'User-Agent':'TarkovNavigator'}),timeout=30) as resp,Path(path).open('wb') as out:
        total=int(resp.headers.get('Content-Length') or 0)
        if total>limit:raise ValueError('Asset exceeds size limit')
        while True:
            if cancel.is_set():raise InterruptedError('Cancelled')
            chunk=resp.read(256*1024)
            if not chunk:break
            size+=len(chunk)
            if size>limit:raise ValueError('Asset exceeds size limit')
            out.write(chunk);progress(size,total)
    if total and size!=total:raise ValueError('Incomplete download')

def checksums(path):
    result={}
    for line in Path(path).read_text(encoding='utf-8').splitlines():
        m=re.fullmatch(r'([a-f0-9]{64}) [ *]([A-Za-z0-9_.-]+)',line)
        if m:
            if m[2] in result:raise ValueError('Duplicate checksum')
            result[m[2]]=m[1]
    return result

def prepare(release,root,work,cancel,progress):
    current=read_manifest(root/MANIFEST);target_version='.'.join(map(str,version_key(release.tag)))
    base=f'https://github.com/Artem877/TarkovNavigator/releases/download/{release.tag}/'
    manifest_name=f'TarkovNavigator-Manifest-v{target_version}.json';full=f'TarkovNavigator-Update-v{target_version}.zip';delta=f'TarkovNavigator-Delta-v{current["version"]}-to-v{target_version}.zip'
    fetch(base+'SHA256SUMS.txt',work/'SHA256SUMS.txt',2*1024*1024,cancel);sums=checksums(work/'SHA256SUMS.txt')
    def verified(name,dest,limit,callback=lambda a,b:None):
        if name not in release.assets or name not in sums:raise ValueError('Missing asset checksum: '+name)
        fetch(base+name,dest,limit,cancel,callback)
        if digest(dest)!=sums[name]:raise ValueError('Asset checksum mismatch: '+name)
        reported=release.assets[name].get('digest')
        if reported and reported!='sha256:'+sums[name]:raise ValueError('GitHub asset digest mismatch')
    verified(manifest_name,work/'target.json',16*1024*1024);new=read_manifest(work/'target.json')
    if version_key(new['version'])!=version_key(target_version) or version_key(new['version'])<=version_key(current['version']):raise ValueError('Incorrect target version')
    selected=delta if delta in release.assets and delta in sums else full
    def get(name):
        verified(name,work/'package.zip',1024*1024*1024,progress)
        included=inspect_archive(work/'package.zip',new)
        return can_apply(root,new,included)
    if not get(selected):
        if selected==full or not get(full):raise ValueError('Incomplete update package')
        selected=full
    if cancel.is_set():raise InterruptedError('Cancelled')
    return selected,sums[manifest_name],sums[selected]
