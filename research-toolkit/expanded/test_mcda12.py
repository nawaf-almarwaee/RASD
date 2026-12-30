import importlib.util, pathlib, unittest, numpy as np
p=pathlib.Path(__file__).with_name('mcda12.py')
s=importlib.util.spec_from_file_location('mcda',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class Tests(unittest.TestCase):
 def test_ahp(self):
    v=np.arange(1,13);a=v[:,None]/v[None,:];w,cr=m.ahp(a)
    np.testing.assert_allclose(w,v/v.sum());self.assertLess(cr,1e-9)
    np.testing.assert_allclose(m.fuzzy_ahp(np.repeat(a[:,:,None],3,axis=2))[0],w)
 def test_bad(self):
    with self.assertRaises(ValueError):m.ahp(np.zeros((12,12)))
    with self.assertRaises(ValueError):m.ratings(np.ones((3,10)))
    with self.assertRaises(ValueError):m.aggregate(np.ones((3,12)),np.ones(12),'GRA')
 def test_methods(self):
    rng=np.random.default_rng(412);x=np.vstack([np.ones(12),rng.integers(1,6,size=(100,12)),np.full(12,5)])
    for w in [m.entropy(x),m.critic(x),m.hybrid(np.ones(12),m.critic(x),.5)]:
      self.assertAlmostEqual(w.sum(),1)
      for k in ['WLC','WASPAS','TOPSIS','VIKOR','EDAS','GRA','PROMETHEE']:
        z=m.aggregate(x,w,k,waspas_lambda=.5,vikor_v=.5,gra_zeta=.5,promethee_q=0,promethee_p=2)
        self.assertTrue(np.isfinite(z).all());self.assertTrue((z>=0).all() and (z<=1+1e-12).all());self.assertGreater(z[-1],z[0])
 def test_promethee_exact(self):
    rng=np.random.default_rng(5);x=rng.integers(1,6,size=(20,12));w=m.positive_weights(np.arange(1,13))
    d=x[:,None,:]-x[None,:,:];p=np.clip(d/2,0,1)@w
    exact=(1+(p-p.T).sum(axis=1)/(len(x)-1))/2
    np.testing.assert_allclose(m.aggregate(x,w,'PROMETHEE',promethee_q=0,promethee_p=2),exact)
 def test_vif_agreement(self):
    rng=np.random.default_rng(2);x=rng.integers(1,6,size=(100,12));x[:,1]=x[:,0];self.assertTrue(np.isinf(m.vif(x)[0]))
    c=np.array([[5]*11,[1]*5+[2]*5+[3]]);z,a=m.agreement(c);np.testing.assert_array_equal(z,[5,0]);np.testing.assert_allclose(a,[1,5/11])
if __name__=='__main__':unittest.main()
