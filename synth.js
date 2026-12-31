const base='https://cdn.jsdelivr.net/pyodide/v0.27.7/full/'
let runtime, current, speak
onmessage=async({data:{key,text}})=>{
  try {
    if(!runtime){
      importScripts(base+'pyodide.js')
      runtime=await loadPyodide({indexURL:base})
    }
    if(current!==key){
      postMessage('Загружаю голос…')
      if(key==='500k')await runtime.loadPackage('lzma')
      const response=await fetch('ru/'+key+'/tts_ru.py')
      if(!response.ok) throw Error(response.status)
      const scope=runtime.runPython("dict(__name__='voice')")
      try{
        runtime.runPython(await response.text(),{globals:scope})
        speak?.destroy()
        speak=scope.get('speak')
        current=key
      }finally{scope.destroy()}
    }
    postMessage('Синтезирую речь…')
    const result=speak(text)
    const bytes=result.toJs()
    result.destroy()
    postMessage(bytes,[bytes.buffer])
  }catch(e){console.error(e);postMessage({error:String(e)})}
}
