import sys, random
sys.path.insert(0,"calibration")
import cipher_dev as C
corpus=C.load_corpus_letters(); monos=C.build_monograms(corpus)
quad,floor=C.build_quadgrams(corpus)
rng=random.Random(12345)
for t in range(8):
    sigma,sigma_inv,width,colperm=C.rand_key(rng)
    pt=C.sample_plaintext(rng, corpus, rng.randint(1500,2400))
    ct=C.encrypt(pt,sigma,width,colperm)
    if t in (2,5):
        gw,gp,granks=C.solve_transposition(ct,monos)
        true_ranks=C.defractionate(ct,width,colperm)
        print(f"seed{t}: trueW={width} truePerm={colperm} | guessW={gw} guessPerm={gp} correct={(gw==width and list(gp)==colperm)}")
        print(f"  invalid: true={sum(1 for k in true_ranks if k>=26)} guess={sum(1 for k in granks if k>=26)}")
        rec=C.solve_substitution(true_ranks,quad,floor,random.Random(7))
        print(f"  sub-on-TRUE acc={C.accuracy(pt,rec):.3f}")
print("done")
