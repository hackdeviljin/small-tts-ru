vowels = 'аоуыэиеёюя'
consonants = dict(zip('бвгджзйклмнпрстфхцчшщ','b v ɡ d ʒ z j k ɭ m n p r s t f x ts tʃʲ ʃ ɕ'.split()))
devoice = dict(zip('бвгджз','пфктшс'))
def read(word):
    if word in lex: return lex[word]
    stress = word.find('́')-1
    w = word.replace('́','').replace('ться','ца').replace('тся','ца')
    indices = [i for i,c in enumerate(w) if c in vowels]
    if stress<0:
        stress = w.find('ё') if 'ё' in w else indices[max(0,len(indices)-2)] if indices else -1
    out = ''
    for i,c in enumerate(w):
        prev = w[i-1] if i else ' '
        nxt = w[i+1:i+2] or ' '
        if c in vowels:
            if c in 'еёюя' and prev in vowels+' ъь': out += 'j'
            v = ('ɑouyɛieɵuɑ' if i==stress else 'aʌuyɛɪiɵui')[vowels.index(c)]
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


