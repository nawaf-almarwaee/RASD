"""Synthetic grid end-to-end test; requires system GDAL Python."""
import tempfile,json,csv
from pathlib import Path
import unittest
import numpy as np
from osgeo import gdal,osr
from production_mcda import run
from mcda12 import FACTORS
from extract_validation_points import run as extract
from candidate_jenks import suggest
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
            points=root/'evidence.csv'
            def evidence(coords):
                with points.open('w',newline='') as f:
                    wr=csv.writer(f);wr.writerow(['sample_id','source_ref','evidence_type','evidence_reviewed','event_id','label','partition','x','y'])
                    for i,(col,row) in enumerate(coords):
                        wr.writerow([f'p{i}','synthetic only','fixture','yes',f'e{i}',i%2,'train' if i%2 else 'test',gt[0]+30*col+15,gt[3]-30*row-15])
            evidence([(2,1),(3,3)])
            args=dict(mask=root/'mask.tif',manifest=root/'manifest.json',recipe=root/'recipe.json',maps=root/'out',points=points,point_epsg=32637)
            a=extract(**args,out=root/'points_valid');self.assertEqual(a['accepted_count'],2)
            with (root/'points_valid/reviewed_points.csv').open() as f:rows=list(csv.DictReader(f))
            self.assertEqual(len(rows),2)
            self.assertEqual(int(rows[0]['elev']),int(gdal.Open(str(root/'elev.tif')).ReadAsArray(2,1,1,1)[0,0]))
            self.assertEqual(float(rows[0]['score_1']),float(gdal.Open(str(root/'out/score_1.tif')).ReadAsArray(2,1,1,1)[0,0]))
            evidence([(2,1),(2,1),(1,0),(0,0)])
            a=extract(**args,out=root/'points_invalid');self.assertEqual(a['rejected_count'],4)
            self.assertFalse((root/'points_invalid/reviewed_points.csv').exists())
            for v in rec['model_recipes']:v['class_breaks']=None
            (root/'recipe_no_breaks.json').write_text(json.dumps(rec))
            with self.assertRaises(ValueError):run(root/'mask.tif',root/'manifest.json',root/'recipe_no_breaks.json',root/'blocked')
            run(root/'mask.tif',root/'manifest.json',root/'recipe_no_breaks.json',root/'scores_only',score_only=True)
            self.assertEqual(len(list((root/'scores_only').glob('score_*.tif'))),11)
            self.assertEqual(len(list((root/'scores_only').glob('class_*.tif'))),0)
            cand=suggest(root/'scores_only/score_1.tif',bins=64)
            vals=gdal.Open(str(root/'scores_only/score_1.tif')).ReadAsArray();valid=vals!=-9999
            counts=np.bincount(np.searchsorted(cand['class_breaks'],vals[valid],side='right'),minlength=5)
            np.testing.assert_array_equal(counts,cand['class_counts'])
            self.assertEqual(cand['status'],'CANDIDATE_NOT_APPROVED')


if __name__=='__main__':unittest.main()
