import unittest
import numpy as np
import mcda12 as m
from production_mcda import Stats,Model,rate,validate_recipe
from spatial_validation import evaluate
class Tests(unittest.TestCase):
    def test_global_methods(self):
        x=np.random.default_rng(32).integers(1,6,(153,12)).astype(float)
        a=np.arange(1,13);mat=a[:,None]/a[None,:]
        r=dict(ahp_matrix=mat,fuzzy_matrix=np.repeat(mat[:,:,None],3,axis=2),hybrid_alpha=.4)
        st=Stats()
        for chunk in np.array_split(x,7):st.update(chunk)
        st.fit(r)
        for key,expected in [('AHP',m.ahp(mat)[0]),('CRITIC',m.critic(x)),('ENTROPY',m.entropy(x)),('FAHP',m.fuzzy_ahp(r['fuzzy_matrix'])[0]),('HYBRID',m.hybrid(m.ahp(mat)[0],m.critic(x),.4))]:
            np.testing.assert_allclose(st.weights[key],expected,rtol=1e-10,atol=1e-10)
        np.testing.assert_allclose(st.vif,m.vif(x),rtol=1e-10)
        for method in ['WLC','WASPAS','TOPSIS','VIKOR','EDAS','GRA','PROMETHEE']:
            params=dict(waspas_lambda=.4,vikor_v=.6,gra_zeta=.5,promethee_q=.2,promethee_p=2)
            v=Model(st,dict(weights='AHP',aggregation=method,parameters=params))
            for q in np.array_split(x,5):v.fit_extrema(q)
            result=np.concatenate([v.score(q) for q in np.array_split(x,9)])
            np.testing.assert_allclose(result,m.aggregate(x,st.weights['AHP'],method,**params),atol=1e-10)
    def test_nodata_and_unapproved(self):
        with self.assertRaises(ValueError):validate_recipe({'status':'UNAPPROVED_TEMPLATE'})
        x=np.array([1,2,3,4,np.nan,99]);valid=np.isfinite(x)
        np.testing.assert_array_equal(rate(x,valid,dict(kind='lookup',mapping={'1':5,'2':4})),[5,4,0,0,0,0])
        np.testing.assert_array_equal(rate(x,valid,dict(kind='breaks',thresholds=[2,3,4,5],direction=-1)),[5,4,3,2,0,1])
    def test_spatial(self):
        rng=np.random.default_rng(2);rows=[]
        for block in range(8):
            for k in range(12):
                y=k%2;x=rng.integers(1,6,12);x[0]=1+4*y
                row=dict(sample_id=f'{block}-{k}',source_ref='synthetic-test-only',evidence_type='fixture',evidence_reviewed='yes',event_id=f'fixture-{block}',easting=block*2000+100+k*40,northing=100,label=y,partition='train' if block<6 else 'test',score_fixture=float(x[0]))
                row.update(dict(zip(m.FACTORS,x)));rows.append(row)
        c=dict(status='APPROVED',approval_reference='synthetic fixture',block_size_m=1000,block_origin_utm37n=[0,0],min_train_test_distance_m=100,seed=42,bootstrap_replicates=100,train_cv_folds=3,rf_parameters=dict(n_estimators=30,min_samples_leaf=1))
        out=evaluate(rows,c,['score_fixture']);assert out['metrics']['score_fixture']['roc_auc']==1
        # The same label event may not enter train and test.
        rows[-1]['event_id']='fixture-0'
        with self.assertRaises(ValueError):evaluate(rows,c,['score_fixture'])
if __name__=='__main__':unittest.main()
