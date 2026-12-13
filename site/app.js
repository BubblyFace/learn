const $ = s => document.querySelector(s)
const all = s => [...document.querySelectorAll(s)]
const root = document.body.dataset.root
const storage = {
  read(k) { try { return localStorage.getItem('learn-'+k) } catch {} },
  write(k,v) { try { localStorage.setItem('learn-'+k,v) } catch {} }
}
const saved = new Set(JSON.parse(storage.read('saved') || '[]'))
function syncBookmarks() {
  for (const btn of all('.bookmark')) {
    const active=saved.has(btn.dataset.url)
    btn.setAttribute('aria-pressed',active)
    btn.title=active?'取消收藏':'收藏笔记'
    btn.setAttribute('aria-label',btn.title)
  }
}
for(const btn of all('.bookmark')) btn.onclick=()=>{
  const url=btn.dataset.url
  if(saved.has(url)) saved.delete(url)
  else saved.add(url)
  storage.write('saved',JSON.stringify([...saved]))
  syncBookmarks()
  if($('#list')) filter()
}
syncBookmarks()
function filter() {
  const hash=location.hash
  const topic=all('#filters a').find(a=>a.hash===hash)
  const favorite=hash==='#saved'
  const home=!topic&&!favorite
  $('.hero').hidden=$('.subjects').hidden=!home
  $('#filters').hidden=home||favorite
  $('.heading h2').textContent=home?'最近更新':favorite?'我的收藏':topic.hash==='#all'?'全部笔记':topic.textContent
  const action=$('.heading a')
  action.href=home?'#all':'#'
  action.firstChild.textContent=home?'查看全部 ':'返回首页 '
  all('nav a, #filters a').forEach(a=>a.classList.toggle('active',a.closest('nav')&&topic?a.hash==='#all':a.hash===hash))
  let count=0
  for(const row of all('.row')) {
    const keep=home ? row.dataset.aux==='false'&&count<6 :
      favorite?saved.has(row.querySelector('button').dataset.url):
      hash==='#all'?row.dataset.aux==='false':hash==='#'+row.dataset.topic
    row.hidden=!keep
    if(keep) count++
  }
  $('#empty').hidden=!!count
}
if($('#list')){
  filter()
  addEventListener('hashchange',()=>{filter();scrollTo(0,0)})
} else {
  $('nav a:nth-child(2)').classList.add('active')
  const links = all('aside > a')
  function track() {
    const active=links.filter(a=>document.getElementById(decodeURIComponent(a.hash.slice(1))).getBoundingClientRect().top<135).pop()||links[0]
    links.forEach(a=>a.classList.toggle('active',a===active))
  }
  track()
  addEventListener('scroll',track,{passive:true})
}
$('#theme').onclick=()=>{
  const el=document.documentElement
  el.dataset.theme=el.dataset.theme==='dark'?'light':'dark'
  storage.write('theme',el.dataset.theme)
}
const input=$('#finder input')
function search() {
  const q=input.value.trim().toLowerCase()
  const list=$('#results')
  list.replaceChildren()
  for(const n of window.notes) {
    const i=n.body.toLowerCase().indexOf(q)
    if(i===-1&&!(n.topic+n.title).toLowerCase().includes(q)) continue
    const a=document.createElement('a')
    a.href=root+n.url
    a.textContent=n.title
    const hint=document.createElement('small')
    hint.textContent=n.topic+(i>=0&&q?' · '+n.body.slice(Math.max(i-16,0),i+50):'')
    a.append(hint)
    list.append(a)
  }
  if(!list.childElementCount) list.textContent='没有找到相关笔记，换个关键词试试。'
}
$('#search').onclick=()=>{
  $('#finder').showModal()
  input.value=''
  search()
  input.focus()
}
input.oninput=search
addEventListener('keydown',e=>{
  if((e.metaKey||e.ctrlKey)&&e.key.toLowerCase()==='k') {
    e.preventDefault()
    if(!$('dialog[open]')) $('#search').click()
  }
  if(!$('#finder').open||e.isComposing) return
  if(e.key==='Enter'&&e.target===input) $('#results a')?.click()
  if(['ArrowDown','ArrowUp'].includes(e.key)){
    e.preventDefault()
    const items=all('#results a')
    const i=items.indexOf(document.activeElement)+(e.key==='ArrowDown'?1:-1)
    ;(items[i]||input).focus()
  }
})
all('[data-close]').forEach(b=>b.onclick=()=>b.closest('dialog').close())
all('dialog').forEach(d=>d.onclick=e=>{if(e.target===d)d.close()})
for (const b of all('.copy')) b.onclick=async()=>{
  const before=b.innerHTML
  const code=b.closest('.code').querySelector('code')
  try {
    await navigator.clipboard.writeText(code.textContent)
    b.textContent='已复制'
  } catch {
    window.getSelection().selectAllChildren(code)
    b.textContent='请手动复制'
  }
  setTimeout(()=>b.innerHTML=before,1600)
}
for (const btn of all('.expand')) btn.onclick=()=>{
  const svg=btn.nextElementSibling.querySelector('svg')
  if(!svg) return
  const img=new Image()
  img.alt='放大的图表'
  img.src='data:image/svg+xml;charset=utf-8,'+encodeURIComponent(new XMLSerializer().serializeToString(svg))
  $('#zoom div').replaceChildren(img)
  $('#zoom').showModal()
}
addEventListener('DOMContentLoaded',async()=>{
  if(!window.mermaid) return
  mermaid.initialize({startOnLoad:false,securityLevel:'strict',theme:'base',
    themeVariables:{fontFamily:'Arial, PingFang SC, sans-serif',primaryColor:'#fff0df',
      primaryTextColor:'#28241f',primaryBorderColor:'#d98541',lineColor:'#766658',
      secondaryColor:'#f6f5f2',tertiaryColor:'#fff',xyChart:{plotColorPalette:'#ed793c'}},
    flowchart:{htmlLabels:false,curve:'basis'}})
  for(const pre of all('.mermaid')) {
    const source=pre.textContent
    try {
      await mermaid.run({nodes:[pre]})
      pre.parentElement.classList.add('ready')
    } catch {
      pre.textContent=source
      pre.before('图表解析失败，以下为原文。')
    }
  }
})
