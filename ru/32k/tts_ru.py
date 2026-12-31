# Russian speech in one file. Inspired by rockyfellr/small-tts (Vox Lilt).
# The voice was distilled from an adapted Piper ru_RU-denis-medium model.
# Decode printable base85 and a 12-bit range asymmetric numeral system.
def decode(data):
  alphabet='0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz!#$%&()*+-;<=>?@^_`{|}~'
  raw=bytearray()
  for i in range(0,len(data),5):
    n=0
    for c in data[i:i+5]: n=n*85+alphabet.index(c)
    raw.extend(n.to_bytes(4,'big'))
  return raw

def network(blob):
  raw=decode(blob)
  cursor=0
  def take():
    nonlocal cursor
    cursor += 2
    return raw[cursor-2]+256*raw[cursor-1]
  lut=[]
  for value in range(-7,8):
    count=take()
    lut.extend([(value,count,len(lut))]*count)
  size=take()+65536*take()
  state=take()+65536*take()
  values=[]
  for _ in range(size):
    value,count,base=lut[state%4096]
    values.append(value)
    state=count*(state//4096)+state%4096-base
    while state<1<<23:
      state=state*256+raw[cursor]
      cursor+=1
  def build(widths):
    nonlocal cursor
    emb=[[(v-128)/64 for v in raw[j:j+10]] for j in range(cursor,cursor+320,10)]
    cursor+=320
    layers=[]
    for a,b in zip(widths,widths[1:]):
      layer=[]
      for _ in range(b):
        scale=take()/100000
        bias=(take()-32768)/4096
        row=[values.pop()*scale for _ in range(a)]
        layer.append((row,bias))
      layers.append(layer)
    return emb,layers, [((take()-32768)/1024,take()/4096) for _ in range(b)]
  return build([85,40,3]),build([90,96,96,72,45])

def predict(net,x):
  _,layers,stats=net
  for layer in layers:
    if layer is layers[0]:
      active=[(i,v) for i,v in enumerate(x) if v]
      x=[bias+sum(row[i]*v for i,v in active) for row,bias in layer]
    else:
      x=[bias+sum(map(float.__mul__,row,x)) for row,bias in layer]
    if layer is not layers[-1]:
      x=[2/(1+2.718281828**(-2*v))-1 for v in x]
  return [avg+sd*v for v,(avg,sd) in zip(x,stats)]




P=' abdefijkmnoprstuvxyzɑɕɛɡɪɭɵʃʌʑʒ'
V='aeiouyɑɛɪɵʌ'
def group(ipa):
  # Keep offsets into the teacher alignment, including stress and softness.
  groups=[]
  start=0
  stress=False
  for i,c in enumerate(ipa):
    if c in 'ˈˌ':
      stress=True
    elif c in P:
      groups.append([start,c,0,int(stress)])
      stress=False
      start=i+1
    elif c=='ʲ' and groups:
      groups[-1][2]=1
      start=i+1
  return groups

def features(g,i,punc,emb):
  x=[]
  for j in (i,i-1,i+1,i-2,i+2):
    _,c,soft,stress=g[j] if 0<=j<len(g) else (0,' ',0,0)
    x.extend(emb[P.index(c)])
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






vowels='аоуыэиеёюя'
consonants=dict(zip('бвгджзйклмнпрстфхцчшщ','b v ɡ d ʒ z j k ɭ m n p r s t f x ts tʃʲ ʃ ɕ'.split()))
devoice=dict(zip('бвгджз','пфктшс'))
def read(word):
  if word in lex: return lex[word]
  stress=word.find('́')-1
  w=word.replace('́','').replace('ться','ца').replace('тся','ца')
  indices=[i for i,c in enumerate(w) if c in vowels]
  if stress<0:
    stress=w.find('ё') if 'ё' in w else indices[max(0,len(indices)-2)] if indices else -1
  out=''
  for i,c in enumerate(w):
    prev=w[i-1] if i else ' '
    nxt=w[i+1:i+2] or ' '
    if c in vowels:
      if c in 'еёюя' and prev in vowels+' ъь': out += 'j'
      v=('ɑouyɛieɵuɑ' if i==stress else 'aʌuyɛɪiɵui')[vowels.index(c)]
      if c=='и' and prev in 'жшц': v='y'
      out += ('ˈ' if i==stress else '')+v
    elif c in consonants:
      if nxt in ' кпстфхцчшщ' or w[i+1:]=='ь': c=devoice.get(c,c)
      out += consonants[c]
      if nxt in 'еёиюяь' and c not in 'жшцчщй': out+='ʲ'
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
  result=''
  for i,w in enumerate(words):
    if i:
      result+=' '
    if w=='v' and i+1<len(words) and words[i+1][0] in 'kptfxsʃɕ':
      w='f'
    result+=w
  return result



def frames(text,speed,pitch):
  if not (.4<=speed<=2.5 and .5<=pitch<=2): raise ValueError('speed 0.4–2.5, pitch 0.5–2')
  found=False
  for ipa,punc in phrases(text):
    g=group(ipa)
    if not g: continue
    found=True
    last=None
    for i in range(len(g)):
      x=features(g,i,punc,timing[0])
      dur,a,b=predict(timing,x)
      x=features(g,i,punc,acoustic[0])
      d=max(3,min(45,12*2**dur))
      n=max(2,round(d*1.161/speed))
      for j in range(n):
        t=(j+.5)/n
        y=predict(acoustic,x+position(t,d))
        f=115*2**(a+(b-a)*t)*pitch
        last=f if last is None else .72*last+.28*f
        env=y[:40]
        mean=sum(env)/40
        yield last,[min(1,max(0,k)) for k in y[-5:]],[v+.15*(v-mean)+min(.7,i/40) for i,v in enumerate(env)]
    for j in range(round((29 if punc in ',;:' else 57)/speed)):
      yield 115,None,None
  if not found: raise ValueError('Введите русский текст или цифры')

# FFT and pulse/noise excitation adapted from rockyfellr/small-tts.
rev=[int(f'{i:08b}'[::-1],2) for i in range(256)]
stages=[[1j**(i*2/n) for i in range(n)] for n in (1,2,4,8,16,32,64,128)]
window=[(1j**(i/128)).imag for i in range(256)]
def fft(x):
  y=[x[i] for i in rev]
  for roots in stages:
    n=len(roots)
    for j in range(0,256,2*n):
      for i,z in enumerate(roots,j):
        a,b=y[i],z*y[i+n]
        y[i],y[i+n]=a+b,a-b
  return y

def bins(edges):
  i=0
  for j in range(129):
    f=min(edges[-1],max(edges[0],16000*j/256))
    while edges[i+1]<f: i+=1
    a=(f-edges[i])/(edges[i+1]-edges[i])
    yield i,1-a,a
spectrum=list(bins([*range(0,3300,100),3500,3800,4100,4500,5000,5800,6600,7600]))
bands=list(bins([800,2400,4800,8500]))
def filter_frame(w,x,v):
  x=[x[0]-3]+x
  g=[x[i]*l+x[i+1]*h for i,l,h in spectrum]
  cep=fft(g+g[-2:0:-1])
  env=fft([cep[0]/256]+[m.real/128 for m in cep[1:128]]+[cep[128]/256]+[0]*127)
  sig=fft([a*b for a,b in zip(window,w)])
  band=[0]
  for i in range(1,129):
    a,b=sig[i],sig[-i].conjugate()
    k,l,h=bands[i]
    q=.8*(v[k]*l+v[k+1]*h)+.2*v[4]
    if i<25:q=max(q,.998*v[4]**1.25)
    band.append(((a+b)*q**.5-1j*(a-b)*max(0,1-q)**.5)*2**env[i])
  return fft(band+[h.conjugate() for h in band[-2:0:-1]])

def speak(text,speed=1.,pitch=1.):
  """Signed little-endian 16-bit mono PCM, 16000 Hz."""
  z,phase,step=123,0,1
  w,y=[0j]*128,[0.]*256
  buf=[]
  out=bytearray()
  for f,v,x in frames(text,speed,pitch):
    buf=(buf+[(v,x)])[-3:]
    for _ in range(80):
      z=z*48271%2147483647
      w.append((z/1073741824-1)*1.73205j)
      phase+=f/16000
      if phase>=step:
        phase-=step
        step=1+.006*(z/1073741824-1)
        t=phase*16000/f
        a=(16000/f)**.5*(.90+.20*z/2147483648)
        w[-1]+=a*(1-t)
        w[-2]+=a*t
    if len(buf)<3:continue
    v,x=buf[0]
    if x:
      cur=filter_frame(w,x,v)
      for i,a in enumerate(window): y[i]+=a*cur[-i].real*80/65536
    for a in y[:80]:
      a*=1.5
      out.extend(int(min(.995,max(-.995,a/(1+.18*a*a)))*31700).to_bytes(2,'little',signed=True))
    y=y[80:]+[0.]*80
    w=w[80:]
  return bytes(out)

def save(pcm):
 def u32(n): return n.to_bytes(4,'little')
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

timing,acoustic=network('O#nFnW&p4N5dob6RRY=qSpuN}2?3!1VE{Y;MgS;#003<^9ywG;#;%$8&=|t<>rP9W%L*)Oc<3mjhi`bA-r5X-+VVw`D*g0BUD_(w`!tW0;p2^@8@t5GrB&ac7>#&A8?rth(v|0sbnV}}4Uc&_&O<E_o=&DCfOMFzr8pb#pGy%Kek;zrc*J$qr;oQH)(z-3Xu6hQ(E=7<RX~P_bj{(cKr_Vo1MX=^i5|aNa!U}(3{tWeFz%1NXvF$6`-VuXPnGjT2hEg?TLy+(xyLqT&G1gKgu>pWEMi$%a`uLrV?T%zz(*GhZyZek$g}U3k((DR-ar@`ons}?V-bK_9*@uaODg?ewu_#BxPGMc2BP!5<-|CWUu(|Oe3u9`i;vueJM!*c66+M8PS4@zG&gw`(b*dy2~iQSoCFK5CUMNh%hDu+w3H`(MLun9Y{ATxeOgKdLfF!WaDyAse=(5?``(Ls8iY||eeC2hQ!015<me!8f<{UPwJb;Ug7;Uu_#<wlcQ0viOimM9IyAhN>bWXuaM3g*86&HcLHOH=ldGid(np0KF3YoqYxF*XyRXB*CM>ottw(XceOIz$l86y(T?}5c9--PSEOn0B;L@s&XXA7|K*E!pksu7SvA%7w3$<$KiR_8S&k39Mxo6#*2UGvdf40z;whWUdyYhRvnIp(j=}uceWII9sz^w~NAlqlKk1Vbu0tpq=(X#rF-%qls^92a(CXiNmJ5qC%RL0eX`&P>Dt>qHZDLy2YbBI)%CDS96&o>I2JbIx|Sh^<9HvaJjA0YzHNk^$d@&H?-IR!puo`r1bYo40&QtF)BH^M+6?A74x%8xHst0kbAIBw@SVODFr2x)K>8@i12-Br^d&0<7?wdst;E4dZUhVYzh20?5OlEP-rL7bVa3Cfuxar6Ed-nQzBQ8lJnltirFaM3`lx{f2?P2(}HAg$mlD++>Hf15^r83%T$>+Y-K&auoalwc(QaARp%!N&LnI=d74yq(YeZ>A(;So8GQipbDds_0@7-<jwkNZduGJwG_7OaO$M=vN<kp^^3335Gr5wS_t0z4-JFC1u$MSp4;vqc5~c#w3yOis2!+8{a8zg*VOVMEExry<Lv&I)_F4OTH+C%o`ndOXhd57R5oNarbjYx{*`^UR9HW$k^o)y69>5rb`%8g-I13mt%NzM$rryijBe7)*UweCx@lE5FCEH+N)$)@aMwC^?pRZiMmM94sdSFd7B!lI)(Iko0d{{Z)%s_ymJK*e)Azt1X8NrrC|+-^QJaHC_k1hg(PSL+stGJr~y;QX<NRB5rTtK*&wHk`2GdMs-H)h+o0)j-Nzm0+1A*q#vEK3h4|$_PsKV-SrzlX1X5ok85MRVVQGRn2Q(M`e<r=Ojl90DvE`j0Txcg%L_!d>VbT@j>sflCB;x@fN>%-(9KDx3pM3!5$c+`d`m%Dd&a$ffCtJO(naC3t(+CZgB4X!n)65^It#4>^Im-y)M-#q-Z<@5=m{hs(q9?9|>0BFF(`*PH*7u6dstwj`)8bE>>)NcfcE0%s%<f3sBo?yE!zg|_O>%eJP5tF?Nb%0}$$K#c4wSjJ`=!Cj+Sy1mT$UF<`Rkk5z^HFl&0ee6q48ob8Y5xhzM}oBBkUlS?1M$=A{7uw+coq}G~*!jvMy9Rm}~m@bdi^PL~t(k3TpHH`GfPQa~$NFVgTWP$*))N2BX^NF@sH&uyVNu<_0w?Hu!6;VvuX`w$=94t63voo@X~L=2p>FTH%CQVfiiyC|vd<c~Pt=9njSBeGpsL`~6}P&zz5iSHfD~paQD6AR8~d0<A%PkB%Woh%2R&49N>bWZu*FZAc1qGxBJz%3|VaT}P)1X;{4eP=RI`ii!xYdD8SaB_*!{Jc{-C?}N;1oX1e|h$xhEE)sTk>IM%mC@0To;7zEY$pY8wZ<o!9)fPa#6U#Nw8L2rCcb$74yuYEfy1irR#<(iMx4pC%Zu3s1(rB(!w&`v&4~o4-4Xju<U}#E8ad36V<ej{!W`>!=*PoM72A)y(x2Auwi+W|77t(73rbI$TWkh}V!d4%ys)#~y4cBKHG?3~Y{|bdM8&&HI%QYoF-C{F5(E*XWQnM^7YoT}PaX%eHV;%)jg^x1aP#P>j|41aSVql@3Pp4>4fdoM|C<IsvZT818{<bP_2k_)0POc7C+RkknY8R>^H5v%_TEK|ZPZM$$v6@>0gmgp86W%F4{myn_aY@+<V`b_f^~Y*Ab%m~w&j6`D3$(A7E<w~p0`#)+-C%Zx_l!q&7{B1%w?9xHg``$U{M5;wd8d=p;+@V1WaMVsM?d&8;X<_YFS}=YIyU~jUGNz3Mi&Tkk0n;AwqjvI^jLdM@X)U>OO6uv&+=(IgoewUW@^t)kZF$zQ>WNf6PyAGfEHg>eltZet5B(OOiwJbfX4h=Cl8gg)55RijgL#2Ym|oYK8p`=EV@!Eq3gIDW-aJqs5KT|=i<qQ2m~v^+&5~<1++rlaYGt{$#`GE38I0lT{w>4k*8oHqp!e(MzoKrF74z%T!3>ESwUcfRc?g?JX?#iILKI};<jnyMS`brx09EaSDRMIE+Ctnbk#$`SdtH=0ct3cZzFE`GwpR5^Z+gG%6^~Y2JV+ksu?(?>Q%3|w_9ox=<RAWTv%!Lp=P~FxsrpSFZU;;r}neLIaW5PS+kh{u#_*aB?H5A@^9SD`}KEn&A^q?v70hKjZhSYSMJ`CO027JE~>!@$zAqeVGt)9HW4NQJ|r0RTjIHG4|@u0y?GYo<*-S=^ZQN|v!9?}ZB|`k;7u@GVG+u3a@m0cE=-~O9#V+A@VS+2#1bw+x0xxna}+|xan0IL*<B1Db>CDP_vyWz+J^Q?JeaaT1-=WES7%kG=(JcovHmBRb<2`+7R4J^(V^gSi@`|2bJ6A|papAxEcp`?;`-a|cJ)<$Dguhbeu6oareo<kwi{-Yzi~uwe35`zMUi$E7lo$Tv)T{#3obwQ+ORnB4OX^zF4<lWkRB>y(X4@&Fd6rYC3mwICPHC6ci%#hRLJgDt~ALT7`KL?jtK#dR9V~it)(?Zxb`soK4k<B?|_o-7)eR@LPidu5!H>En^Kd7%$mRj0S@8#U^^?37Vs+BuP_R^|H4~6m#T*XxQcr0HdVsEITyrTixWeE{HY@~RPvUuDFUvRio(Zwe^XT6<E{?Ymed#v??^3;iZMn7+`S8<g=Di#ODGt&GGqT*=fqGF{FIrxXcTg&>WQVwbqV)X&@thYaXTikBYO6*n}P{%(8(`YAZUbDz0uQeWKB-UA2NyGKfgUmXeoD!^9;rU>Bp`WsAL|p>pt8AMa{;n>GRmP2xzDt_+F92baMb_s<Ko@qbv}qxuR^bEQ{;x`7KUFU|1McuvQ`zlm#tP7L26JOSl!m$ZR+aH3q9BnZtCx5n^EJ{jrwhl*t!5D)|u9a(li;s4bXUzEBGf=FF;d-~PZf8Yb27e6zoU(({o8k~F7Z5xWGzS(Q1D<^AlqvD-%p7~z|2J&pUc7fdB$L)&bL(@HardZ1-~tZ-2JbhA4dCt>k#GGO*|se+V4o!ilfwz)DJ2pIfNpLDFCMT5k)A~Zz>tBhjb6Sc!>LUc=QevP=0z#PL)XDdao9}>!kA?C4w)RzcUY|6UV!uxeb{P_ueL#rN0i68`{MAIRIv7v71ixz6dKUKb>mI(hUae7HE`(OUa@4GoN$O4!)!z%rV;wQ1VF)(j5U#uVMCu*F&jp}#IhnkfqbI1(ToxRFd=L8!<t0Z7C=3p0*ss*)(@0-?uL!dc!a};4&D1EAPnoDm>#BMSkM6v=pb9PVZ%^fr66<y^C`c@T6(%47-u$ceQq*-wWe;ydvJ=@%|avVf}gWmcL_uDxwOBI7Wi>E{CE&M3#JqSR(h@Ek>1I~Jh<uzFaoY&rqXSZB2cwnyO-#a+e?43(ltMRNKZ{1z8L?PHnfKL=AEY9wWXoij>dfU_2w{5ByY;!Nsg)4`}o&o$V35u52mllN>gQI9p-kIY67fD8J-LyHN4mLZDUFG>cx9B1@NbOy5(4hj+ImeAls4UE`7?Q@)0saT`8*%G;Rl``QX)B{?ZO5$wBPE8g=$fKs6A*kw8B5<Q{Ytw5WQ5db<CT$ky+Pa9TKYfLb&{fum_3B_BPE!s6&-)hqfZM-M8WY>y<-iZ58*FA+cW=9R(!SLTQnM<1zCjaE2AWq8s#WZFM|%UtBuwIyxggN57U?RDvUUu%W4VrLJj<YBJDK4@1!*p{#|{7rLe!95H6k^6xj-g)#mF_M3l(}ij|+^v-^o1oRHq#*QC6lt1t`BqiWL(R&w9<upo9MdkwJPpA@UbRGE65K^0q8NMD9Ozt<UF;+R9I?!up{+YN~U3C?hG)`t(>`Yxi<#<e4Y$V?()yl_m!NN-D4y*V){jhC2D!q#nt7m@cgo6#;0G<9?uU3u6;6Z6?9Zh&59#auCYVM>=gNdX-dhlQc0t38L`CFr?FMmJl6#=SW&>ijbW?Ma(oqQKuF?!Hq6oHgVajr#fn5bFDn^RzJcr-y{6Z1xcT+@8o%zgeF~RWjQ8EeHU56g?1_pWK`@Ntb9?={k_NqJT8AL-Fzpu|LLndCkl6`w);!HSMyv4;LY~kpwLnJ0J19me)i$YA5`372FewJ{O{Q&2NI+s(v0nfA`v$ae@ogJ9IYahQ3_?rpOG1?NPHp#YcwTKR_530m?zO<Vho6km=QP<{TjSuHFiJKezoV_-54?uZg5`n?eVI{rgQayuFV(INGzTaut%Z1T!MDf)|i^3TXum5)cagb~0An;o4P<**>oJu`u8@Q_4~;PT&0F!+8o{DqpC~04`Q2R7eg1PMjz*YJvZ?`tm-GIHanytBGRT!Sj!6&pN&xEsf$PM9ylA4}1^Y_!qp934>Z8OBrpJt#F<B?h9Ub+Jmfc+wY??Lp1>hSb%_{guiCk<yfQm$65WStbbNM3+-fj+I9`Ku=%Ae-hj+hVzX#nL*{dis5bl$S_3armhC;$#p}&?Iq3FWb|haeUZ^E_@4G)M5g2JP;jnWF;6hkW`nbX4wPR~3KYw<{SmqxeBKX0(MP7H=G3KxQsH0!0A;iibtEA*L3#_ng(?Uv`yRPIIhIA?3Vm@B~S#K(h-53kzaHlH?e}cYT!gbmz4|dad=3KThWlu+>zQ-!LA-StUv-z6hV>Dp{P>3mINzZ}D?ZhLfi~qGicsbVjWX!B?0U^8oyJYl0-tVi_ixO@Stk^et#eZ1hPl|=<N&$?)PGKeVa73ID_~|(jIH|+m+@3u~Uxxawl_tizd2sBq>Ie~qSNM?`{Rj+~BnAE%rsch<x^q#56wW^X-R3V~TeKG`QM{0+sGy^<h8{^tUO$Rp>TmC$k|}vfAs1)*^yR4q0DEVv*o=M_QLu0LfZK)Q@f8`DH<IH0=-ej=l5UoWO&L}F0Ko5dd97?Qq@0S}wz9G*BRlZc($5K{;{(_uaC5$K_)@0T&)y8p!l+rID>tX}cfc_Lp^GKrC(fOF4q?U11e$8iFL7_QxKEmK%5GsL&nUSdENEbh6vQpm#nj*dOfAeMmrA#d6GUxxEVB}L`g~k_55D`?sSWJ0@5ojW-3v8BD))4kSJ0`l6zX+eTr97Bp?zreVaj1)hQZafp2=@Qf!(j58s(aQ6Iej|49;|Eh(_WS{hBa>d_1K@9;{o-OOtmgL`$J#@T4W7ODQgxodD3`aluR7wplxBlsfv-`C>s}=_QuwnWd^i`|`D-bFrB`B+)f9W1CS%nNj>K8)OFa-?F}lhg<C->l5&Q*qosI{s6Ih9S7zoBF0(k^j^<J%k|s#c~oUlj^dPVKkSF2z)9kwQ1%}^!6ZYd2otKs7BQL`jUs`lfZ<FQ03L#|1w7Yuxlb?_)LjgZ(Z$PZE^P&W#57m(JDNlaRc4<bTIO}pWO*c|<!)gKA4{;o`c7KU8wJ7m>E?yMB43laN}K76r8Lx^-``;u_eF#%jL!tn%9fQNK1jAXk>YLHv*{k1>MILi=%hH;5rGQo^36zh`l<T&!2&#!`s;>TwyJ%s!c;ZcR!QGL->-e$3+F7a1RQxYq!C-Hk0brm;x3f69owT1z}sk+&Mdc@&SxNjRh>EH70j`gIf-(BR$C-*%(t8zRFSCll9z^(drr{n5mb#!h3IHjof-2>LeFuU6FAVUKY>WhL3-bY$}r*JATentNe#^<<;%?bthiBMLn_pTEtjsGU;E*;ep4Lv)DOiZVCWz%K;BCl$E&RuvJ$jFk&fdz%rti-vL%r)oG%y>o**m<V`|w-O8Lb_1X5Ke&Y)4H!eS4e84&NWpxa60^ea$|DnV=#2{Zn7vkwer6Y@Q8VuHCNbn30RgrfT&9(YNbMa%|aK1lYjei`=|GEc|phJBfz+jV|)Lr$n7&(BK)k@gJk0sYfj9&;8|L%ivvwEsg{>#;w&h-B`N9#%uV=Md9LQOl7qLI`lN`7Azf1Of8*R_UzMZqzu>)IY5M)(fUDpOm*hO3$R`7{&$YED%0p3O)MR&aQpjJLV;VWT?@POCSKUTrvGuyzJOb@Sq+yTq8zmuvHC6)i;f#8s*hwXJC&=fS#^1BJmG52zy@aMX9EuL<KU|lDg(p;-@VHSFvS+dmsx;h${s6Vvf7<^OT}U$t4-hA7DeD*EpTvTbNpASS2-Z8Sl9@qq3ONbMziN`oFl59=|4@4?uYlt?D`e)#Fs#8(7cK3p1Js;LN;c1<pCdau<*5ME>YT5{*ljDq>)yc53y<8>A-|j$RN4k}j%wMzO|8M2*$8a6sZV@Zgbep&kt~8=;#W$Xe+A;WJY<f!~{7iM4p&OZcA44HdjQ@ph*N%45bZI)PcC*-x{f1MLh}(IcD2?-DF@BRyfzoAGe-PoMpra(838uGN$syydV52+d2W@&5JIX@bVJ$)BCTmToElgZiy*NBtK?jj~{`ahMWW?&=H9J|r>LsN9|Hwh8(LP3MBE$E<8Fc`=mZsWLg_+IX2$&3;iZD6<6CMHg5KpZ;zr7DBGaC!oSQFRZC!G!uvs64FRHD!udbb3>YY5bJ4QZ2GHDa_~b_50$WqHo=!2hqtl}hyKQD0wV636SUE2C1)A<0vUou4_wDH=JQwK87!{P4VkVVV7QhnVR*HVjNt!MU~B=H$#6qSapf?W_$=mYF(@tjv2f=Vv(Fvg@_D$#UBv?WsqowXHE;&G#l%^qtYnBz!hD>{6>SU}5j-}TujAVmbF$qIRR$K__eqR8dy$`dnjvM}?%MtDbKT=h#C1V4PW3rc#vY$n^r5L03$geNNQddixc!9~Ckxw!1OuZY${4*-k)?8lJA-$!iXQoC;1~)AVgTfn8QfE@k3uTt7v|1!Wh9oM38?{UW4i$L#IZ!>sN(igzNmepOGa)Dc<*xvv3@_>Hd*!#y78$;@@7XbR#WE}BH&{{GAG+k4cey9TD_*3v`e9LT@m?U0&woOO<x3)9wn=9vd$9HyCps$jiZ1{OzzR-`wTq%G)HZGsWp(7jx!r4Hdz>He1^E%R1`V|2v=cT1cd~)9A`J%`M#AWEVw)5%#BC3q+=kD=jlv9L2e!9qEVMrh2k3=>=QgO$7ZbQ2(qwgLXsV_Z*n4as^?OyRH$)*1B2M4=Og|%1zQv9UFxQ$gx?g1zNti$NSzaPY}-}c<-DQ*t4@>>!3c9fNN#KFjd+a4&EGjR<3(?jfmNSQy-J3jXl9eu@~twT%va+y=V1T4X5By7`;f0Rd0$GBFXH>jKOv$(ez2BS>f{cP_y7-XvXck(qvWxOMq6)UnV3rjhk>QYwqzIYp6^RBg~ZF1Zt^m*Tx`d>jSKNJ;!pbz{l9$ii5y=!UoHyX#=7t$F&&=Ac4o#2t=b9{%HKBz*^pA-g{58F1sD{(;eyf@Q2)qC*AQU(FP%xb0@?aWG@2hQX@v+cW?%oV@<D2}h?J-P2a<Ilb?lXUsDo1%_jBuH`~vIkG~2N;0O}wzut?V7-uDfCHE#<Vu)SwMThNp}Z@x6K?7QE@79rDjQS1^chQ5^uO&SUB=ih?H;_&Sjuxb-3zJf++>E4rN9dQ+0(Pwo}b}yLBHp2okk@`&Fl=>#%y)g{;Z_m!gCFWjh-)juU=7dAPC1g(wLu>*li?&6MyB_-UA<4nJhLLu#=t4=4f;SVd=o=e~g^CZCFp5&i)%wBRXFGu1hj+w&miYM_R&dF=6Q^^$rHbYh(gNR#id+>EeuO7DQ`?2u1&cY}U=m003aEHf-7Uac-szP8H%&&VFSpD7qyl5{m>dT}z@dT@EPC~@yNSti#;@xkSeu$fWdBEfykA1&f0p9w-w4Fae}zsOs0%Kwv35fDET%lhYf^x3px1=}Y$ngo4GYwS!<*U*z4YU<@UxJS_92Tay{dimB<{{SM~f5keORtVh!>*Zy;qTHJ=(fTHIZbg8Fo3PE}O%Pr+?4Oy?*;}39<_-sup#woSvC|CZ1rTvkZ&G)7-%lKaFK&-^7!YR7SlhJ#mm5o)wYKMs}J-7Dw&aW_K_1;B?_|^Stt$r4c}SDamNb>)j&Y=kxxi3SS5!vebrJaw=X$-1Ib7CH!7^WUS3J61D5ms_{=g_f`8X?Xa=ALML(<QPN;RU~u00U!DMds)778mW%UdUDF=k&2j5M{%`tk?cTJ57*+eZYg5}J@WonAJ;l?_JAORLQ+QPzE7NN3&jY1;e?fv01$_N|ywYlIZ4%Ojrhhq5imAZ^kRwG{d%f&?OS-z2*5J4=z#dqbIZb#oF>=1+v()yChQ{(S&zh5jU}o;4#~|Yy@JwwWmC}bc9ycn}a)57+SbwrjepF_$_-o~>EVKLeA%&M<q67MTMvjBp%v7TVtg?`ts}oCu1AL`wUMCYoG<|i3Q%euc2S5Dxu7cHr*{Cv_V~M3lKpB1o1eC@$^Owhgq*Bz69#MI!bY&VT!pKM@O%Xy6!djF`(vA<y&VSP>!;1~z>@|{oyL>!RqTA8dopDHsxtNKkgr+isJRoT@;xqy9^KG`dJ2yKIzBkIhm&aTljnHqDoUf-FRu)*AM(9D@toxk6C}aLT?f{2%S`!i9u51;qk*dxL|K}QXNZAS>({x{+2yZMY+E>g|A*i7ZEyfKhBhc&y^%JZXdQ!h>bv5T0on5Zwxk?pjBC#4$X7h21U4oPxJD{-;WRB9=A!6{HTr6n`oTE=f{7!lfalzC1v1YsxYB85M<v@;qGiE$^b2H^^H2goA2}27GUdB20+}uh>^!K?6lmq-{ew``+DARaONFtbEERKFu=-_+oQcZoBkVP%WfeV&_cNUsF-KR<=#bXB2HxWm35h+0V#KQhDO7b!_4D>KTdXbBHaRox}OjL4!klakXGBsL`DJq?3P|!t)(`OxJC}P<cGfkUP)=Y3{ItttVHHz4Yg<Gwx7=^^Zw^#W{2J~9Akj7OFiP6!O5#+S#mqyrK=3CC&$e|^%KYg}smi$F)!M#7*1zQ3qOs0_7S^U*Op{bMw?Y2XV2@{xCKewO6)Kh4yB{1kM+gZ1w@mq+At4mIV3%Rr1IPo>7L=2_$@Qe7FEA!=c{{^Z{*XVrGipqUER_p4!WVXL|-o10t+pN|pVEIkK)*q!(@5Tj1xY~h@aRKOo@ToUy$O3J~AZ2AY?j8qK_EC`QT9!k@HtnH)Q<IGoO68vx+5_t8mqdZv@)&yRwTbvCC7&>Rp8s9OkF&(HjCv#2Xyem6k~3{hTJZ#cG8&86?k*Dc?Y<0@5g(ggQ|xTK>km!4M19mA+U83MM2my$ZC9m2VBz({h<U?bM<BI?Xts0P4ex7dQl=oTj@3_JkT$xs?(FkIKW#m@j@#RQl5xTau!AcRGlZrqRByfNf^@%w8{}tD-8*pylu3RqlZhk0oUplfj@%mAEq^ZDMKS>hO<SMWfxx!$=sZTi?EjGa1$OQrte)aCf)+UR<9$2MX{`H^yniVYR-`mM*6>g(yup;f9=abprQS!L{8j$>Y0eyc@fYvQvEWHXA}J`{BNb6i6JP*Y@StRCr9$QbDCWfFR7L%E#1_1iJn5I43pn2m>|io(qED=9X3T$!?esZ-B>`x=>&>tkg&|}OqK!GUaSLrBOl)bcj6Cjw`aS2s?pu8R6t007R|%drJ4=pkiA3B+UK4bB*XP*Gb(V0@H;&@Vcg$O&L%Q9CwKS6*z6D24@4JF>o+-phfOm$dfJN&Vy31>FFW!-OF_)V;u<YtVd$J3H*=VkhQ1`=_c4NF-8Tdf8$<pUXVxRm(XV*#h`iI<yaI2jnd{g%1j%JFmTVyMp)?IP$PVAzvbS|^AOyg=nrTenCgAWibGDM{c4K;c;Ek0Y^m;<q4r*08ar%m~OZ?fTT_HO(BUBHmr&_HjAGaA-G4EBa?4$s6VFyHD~R7<UAhQH_Hm*=K1M&qVUnw2hE=&{hJ<CfAfFdK(`g!`VpsnaWB<EG*y4@l@}(d&Zxp)~K00RUsXFu^s3=ENtCkn<zJB+XLX+93N%xNjysY&Yz+J6`wTUCU&lO(>LM`AIK^KpA>8ziR3OYBnlts7{TwO8;P=KjxTN1LKyoT--`gkBnp^<Np7FusU)tAUpGe2+_C<5Z2E|4tO8Lal@{vR#)_+RE;Op)Y36Fw}$0&dcGXgW#jqOL)R=J8wNq<J^VaGNt#XxWvO%eK!I5#fu-HF_Nv0td>0!ngy3Ry&Id@acF2}(6Q&}pX1N!)1HttzI6bm%3<Q(irg)#*+qW4}If`{%fGw3#B%1b`Rs_HiJ>}$I#*NezFf3b{g#<mj5BQdRoy?UvLxF*tGS1TlVamZ}&ja8D6HkpG0x20cfXZey&ckty0C1rACF1!IO^;FVx-6>O(MfH`&eImj!TfYU62T~luUr|~52R3SQ(L#vd-UYr<%1<f!j@)1mxR?_WHmE+Y%`X)1{GT*k2b{wpef$6gLDf@qk9{2jIXuGx)MVML9b_u%$yhh?xDg}YrrZ+iTwR|>8`6iA#M2(AEf1LduJ^geqJB}SQWF0xL%}=l6DqePu6}z)n7_;5H7eOcn1qjEkGOU+nC1;w_+69cpKjie&rh3wvTbFARM7#+xeuqYU$XJqU;8@@0Hp(p9DOz$|0nk18scI0}HW@klSrcEGW(|+p;_Jkf(CvzLG;iTB}#|erur#Q*6NsP4E|0QtCp=5q^#D$&~*9l*3w;#GEToe?JB1sFM0}<|i0&?s;x0)9#ZWGfTt5IvbuT^Mw+L{M4_E{_YIubW#3JcDr)M(+<z!zuV@=U{6AiwLzo&J&+!%j{vD{NPr(>WV&11D04RnE+93f%S93thf&$;exl-j6-s>U`!9y8O(_kjvc^NKiC6ywyb`S9g}&pCb{LUQRKec2q59jTOosBpuY(X*aC8HiMV?-V&Z5sUNeyOU>6-QXRyO}z(_Gjo7KTP&v@WYnlVU00=vQXrBi;10Oa|K6Q>OB?$-wTDyOrd!KJ9Ty?=1eqG<N<9+6Pa$QC)|_%gn-PHXt*PtmdlxyKyJ3T#h+86IkOz$^sqOqj3pFXN0Gd{V2e77YSV@+X1t-<imtLp~{6sq*eL>MB?mb)7!{wh$XNI9s~fV=%JSGts|JHcRj6H9i;qd{Io|?dk9j))I8Hfiwg6|qR1N*(83D~IhYm4LXIpB0y|~hi=k>+@c8NmZ{*s6QcJFc1-njxt#n8T$o7L!gCZfOz)?q%SyT73zaG*RI9r+h>*q*&-CMDr;Tz4b^I95?IfeswG{>d<2sg~3#Uo2TN1D(lFVD?uRFi2{k=|Jgf<1XcBfesuSe_X`YcR+|_7F%QNv@U8s(`qFMY*e*%d87>lZTgru#Wg8?BP7KGG<$T)8yIk+FfAZEQ(^WN`$|$M0>@C9wGq~CSvXVgSshKj_O%&^BFH2s9h-o2^Z7d>8XQTiTdm3d`Hn_D|49;(5p7AyMAwBgH=@OfyP?<Cr=otfKs~2M)M&Ur`6(ufe|otd06*<m0dpJtlQyY@Xj|L;n0l2O;AWY-()Wg&mlf|flPb?#ovDREe<pwG*vey^E)tzL-{y%h?Vj<vVmf&`~4sXaM{iqUB+CLuW@RoA~@MX1r3r#$X*G*K=Vv122*&RHGNpNK#Oh?1Jg!*42hxnJD=_V@{)C?!=Gf^$Nm-yeBVoEWWRV5jSnwL>W+8?Kqc5bQ>F{Q)wb=P)P(=wWpy`kvr&IVkU6d!UMD<|h?=Ubp~S+lKBF(QVz_WsP(N)HrveP8rJy0dN>0+s_0VtA;adAa1P*_vMiK43l=F-4W88hgpQnG~c%W<b5IC6UX*wW`)dI%Qy#}w$!0B2(_}Y_|R&zJZh>%x1ZVl0uh!5*AlC}SAYNfU;_*>-Werz^NHciz*`ZN(|Gi_?}_sjQx;m2;r^h2$$Og`^SVHHtHVfd_2B+?KYG?jt16jj%rwqY@spJrI0H>IyL#in*dQDT34NGDxr5Dwo99HvIfAd6O>lwjQKY$>26%#Qcrn8h&0wJ<rYx7Ql9M^L6twRis}PE!}#Wl9AZbWlnW;>5J#4yL7N9G)Mb&vl$~d#Gur+A$x*+UN7A6e+829n*4v>YB>s>uk9Ov|D6RYn<wRLv{D6y>D7PO#`A1e*v?Darcj<?t5G(pMEx)Rw1%0_*?xHeP&1=wFjYk%Sb<ncI%))LJLSxk+Xlyu$$zip>r?%y=_265Np(>t}TR8Y5w!2ST?*!Jx8^zM^j#{8o3Z1cdns6Gx@*fph|4;MK(`84D$Q=a5N+V8k|hF?et9zO~e__JV!AOrT*W4l5)Ces4|EhC9Cl7kJv|TmgutxdM|NW<x3dv9*>pWMNMseaQMWcFr4x?|BgGM;PVcah`kUpPJEo#TLRL@5k+LI)Tpc5)rmHBps?Md`-a#aA~s8SQ9Ry793eA`qPS|_$)yT)P?MfGLbA;HS!9~_%+J;jwV%4j!>p;4npjxFGq?1cjextg8~#hyMHgkzT~$@YDD&m<pAd7Wvv!X!O<)9q-RkDb;*#ko^9c7nd>07~Y!MQKnjrTmC<r19DG%=Nuhz{%YB=wQxP*mAbUSwKI%Mn5&v0h)P|xDUrp08ASdz|aVEECXRHGSk1v$kS845-0Em}M&6|?$J*o-qL-dZ{PA2S_0RW<-;uU{dI9E)Q#y8h_Su7x#+$tT^@OL%?A%e<paf3f1SUYLSLQFtMD;IQce8**IP-cJAdjnK)+F%S+e<f#gQc8FfTuC1G5X`TvD<#m(fH@MZA`Rk@y)7$dD%CpmtTMAJP{2$2H<+ie28Rs@+okUpb7J3E$c-s~5sfq+NtM_E?$uYKhwJ8fs@zD)O_?&fym^;6iyTG()^IU!>i3s{VxDIcGArFEt?`HX+PrW8DUTT);H!wG)A7LfBF5--Kx%@ouemb9al3x)%G87#a2^=`cKM|BAfTuBy#>Y~r`oHV#ggn5ieDqC&?iQ+bq<Sv7aAiUZ^H<JMs7T3P$<t8T(2|Tu(`lQyu=IS5=H<mngZu(0liLUtE~&0pkkb?9HWsigNb#>5B^ryRuJ4fbC*!9X{ukA8+JkL#hH@%}#c`&!2q^Q<Gy5&E;FnO7I=y7@H%kxvU8m1F%rvi<tK~ujjSZNpYO6r7JjhzUw?^rpo}Pwou+86s9_cq9Vg6<x$3MG)i{JO??^j#ez$QCLuvjyuui$U9_br&eY=3(9dg29G+IHa4?La7dqni%q{ta-?I{j0Ng0`vq-{y;aJD&ZE$Xd>+q6nIaC!3($JBPo!ushq(r}0bgP@`?7I5p4K(5McKmG9j+5rJf-47XgHFltylu=K_pkCmI$%}wQdvGu>dLe`XJnIvSjKMF>YQgG7*4QHl@tgHhJjwOYlcd88dbwbO6jr)+gP|+izQT_yf=tUt5vX?iU<{V<xdGw73;nz51I6b52p7c~go0MtV`$v;oa&-94o;cEO`*gH^s1{aiHhJ*SwWZD9lSxI#cPN4MEhK6^n@`Zb<43wbYiI0@*?dZnaL5_WJjgV8Gh?Kk{|_111ueoo7urkoS+i#_RC1uA`pbB{L97UT_e?2sbTvR|{O_J)S@61UfEGh|h-H7uWrdVY%&Itq7(U*uR=9{Gai#__6(a2X51@WhwnUrkDQIUD6d?1t1TH})g)2U(r2TpFPiQ?y!cRt)ye!*As;sysC17Vo$uG^GXdP0}k!R`L$|}!@bxB*!is}4}Iw2^7ENHWJT-EQ!j-S)ZQA}#~lQzXEzQn!}jF9(^hJB`oci1ANBi)+6h-z)!4eyk10BEN{X+3SRNxirQJaGsVCh}lYQC|x1|05o-bZqPcP~b30^<`@Fh+@&bR%Kj-yW~oTe=!&GyocfGiLwhPDGTQSb0LZhLrA|WuzyiHqSrv88CsSmf}omc7?RsQcHJziBVK;KSf<94KLjf{JVS<2HzJlE?WN%;y@Mjd6{@j>RiDOi?n*ef=N&-#ErGaI&=2ZBbp(4^=1jb2%Vp)5GgDdmr9)_Dsym1Q?hy?-z)bqP-5L)8Z*E$`Rnf!yVh{B<f?vuE1&sy+b&CR17sFyYB>ejzawCEqFETdHH~JB2x$h$N`yuD3JW=e}ZX+%fZ}V4|Wa8!fyVkqWZppKA6W*<qqZ<4i0OWU6*Va~*9><W`E3klynOPWJI(5#MGU8jTNIoY}UUk{d(v=LC_nsz0@PC~(FE*n){6V#KJ7d00LUvp{<L)0twlc36#mEYPWX$54OxsJxrr!GSo)iFf^bh^~5%YfMbM(|6dLGH;;OkJP8Dicj9^z;WAk+jmIRa3mhODn3Xc<^zt9B?V14$HojhkUE)`a3}ys%q*?=pTcq9oEFiFf(NFDY#Qa0aR`$E?Nm>V*v-U+h252wx<m(mdlSXeRk~*2oBjMVjPjK3HM~CugCSRw~wD`6=WReGZ>qSUqz?-0-*&W%?f^xtjcS^Tje@7rlX~@c)|@4u8by@ZlV%kgd<v!}yYsQ&Uzzd?VL{|1rg>yAsEV&z=z`3INd9;F`m(W5ihY14fuxh^z9Tsr|xf-e7YTk@|DSd9AtCUpsx5@D3!*p_0U6qtxUK%!_>w^L_!d?Q(bqhkD*o7KzmO*uWsWkcQzz&ZKR-RE0|*`vPzLZSE~gt5G$V-+O8g{gzy1PCH+=d2%K~eWKvalxIYpq%qszE8`h)_{_9aW}lA{(}$Q@c90wCfRPxkb`RB&gQ2IoV+qtR1>f%opUN_`GAz-Ror{|`D5tWku%OF@>>l4X>FTY#`Z84~^jSYQ?-$0Nraw6(^V0eJdCbgDh0=<$^_w{IMu5(M`D9#di*K;BoSnhoiPFto(C@&G3qD1N<NjS$HL&b-hk*vB)9OVC-`Td>+wA^cyPw^oO=w#d5=$IKnFIPH<+~-L<z}}b>gV-ri`Bb>E&5|!p<ctP3+nKV!8I`7ywf9Jlil51+-TCn5JXl$Q;nxiLm`xu0cd--9Cw<&@|sH+Y_+S{gsYLES9X628)k!}t5d~o%ppVzUu2cOajVN&yKV<b5(B-ap_nF-zGD|@r!)k+h4DC_SUb~{QQS<@<~nHsNS3S=(ovFZlESbxMSYXfwZ`6}WUjU-|4C;ybg4CEq1oj<%{j5aoqe5wpQ!KE#stVkMG+sI$u9zbDi`?Ai8|v}G|I4CPN^uD3}UcK15*5A4>HpnEong%FmuS)@=OsH-Eq-Z6+-P^wib;?)+ztKf06F$JF2vImgQh_1y~0dm}s4_q7x@P5=yoSHBmHNTPZYMf$oo1YZEK2n&1x8X>3r!Fcr*DQcKG$1_#*-9e(p~0Lv#yGG!U&7>k*^Q|0GYPZGYR0PD^mH1eb3`zyAIqNIdh#LPFaQbz(MbonR?mdfvKD%TUn>|vMR#43xWVCeq~YUYl3Z4~oC;(g4l$#8OWG$x~HKdpF97n?Wl<b8AT>YFmsF3*Mdp()zP9sYHlN^&LX3~pi+n=d`e^TyD8tpj?eN?{Z-T85b9ue>cddkKfV5?fc!j5Rc;Gj&(2p?X~2XGu@N6)PYy!jqf8%GFF)(uUV|JPlwUB}zCOL}MXrna4vAM89C@urRMSq_+suAGfUT2d0_qwUb1~usT0t-L}`r+Q~sk&0#urcA@GXN>r^C*f0**Ry_~wT&24|vDkjIwgSyh1~ShQ9O(3QG;~*Fn|rXMacaYD2T@_%aGlRM=fUG~z+qLJ(18(Z&>n`sCFx;&8B0YlKHfA$&=D|}>|mZ<P%t_<h;@cCLOrZao3PS7f4tO~d1Ru1#`@N%^Nl^^6i4m;k-DGHz<aAd%RPFgkBDd?Uf2?a`m7}9IQsg@w6p-&kX0pEM(;rO^*rCc_DM@XSKp}l?lG2gjR>Pt*8(qh(-vCExoPk^D!v^$3)SyF{vIqAaWhoF0(Y?rs)z(*RHuX%IiJHKS~Y_t*M!DEM-7ZaWA-D9eCe2`{c2hbZR9%iU+RGYxCQYnL@6YBof8_ygY`yrw$SpT#up2|7Oes|Lwndk{HB{Bzl-d0qt}ce95%DNU2ZjPw?{Rue_(0T6LpTM_o@;)hQR&3@Hr@>{#5DOSMTCte#sqxv+NY&z~vAOjo<;+fF}9n#rI!|^9J{DJ{ps=&;WPsJS7?-G^oL_n2j32Zmkn|6PmLiAC&;CMbEKc2kO`Sfj09FZ7bON*!V^*j!gpPe!Ep`m&wGoI^XlPkq0IGi3tdU*6bq2DI}{b0LHSigMvG7`LB$)C4E7zvp4f;LeAj!1Q!#i;*H(4O<|82M}0-?V@w*lBUZoEh}0O|00vT16s2P7KY<5&)IGK3U#SUzssfrGsgiWB7TwZKK?D17ti}^zHEHZW0FqZEKf~_3coJCEd1sEdsn5$=h=E|+UVV?<g@6Pg(|+&0Xbq~q{+NbR<<*+d?@*}2?X;4Hk@pRNp1mzTbEB0V8vbvga(Sp+n)aPgvCd_d&UU73n>eGzEHxEbGu458Z1}@rR#dA2Rcf(*GNnJCrxW{Sg3X7zi!rpAJNm9Dbl&ra`)og{x1ygs?iBjT7apOd?bB=hQl*;hkopJMgK#^G^31{gH+-I^A5G@3q6ZtB!><L_Hbq;HJIwHz&~Bwle6<}2ST2AYByl1@#HR_~$G{KJgob)Qmv^ff7?MCR@Z$I=rUkpoz+*vo(nD3Aft{!(as6g%|B$n*Cu*M}vsR01!IbU}@wWHU>kK&!n)Wk2rIf}HJEGZKnzJ-xM?!^`N_vBqcHzE<7}G3fh-Ms@xuZjPs=^OzcT`y{<Dt9WGxSSL4p4iNM<;ng8&%+ioa$7+jcMU(YK#IV1yvAF&5_<SdMvbeT3E79Gm3kqS!SM}oZsS_M-UMID~6gP7fUp&|JLQu2A^Cw-`YQT7wD$p1?c%7%$nQkVN^x5^`UVl7kj)S4ix>Pz})Vg*Q_9e2sgRv%&)at5Mr9!^Z^(Ub-Z3D35RF}{fss>$yeVUelh6fikEX9KO7e>w|EbMgnE>J1K25yn<%@M(pG6@@wW3+{A2etD?HB2@vH6a1ni2Mjf01M6uj5By{jXY&RyE&PU^pO!S$zfN`&e%t$`r>3ky7<iY>MM`Sl(WX(2G7&T;&Rr8`k*;VP9=g0W~b{SGF@4xus|dwF4-<Txp(O<y&7dY@l!oPngBg`;m|i)4gbw3nb`YM5Y`dvlq4bf1W>g^Ofvi;jh>k8^=;bDw>DhACEnj)r1xm41VRm6oG(a*>pLr)#HceQ(iuXo`%0d25r<n~|qyhH->;YK~r*aAtXShjD>-U6f|4l7?PhX?%y9QH5`Le`<rylVhifd2WiPl#P6fWqW*feNcjlR)@f7T5?`uu90tdi=KjAqkC|1c#3~ln1-c;l!$<Qj)a+oTX=z$kYcBGZhK{il!S(RT&QMhfr5sBQ<su}jE--Ie1T(BZ-lvVfpbxVL|>Ufj)Ik3Pk)GTYK@S1fTxn5bcdyHba!cOr%Q*5e3OJ!oR^G?e|c52g@=5Ajfhu}jd-zuDS%p@Z;Gsla(Q}fb#Zb_i+^;AZGNbYU|ElrYk_#3il1Sei0cxbf(0>kfZ-Dqf^Hm-fKEayeVz?Aew-oVd0HOye?uB_fG;19fO!=!eYPGIfpHr|f|VeYdoC5peqkG!fHNVieoPRMfVdM~eA5`6eq$JCdx{ddf$$yGeKQp|epC{=f*dAsfS)}}dtxY@e~%(NeMS;gf8rGfg0v{VfYl=Ze%Ko5gRvR-e?S@^gZLFAg6bE;fxH_Vf6W_teZd&Ce+3zoeoGh8eGPxD3KxN_1QdbD1f+?Qa&(1nXmE6WWo>waVT5UNo=KZ@NrjGthL?9-n~#ZdxQ$t;ieihDqoi|Xg=><6m|aqeX3vRkdZUYbf}(<ZmUoPniiMq<k7S@?r($@4TcfR(vZrr(mSKr$QedE~XN9a&m{x3Vf1;OFXPks+ZDopdRxGxZNReuego}k=b8>f(a*tYBj)0z}q;YBFlXZJ$m6?8Fp`ePNqj`dZWMgh^n{-!+e05)(Zj+3MW^!bFf~%ILmWeu&dVztAhkJ#BgO{0(p?8PQZ=h&wI)0svbbfb(fnC#9wvedKk3x!gcX@`Ug>`amk7#{=Y@x@0maJBipnim_dUA|yl#Eq=W<-6HxNwb3eWR9vWMY+RU~QQzqHNK;o=IqnYG-zWVT)&amYAl5o0FftbcT9lqcxXotgdlUUHK#KeV-|pg2XLLes&`tf}<(^eR~)NgmN4Med8psd_Ex2e}OBlfIb^DepMPOe(fMAdPXQNh5SS_dm%FbdwCbnfEy{{fe#!)gqSY<czPcMgF_w*e;py>gvl7ufs`}peT^!nfY&AffNUFRf4(BYfKDFoe|ar2e!?!6fmbo>ey1t=gVP_Pe_0^Hg7qR}f>0l#fM*yVe|R8+f!Z27f(a$Ae(xAjfOs7Yd_WyYgu4_@fa^Fff=e7Ifb=f^e1I$3eHtixfK)hBf$tOUex@EofQ=k1d?Fn7e{3BTe##q3e;OGpgR3J6ef&$Xf9Msofh!(^e{Uptg4iblfE^w%gC`>BeB}{Gfj%?0e9I(LfEp4LeZCuYeTWu|fio9FfVB^2eRLL~eWw`$eE}UdehVHdeaauqf|V{Tfjut&fa@Y@e7G*aer-8afv_sPfKD0Wf=U#`eDyWSgTyNad@LVYffXMgebOKug54l1gee;>fD1PMfo&nQej^k8f&?T^gr6aVg%cN<es>n@fcg|ye}Wo9fg>8Le;paYg54YpenJ<sfBqM6e7qI6efJi1fqx$#g5Dk9eajkZf+iaAeF+(!f#o3mhU*jxfxQ<1e_;{ogIN++f0h?zg-a!Pewh{3fAka8e!L+ffngMhf3p?If5Q|8fDjlFeV-Vaf2<o(frJ=Ee(@iJe@idlfp{Q!f};?OfBhEIfL|3MgQ6FHe~1)Xe;*f+d&dzVeTElKg2f>}dP5MofDjQXfTTNnf)EpKgFF;xfW8o5f<7tEh5Qpef0!NDevcObe?1V5fgKp8g0mH&fX)_Wdzl`keDM{MenJ+RfF={$eLxVEfxr}!eSjd!f!`X-eQhTvfwUX4dSw+?futfmf2J4}eHa;QfY2P)e0v&yg6ketem)s-e_$7Vf3X$we;yfgf-e@7fua^VfJPb^f>aaAeQ+8Rfs-AjenS<|f@2zue@q!AguxU$e$XQWeCQV|fV&jff<YG<e(Dhqei0EDgx)3Zda@mfe>o9@d^8x+een*re(xC1f8G(me`yxbfGZKFfFcjneSjPWgV+yEeJv6+fxQ*`fZY}tf$|cvdwCm>dpi};f@u@_fW{Qne-0mffO`|zdV?YmdVv^GgRv#!e{&T{f@2l|fPop2fkGR_f5#CgfWaHPg9aL2eqI&hf~pW+hBp`Le`F8ofu<7Oe6taofI<~if4mhFfyox*fnyw8d>{@2eVri*eQOh0e;Fa5fI2Tre8U$GekB%UglrYgd~FeQf!Z34f4>y;dJ7mff5H{FfhrmddwmraeO()5fFTsvdHEYdfV&Tsgvk}0f<iTbd_WLrdxjB%e>D+^hRPDyfma(TgQ_M&drKwPd2=2vcyt#8cSjPLc}x?Le6$nIf0+@Ufs7RHf!q{|f)x{Pg0dNHft48$fHM?!e$*NqeJ&oldi5EYc}f?ZdT$vrefAbNe+>_Te-sYJey|T=efkiad^Qu#d{q(rd`AsNezgomf8h<Rf7=jCf1(n5eV7rWd_xc&d@~q!e{&XIfIk-hePb5QgWeZ_eWDqleVZ9$g5o8veF#vPgCj6viFH7whlMI}dk%8%B3^UEBPw%xC24XAC%thJDOhlRE4*zlEY511D%fX`DCK0$C#howDTQP!DyL<yDxGDwDrscnDO6*^C}LyOD3@b(DSl%eDpX^PDlucHDiC8YD!gJfC?H}JCZS<aCE#HQCp2QOD2rkJC~RQkCnaF(Coy3KD(+#hEB;+aCZSpdBSTnSBNSC-BfV4aB!5&5CJ9$!CSgw;AGv~30)K#;0V06901tq90HK2C0ssI2')
lex=dictionary('PEJO:cCfgFJ TRJ:OMfgY ZFSTd:bgWNOf EFCgTd:CfgDQfcOf POA:cJgU POJ:cJfgY TFBg:OfFBfgU NFOg:IfFJfgU FG:GYGga FDP:GYQgK JW:gYR YTP:bOgK QP:Lc C:Q J:F OA:JA SFDPEOg:NfFQgKCJfA YFMPCFL:ObfFZcQfgDH QRJCFT:LMfFQfgDO WPRPZP:RcMcbgK DPCPRJT:XcQcMfgFO DPCPRJTd:XcQcMfgFOf RABPTAFT:MABgKOcGFO gIcL:GATgSH gIcLA:GATSHgU RUSSLPDP:MgPNNHcQc JOTFROFTA:YJOWMJgWOA QPNPaJ:LgKIcVY NFOdZF:IfgDJbS BPMdZF:BgKZbS CSFDP:ENfFQgK SLPMdLP:NHgKZHc CRFNg:QMfgDIfc SFKYAS:NfFGObfgUN SLAIAM:NHATgUZ SEFMATd:dCfgDZcOf EFMATd:CfgDZcOf LPDEA:HcXCgU IEFSd:dCfgDNf QPTPNU:LcOcIgP QPYFNU:LcObfFIgP TPMdLP:OgKZHc UHF:PegW YTPBc:bOgKBS MfBMf:ZfPBZfgP OJYFDP:JfFObfFQgK CSFDEA:ENfFXCgU FaG:GYVga EFSgTd:CfgDNfcOf ERUIdg:CMPdGgGA EPBRP:CcBMgK EPBRPF:CgKBMcGY TRJEXATd:OMfgFONcOf WPRPZAg:RcMgKbcGA WPYFTSg:RgKObfFONc RUSSLJK:MgPNNHfFG DPCPRf:XcQcMfgP LPNQdfTFR:HcIfLGgGPOWM IERACSTCUKTF:TCMgUNOQPGOfF JDRA:YXMgU JDRU:FXMgP JOTFROFT:YJOWMJgWO OFKRPSFTd:JfFGMcNfgDOf QRJNFR:LMfFIfgDM CPQRPS:QcLMgKN QRPSOUMSg:LMcNJgPZNfc QUTFZFSTCJF:LPOfFbgWNOQfFGY LJMPBAKT:HfFZcBgUGO LJMPBAKTA:HfFZcBgUGOA IAOJNAFT:TcJfFIgUGFO QJTPO:LfFOgKJ JEFf:FCfgDGP ACTPRU:gUEOcMP IPCUT:TcQgPO EFOJS:CfFJfgFN SJOTFIA:NfgFJOWTA LPNQdfTFRF:HcIfLGgGPOWMfF NAMFOdLJK:IgUZfFJHfFG NAMFOdLAg:IgUZfFJHcGA YJTATd:ObfFOgUOf QPHAMPCATd:LcegUZcQcOf QPHAMUKSTA:LcegUZPNOA SCJEAOJg:NQfFCgUJfFGA CYFRA:EObfFMgU OJLPDEA:JfFHcXCgU NFEMFOOP:IfgDCZfFJJc SPCSFN:NcENfgDI IAYFN:TAObfgDI LALPK:HAHgKG LALAg:HAHgUGA LALJF:HAHfgFGY QPRA:LcMgU LPOFYOP:HcJfgDbJc EACAK:CAQgUG EPNPK:CcIgKG OAIAE:JATgUO COJNAOJF:QJfFIgUJfFGY QRPTJCOJL:LMcOfgFQJfFH QRJBMJHAFTSg:LMfFBZfFegUGFONc PTLRPK:cOHMgKG IALRPK:TAHMgKG PLOP:cHJgK OAYATd:JAObfgUOf OPCUf:JgKQPGP SPWRAOJTd:NcRMAJfgFOf IADRUIJTd:TcXMPdgFOf NFOf:IfFJfgP NUIcLA:IgPTSHA URPCFOd:gPMcQfFJf IAEAOJF:TACgUJfFGY CcQPMOFOP:QgSLcZJfFJc QPRAHFOJF:LcMAegWJfFGY LPOFX:HcJfgDON HJIOJ:egSdJfY IEPRPCdF:TCcMgKQGGY eOFRDJg:WJgWMXfFGA PRUHJF:cMgPeSGY IALPOYJMJSd:TAHgKJObfFZfFNf BFDJ:BfFXfgY QRcDAK:LMgSXcG PDPOd:cXgKJf CPEA:QcCgU IFNMg:dFIZfgU SPMOXF:NgKZJONS MUOA:ZPJgU gRLP:gGAMHc SCFTJT:NQfgDOfFO EPHEd:CgKbOf SOFD:NfJfgDH QAEAFT:LgUCcGFO PLOPN:cHJgKI TFQMP:OfFLZgK WPMPEOP:RgKZcCJc IJNA:dFIgU CFSOA:QfFNJgU UMJXA:gPZfFONA QPFIE:LgKGFNO SANPMGT:NcIcZfgaO RFLA:MfFHgU XCFTc:ONQfFOgS QPfT:LcgGPO NPMPLP:IcZcHgK gBMPLP:gGABZcHc BPMdZPK:BcZbgKG SJOJK:NfgFJfFG IFMGOcK:dFZfgaJSG CTPRPK:EOcMgKG TRFTJK:OMfgDOfFG QPSMFEOJK:LcNZfgDCJfFG TcSgYA:OgSNfcObfc YASPC:ObfANgKE NJOUT:IfFJgPO SFLUOE:NfFHgPJO NAMdYJL:IgUZObfFH EFCPYLA:CfgDQcObfHA HJIOd:egSdJf SYASTdF:VgUNOfGGY MfBPCd:ZfPBgKEf SFREXF:NfgDMONS STRAOF:NOMAJfgD RPSSJJ:McNfNfgFY NPSLCA:IcNHQgU QFTFRBURD:LfFOfFMBgPMH HGMTcK:egKZOSG ZGQPT:bgKLcO XAQMg:ONgULZfc JSLUSSTCFOOcK:YNHgPNNOQfFJJSG')

if __name__=='__main__':
    try:
        with open(0,'rb',closefd=False) as stdin:
            text=input('> ') if stdin.isatty() else stdin.read().decode('utf8')
        print(save(speak(text)))
    except (ValueError,EOFError) as error:
        raise SystemExit(str(error) or 'Введите текст')
