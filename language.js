const strings = {
  ru: {
    title: 'Нейроголос', subtitle: 'Русская речь из текста прямо в браузере',
    description: 'Сравните шесть русских голосов от 25 КБ до 10 МБ. Озвучьте свой текст прямо в браузере.',
    star: 'Откройте репозиторий и нажмите Star на GitHub', language: 'Язык интерфейса',
    label: 'Текст для озвучки', placeholder: 'Напишите что-нибудь по-русски…',
    model: 'Модель для озвучки', speed: 'Скорость воспроизведения',
    speak: '▶ Озвучить', stop: '■ Остановить', cancel: '■ Отменить', save: 'Скачать WAV ↓',
    intro: 'Текст остаётся на устройстве. При первом запуске загрузятся компоненты голоса.',
    private: 'Текст остаётся на устройстве.', ready: 'Запись готова',
    invalid: 'Введите русский текст или цифры.', stopped: 'Синтез остановлен.',
    preparing: 'Подготавливаю голос…', loading: 'Загружаю голос…',
    lite: 'Загружаю Lite и нейронный вокодер…', denis: 'Загружаю Дениса и русский словарь…',
    generating: 'Синтезирую речь…', failed: 'Не удалось запустить синтез. Проверьте подключение и повторите попытку.',
    compare: 'Сравните 6 голосов', example: 'Одна фраза во всех версиях — «Почему ты сегодня так рано проснулся?»',
    playSample: 'Воспроизвести пример', stopSample: 'Остановить пример',
    sampleError: 'Не удалось воспроизвести пример. Обновите страницу.', error: 'Ошибка',
    footer: 'Все шесть моделей озвучивают русский текст в браузере. Размеры указаны без среды Python и внешних библиотек.',
    original: 'Оригинал small-tts', KB: 'КБ', MB: 'МБ', kHz: 'кГц', seconds: 'с', Denis: 'Денис'
  },
  en: {
    title: 'Neurovoice', subtitle: 'Russian text to speech in your browser',
    description: 'Compare six Russian voices from 25 KB to 10 MB. Turn Russian text into speech in your browser.',
    star: 'Open the repository and click Star on GitHub', language: 'Interface language',
    label: 'Russian text', placeholder: 'Type or paste Russian text…',
    model: 'Voice model', speed: 'Playback speed',
    speak: '▶ Speak', stop: '■ Stop', cancel: '■ Cancel', save: 'Download WAV ↓',
    intro: 'Your text stays on this device. Voice files load on first use.',
    private: 'Your text stays on this device.', ready: 'Audio ready',
    invalid: 'Enter Russian text or digits.', stopped: 'Speech generation canceled.',
    preparing: 'Preparing voice…', loading: 'Loading voice…',
    lite: 'Loading Lite and its neural vocoder…', denis: 'Loading Denis and the Russian dictionary…',
    generating: 'Generating speech…', failed: 'Couldn’t generate speech. Check your connection and try again.',
    compare: 'Compare 6 voices', example: 'Each voice asks the same question in Russian, “Why did you wake up so early today?”',
    playSample: 'Play sample', stopSample: 'Stop sample',
    sampleError: 'Couldn’t play the sample. Reload the page and try again.', error: 'Error',
    footer: 'All six models read Russian text in your browser. Sizes exclude the Python runtime and external libraries.',
    original: 'Original small-tts', KB: 'KB', MB: 'MB', kHz: 'kHz', seconds: 's', Denis: 'Denis'
  }
}

const storageKey = 'small-tts-ru.language'
function browserLanguage() {
  const preferred = navigator.languages?.[0] || navigator.language || 'en'
  return /^ru(?:-|$)/i.test(preferred) ? 'ru' : 'en'
}
let override
try { override = localStorage.getItem(storageKey) } catch {}
if (!['ru','en'].includes(override)) override = null
let language = override || browserLanguage()
const t = key => strings[language][key]
const number = n => Number(n).toLocaleString(language, {maximumFractionDigits: 2})
const duration = n => Number(n).toLocaleString(language, {minimumFractionDigits:1, maximumFractionDigits:1})+' '+t('seconds')
let statusKey = 'intro', seconds
function msg(key, length) {
  statusKey = key
  seconds = length
  $('status').textContent = t(key) + (key==='ready' ? ' · '+duration(length) : '')
}
function translateRow(row, i) {
  const [key, name] = voices[i]
  const size = parseInt(key,10)+' '+t(key.endsWith('k')?'KB':'MB')
  const rate = number(rateFor(key)/1000)+' '+t('kHz')
  const voice = name==='Denis' ? t(name) : name
  $('model').options[i].text = size+' · '+rate
  row.querySelector('b').textContent = size
  row.querySelector('small').textContent = voice+' · '+rate
  row.querySelector('button').ariaLabel = [t(row===active?'stopSample':'playSample'),voice,size].join(' ')
  const time = row.querySelector('time')
  time.textContent = row.dataset.error ? t('error') : row.dataset.duration ? duration(row.dataset.duration) : '…'
}
function translate(lang) {
  language = lang
  document.documentElement.lang = lang
  document.title = t('title')+' · small-tts-ru'
  document.querySelector('meta[name=description]').content = t('description')
  document.querySelector('.star').title = t('star')
  document.querySelectorAll('[data-copy]').forEach(el=>el.textContent=t(el.dataset.copy))
  document.querySelectorAll('[data-lang]').forEach(el=>el.setAttribute('aria-pressed',el.dataset.lang===lang))
  for (const id of ['language','model','speed']) $(id).ariaLabel = t(id)
  input.placeholder = t('placeholder')
  for (const option of $('speed').options) option.text = number(option.value)+'×'
  btn.textContent = t(busy?'cancel':source&&!active?'stop':'speak')
  msg(statusKey,seconds)
  document.querySelectorAll('.row').forEach(translateRow)
}
function initLanguage() {
  for (const button of document.querySelectorAll('[data-lang]')) {
    button.onclick = () => {
      override = button.dataset.lang
      try { localStorage.setItem(storageKey,override) } catch {}
      translate(override)
    }
  }
  window.addEventListener('languagechange',()=>{ if(!override)translate(browserLanguage()) })
  translate(language)
}
