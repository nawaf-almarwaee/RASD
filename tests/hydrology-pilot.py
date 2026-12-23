import importlib.util,json,subprocess,tempfile,unittest
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("pilot",ROOT/"research-toolkit/python/14_hydrology_pilot.py");p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
class Hydrology(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
    cls.tmp=tempfile.TemporaryDirectory();cls.d=Path(cls.tmp.name);cls.bin=cls.d/"d8"
    subprocess.run(["g++","-O2","-std=c++17",str(ROOT/"research-toolkit/cpp/d8_priority_flood.cpp"),"-o",str(cls.bin)],check=True)
 @classmethod
 def tearDownClass(cls):cls.tmp.cleanup()
 def route(self,z):
    z=np.array(z,dtype=np.float32);z.tofile(self.d/"z.raw");prefix=self.d/"result"
    r=subprocess.run([str(self.bin),str(z.shape[1]),str(z.shape[0]),str(self.d/"z.raw"),str(prefix)],capture_output=True,text=True,check=True)
    d=np.fromfile(str(prefix)+"_dir.raw",np.uint8).reshape(z.shape);a=np.fromfile(str(prefix)+"_acc.raw",np.uint32).reshape(z.shape);s=json.loads(r.stdout)
    self.assertEqual(a[d==0].sum(),np.isfinite(z).sum());self.assertEqual(s["valid_cells"],np.isfinite(z).sum())
    return d,a,s
 def test_uniform_plane(self):
    z=np.tile(np.arange(5,0,-1),(5,1));d,a,s=self.route(z)
    self.assertTrue(np.all(d[1:-1,1:-1]==1));self.assertEqual(a[2,4],4)
 def test_pit_and_flat(self):
    z=np.full((5,5),10);z[2,2]=0;d,a,s=self.route(z)
    self.assertEqual(s["filled_cells"],1);self.assertEqual(s["max_fill_m"],10)
    self.assertNotEqual(d[2,2],0)
 def test_nodata(self):
    z=np.ones((5,5));z[0,0]=np.nan;d,a,s=self.route(z)
    self.assertEqual(d[0,0],255);self.assertEqual(a[0,0],0)
 def test_gradients(self):
    z=np.tile(np.arange(6,dtype=np.float32)*90,(6,1));s,a,c=p.gradients(z,90)
    self.assertTrue(np.allclose(s[1:-1,1:-1],np.pi/4));self.assertTrue(np.allclose(a[1:-1,1:-1],270));self.assertTrue(np.allclose(c[1:-1,1:-1],0))
if __name__=="__main__":unittest.main()
