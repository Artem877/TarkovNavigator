"""Quest dependency graph based only on indexed prerequisites."""
from collections import defaultdict,deque

class QuestGraph:
    def __init__(self,by_id):
        self.by_id=by_id
        self.parents={k:tuple(dict.fromkeys(r for r in q.get('requirements',[]) if r in by_id)) for k,q in by_id.items()}
        self.children={k:[] for k in by_id}
        for child,parents in self.parents.items():
            for parent in parents:self.children[parent].append(child)
    def reachable(self,key,neighbors):
        seen={key};queue=deque([key])
        while queue:
            for n in neighbors[queue.popleft()]:
                if n not in seen:seen.add(n);queue.append(n)
        seen.discard(key);return seen
    def focus(self,key):
        if key not in self.by_id:return {},[]
        nodes={key}|self.reachable(key,self.parents)|self.reachable(key,self.children)
        edges=[(p,c) for c in nodes for p in self.parents[c] if p in nodes]
        levels={n:0 for n in nodes};degree={n:0 for n in nodes}
        for p,c in edges:degree[c]+=1
        queue=deque(sorted(n for n,v in degree.items() if not v));visited=set()
        while queue:
            n=queue.popleft();visited.add(n)
            for child in self.children[n]:
                if child not in nodes:continue
                levels[child]=max(levels[child],levels[n]+1);degree[child]-=1
                if degree[child]==0:queue.append(child)
        if len(visited)!=len(nodes):
            # Never hang on a malformed dependency cycle.
            levels={n:0 for n in nodes}
            for direction,neighbors in ((-1,self.parents),(1,self.children)):
                seen={key};queue=deque([(key,0)])
                while queue:
                    n,depth=queue.popleft()
                    for child in neighbors[n]:
                        if child in seen or child not in nodes:continue
                        seen.add(child);levels[child]=direction*(depth+1);queue.append((child,depth+1))
        offset=levels[key]
        return {k:v-offset for k,v in levels.items()},sorted(edges)
    def unresolved(self,key,status):
        return [r for r in self.by_id[key].get('requirements',[]) if r not in self.by_id or status(r)!='done']
