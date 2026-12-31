const $=id=>document.getElementById(id)
const voices=[
 ['25k','25 КБ','Python'],['32k','32 КБ','Python'],['79k','79 КБ','Python'],
 ['100k','100 КБ','Python'],['500k','500 КБ','Python'],
 ['lite/small','500 КБ','Lite'],['lite/voice','2 МБ','Lite Neural'],
 ['10m','10 МБ','Денис'],['54m','54 МБ','Денис'],['64m','64 МБ','Денис']
]
const art=$('art')
for(let i=0;i<70;i++){
 const h=3+Math.pow(Math.sin(i*Math.PI/70),.75)*(12+55*Math.pow(Math.sin(i*.155),2))*(.8+.2*Math.sin(i*2.7))
 art.innerHTML+='<path stroke="hsl('+(257-i*.62)+' 78% '+(54+i*.24)+'%)" stroke-width="4" stroke-linecap="round" d="M'+(3+i*6)+' '+(75-h)+'v'+2*h+'"/>'
}
let ctx,source,worker,busy=false,active,url,cache
const btn=$('speak'),input=$('phrase'),msg=t=>$('status').textContent=t
function unlock(){
 ctx??=new AudioContext()
 return ctx.resume()
}
function reset(){
 if(active){active.classList.remove('active');active.querySelector('button').textContent='▶'}
 active=null
 btn.textContent='▶ Озвучить'
 busy=false
}
let job=0
function stop(){
 job++
 if(busy){worker?.terminate();worker=null;msg('Синтез остановлен.')}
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
 stop();msg('Не удалось запустить синтез. Проверьте подключение и повторите попытку.')
}
function render(bytes,key){
 busy=false
 const rate=key==='100k'?22050:16000
 const samples=new Int16Array(bytes.buffer,bytes.byteOffset,bytes.length/2)
 const buffer=ctx.createBuffer(1,samples.length,rate)
 const out=buffer.getChannelData(0)
 for(let i=0;i<out.length;i++)out[i]=samples[i]/32768
 if(url)URL.revokeObjectURL(url)
 url=URL.createObjectURL(wav(bytes,rate))
 Object.assign($('save'),{hidden:false,href:url,download:'small-tts-ru-'+key+'.wav'})
 msg('Запись готова · '+buffer.duration.toFixed(1)+' с')
 btn.textContent='■ Остановить'
 play(buffer)
}
btn.onclick=()=>{
 const halt=busy||source&&!active
 stop()
 if(halt)return
 const text=input.value.trim(),key=$('model').value
 if(!/[а-яё0-9]/i.test(text)){msg('Введите русский текст или цифры.');input.focus();return}
 unlock().catch(fail)
 if(cache?.text===text&&cache.key===key){render(cache.bytes,key);return}
 busy=true
 btn.textContent='■ Отменить'
 msg(worker?'Подготавливаю голос…':'Загружаю Python для браузера…')
 worker??=new Worker('synth.js')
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
 msg(worker?'Текст обрабатывается на устройстве.':'Текст остаётся на устройстве. Первый запуск загрузит Python.')
}
input.oninput=$('model').onchange=update
input.onkeydown=e=>{if(e.ctrlKey&&e.key==='Enter')btn.click()}
update()
voices.forEach(([key,size,name],i)=>{
 const rate=[0,1,2,4].includes(i)?'16':'22,05'
 if(i<5)$('model').add(new Option(size+' · '+rate+' кГц',key))
 const path='ru/'+key+(key.includes('/')?'':'/question')+'.wav'
 const row=document.createElement('div')
 row.className='row'
 row.innerHTML='<button aria-label="Пример '+name+' '+size+'">▶</button><b>'+size+'</b><small>'+name+' · '+rate+' кГц</small><svg aria-hidden="true" viewBox="0 0 480 40" preserveAspectRatio="none"></svg><time>…</time>'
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
   row.querySelector('time').textContent=(samples.length/new DataView(data).getUint32(24,true)).toFixed(1)+' с'
   return data
 }).catch(()=>{row.querySelector('time').textContent='Ошибка'})
 button.onclick=async()=>{
   const halt=active===row
   stop()
   if(halt)return
   const token=job
   active=row;row.classList.add('active');button.textContent='■'
   try{
     await unlock()
     const buffer=await ctx.decodeAudioData((await recording).slice(0))
     if(token===job)play(buffer)
   }catch{if(token===job){stop();msg('Не удалось воспроизвести пример. Обновите страницу.')}}
 }
})
