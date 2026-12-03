
import numpy as np, json, hashlib
from pathlib import Path

KET0=np.array([1+0j,0+0j], dtype=np.complex128)
H=np.array([[1,1],[1,-1]], dtype=np.complex128)/np.sqrt(2)
X=np.array([[0,1],[1,0]], dtype=np.complex128)

def apply_1q(state, n, gate, q):
    bit=1<<q
    for base in range(1<<n):
        if base & bit == 0:
            i0=base; i1=base|bit
            a=state[i0]; b=state[i1]
            state[i0]=gate[0,0]*a+gate[0,1]*b
            state[i1]=gate[1,0]*a+gate[1,1]*b
    return state

def apply_cx(state, n, c, t):
    cbit=1<<c; tbit=1<<t
    for base in range(1<<n):
        if (base & cbit) and not (base & tbit):
            i0=base; i1=base|tbit
            state[i0], state[i1] = state[i1], state[i0]
    return state

def state_entropy_from_probs(p, sample=100000, seed=123):
    p=np.asarray(p, dtype=np.float64)
    p=p[p>1e-15]
    if p.size==0: return 0.0
    # deterministic subsample approximation for large distributions
    if p.size>sample:
        rng=np.random.default_rng(seed)
        idx=rng.choice(p.size, size=sample, replace=False, p=p/p.sum())
        p=p[idx]
    p=p/p.sum()
    return float(-np.sum(p*np.log2(p)))

def ghz_state(n):
    st=np.zeros(1<<n, dtype=np.complex128); st[0]=1
    st=apply_1q(st,n,H,0)
    for i in range(n-1): st=apply_cx(st,n,i,i+1)
    return st

def random_circuit_state(n, depth, seed=42):
    rng=np.random.RandomState(seed)
    st=np.zeros(1<<n,dtype=np.complex128); st[0]=1
    for d in range(depth):
        for q in range(n):
            theta=rng.uniform(0,2*np.pi)
            c=np.cos(theta/2); s=-1j*np.sin(theta/2)
            st=apply_1q(st,n,np.array([[c,s],[s,c]],dtype=np.complex128),q)
        pairs=list(range(n)); rng.shuffle(pairs)
        for i in range(0,n-1,2): st=apply_cx(st,n,pairs[i],pairs[i+1])
    return st

def qft_like_state(n):
    st=np.zeros(1<<n,dtype=np.complex128); st[0]=1
    for i in range(n):
        st=apply_1q(st,n,H,i)
        for j in range(i+1,n): st=apply_cx(st,n,i,j)
    return st

results={}
for name, fn in [('bell',lambda:ghz_state(2)),('ghz_5',lambda:ghz_state(5)),('ghz_15',lambda:ghz_state(15)),('qft_like_8',lambda:qft_like_state(8))]:
    st=fn(); probs=np.abs(st)**2
    ent=state_entropy_from_probs(probs, sample=50000)
    results[name]={'n_qubits': int(np.log2(st.size)), 'entropy': ent, 'nonzero_probs': int(np.sum(probs>1e-12)), 'sum_prob': float(probs.sum())}
    print(name, results[name], flush=True)
# random 20 separate memory/time
st=random_circuit_state(20,10,seed=42); probs=np.abs(st)**2
results['random_20_depth10']={'n_qubits':20,'entropy':state_entropy_from_probs(probs, sample=100000),'nonzero_probs':int(np.sum(probs>1e-12)),'sum_prob':float(probs.sum())}
print('random_20_depth10', results['random_20_depth10'], flush=True)
Path('/mnt/agents/output/quantum_sim_selftest_sat_attack_007.json').write_text(json.dumps(results,indent=2))
