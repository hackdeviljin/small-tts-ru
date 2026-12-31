# small-tts-ru 25K, adapted from rockyfellr/small-tts (Vox Lilt)
def decode(data):
 A='0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz!#$%&()*+-;<=>?@^_`{|}~'
 raw=bytearray()
 for i in range(0,len(data),5):
  n=0
  for c in data[i:i+5]: n=n*85+A.index(c)
  raw.extend(n.to_bytes(4,'big'))
 return raw
def network(blob):
 raw=decode(blob)
 C=0
 def take():
  nonlocal C
  C += 2
  return raw[C-2]+256*raw[C-1]
 lut=[]
 for J in range(-7,8):
  K=take()
  lut.extend([(J,K,len(lut))]*K)
 size=take()+65536*take()
 S=take()+65536*take()
 D=[]
 for _ in range(size):
  J,K,base=lut[S%4096]
  D.append(J)
  S=K*(S//4096)+S%4096-base
  while S<1<<23:
   S=S*256+raw[C]
   C+=1
 def build(W):
  nonlocal C
  emb=[[(v-128)/64 for v in raw[j:j+10]] for j in range(C,C+320,10)]
  C+=320
  N=[]
  for a,b in zip(W,W[1:]):
   L=[]
   for _ in range(b):
    Q=take()/100000
    B=(take()-32768)/4096
    row=[D.pop()*Q for _ in range(a)]
    L.append((row,B))
   N.append(L)
  return emb,N, [((take()-32768)/1024,take()/4096) for _ in range(b)]
 return build([85,32,3]),build([90,80,80,56,45])
def predict(net,x):
 _,N,M=net
 for L in N:
  x=[B+sum(map(float.__mul__,row,x)) for row,B in L]
  if L is not N[-1]:
   x=[2/(1+2.718281828**(-2*v))-1 for v in x]
 return [avg+sd*v for v,(avg,sd) in zip(x,M)]
P=' abdefijkmnoprstuvxyzɑɕɛɡɪɭɵʃʌʑʒ'
V='aeiouyɑɛɪɵʌ'
def group(ipa):
 G=[]
 R=0
 for c in ipa:
  if c in 'ˈˌ':
   R=1
  elif c in P:
   G.append([0,c,0,R])
   R=0
  elif c=='ʲ' and G:
   G[-1][2]=1
 return G
def feat(g,i,punc,emb):
 x=[]
 for j in (i,i-1,i+1,i-2,i+2):
  _,c,soft,R=g[j] if 0<=j<len(g) else (0,' ',0,0)
  x.extend(emb[P.index(c)])
  x.extend([soft,R,c in V,c in 'bvdzɡʒʑmnɭrj'+V])
 x.extend([i==0,i==len(g)-1,max(0,1-i/6),max(0,1-(len(g)-1-i)/6),
   i/max(1,len(g)-1),punc=='?',punc=='!'])
 for side in (g[:i][::-1],g[i+1:]):
  x.extend([min(1,len(side)/20),min(1,sum(v[3] for v in side)/4),
    next((1-j/10 for j,v in enumerate(side[:10]) if v[3]),0),
    next((1-j/10 for j,v in enumerate(side[:10]) if v[1]==' '),0)])
 return x
def pos(t,d):
 return [t*2-1,4*t*(1-t),max(0,1-t*d/6),max(0,1-(1-t)*d/6),min(d/20,2)]
vv='аоуыэиеёюя'
cc=dict(zip('бвгджзйклмнпрстфхцчшщ','b v ɡ d ʒ z j k ɭ m n p r s t f x ts tʃʲ ʃ ɕ'.split()))
dv=dict(zip('бвгджз','пфктшс'))
def read(word):
 if word in lex:return lex[word]
 R=word.find('́')-1
 w=word.replace('́','').replace('ться','ца').replace('тся','ца')
 I=[i for i,c in enumerate(w) if c in vv]
 if R<0:
  R=w.find('ё') if 'ё' in w else I[max(0,len(I)-2)] if I else -1
 out=''
 for i,c in enumerate(w):
  U=w[i-1] if i else ' '
  X=w[i+1:i+2] or ' '
  if c in vv:
   if c in 'еёюя' and U in vv+' ъь': out += 'j'
   v=('ɑouyɛieɵuɑ' if i==R else 'aʌuyɛɪiɵui')[vv.index(c)]
   if c=='и' and U in 'жшц': v='y'
   out += ('ˈ' if i==R else '')+v
  elif c in cc:
   if X in ' кпстфхцчшщ' or w[i+1:]=='ь': c=dv.get(c,c)
   out += cc[c]
   if X in 'еёиюяь' and c not in 'жшцчщй': out+='ʲ'
 return out
def phrases(text):
 words=[]
 w=''
 for c in text.lower()+'.':
  if 'а'<=c<='я' or c in 'ё́':
   w+=c
   continue
  if w:
   p=read(w)
   if p: words.append(p)
   w=''
  if c in '0123456789':
   words.append(read('ноль один два три четыре пять шесть семь восемь девять'.split()[int(c)]))
  if words and (c in '.,!?;:\n' or len(words)>=25):
   yield join_words(words),c
   words=[]
def join_words(words):
 res=''
 for i,w in enumerate(words):
  if i:
   res+=' '
  if w=='v' and i+1<len(words) and words[i+1][0] in 'kptfxsʃɕ':
   w='f'
  res+=w
 return res
def frames(text,speed,pitch):
 if not (.4<=speed<=2.5 and .5<=pitch<=2):raise ValueError('speed/pitch')
 F=False
 for ipa,punc in phrases(text):
  g=group(ipa)
  if not g: continue
  F=True
  last=None
  for i in range(len(g)):
   x=feat(g,i,punc,timing[0])
   dur,a,b=predict(timing,x)
   x=feat(g,i,punc,acoustic[0])
   d=max(3,min(45,12*2**dur))
   n=max(2,round(d*1.161/speed))
   for j in range(n):
    t=(j+.5)/n
    y=predict(acoustic,x+pos(t,d))
    f=115*2**(a+(b-a)*t)*pitch
    last=f if last is None else .72*last+.28*f
    env=y[:40]
    mean=sum(env)/40
    yield last,[min(1,max(0,k)) for k in y[-5:]],[v+.15*(v-mean)+min(.7,i/40) for i,v in enumerate(env)]
  for j in range(round((29 if punc in ',;:' else 57)/speed)):
   yield 115,None,None
 if not F:raise ValueError('Введите текст')
rev=[int(f'{i:08b}'[::-1],2) for i in range(256)]
st=[[1j**(i*2/n) for i in range(n)] for n in (1,2,4,8,16,32,64,128)]
win=[(1j**(i/128)).imag for i in range(256)]
def fft(x):
 y=[x[i] for i in rev]
 for rt in st:
  n=len(rt)
  for j in range(0,256,2*n):
   for i,z in enumerate(rt,j):
    a,b=y[i],z*y[i+n]
    y[i],y[i+n]=a+b,a-b
 return y
def bins(ed):
 i=0
 for j in range(129):
  f=min(ed[-1],max(ed[0],16000*j/256))
  while ed[i+1]<f: i+=1
  a=(f-ed[i])/(ed[i+1]-ed[i])
  yield i,1-a,a
sp=list(bins([*range(0,3300,100),3500,3800,4100,4500,5000,5800,6600,7600]))
bn=list(bins([800,2400,4800,8500]))
def filt(w,x,v):
 x=[x[0]-3]+x
 g=[x[i]*l+x[i+1]*h for i,l,h in sp]
 cep=fft(g+g[-2:0:-1])
 env=fft([cep[0]/256]+[m.real/128 for m in cep[1:128]]+[cep[128]/256]+[0]*127)
 sig=fft([a*b for a,b in zip(win,w)])
 band=[0]
 for i in range(1,129):
  a,b=sig[i],sig[-i].conjugate()
  k,l,h=bn[i]
  q=.8*(v[k]*l+v[k+1]*h)+.2*v[4]
  if i<25:q=max(q,.998*v[4]**1.25)
  band.append(((a+b)*q**.5-1j*(a-b)*max(0,1-q)**.5)*2**env[i])
 return fft(band+[h.conjugate() for h in band[-2:0:-1]])
def speak(text,speed=1.,pitch=1.):
 """16 kHz PCM"""
 z,ph,dt=123,0,1
 w,y=[0j]*128,[0.]*256
 buf=[]
 out=bytearray()
 for f,v,x in frames(text,speed,pitch):
  buf=(buf+[(v,x)])[-3:]
  for _ in range(80):
   z=z*48271%2147483647
   w.append((z/1073741824-1)*1.73205j)
   ph+=f/16000
   if ph>=dt:
    ph-=dt
    dt=1+.006*(z/1073741824-1)
    t=ph*16000/f
    a=(16000/f)**.5*(.90+.20*z/2147483648)
    w[-1]+=a*(1-t)
    w[-2]+=a*t
  if len(buf)<3:continue
  v,x=buf[0]
  if x:
   cur=filt(w,x,v)
   for i,a in enumerate(win): y[i]+=a*cur[-i].real*80/65536
  for a in y[:80]:
   a*=1.5
   out.extend(int(min(.995,max(-.995,a/(1+.18*a*a)))*31700).to_bytes(2,'little',signed=True))
  y=y[80:]+[0.]*80
  w=w[80:]
 return bytes(out)
def save(pcm):
 def u32(n):return n.to_bytes(4,'little')
 header=(b'RIFF'+u32(len(pcm)+36)+b'WAVEfmt '+u32(16)+b'\x01\0\x01\0'
      +u32(16000)+u32(32000)+b'\x02\0\x10\0data'+u32(len(pcm)))
 i=0
 while True:
  name='voice'+(str(i) if i else '')+'.wav'
  try:
   with open(name,'xb') as f:
    f.write(header)
    f.write(pcm)
   return name
  except FileExistsError:
   i += 1
def expand(s,abc):
 return ''.join(abc['ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789'.index(c)] for c in s)
def dictionary(pairs):
 return {expand(w,'абвгдеёжзийклмнопрстуфхцчшщъыьэюя'):expand(p,'abdefijkmnoprstuvxyzɑɕɛɡɪɭɵʃʌʑʒʲˈˌ') for w,p in (s.split(':') for s in pairs.split())}

timing,acoustic=network('BLFD?O8|=i`T(8*ngTlmm;$B&`~Z>wO8_qbD*$*~003{cD+YoFFTW@I9Z^Vwy3Mn%Cz-}PS=0Gu#G<U8^sf>0OFMqOAB{|_ZULgE2*?%@j0SS#Yo_5(BRn<PMkw)$#iJ#J<;iK_^+CvTCt(c2Dgl}b{;|y7tTIVrP+loFbs}UB>)JfvfI#6S_WgU@_X#mV4TIzLGub^9SY#84qRemSc|FvWXms(-6*&nQ2@`|tD&B7rYT{@#Is~PR0rtvaM+|B(u-Wh&4xgm^47@LaEc&9bgYv5TR16)};U17~kXKlxYqfyON6S;H;hPh;-M(8f=MIwO*rp}hgGV};JJtgVQ?mSXiGMvnlgzj?Kw<Q0Zq?5YYkV?C*#PP<KmP{4Ae6E*e0U9$)f(pXCI5?jH~k6H8kTI!a;d?&-=%`0L6YaQv-|X84v#!9XmKfeN>H0%+s7@I=#=x1AZfi5{<EsOPaSbBh!P;_^F#9E*u6ZAD$7k=>M<>bfN!!gCpF7}#uGP}x|iJIndn860Bsj<+7}s}P#~|SMqPIwl}O^nP+KC1YTV5gB^%Pc@1;+tP}^Dz{%jYg{~}!O836l{BJM$3aYYSbs>=_PQ`h<C#{%OKhbq=?O{=7`Kv>!eZ^bz=gE;~Ht<K%pkK3qxdudercD-gYxo5UNDGXJ7^j&A+5La=XY-G;L;en{#i+?QsB|klN6X2_}8&=CwwBA6jxO~gDVG+kwW(@kdW8R@r6IJEc0%*{(=oK$s%3W{Z@k{IGz^yn>1Cv6vD}p!#!#lEm)-E$fMmzsO5*rfG&?_>AAB6y`s27v^?y`KfVPsb3rJ*x<8D|6T4dd{)=S8NnxRnZ15DxD`*032VFVsqZ6ZVQ1sHz-Z9(AcD6T0CBKFqPaNNlzoU%PV-Cnc+5*6a5<jU@sM`!jGch>z&8CVPneKq4^8TPV2Kc@2&dyYdCPv<_y~eY?~`v2C0}QD&yKBXdp8r}|ghF2zuQ5>&BlplSL|I?RT5s<tj3i?%!OFDFQMqWB8Pjs&d5U5(m6+<l*c5l2b<uHl%SC)$AHG2^>sT&r4lER4x}GM?&^4RHtNJI_OJmshuKpgYv%T~#5b`r`XA1pfL)T%T$`nHhI9>jHYheO@-5!D}Q#bRLy0zEb#Q;)ZD<4@_>9-zqzkNR#kNY6@#fV>*QQ1&iGPiGh79hSaS<nR?7$b@S(soT(z3IuY~3Qgy1hj*=W3lcu@9$7?Q*Pdk`Z0gIlP#{w*o3NBwxOR|yU2SrFU*!|+c`E4lHSrm+2mgMgvl*Pc8d|2~<*GHy|;FD1W+$FJd$Y49P*Ghe%Dsw+^v|D0<Owc4lRX3}p$bIwF62Cg9Pmb}mGKWP!3gQ^=fVhiF%QNXxooNIL=f6`^#05K&I_+6pDtVqpt+<bV!nOr=BlD48<zASZcYAKVOQ@;w_M#G1Ga^jr`e&5F@{c{CJ8q1q9pcwb|H}WPUh8pftLW&B66^hR67_seLZ5P$05Pqv<)k6ec0_G5AqaWnAo=omVvtu=;$arbOvM4$l=ka~-G=#WcN?wzg40Y7Jm4GSX7rd>efH1lkMMQkUT|OgwQT5+C>@u)be?Ud%(?$qKR)0me?U!doM{)`Yu9=oA-7$sG?OpLu7@2{zY}i@@oBh^5k|s$HBsj!<PxFN2@Lx7NFMO3a6N>L9r?*<aHS=}En9t_3ZJgADB%Au%2W4|eO})VYLd$lbr*kt;Anyj_gDgwASaJtE$W4)SJ`gg9$TvKL99&k6o+z}=t{Y2t=4-ubC55i&@-A=!$Q(kdchxl0AAAdKfm~Q2u{l*5uyIpALclZoINrfPtL@?NwUZGC7WxeCyqB~>2uR_IG*8^)bsDw9Q`hB6>@krv_i}{gR$E4ULpH(_>Bx*M8hC=P}&^r|Mk8jawOnorM_lzaP_Opd33XU`<<lTf~qBJ&NHMGTGv|NTXq1qA?_w3GkH}R`1{iD4vPDbQQN*hrp4b)u&bh{bAIc=Xyt`py`Wl1z35L@W%)SQm+pi1JAX-1$+V!D%Z+UNt0`MX=kM1Il6!y>RCRFa{I~%Hbiix!|1eC^UE7`=X;S|w!MB?d;@Y`oa=yza3lCxL*-jw)sacRfh#NIJKQ&e@VPL5tUupjio6JF<1=5QMk112N@rgE$Apqacl}zxG{9Pj7`9QskKItfP$4qCnI^vfwd$_OBDYqRyCsO-M@C9A1^r1phg{-vhlk4+90BVkf`mPfPd~b%WoyU!MuMTsC)Hd1PbB+Ats$6FQMHKn@RmEq?_dx%F8hT>?Q@+dZV{pz#m%Kt6ePaGsjDIxME<8y>6~@v+Pz~GRl~KWPTA6=kzI!)+^WFXEw4Q5Ik5}6t0}VL9cNVgj2F(-T_E{4|Fv&!?Xu^o>i^QHW@&@G0R+9WcR3);(yc7g-!+!NvO84<(3SPtbi5{T5nM@PR!J4@ap9o8nH6-4tg-9~!@#aZw6}Fl>7*VocsfEJHcV;zxb&C7tUt1m#F<^W7z+lwmy|oKJb}Q<8-XDm2?f{?jJ;{yR-5-*VcMPZjMxb)=zDeNuHZ!s==K8b^rW&QXJxiH`Z*T;>c}X@K<e#&Y_JB&K*Bm0wNn^A;_1{J3JfWZVe_DHeUIEJG)H65iuxadohi99M_mh&}GmiBU8jxei_vzB8X4OIGdV{OqVTFp1>K|L`SKJCXfMGC6YEio;Yk(RcWG#1)AUB$+z>BpS%4(4RIX1I4H)0<?lcuFuZIBmZY9OFPctovq>^5(>mP#9o`^k%(IQ?A?f)qEmFAB+(QO=ptF5UsS?+(4*>FqvRm`4IYz_9?zb~#Ya0Z75^T%!hLG7yn^ZFI6DT7u6%w6u30aBLGq%u*o^y|kS7n1EJ<L1YB}p9hXSGo>p_5RGcnE$POP@5!~XtZ#$!4Af%36`o0>587%NqB<Mt(JsB?GhHYwDzS!wavK+O*Q5AM3X+U%a5o@As0t0erc?-=xm076*>^-9gvGObX`r6FyD!~Rh1s~2aQexqAVfRB=d>kCy0{tLJabHWNMxI%WcYR`6Dl<sngz~2cALb0W}vHbehNwPUt?0?>jG~0#*&ykdqVnacAt=vK|%wCYC7$2g^A7Ds5{<hK7N!zSY|lr)>JKtH21F+N<^M@PqW1zE;d+6(9}*E%j=O!exDD3Jh7mWibfUthxVX6wAFLW<>-k6veP&+T|Wa8tU}P(t}iDV2t(lY2V*{Edn-o|{Vd3bNC*rcOt?4NMid%BaViA~G+cGX{WUPV@J)p{oaxi0fYckgpYHmG(MwAplA<Wt5Y?cCxIiM2HsW<gjy9#VXUT>)&OCG2zLC(o=dIZ|2d(mr3}E_xRWIu|EsYrNPy2^z2le3c$==U-bMZe$ToTCk3r*Kq^K;S2=R(dl_e1|spDi9H(J(=1T(3sO?eg<K(o3enY<!kZvB~grstxvdIzNhh<653snO9}41aQ0)8aV62L8MDU5=OwHkki|XSH*qk?@YmNEObWn(And#R=cHvlhsr<_#+eQNksrh^M(U+{+;Wcp5CAFwOZvrR{f4E)+EhF5n&a$Tq0M;%sTTt&)o-`Wn2V9Ao-d2zr?HygFrz*`om8YilI;At7(cZfsyD5G~G1HbU_<R{3-QeQt77)+!2Qr)1!YtIyzSKeqbx49iI8aK+{1QgyqHb4KX#jd!xPwKIDALRP7-5DIo+(DN}du61?4xjD^Uu-G93oJMK>?VJDd_)2PbI?fSRwJT4qxUecMd9kT|G9<c44Nss5#uS}690sd<%cX!QzykrTy`f_X*JbUFLxwTfNyAAxN+#<!z3QtWJ2?}oqD#WJn7)#5I+UNF0%)!uoJDbSdFOVZGiRqA`Q>Ea>M3h;?uY*&?@uo=l1&@i8hy_^8IRljCzq+RD{EB!(^$7Dux^n%Hw2hpa{a=cDEG}vNQ@z5uaHnhp*vz8)OFCb*#eD=^4A7ls$i!0e_E!FI`%v>|;(u~x0lMLxl5_yvJs?ah2<NYYoA3gpheDC<#q3<>cc~aV3n;p@J<Avu*mhqdb?|^em<-lMlKHmSm->fSK=)-<CxO#kMXEi;B=~2&V_%suklBRM>bhh-z4<`gruZVBoGue90k!x9$AlUOBsh@+F4uV0C+A8NR&OebReEER-mtM^N7?r3{7jqKcHRU-<0p~aMbG*b##R_+!wZ(Jy6|wh^wI5cXxY6!V)u7P7{k|teOm<kOq1B+NEJ!nee)Duzfa{lLb64&9B`fjHP$WOt<K!c$nYIlebdJt$(5zs`OxS6?=r{{d8=?$AI@|Gf5Oyn|EoqyK&Y$Kb-tWJ^bhr4slm5nix59FuokZTc9_L3gft?oyC3Nwa<FXY3?ci^<_LUdy5AZAARt0bfev`3nEW|8o%M;J6G);i)mmFNd0l`EMbI_{Cf(E^(~=CY$hV^H-dqkR9{=_guL}2)+uS?3=WK?ba)!~y>afchmwUY%@&e@b2_=r5X(gBYujKucWr!4SjMARUflub%-W*q?!lsl$98m7}#lOc;Do)Y@C(zwsSkavWW1UI*uAqEzm8Ppcy^UYtGz9$%8_=aAZm`AGkN@MYD-ti2NG?f}!+=?#{eH9cZ-^q>t%fW-8L}GX)c6w0(3}@Dc>^YaH}0QclVcaIjeN?83Y+4V4@D#LE&EDB%Q4S@RED$Hk<V<`cjR_5Kxo%W(D%&=<`2D4uJz&LBuXJ43iivz@OdmHJz-SKVWASmnR;Vr0A=$uM$y6N$Fr_P>2_s@GR@WcO>14?lSbTJqtB_8Tx^SiHBw^YnK-P-djoGYzY@NQdnrCWSPpgtm85xcUGUA{x9r2*vsbnd!q;dov{ouF9L&=wC?)13^SkU`t=zKD=ojnYV~rd)miPv=!a|lMD27g8HO2S=`8D>x19izbOP~5wtgY5T8!gX}bo^D84j4V8`$;vcCqg8i)ipjglD3u><ss<LeWX{^8G@c1V~gh_vy+{uF;>Fi(egl8EF3A$#j*+FJY2FQqWEWuab8serwZYN*)GUHkhN^yzqdL|cyNhN*KJ;SElb~<67~;o+2`bfF!(g7b=Gq#yK@%*nR6?##M^3@(zC>EFKzXPL`M!>%`udOK-uFS^abrPj8`u9i*HRAt@5tr|8(Z@pf>0b;2gX5&qY%@TMGPSpIr^4LneE3fIf?bLs4<^4<Eh<Ee2ec$g}Qz()xR5C1<osNPta$FeYNjuNXTZXhIR6@m|Vg-NKx0zSE)(A#dzARn0|R6i1Q8@JJaX1K3!KruliY`v4n~M$Y~VwAzQjFF0Ha+y#W`8L?e9MbPtqxVpn@1R;i36J#;YdRw(fe(Z|knbPH+lwH}Ye0wfrC-y8qG9WliUv6Fea5spUk`tYAP<H1Vlk%LXb)IsSd0H7=MVRHib~qXB<k2bC><k3GwW6J>P~pqd-B97|Q<OxL@ASi6rKyC->`CD$3}6F0yw5c@Qa+=K!m<3xe%PI1X$|}9f1GZRKKN|Ov|q)r^?8qUS5O8*jv*3)f>ts5y31QFRhgiqF3=AdQmM}YK?7Z~S}7!=1e%Ok|I3T{X;?g)mIz+nFx+EYOUyT<B>xsZzVy*>51mvFA3BYFv_F+SnEIQE!B_o^G=R5?v*yu*sp{X}<a0faccY#HwV$lFD7?b$??UujzH~JA(opkoHw*LDqpBx*;J(Anv%^9m{k7Hy2mN~Uv7^q_g~bR~nM;g<JXYQQX>+TztaZ+yBc|u#EIS%Fy;4SEqBQvcy6P!iwkfCf)@8;D9%}kL1eF0n1mg6uQe-V0`~*tlP2<mr*;J-wzB>JXm)dE9HjU{vdG5(TjQ?>PSbE)+hKQCzUn+!yx}d6W?{sewSek57w4VIH@Z=gzgoYQv$U-gl>dQ_JgQ#VM?mSBXa@iuF(hUSnm-{|~XW^7IbP>{CYmah`*iLXt6`;*TtuOp!p4>C3f!MQ(yFc3rsc|-8L$oaYy>$<Y;rXO-L9c_e%p?5|#E+$Nvi(U&|8`V*+i&B17V8>JfdTk#Kq1=D{>P9%AF^DO4kL_)5wx<y^7o;n>V<xw^S4y+L#1HN-;A6tvwwrnF{Wno=0WrZKB}G`Ac@%kor)drMAV92Q$lXuC$4M#m0!p1sFJ;23b((canAkZHuO_LIJc$%A%5-gj#2~Bi(F#$?@^da#cQ71|GLv&nhp-rblnvxe#u7FoBC~m84iNol|L=q7BTc^k6DP*0yqtu)mEz_a|k*?`mY=XNpOVEQr~D)y{H;`w-#u-H)RRNaS{;$$UJpzm6~I$k4$SnRezKA8W_rh87Dypzt&1??3o)<5k}Tq2wi028^TG?UL|*(oI+h*(PjgUy(=lTOWbu5D8Fx5=X_j{P8a4XXHK1rVM76#W2p2NSgeJz($mb7qTjN0_YLTW*{upAYmO|k+41BM(i)L`IV?EoiRMGT2v%&n>AGsSK?K?dh#7VXTGb5%12R~|>vTf&G}Ynk98E|qGAO+&gWNMo@xJh_!)0OfU>F&>d@Yk-|3%CK&cm24b!O!g@sZNei7k(11Q~2MoFfpa>z8!1$m3}$l8cirw?Iz)nogmx1{uBLKM`bZEmzc=*o}Ylf=Y)JDJ+^26__oc0+1<;)D_o8AzmK~kYhaKdsxV6NbY0>f0b1@zC#Mb|2c-XPL<7Sd<HnLJajcAktG~&&!0twx(E49)jV<nZFpC#^1oFu(v$+C7a76r5N5j@e6~=QJqeqRia+xlz~NBwsmx|R6}2Y~G8XY=yjEZI^!J)&&B2~RP%=uaagEXycT}MfClK0e)}@c?v{;(4Zb3IRPRrIG-5$#Vjc`-`JSw;GDa_SaLa~G0Dbp+@7E(BvsqNAzn1}56BZ%(VyqVbIpT`>2!fsb|*FaYbO^qgw@#=JJUgh|e<anOjTUi4sF5;{7OAJ3MuMF>TVwiA_`9yJ#8%!$hnkbaq$*V8Xec<!))Wn9EeZqQd9#}+J@x&Tg$zg}K3a|NFe9##TKuJEU_(#0>#P}RBgF2NHFq}!x5GEl}Xai<V#AZj2!x26L!`yk4{kgZ0I8ypOL$?6%&IUzYo*!d@(TNSDrL()}iaprw9I`~na~)gq5#1b-plp4ZkrQW(-(3pQ@w+Byrbjh3GUx&`$V65L=E{U84a@OQXfy`pKE{eq&pi77?v;Y2!hZm90Z^kl%MXE>R`<ysopReFqEvz*>Sc|(9csblx-WKED#-wYuQp|8;q^vqjchkUZVO!Eh+1tpk~ISF8}`%3YF^%q8#ZFv(vqIP9niTW712(lAeywkteo1Dmjkdkz6`H5hcI6_078Zx^VGI8$c1WIjvo8UiiBcrg3MvDcJ-QNsh2_YSJ~2F<I91S$(Z`VMWDHr008Ol)So<R7Wj0(3w;)GBW(C*Z~TuYxZ1ea?9qvBnP&3y;gY}>LXuy${TB3>i2x)VEvEwmh?x3Nrnb1x#r8?{M*(3@#d7mvk7ee~wA3j~4VdDzNOhgNX?m|2Rxs7i@roYT-#~7S<uYQw=h)mGwtkN%W$O;i3k0OBQ-y3zttj3Z+TPJQ1W&{9J2~b(dxDX&aYL%pE%|+iJ|P(Dj>c!&j&50_opS|DfvHsf(`|Hf2~3~u_F{8P#UZJ5-ygqWTs-`s9}m#s=6G9tFMCJ%1koppJ%;@MJA1a$t9KG3#178Jj3qTVq+cwL;tDME!_JgI&!1q)jRrnO_K?K350t*uodOMFx%|@|51>LA$}AZXBWqM*_NS&q;Zb-gkV=%fr|-~&bpg`Y&b#iI$!<P>MH&HlHJC;9GOyet-FXLwPuRh&7x%k*hcU$KhPHGS)+#iQ=?_6%%Vrh_Fo<EqdW~N)G*4iC6b<JhlRw&amLlgL190iG^+0H;edxnl(%1MvHMJs00GNDR#Kzmeg>Ca9#)vFh8Q&-?FQFl0JPeb1qU#NWfn**^Z74dENP@-f_^T5ZvWyZX$XOqRb%ZKkB-*_tx(#1?-G9=y3NY=aTXR9A_~93ZF{(j-K~m5G9{5@}%8={|qTFn>JCy&O0d-g&PM&y~wHUy(3}KkCwMAH#Rkz#L$rpqedO^S6eSLWvs*gNOP)l)E(5w`sXDfVT1MfUr0cx|<kvzN!<^=OQnlL7_QdWdB4*gxqX${w~upIw(mR=tnOVh(_P9eQpQ6c!`Zl2RekJQ|ySMLJ6)ZB+WB0c>tU5&n57VGTr@?uLk3M`j??~Tppb-#1Ye&^>SNL~#wVrKQz#{{yK4j`lW79g@>|7g+ecpQ92jm6P@YrraLN*vF}RmVy$1*JSx`5ZMt2)4-36VxL}Z`?%L^i`YFmWvEn%CeX&p;dMi&uO7<L+e(*{{mthA`IYd?n3(a*evlS2%?<36IvyId3&<N(ck#4a3sD#YTI88fIfQR^)ZtoVK|BtI5B2hK?UW}Dkbxb;{PV|!<<SR`$05)vXQwzA^NNDpG<yKgwu32$t)KN1(w=mObWa&+B0}Z)jzv>AsJ{uyF#AG#nHlq)?^J`o?XBEMM-V%G-~$l=ME+;ElJAF4(tOb@d@9aAUqHLqxX7y)y!fo@~Y}hgRr(k^CKM~$BEyN2!#4T7n?ZW@Z`}9a`l0mZn}9qNW4F-L^yLosT&+qk<)l)jmC1~9dKV;G-n`AHgm<58;n6jCblr6W^!Y(KX=rm^Z$Se?#K*O{seo$Cn>^KbDc^VVgsMC3Jj~c1&clIsS*|S<Dd22jvMU*2da@3UGOzZJ;^?Z@V6yGHmJbKMmXFvCq-)BOeLh)X{Y{_^{1{}ud|5X|K>Jz$3pb@l6?hZFGf#mVG8H~5_?C%${372&hXPOs((=oaOV*qZXArA%9MM&`gq5lql@t(RF&5O#FXu8>)2I3M!87sFV0{lvF2d-xyp|_PTjEV?^B{wwH4m_vJR0Z5MY07ykpMjZc7MfzKk<dR);!O#}(zpxasRF0e$%!fdJKzo@kUOGDB(%Ur99FVPg}St1vyp;tUz4<(i@p!hVXDzsZb!QPEnCMhZEj;Vk?P61v8Tm@owjO0E7Wnb*XBU%-p<^H|sv%XrvPed-W`7RCeR!VPCB=cyWThLgt)WchTT{IeyCm*K{5Z})56Kq4(mTM`gnu{xgLwK_pxSriGR2KVu-t!CV$Tf`V&u)$O{#{@R8Kyb5s!A5^TPI#~7_5zyFm3bJno&67py`q5TI7a)D491A$Hi3Dc7v~?y<{Yazxu{<X;BdaS8CCfs%zkk)W8O3ZsPFSOlp@|`TcCIK`MDLz0N%#JR0@zGk>Hch&B(3V5swGP+6Jf-iYPWN8t3M<JBh`XdbRkraiN*eXjOxmr8ykH6&n6Y5IIS22F**F?d!l6<{_Uppkr1tH&`EFa)8B`+!#z0fp#^RNO<(5vxSYhi~oYvt$n45H>QB$VO#XZyK)-yy%m@$P;>l^au2W+GTWcE)A7v|i17h=lz6KAK6hDx4zzjMTXzgwivc=ki+FE1!V8vKfWDnaXE`L^bk%(Gv6(GG7b!H-4or;Zv$)OlQlk;p!W!9@)U4lc4p2@$fFA+|5gj#mRUs`Z*2D67P#(DOK#Kd=m0&Z;$MX0J`}MkuXE_9!*87sy!Lf(TC}Z27S0W=j@Dq$4HGdOgG#lPh%r<UQas7tz*8M~^iePlA{ZgNq-dM`b;tYl_tqxvy4w*zVRGcqPD66=MNjJ#E*gGtFWvYFfVhtG9{&Mp`hT7?9tE|tD8CY5Z#1%W5U3G*8%RKkpxxyzTInmcp>bE$57Jz%1Ig$joJ1g_m2h#4#60mWc;vzk#%`bA4KJ3ehcCtU~Z=L%_6O;{A<WJCtuPg<G3B<xXQHeCywhA20aUIgs3wBmn1%uC2j%Wm_NK~)5xmWwwo^#6>ZV!gTMlyEjj-K`sLtMwG8YEyX;Gc&j`kiQi({jUX#!yeub;_M4EkQ6l!zELVi@@1sQ6bE8Z(JKL(vlH#79gUsq*GLh-K1kv89s|qg6j&NN@sD-qKP2$&^>V;+@%gWt~8N0-gA-MXy)IHfXguND7-2A!59?D>oXo%Rugp(UZVS|qWXy)ggapxy|qW>s`*J{mI+^nK)09aZ8@u5Oz0nRd209^C0^Y7IQOJs?hC)6!jiU6ro8|(dR}dQ@<M=o)(Pgt&Y##)9B!;`ZNpQzFdMnb&C`pS%*B-NuaJA&XzIeR&q{V0u+K?LWKW%XAo<4=a+;=6QNxS^a!mY!Y`$3N^0LZ%mrVnHZ#4HOfXGn5?!)SrSgOV0CT38u+7n)Qfq{MRj5?n};POjGB0gMdX`6b!EDE3EgrWC|1jjz&$SC)#3_V!0VZLQBtbeZNJRW4daopo&ZW8P9YapU3pM{<d?ClWxVlUs?q6<_uV(#DoE%T~9X)^mVMEQoB?yMZ*<=M;a`2BSMo0oh5ak4%%$PU_%lC8)y?C&wWW18wHC;M60Rp>S<X+&(1d+S5a4&v?TS`w)Pg$sFofV8MznVYDoec1NE;*3K*Y!A^Jfcw1%;+1w4_yT@sH0{LHY`&^&_zDJkZ~8Nim;J>ygJ%0JNJ0mXl6ng9L=EMe^A(mnV<;XNHM$$<;`T2npt=BzQXc=gqbW>cS|!SQ4JKv+HzUbTtZ=F<5K$r0tKl{IYFY8rI*&Mfwkt}gnw;d$*cvQ8pIZ)AGGTg5b~Z=ETKJP`;)s}^T=ode-OJP1)y`RF_biIwW{~pz(GGnUPn6azi2Yaag`FVziu>z{_No$#WVOsiJMVnx-XgaPN@f+c08<P3hEeOd4seB&LHqI$Ib1bVw;!I-bJtHxUbmWFYM8z}DmHz%5NZmJAP8l18(Ze@*^I=nj90WZY5#ctE(zW^_j>erwJ$%zQAjAz5*x3h4R3k=nCfY}m|-D*cF>MMueV*T-e6TcqP5%WGsR!Ii{PhIs>RN!%+_-=Q&UV(M@dIFh$BT+^kOLUlf9vZvl5SzAuCuB*(gsskzv!W-47L!XB7vGNkVdEs=<-Uj!VVEwg8mi4*p`@!zkjA@JH%;jJC?|-ggK)IEvk39|%f<q+CGLZB*UY6#Q=uqJ8d<G`>I!V?3=MHCWM|zZFdSrjVxs0?+1riqLd)ltDXT7e}S$^6sJZC|zG83D>~WB6hAcAU|ws58v;!8i|FdKu-DNKu~oFm8&~c{6D9dV|l%|gBgRHB@==!fNwm_NV;9B475`nLf#Idi!mc3stn=K&0QsOX+?G0ZT1VzhDGp-q{JH~r_D?$^2zNb@p<({EoKMebu`-r0)}?{`{L`?lGCH%u>n^c|KH_o^aUQ#(NdrTnn8AUMlgKRZ|GC|z7VGidnJS7+7#gGM|XHM*O}bJm9VYv8W?4UMR@R-?#UN65rK<J<mi}xh=q*%TPs<JyM1%xVFR}F+j;c|4}z(9AMKb*1cEEthss9)QePEhG)N3%0jkHUMtPIvcJCn1Nc!in7S5TVyPe1_Df%qd+xcE06B9R#AB?Nzo86S?$cbE0!jKJMk&Ixqg%zv9%Ow$J-AvrMcH4{s4lx(V*7!@Fs|3B)f2~ALF6!%%FSjTt({qBiLsvQquX)5^oPbU58ZHhaSt<+|t~jzmAh)Dj&hAvgNOtr0HTP&JY}6(pL<0zZ8aWdsPybR7mAT~#Z@Mw*(`99we<oNi>*lhTmD4LRT>;RNaG7}s&<8vhJYJ+kiZ+WG3f$dgN!BSKZDlpLa58hKxo?ldCDf!#&o(vS4?LDJ4cl^FfAR{V3<+l{5?e8%Dv`OFP<%N0;2Y`4qObN`%YZlNP8rwNqf~5JQ6gD{yepNKcn&et^Lnc3gWaX2U@^h9T*#gQw*r&y_Au~Inpc;5BA;b&WebM<y8SM=8B%8^_p?<_19R;MyW*JJEsUAddHieni<7Qp$(k_uZHjd9&FCOMZXFnnM|+M?yHatO!bP#46`$G#$AP>LoJy?ED*|-#W8C5}6etPq*U8a-^iiwUSf!Yw7G`kM+DGRb&4C>tz9=4#Y`kSVCx<ZwlXI)cSz@Sz0CCd1z`5UEaxAf~Xz~)A)XR?=E$)mgDL=!s6817oxS=5w#edAOibB#4Ce5##eEuvx`+1=Nt%e8*;_AoGs$6Pi>)-=~=CHo2j8_OV_6i;0O5=*19sGQ|Q7uIfkSsJXvp~W<rzq<O=9BEZ0{tdb#Dwv}CGk!}()P7jpj$yk?>2;bVx<M%5o1P8lIzZT$4eK{6+A(=8wPGkZkXQ4=hx>LlZQ)Vi4w4xs_!Urie4sHpuhUFutpRdX<t$h#O2>q0tJsh^Wn#Q=5+%H_*{Kar$S`MGD$;!oDDJ_cqKAa41>znDU2d7^F%q_@b1&77xBZ0(yzG&J+g&F4AZQSOq){lFA8Fqq2NZ_68u@LQ?-76_oMzj+E5+<T@n1|g96@r_u#ZkNSTs6v*WUZ=(KED<KgaJ*_pe%A6fX{=qO529~cKZz|M%y;KX2t5tHLk7^OFSyzC1PFy%94X}u#VdS*L-cb{HulY^X^j;DTZdt`-Iu7#yujkI5}cVu^af0Kc_pO0#9jh&aBcXM`agp7rOq&0<zaF=ClorQmdh?bUZagdaKp;n%9acI7FZ;Xw7Y-WeMj+(o3g<W)wbc<<|U1xl1j&+-CY?f-BlZS?KXqBOsRDyknZdr82eq+Ile|wXbtCfqDhiis$c3NVBLxHJ+UuIfku8M7Qp_FTMn|O7DcZY0VkARnUgLjF2l6<0YR)dR;f?c75Z*x_8ifd_(XO?nsq?&JvMU;Vdm63CCi-B@wd|<MVigs$1N>q4DW1F5)e1xNKUW1i-ho_93aD}OGetURxl}Lt(je2-?rfGwegNtdgn}%&|V0}`Wj8UJBH+5gAbAyDHY<qcjba-)4c#DCEb$y9|RdbGlYLAYLk(*VPluR9%fX_}7g3cRTfc87?f|FGleNZ7mfU+8pf9@g)fC(cAf_552e-|pyf@wPIf5bARe_kk(eAgM4eoz;|e?uRXfIbz1f1NDMe_$2*fg~qFek~i7fgd1id)y^Cfvy<}f!`jjepwkFeMu29e}fu(fKV2bfy5HGet#91g1{d~ev%|Zeo-W2ehq)E3KxN_1QdbD1gMCQc6EesV`_DKWP5{<VS{XPoky60Sa^|sg_dAipqYqdw}on_fn<Y+premwj9`n7rd4W<X32DlbfSuOftrSXlyQ`dl82qAjAfK%qileNV6&v0sij_kk7<cwRb;86Xo{|Jq+McciK~TAYkz`VZgPfWWihgcO^j%cl!bI`b#!Qnca36moqn6Eq-}2Cjca>rmZNuKo0*ENo`QL8T~~2;nQm{Dcyn2hZIO_VaguUhhqRHmh>S**eQ<w^h=G8Dij<b1ooR!{e2H>qMsTH?hJa*)c51^!r*WvuhfS|_d2EEFly-4xk7|pBb+5IDkEKe8nuC6%e{`B#oQg@5aZ!Vax_^a8eTa;Hd1H@OXK<G;nNhvJpi`QHZFYQ(Rg7wNoUWaPj)AYba*~H_qC<;Lsk3QcjanjwgSj6~f7KSQgR3abe)cjWfE_GLe-|c#eKId7gTx)9fUhY;f^#3Uem)#Bf`=d0emh2IgZ4Ave>5Jgf%Yi%gV!nJd!r*>ftNFafZHnof&eYmfp;8&d*CRYe*7#0f`uYOf$A%>f?yw}egiLDfYmA9g55Z$g1;Cugy|n;eq%7-fow9+esd?Se{vWWfRr2fd_O5BgpV=qf9NAFfha80g6%hDf9e~deS#!feqkdTgrg}4e)=_mgQh3ef#*86gn$!Zfz}~9emEoAgCrw>eia)Gequ3#f51A{ey1Q|epw%Cdkq~!d@dXtf^IEhfP5rPf8ifaf`1}ueZ?UIf2<{aer7K#gA*!zfdxEEeeXKxd9EEnfi)g)f|4zZe~cPEeupXufXP0vgkvKkfbS#^gfShvfSx8Ye!&)aeG(Qfe=8aKg7h9|f5aK-f9)wveS#agfBP?$fPORwf#n;0e~uY1e~2AvfMFh0gN7k<dvY8De;^y*fBPL3f^;2<gMcC{gQFQceXASxf}J4XeiA7&d^{JFe^@4Le5@T7fSf3_e$Ev5fHWB%f}9&pf?FE6fN2)$fYTgAftMS3ewY;yfhrx-fTbGUdhQ##f&C#uf!rIxfM-2rePJ5ZfebeKd!!r=fI=6%d(t9~f4m#vdhr|deQg%gfcq63f-o69dk__3fEFPWeFqg{eHRv!f*>8^e&!K^f7TpMf&3&bg=7~LeitZ;ftVJZe|jQweOe!pel8tMe~%ckfj=RRe_b9(g|9A9dBZC-e&rG+fodpod-ogCes~)xgia@5eh?jifchhfe>W{pcmx+$g6SEjf6X1-fMFE_fVCa`eKjBlgPt*Cex4+;fyyT3f%zBRe=#7jeythMfax5ufXX8sfqNEsd{Yu@f-g3)dTtrvf8ZBIfr~5ye|8&YeZ?5Zf500jd(0Vre(Vz*gN_qDfP)@ofgm6ofm{}fd?*!Eh430Meia;edbK|?eNYp?eN-sidIT9JfZ`n9fGHzZd)q3ohE5z&e}f<1dfy}ZemWD%dp#C4d%iAtg7Fy4fo3KSgf<t}e%c)<eL5Zsfejtlf$%1yfAl79fYmLSf7=&}e)t=1fB-ONgMui~d{8Pjd@m*3dfFemc_taBdN>(OeTyBzfHE5)gnJg_h2a#7g;EuRf`%8dey0}fe2E{>d;BC=dYB|eco83@cibD*c#;_CdrK5)e&!Y5e$5k*eN+*%d#Dr$dtMhcd+QYveP9zZe{T}if87-vfWH+%fcq8+fXEq=e>EBLe~uQpg4h`jfs!Erem^9)hF~A?f0-Wfez79=gvdD~eQabChdncEgvwtlgX1qVdJb~$B3^UEBPw%xC24XAC%thJDOhlRE4*zlEY511D%fX`DCK0$C#howDTQP!DyL<yDxGDwDrscnDO6*^C}LyOD3@b(DSl%eDpX^PDlucHDiC8YD!gJfC?H}JCZS<aCE#HQCp2QOD2rkJC~RQkCnaF(Coy3KD(+#hEB;+aCZSpdBSTnSBNSC-BfV4aB!5&5CJ9$!CSgw;AGv~30)K#;0V06901tq90HK2C0ssI2')
lex=dictionary('PEJO:cCfgFJ TRJ:OMfgY ZFSTd:bgWNOf EFCgTd:CfgDQfcOf POA:cJgU POJ:cJfgY TFBg:OfFBfgU NFOg:IfFJfgU FG:GYGga FDP:GYQgK JW:gYR YTP:bOgK QP:Lc C:Q J:F OA:JA SFDPEOg:NfFQgKCJfA YFMPCFL:ObfFZcQfgDH QRJCFT:LMfFQfgDO WPRPZP:RcMcbgK DPCPRJT:XcQcMfgFO DPCPRJTd:XcQcMfgFOf RABPTAFT:MABgKOcGFO gIcL:GATgSH gIcLA:GATSHgU RUSSLPDP:MgPNNHcQc JOTFROFTA:YJOWMJgWOA QPNPaJ:LgKIcVY NFOdZF:IfgDJbS BPMdZF:BgKZbS CSFDP:ENfFQgK SLPMdLP:NHgKZHc CRFNg:QMfgDIfc SFKYAS:NfFGObfgUN SLAIAM:NHATgUZ SEFMATd:dCfgDZcOf EFMATd:CfgDZcOf LPDEA:HcXCgU IEFSd:dCfgDNf QPTPNU:LcOcIgP QPYFNU:LcObfFIgP TPMdLP:OgKZHc UHF:PegW YTPBc:bOgKBS MfBMf:ZfPBZfgP OJYFDP:JfFObfFQgK CSFDEA:ENfFXCgU FaG:GYVga EFSgTd:CfgDNfcOf ERUIdg:CMPdGgGA EPBRP:CcBMgK EPBRPF:CgKBMcGY ECAEXATd:CQgUONcOf TRJEXATd:OMfgFONcOf WPRPZAg:RcMgKbcGA WPYFTSg:RgKObfFONc RUSSLJK:MgPNNHfFG DPCPRf:XcQcMfgP LPNQdfTFR:HcIfLGgGPOWM IERACSTCUKTF:TCMgUNOQPGOfF JDRA:YXMgU JDRU:FXMgP JOTFROFT:YJOWMJgWO OFKRPSFTd:JfFGMcNfgDOf QRJNFR:LMfFIfgDM CPQRPS:QcLMgKN QRPSOUMSg:LMcNJgPZNfc QUTFZFSTCJF:LPOfFbgWNOQfFGY LJMPBAKT:HfFZcBgUGO LJMPBAKTA:HfFZcBgUGOA IAOJNAFT:TcJfFIgUGFO QJTPO:LfFOgKJ JEFf:FCfgDGP ACTPRU:gUEOcMP IPCUT:TcQgPO EFOJS:CfFJfgFN SJOTFIA:NfgFJOWTA LPNQdfTFRF:HcIfLGgGPOWMfF NAMFOdLJK:IgUZfFJHfFG NAMFOdLAg:IgUZfFJHcGA YJTATd:ObfFOgUOf QPHAMPCATd:LcegUZcQcOf QPHAMUKSTA:LcegUZPNOA SCJEAOJg:NQfFCgUJfFGA CYFRA:EObfFMgU OJLPDEA:JfFHcXCgU NFEMFOOP:IfgDCZfFJJc SPCSFN:NcENfgDI IAYFN:TAObfgDI LALPK:HAHgKG LALAg:HAHgUGA LALJF:HAHfgFGY QPRA:LcMgU LPOFYOP:HcJfgDbJc EACAK:CAQgUG EPNPK:CcIgKG OAIAE:JATgUO COJNAOJF:QJfFIgUJfFGY QRPTJCOJL:LMcOfgFQJfFH QRJBMJHAFTSg:LMfFBZfFegUGFONc PTLRPK:cOHMgKG IALRPK:TAHMgKG PLOP:cHJgK OAYATd:JAObfgUOf OPCUf:JgKQPGP SPWRAOJTd:NcRMAJfgFOf IADRUIJTd:TcXMPdgFOf NFOf:IfFJfgP NUIcLA:IgPTSHA URPCFOd:gPMcQfFJf IAEAOJF:TACgUJfFGY CcQPMOFOP:QgSLcZJfFJc QPRAHFOJF:LcMAegWJfFGY LPOFX:HcJfgDON HJIOJ:egSdJfY IEPRPCdF:TCcMgKQGGY eOFRDJg:WJgWMXfFGA PRUHJF:cMgPeSGY IALPOYJMJSd:TAHgKJObfFZfFNf BFDJ:BfFXfgY QRcDAK:LMgSXcG PDPOd:cXgKJf CPEA:QcCgU IFNMg:dFIZfgU SPMOXF:NgKZJONS MUOA:ZPJgU gRLP:gGAMHc SCFTJT:NQfgDOfFO EPHEd:CgKbOf SOFD:NfJfgDH QAEAFT:LgUCcGFO PLOPN:cHJgKI TFQMP:OfFLZgK WPMPEOP:RgKZcCJc IJNA:dFIgU CFSOA:QfFNJgU UMJXA:gPZfFONA QPFIE:LgKGFNO SANPMGT:NcIcZfgaO RFLA:MfFHgU XCFTc:ONQfFOgS QPfT:LcgGPO NPMPLP:IcZcHgK gBMPLP:gGABZcHc BPMdZPK:BcZbgKG SJOJK:NfgFJfFG IFMGOcK:dFZfgaJSG CTPRPK:EOcMgKG TRFTJK:OMfgDOfFG QPSMFEOJK:LcNZfgDCJfFG TcSgYA:OgSNfcObfc YASPC:ObfANgKE NJOUT:IfFJgPO SFLUOE:NfFHgPJO NAMdYJL:IgUZObfFH EFCPYLA:CfgDQcObfHA HJIOd:egSdJf SYASTdF:VgUNOfGGY MfBPCd:ZfPBgKEf SFREXF:NfgDMONS STRAOF:NOMAJfgD RPSSJJ:McNfNfgFY NPSLCA:IcNHQgU QFTFRBURD:LfFOfFMBgPMH HGMTcK:egKZOSG ZGQPT:bgKLcO XAQMg:ONgULZfc JSLUSSTCFOOcK:YNHgPNNOQfFJJSG JOTFMMFLT:YJOfFZZfgDHO')
if __name__=='__main__':
 try:
  with open(0,'rb',closefd=False) as stdin:
   text=input('> ') if stdin.isatty() else stdin.read().decode('utf8')
  print(save(speak(text)))
 except (ValueError,EOFError) as error:
  raise SystemExit(str(error) or 'Введите текст')
