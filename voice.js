const $=id=>document.getElementById(id)
const voices=[
 ['25k','Python'],['79k','Python'],['100k','Python'],
 ['500k','Python'],['2m','Lite Neural'],['10m','Denis']
]
const rateFor=key=>['100k','2m','10m'].includes(key)?22050:16000
const art=$('art')
for(let i=0;i<70;i++){
 const h=3+Math.pow(Math.sin(i*Math.PI/70),.75)*(12+55*Math.pow(Math.sin(i*.155),2))*(.8+.2*Math.sin(i*2.7))
 art.innerHTML+='<path stroke="hsl('+(257-i*.62)+' 78% '+(54+i*.24)+'%)" stroke-width="4" stroke-linecap="round" d="M'+(3+i*6)+' '+(75-h)+'v'+2*h+'"/>'
}
let ctx,source,worker,busy=false,active,url,cache
const btn=$('speak'),input=$('phrase')
function unlock(){
 ctx??=new AudioContext()
 return ctx.resume()
}
function reset(){
 const last=active
 if(active){active.classList.remove('active');active.querySelector('button').textContent='▶'}
 active=null
 if(last)translateRow(last,Number(last.dataset.index))
 btn.textContent=t('speak')
 busy=false
}
let job=0
function stop(){
 job++
 if(busy){worker?.terminate();worker=null;msg('stopped')}
 if(source){source.onended=null;source.stop();source=null}
 reset()
}
function play(buffer){
 source=ctx.createBufferSource()
 source.buffer=buffer
 source.playbackRate.value=active?1:Number($('speed').value)
 source.connect(ctx.destination)
 source.onended=()=>{source=null;reset()}
 source.start()
}
function wav(pcm,rate){
 const h=new DataView(new ArrayBuffer(44))
 function str(i,t){for(const c of t)h.setUint8(i++,c.charCodeAt(0))}
 str(0,'RIFF');str(8,'WAVEfmt ');str(36,'data')
 for(const [i,n] of [[4,36+pcm.length],[16,16],[24,rate],[28,rate*2],[40,pcm.length]])h.setUint32(i,n,true)
 for(const [i,n] of [[20,1],[22,1],[32,2],[34,16]])h.setUint16(i,n,true)
 return new Blob([h,pcm],{type:'audio/wav'})
}
function fail(){
 stop();msg('failed')
}
function render(bytes,key){
 busy=false
 const rate=rateFor(key)
 const samples=new Int16Array(bytes.buffer,bytes.byteOffset,bytes.length/2)
 const buffer=ctx.createBuffer(1,samples.length,rate)
 const out=buffer.getChannelData(0)
 for(let i=0;i<out.length;i++)out[i]=samples[i]/32768
 if(url)URL.revokeObjectURL(url)
 url=URL.createObjectURL(wav(bytes,rate))
 Object.assign($('save'),{hidden:false,href:url,download:'small-tts-ru-'+key+'.wav'})
 msg('ready',buffer.duration)
 btn.textContent=t('stop')
 play(buffer)
}
btn.onclick=()=>{
 const halt=busy||source&&!active
 stop()
 if(halt)return
 const text=input.value.trim(),key=$('model').value
 if(!/[а-яё0-9]/i.test(text)){msg('invalid');input.focus();return}
 unlock().catch(fail)
 if(cache?.text===text&&cache.key===key){render(cache.bytes,key);return}
 busy=true
 btn.textContent=t('cancel')
 msg('preparing')
 worker??=new Worker('synth.js?v=8')
 worker.onerror=fail
 worker.onmessage=({data})=>{
   if(typeof data==='string')return msg(data)
   if(data.error)return fail()
   cache={text,key,bytes:data}
   render(data,key)
 }
 worker.postMessage({text,key})
}
$('speed').onchange=()=>{if(source&&!active)source.playbackRate.value=Number($('speed').value)}
function update(){
 stop()
 $('count').textContent=input.value.length+' / 240'
 $('save').hidden=true
 msg(worker?'private':'intro')
}
input.oninput=$('model').onchange=update
input.onkeydown=e=>{if(e.ctrlKey&&e.key==='Enter')btn.click()}
update()
voices.forEach(([key],i)=>{
 $('model').add(new Option(key,key))
 const path=key==='2m'?'ru/lite/voice.wav':'ru/'+key+'/question.wav'
 const row=document.createElement('div')
 row.className='row'
 row.dataset.index=i
 row.innerHTML='<button>▶</button><b></b><small></small><svg aria-hidden="true" viewBox="0 0 480 40" preserveAspectRatio="none"></svg><time>…</time>'
 $('list').append(row)
 const button=row.querySelector('button')
 const recording=fetch(path).then(r=>{if(!r.ok)throw Error();return r.arrayBuffer()}).then(data=>{
   const samples=new Int16Array(data,44)
   const step=Math.floor(samples.length/120)
   let d=''
   for(let x=0;x<120;x++){
     let h=0
     for(let j=x*step;j<(x+1)*step;j++)h=Math.max(h,Math.abs(samples[j]))
     h=Math.max(.6,18*Math.sqrt(h/32768))
     d+='M'+(x*4+2)+' '+(20-h)+'v'+(2*h)
   }
   row.querySelector('svg').innerHTML='<path d="'+d+'" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/>'
   row.dataset.duration=samples.length/new DataView(data).getUint32(24,true)
   translateRow(row,i)
   return data
 }).catch(()=>{row.dataset.error='1';translateRow(row,i)})
 button.onclick=async()=>{
   const halt=active===row
   stop()
   if(halt)return
   const token=job
   active=row;translateRow(row,i);row.classList.add('active');button.textContent='■'
   try{
     await unlock()
     const buffer=await ctx.decodeAudioData((await recording).slice(0))
     if(token===job)play(buffer)
   }catch{if(token===job){stop();msg('sampleError')}}
 }
})

initLanguage()
