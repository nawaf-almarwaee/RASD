"""Synthetic grid end-to-end test; requires system GDAL Python."""
import tempfile,json
from pathlib import Path
import unittest
import numpy as np
from osgeo import gdal,osr
from production_mcda import run
from mcda12 import FACTORS
class TestRaster(unittest.TestCase):
    def test_grid(self):
        with tempfile.TemporaryDirectory() as root:
            root=Path(root);rng=np.random.default_rng(47);w,h=18,145
            s=osr.SpatialReference();s.ImportFromEPSG(32637);gt=(459120.,30.,0.,2636220.,0.,-30.)
            def make(name,data):
                d=gdal.GetDriverByName('GTiff').Create(str(root/name),w,h,1,gdal.GDT_Float32)
                d.SetGeoTransform(gt);d.SetSpatialRef(s);d.GetRasterBand(1).SetNoDataValue(-9999);d.GetRasterBand(1).WriteArray(data);d.FlushCache();d=None
            mask=np.ones((h,w),np.float32);mask[0,0]=0;make('mask.tif',mask)
            mani={};rules={}
            for j,k in enumerate(FACTORS):
                data=rng.integers(1,6,(h,w)).astype(float)
                if j==0:data[0,1]=-9999
                make(k+'.tif',data)
                mani[k]=dict(path=k+'.tif',status='REVIEWED_FINAL_METHOD',method_reference='synthetic fixture only',native_resolution_m=30,pilot=False)
                rules[k]=dict(kind='lookup',mapping={str(i):i for i in range(1,6)})
            pairs=[('AHP','GRA'),('AHP','WLC'),('FAHP','WLC'),('CRITIC','WLC'),('ENTROPY','WLC'),('HYBRID','WLC'),('AHP','WASPAS'),('AHP','TOPSIS'),('AHP','VIKOR'),('AHP','EDAS'),('AHP','PROMETHEE')]
            params=dict(waspas_lambda=.5,vikor_v=.5,gra_zeta=.5,promethee_q=.2,promethee_p=2)
            rec=dict(status='APPROVED',approval_reference='synthetic test only',factors=list(FACTORS),ratings_by_factor=rules,major_wadi_definition='fixture',hand_channel_threshold='fixture',density_window='fixture',spatial_block_definition='fixture',ahp_matrix=np.ones((12,12)).tolist(),fuzzy_matrix=np.ones((12,12,3)).tolist(),hybrid_alpha=.5,model_recipes=[dict(id=i+1,weights=a,aggregation=b,parameters=params,class_breaks=[.2,.4,.6,.8]) for i,(a,b) in enumerate(pairs)])
            (root/'manifest.json').write_text(json.dumps(mani));(root/'recipe.json').write_text(json.dumps(rec))
            run(root/'mask.tif',root/'manifest.json',root/'recipe.json',root/'out')
            audit=json.loads((root/'out/audit.json').read_text())
            self.assertEqual(audit['complete_cells'],w*h-2);self.assertEqual(len(audit['stability']['variants']),36)
            for j in range(1,12):
                d=gdal.Open(str(root/'out'/f'class_{j}.tif'));a=d.ReadAsArray();self.assertEqual(int((a>0).sum()),w*h-2);self.assertEqual(a[0,0],0);self.assertEqual(a[0,1],0)
            d=gdal.Open(str(root/'out/agreement_mode.tif'));a=d.ReadAsArray();self.assertEqual(a[0,0],255);self.assertEqual(a[0,1],255)
if __name__=='__main__':unittest.main()
