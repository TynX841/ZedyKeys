import math
MAJOR=(6.35,2.23,3.48,2.33,4.38,4.09,2.52,5.19,2.39,3.66,2.29,2.88)
MINOR=(6.33,2.68,3.52,5.38,2.60,3.53,2.54,4.75,3.98,2.69,3.34,3.17)
def detect(rows):
    hist=[0.]*12
    for a,b,n,*_ in rows:hist[n%12]+=max(0,b-a)
    def corr(k):
        tonic,mode=k%12,k//12;p=MINOR if mode else MAJOR
        x=[v-sum(hist)/12 for v in hist];y=[p[(i-tonic)%12]-sum(p)/12 for i in range(12)]
        return sum(a*b for a,b in zip(x,y))/(math.sqrt(sum(a*a for a in x)*sum(b*b for b in y)) or 1)
    return max(range(24),key=corr)
def pitch_for(n,source,target):
    shift=(target%12-source%12+6)%12-6
    d=(n-source%12)%12
    delta=-1 if source<12<=target and d in (4,9,11) else 1 if target<12<=source and d in (3,8,10) else 0
    p=n+delta+shift
    return p if 21<=p<=108 else n

def convert(rows,source,target):
    return [(a,b,pitch_for(n,source,target),*rest) for a,b,n,*rest in rows]
