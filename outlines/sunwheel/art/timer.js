const find = id => document.getElementById(id)
const start = find('start'), reset = find('reset'), timer = find('timer')
const initial = 87000
let remaining = initial, end = 0, job
function draw(){
  const secs = Math.ceil(remaining/1000)
  timer.textContent = [Math.floor(secs/60),secs%60].map(n=>String(n).padStart(2,'0')).join(':')
  const label = end ? 'Pause' : 'Start'
  find('start-text').textContent = label.toUpperCase()
  start.setAttribute('aria-label',label+' clock')
}
function pause(){
  if(end) remaining = Math.max(0,end-performance.now())
  clearInterval(job)
  end = 0
  draw()
}
function toggle(){
  if(end) return pause()
  if(!remaining)remaining = initial
  end = performance.now()+remaining
  draw()
  job=setInterval(()=>{
    remaining=Math.max(0,end-performance.now())
    if(!remaining)pause()
    else draw()
  },100)
}
function restart(){
  pause()
  remaining=initial
  draw()
}
for(const [button,action] of [[start,toggle],[reset,restart]]){
  button.addEventListener('click',action)
  button.addEventListener('keydown',e=>{
    if(e.key===' '||e.key==='Enter'){
      e.preventDefault()
      if(!e.repeat) action()
    }
  })
}
