import itertools,json,unittest,random
from pathlib import Path
from route_model import *
class Routes(unittest.TestCase):
    def test_exact(self):
        a=[0,0,0];b=[8,0,8];s=[[5,0,0],[1,0,6],[4,0,4],[8,0,1]]
        route=order_route(a,s,b)
        target=min(length([a,*p,b]) for p in itertools.permutations(s))
        self.assertAlmostEqual(length([a,*[s[i] for i in route],b]),target)
    def test_many(self):
        a=[0,0,0];b=[5,0,8];s=[[i,0,i%5] for i in range(25)]
        self.assertEqual(sorted(order_route(a,s,b)),list(range(25)))
    def test_no_targets(self):self.assertEqual(order_route([0,0,0],[],[1,0,1]),[])
    def test_rotation(self):
        x,y=project([10,5,20],180);self.assertAlmostEqual(x,-10);self.assertAlmostEqual(y,20)
        a,b,c,d=rotated_bounds([[5,-10],[-5,10]],180);self.assertAlmostEqual(a,-5);self.assertAlmostEqual(b,-10);self.assertAlmostEqual(c,5);self.assertAlmostEqual(d,10)
    def test_hazard(self):
        poly=[[0,0,0],[3,0,0],[3,0,3],[0,0,3]]
        self.assertTrue(intersects([-1,0,1],[4,0,1],poly))
        self.assertFalse(intersects([-1,0,-1],[4,0,-1],poly))
        self.assertTrue(intersects([1,0,1],[2,0,2],poly))
    def test_astar(self):
        w=h=8;cost=[1.]*(w*h)
        for y in range(7):cost[y*w+3]=0
        path=grid_path(cost,w,h,(0,2),(7,2))
        self.assertTrue(path);self.assertTrue(all(cost[y*w+x]>0 for x,y in path));self.assertIn((3,7),path)
    def test_index(self):
        d=json.loads(Path(__file__).with_name('map_index.json').read_text(encoding='utf-8'));self.assertEqual(len(d['maps']),17)
        for m in d['maps']:
            for k in ('spawns','exits','quests'):
                rows=m[k];self.assertEqual(len(rows),len({i['id'] for i in rows}));self.assertTrue(all(len(i['pos'])==3 for i in rows))
            if m['svg']:self.assertTrue((Path(__file__).parent/'maps'/m['svg']).exists())
        woods=next(m for m in d['maps'] if m['key']=='woods');self.assertTrue(len(woods['quests'])>50 and len(woods['spawns'])>100)
if __name__=='__main__':unittest.main(verbosity=2)
