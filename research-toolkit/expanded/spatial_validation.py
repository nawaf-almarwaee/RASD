"""Independent held-out flood validation; explicit labelled evidence and spatial split.
Inputs are CSV from verified point extraction, not flood/no-flood guesses.
No automatic pseudo-absence generation. Outputs research metrics, not alerts.
"""
import argparse,csv,json,hashlib
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score, roc_curve, average_precision_score
from sklearn.model_selection import GroupKFold
from mcda12 import FACTORS

def metrics(y,s):
    s=np.asarray(s,float)
    if not np.isfinite(s).all() or len(set(y))!=2:raise ValueError("finite scores and both classes required")
    f,t,th=roc_curve(y,s)
    return {"roc_auc":float(roc_auc_score(y,s)),"average_precision":float(average_precision_score(y,s)),"roc":[{"fpr":float(a),"tpr":float(b),"threshold":float(c) if np.isfinite(c) else None} for a,b,c in zip(f,t,th)]}
def block_ci(y,s,groups,seed,n_boot):
    rng=np.random.default_rng(seed);g=np.unique(groups);indices=[np.flatnonzero(groups==v) for v in g];out=[]
    for _ in range(n_boot):
        idx=np.concatenate([indices[v] for v in rng.integers(len(g),size=len(g))])
        if len(set(y[idx]))==2:out.append(roc_auc_score(y[idx],s[idx]))
    return {"valid_replicates":len(out),"ci95":np.quantile(out,[.025,.975]).tolist() if len(out)>=max(30,n_boot//2) else None}
def evaluate(rows,config,model_columns):
    if config.get("status")!="APPROVED" or not config.get("approval_reference"):raise ValueError("approved validation protocol required")
    size=float(config["block_size_m"]);origin=np.asarray(config["block_origin_utm37n"],float);buffer=float(config["min_train_test_distance_m"]);seed=int(config["seed"]);nboot=int(config["bootstrap_replicates"]);nfold=int(config["train_cv_folds"])
    if size<=0 or origin.shape!=(2,) or not np.isfinite(origin).all() or buffer<=0 or nboot<100 or nfold<2:raise ValueError("explicit positive spatial design required")
    if any(not r.get("sample_id") or not r.get("source_ref") or not r.get("evidence_type") or not r.get("event_id") or r.get("evidence_reviewed")!="yes" for r in rows):raise ValueError("every sample requires reviewed evidence provenance")
    ids=[r["sample_id"] for r in rows];xy=np.array([[float(r["easting"]),float(r["northing"])] for r in rows]);y=np.array([int(r["label"]) for r in rows]);part=np.array([r["partition"] for r in rows]);x=np.array([[float(r[k]) for k in FACTORS] for r in rows])
    if len(set(ids))!=len(ids) or not np.isfinite(xy).all() or not np.isin(y,[0,1]).all() or not np.isin(x,[1,2,3,4,5]).all() or not np.isin(part,["train","test"]).all():raise ValueError("bad labels/ratings/partition")
    if len(np.unique(np.floor((xy-origin)/30).astype(int),axis=0))!=len(xy):raise ValueError("duplicate 30 m cells")
    block=np.floor((xy-origin)/size).astype(int);groups=np.array([f"{a}:{b}" for a,b in block])
    tr=part=="train";te=part=="test"
    if len(set(y[tr]))!=2 or len(set(y[te]))!=2:raise ValueError("both classes in train and test required")
    if set(groups[tr])&set(groups[te]):raise ValueError("train/test spatial-block leakage")
    if len(set(groups[te]))<2 or len(set(groups[tr]))<nfold:raise ValueError("insufficient spatial blocks")
    events=np.array([r["event_id"] for r in rows])
    if set(events[tr&(y==1)])&set(events[te&(y==1)]):raise ValueError("same flood event across holdout")
    if float(cKDTree(xy[tr]).query(xy[te])[0].min())<buffer:raise ValueError("train/test spatial buffer violation")
    params=config["rf_parameters"]
    if "random_state" in params or "n_jobs" in params:raise ValueError("seed and n_jobs controlled by validator")
    def fit(a,b):
        rf=RandomForestClassifier(**params,random_state=seed,n_jobs=2);rf.fit(a,b);return rf
    cv=[]
    for a,b in GroupKFold(nfold).split(x[tr],y[tr],groups[tr]):
        if len(set(y[tr][a]))!=2 or len(set(y[tr][b]))!=2:raise ValueError("each spatial training fold needs both classes")
        if set(events[tr][a][y[tr][a]==1])&set(events[tr][b][y[tr][b]==1]):raise ValueError("event leakage in spatial CV")
        if float(cKDTree(xy[tr][a]).query(xy[tr][b])[0].min())<buffer:raise ValueError("training CV spatial buffer violation")
        rf=fit(x[tr][a],y[tr][a]);cv.append(float(roc_auc_score(y[tr][b],rf.predict_proba(x[tr][b])[:,1])))
    rf=fit(x[tr],y[tr]);scores={"RandomForest":rf.predict_proba(x[te])[:,1]}
    for k in model_columns:
        if not k.startswith("score_") or k in scores:raise ValueError("MCDA score column required")
        scores[k]=np.array([float(r[k]) for r,t in zip(rows,te) if t])
    result={"status":"held-out research validation, no operational prediction or calibration claim","train":int(tr.sum()),"test":int(te.sum()),"test_positive":int(y[te].sum()),"train_blocks":len(set(groups[tr])),"test_blocks":len(set(groups[te])),"train_spatial_cv_auc":cv,"feature_importance_impurity":dict(zip(FACTORS,rf.feature_importances_.tolist())),"metrics":{}}
    for k,s in scores.items():result["metrics"][k]={**metrics(y[te],s),"block_bootstrap":block_ci(y[te],s,groups[te],seed,nboot)}
    return result
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--samples",required=True);p.add_argument("--config",required=True);p.add_argument("--out",required=True);p.add_argument("--models",nargs="+",required=True)
    a=p.parse_args();rows=list(csv.DictReader(open(a.samples)));config=json.load(open(a.config));r=evaluate(rows,config,a.models)
    for k in ("samples","config"):r[k+"_sha256"]=hashlib.sha256(Path(getattr(a,k)).read_bytes()).hexdigest()
    with open(a.out,"x") as f:json.dump(r,f,indent=2,allow_nan=False)
