"""Compare compiled exact_edt against SciPy using deterministic small fixtures."""
import sys, tempfile, subprocess
from pathlib import Path
import numpy as np
from scipy.ndimage import distance_transform_edt
exe=str(Path(sys.argv[1]).resolve())
r=np.random.default_rng(101)
with tempfile.TemporaryDirectory() as tmp:
    src=Path(tmp)/'ranks.bin';dst=Path(tmp)/'dist.bin'
    for i in range(5):
        a=r.choice([0,1,4,5,6,8,255],size=(39,43)).astype(np.uint8)
        if i==0:a[:30]=255
        for th in [5,6,7]:
            a.tofile(src)
            subprocess.run([exe,'43','39',str(th),'30',str(src),str(dst)],check=True)
            actual=np.fromfile(dst,dtype='float32').reshape(a.shape)
            exact=30*distance_transform_edt(~((a>=th)&(a<=8)))
            assert np.allclose(actual,exact,atol=.001,rtol=0)
print('15 exact synthetic comparisons PASS')
