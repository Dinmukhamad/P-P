def same(a,b):
    if isinstance(a,(list,tuple)) and isinstance(b,(list,tuple)):
        return len(a)==len(b) and all(same(x,y) for x,y in zip(a,b))
    if isinstance(a,dict) and isinstance(b,dict):
        a={str(k):v for k,v in a.items()}; b={str(k):v for k,v in b.items()}
        return a.keys()==b.keys() and all(same(a[k],b[k]) for k in a)
    if isinstance(a,bool) or isinstance(b,bool): return type(a)==type(b) and a==b
    if isinstance(a,(int,float)) and isinstance(b,(int,float)): return abs(a-b)<1e-6
    return type(a)==type(b) and a==b
