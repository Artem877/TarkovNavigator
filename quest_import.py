"""Conservative title/ID recognition from a user-provided list of active tasks."""
from collections import defaultdict
from difflib import SequenceMatcher
from quest_model import norm
import re
def match_lines(text, catalog):
    aliases=defaultdict(set)
    for k,q in catalog.items():
        for name in (q.get('ru',''),q.get('en',''),k):
            if norm(name):aliases[norm(name)].add(k)
    output=[];seen=set()
    for raw in text.splitlines()[:1000]:
        raw=raw.strip()
        if not raw:continue
        # Strip list numbering and common UI bullets only; preserve title digits.
        raw=re.sub(r'^\s*(?:[•●▪✓*-]\s+|\d+[.)]\s+)','',raw)
        n=norm(raw)
        if not n or n in seen:continue
        seen.add(n)
        ids=aliases.get(n,set())
        if len(ids)==1:output.append((raw,next(iter(ids)),'exact'));continue
        if len(ids)>1:output.append((raw,None,'ambiguous'));continue
        if len(n)<6 or len(n)>160:output.append((raw,None,'unknown'));continue
        # A screenshot's OCR may concatenate a title and progress/trader columns.
        # Full multiword title matches in such a line are always suggestions.
        embedded=[(a,keys) for a,keys in aliases.items() if len(a)>=9 and ' ' in a and (' '+a+' ') in (' '+n+' ') and len(a)<len(n)]
        maximal=[(a,keys) for a,keys in embedded if not any(a!=b and (' '+a+' ') in (' '+b+' ') for b,_ in embedded)]
        embedded_ids=set().union(*(keys for _,keys in maximal)) if maximal else set()
        if len(embedded_ids)==1:
            a=maximal[0][0];suffix=n.split(a,1)[1].strip()
            # A different numbered part is not a match. Allow progress like 0/1 only with clear separation.
            if not re.match(r'^\d+\b',suffix):
                output.append((raw,next(iter(embedded_ids)),'suggestion'));continue
        elif len(embedded_ids)>1:output.append((raw,None,'ambiguous'));continue
        scores={}
        for a,keys in aliases.items():
            if abs(len(a)-len(n))>max(4,len(n)//4):continue
            # Task parts must never be conflated.
            if re.findall(r'\d+',a)!=re.findall(r'\d+',n):continue
            matcher=SequenceMatcher(None,n,a,autojunk=False)
            if matcher.quick_ratio()<.83:continue
            score=matcher.ratio()
            if score>=.83:
                for k in keys:scores[k]=max(scores.get(k,0),score)
        best=sorted(scores.items(),key=lambda x:-x[1])
        if best and best[0][1]>=.86 and (len(best)==1 or best[0][1]-best[1][1]>=.05):output.append((raw,best[0][0],'suggestion'))
        else:output.append((raw,None,'ambiguous' if best else 'unknown'))
    return output

def _series(q):
    """Only explicit Part/Часть suffixes count as a numbered series."""
    for name in (q.get('en',''),q.get('ru','')):
        n=norm(name)
        m=re.fullmatch(r'(.+?) (?:part|часть) (\d+)(?: (pvp zone|pve zone))?',n)
        if m:return (m[1],m[3] or '',int(m[2]))
    return None

def completion_candidates(catalog,selected,status):
    """Find ancestor proposals, never infer from title alone.

    Direct consecutive parts of the same series are default checked.
    Legacy catalogue stores dependency IDs, not acceptable prerequisite statuses:
    other paths are displayed as review-only unless all edges have confirmed
    completion-only metadata in a future catalogue.
    Explicitly selected active tasks take precedence over inferred completion.
    """
    from collections import deque
    selected=set(selected)&set(catalog)
    proposals={};conflicts=set()
    for root in sorted(selected):
        queue=deque([(root,True)])
        visited=set()
        while queue:
            child,strict=queue.popleft()
            if (child,strict) in visited:continue
            visited.add((child,strict))
            q=catalog[child];child_series=_series(q)
            for parent in q.get('requirements',[]):
                if parent not in catalog or parent==root:continue
                parent_series=_series(catalog[parent])
                chain=bool(child_series and parent_series and child_series[:2]==parent_series[:2] and parent_series[2]+1==child_series[2])
                confirmed=parent in q.get('completion_requirements',[])
                safe=strict and (chain or confirmed)
                if parent in selected:
                    conflicts.add(parent)
                    # Don't draw conclusions through a conflicting active prerequisite.
                    continue
                if status(parent)!='done':
                    record=proposals.setdefault(parent,{'default':False,'roots':set()})
                    record['default']|=safe;record['roots'].add(root)
                queue.append((parent,safe))
    return proposals,conflicts
