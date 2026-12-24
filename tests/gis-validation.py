import importlib.util, pathlib, unittest, numpy as np
p=pathlib.Path(__file__).resolve().parents[1]/'research-toolkit/python/13_gis_validation.py'
spec=importlib.util.spec_from_file_location('gis_validation',p); g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
class Tests(unittest.TestCase):
 def test_flat(self): self.assertTrue(np.allclose(g.horn(np.zeros((5,5)),30,30),0))
 def test_plane(self):
  y,x=np.mgrid[:7,:8]; a=30*x+60*y
  self.assertTrue(np.allclose(g.horn(a,30,30),np.degrees(np.arctan(np.sqrt(5)))))
 def test_nodata(self):
  a=np.ones((7,7));a[3,3]=np.nan; s=g.horn(a,30,30)
  self.assertEqual(np.isnan(s).sum(),9);self.assertEqual(np.nansum(s),0)
 def test_metric(self):
  dx,dy=g.metrics((38,.000269494585,0,24,0,-.000269494585),np.array([0,10000]));self.assertTrue(np.all((dx>25)&(dx<31)));self.assertTrue(np.all((dy>29)&(dy<31)))
if __name__=='__main__':unittest.main()
