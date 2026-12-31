P = ' abdefijkmnoprstuvxyzɑɕɛɡɪɭɵʃʌʑʒ'
V = 'aeiouyɑɛɪɵʌ'
def group(ipa):
    # Keep offsets into the teacher alignment, including stress and softness.
    groups = []
    start = 0
    stress = False
    for i,c in enumerate(ipa):
        if c in 'ˈˌ':
            stress = True
        elif c in P:
            groups.append([start,c,0,int(stress)])
            stress = False
            start = i+1
        elif c=='ʲ' and groups:
            groups[-1][2] = 1
            start = i+1
    return groups

def features(g,i,punc):
    x = []
    for j in (i,i-1,i+1,i-2,i+2,i-3,i+3):
        _,c,soft,stress = g[j] if 0<=j<len(g) else (0,' ',0,0)
        x.extend(int(k==c) for k in P)
        x.extend([soft,stress,int(c in V),int(c in 'bvdzɡʒʑmnɭrj'+V)])
    x.extend([int(i==0),int(i==len(g)-1),max(0,1-i/6),max(0,1-(len(g)-1-i)/6),
              i/max(1,len(g)-1),int(punc=='?'),int(punc=='!')])
    for side in (g[:i][::-1],g[i+1:]):
        x.extend([min(1,len(side)/20),min(1,sum(v[3] for v in side)/4),
                  next((1-j/10 for j,v in enumerate(side[:10]) if v[3]),0),
                  next((1-j/10 for j,v in enumerate(side[:10]) if v[1]==' '),0)])
    return x

def position(t,d):
    return [t*2-1,4*t*(1-t),max(0,1-t*d/6),max(0,1-(1-t)*d/6),min(d/20,2)]


