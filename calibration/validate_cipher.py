import sys, gzip, random, time, importlib.util
sys.path.insert(0,"tasks/fractionated-cipher-recovery/tests")
import cipherlib
# load oracle module
spec=importlib.util.spec_from_file_location("solve","tasks/fractionated-cipher-recovery/solution/solve.py")
solve=importlib.util.module_from_spec(spec); spec.loader.exec_module(solve)
# load model from gz
import tempfile,os
with gzip.open("tasks/fractionated-cipher-recovery/tests/english_quadgrams.txt.gz","rt") as f: txt=f.read()
tf=tempfile.NamedTemporaryFile("w",suffix=".txt",delete=False); tf.write(txt); tf.close()
quad,floor=solve.load_quadgrams(tf.name)
def acc(a,b):
    n=min(len(a),len(b)); 
    return sum(1 for i in range(n) if a[i]==b[i])/max(len(a),len(b)) if a else 0
SEEDS=[1001,1002,1003,1004,1005,1006,1007,1008,1009,1010]
accs=[]
for s in SEEDS:
    ct,pt=cipherlib.make_instance(s, random.Random(s).randint(1600,2400))
    t0=time.time()
    ranks=solve.solve_transposition(ct)
    rec=solve.solve_substitution(ranks,quad,floor,random.Random(20260629))
    dt=time.time()-t0
    a=acc(pt,rec); accs.append(a)
    print(f"seed{s}: N={len(pt)} acc={a:.3f} time={dt:.1f}s")
print(f"mean={sum(accs)/len(accs):.3f} min={min(accs):.3f}")
os.unlink(tf.name)
