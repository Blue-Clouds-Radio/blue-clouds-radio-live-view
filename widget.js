'use strict'
const el = id => document.getElementById(id)
const labels = {idle:'Nothing playing', private:'Private listening', hidden:'Display hidden',
  offline:'Signal unavailable'}
let current, received, busy = false
function clock(ms) {
  const s = Math.floor(ms/1000)
  return Math.floor(s/60) + ':' + String(s%60).padStart(2,'0')
}
function tick() {
  if (!current) return
  const age = Math.max(0,Date.now()-received)
  if (age >= current.ttl) return render({status:'offline'})
  if (!current.durationMs) return
  const pos = Math.min(current.durationMs,current.progressMs+(current.status==='playing'?age:0))
  el('bar').value = pos
  el('elapsed').textContent = clock(pos)
}
function render(data, start=Date.now()) {
  const active = ['playing','paused'].includes(data.status)
  current = active ? data : null
  received = start
  el('mode').textContent = data.demo ? 'DEMO' : 'LIVE VIEW'
  el('signal').textContent = active ? (data.status==='playing'?'Now playing':'Paused') : 'Live View'
  el('title').textContent = active ? data.track : labels[data.status] || labels.offline
  el('artist').textContent = active ? data.artists.join(' · ') : ''
  el('timeline').hidden = !active || !data.durationMs
  if (data.station) el('station').textContent = data.station
  el('bar').value = 0
  el('elapsed').textContent = el('duration').textContent = ''
  if (!active || !data.durationMs) return
  el('bar').max = data.durationMs
  el('duration').textContent = clock(data.durationMs)
  tick()
}
async function refresh() {
  if (busy || document.hidden) return
  busy = true
  const start = Date.now()
  try {
    const response = await fetch('/state',{cache:'no-store',signal:AbortSignal.timeout(3000)})
    if (!response.ok) throw Error()
    const data = await response.json()
    if (!document.hidden) render(data,start)
  } catch { render({status:'offline'}) }
  finally { busy = false }
}
document.addEventListener('visibilitychange',()=>{render({status:'offline'});refresh()})
window.addEventListener('pagehide',()=>render({status:'offline'}))
setInterval(tick,500)
setInterval(refresh,2000)
refresh()
