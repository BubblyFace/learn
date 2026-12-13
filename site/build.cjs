const fs = require('node:fs')
const path = require('node:path')
const {execFileSync} = require('node:child_process')
const {Marked} = require('marked')
const katex = require('katex')
const hl = require('highlight.js')

const topics = [
  {id:'agent-memory', name:'Agent Memory', text:'记忆机制、RAG 与 LLM Wiki', art:'layers', since:'2026-07-25'},
  {id:'llm-evaluation', name:'LLM Evaluation', text:'检索、回答与智能体评测', art:'chart', since:'2026-07-25'},
  {id:'investment-notes', name:'投资笔记', text:'读书记录、周期与企业估值', art:'coins', since:'2026-12-13'},
]
const repo = 'https://github.com/BubblyFace/learn'
const esc = s=>s.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const icon = name=>`<svg class="icon" aria-hidden="true"><use href="#i-${name}"/></svg>`
const svg = fs.readFileSync('site/icons.svg','utf8')
const save = (name,body)=> {
  fs.mkdirSync(path.dirname('dist/'+name),{recursive:true})
  fs.writeFileSync('dist/'+name,body)
}
fs.rmSync('dist',{force:true,recursive:true})
fs.mkdirSync('dist')
for (const file of ['app.js','style.css','desk.svg','logo.svg','layers.svg','chart.svg','coins.svg'])
  fs.copyFileSync('site/'+file,'dist/'+file)
for(const file of ['katex.min.css','fonts'])
  fs.cpSync(path.join(path.dirname(require.resolve('katex')),file),'dist/'+file,{recursive:true})
fs.copyFileSync(process.env.MERMAID_FILE || path.join(path.dirname(require.resolve('mermaid')),'mermaid.min.js'),'dist/mermaid.min.js')
save('.nojekyll','')

function dateOf(file,topic) {
  const date = path.basename(file).match(/^\d{4}-\d\d-\d\d/)?.[0]
  if(date) return date
  // Preserve the original dates on initial import. Later commits supply new dates.
  if(fs.existsSync('.git')) {
    const log = execFileSync('git',['log','-2','--format=%cs','--',file],{encoding:'utf8'}).trim().split('\n')
    if(log.length>1 || !imported.has(file)) return log[0] || new Date().toISOString().slice(0,10)
  }
  return topic.since
}
const imported = new Set(fs.readFileSync('site/imported.txt','utf8').trim().split('\n'))
const notes = []
for(const topic of topics) {
  const files = fs.readdirSync(topic.id,{recursive:true,withFileTypes:true}).filter(d=>d.isFile())
  for(const d of files) {
    const file = path.join(d.parentPath,d.name)
    if(/(^|\/)[_.]|\/(wiki|corpus|sources|node_modules)\//.test(file)) continue
    if(/\.(png|jpg|jpeg|gif|webp|avif)$/i.test(file)) {
      save(file,fs.readFileSync(file))
      continue
    }
    if(!file.endsWith('.md')) continue
    const raw = fs.readFileSync(file,'utf8').replaceAll('\r\n','\n')
    const title = raw.match(/^#\s+(.+)$/m)?.[1] || path.basename(file,'.md')
    const body = raw.replace(/^#\s+.+$/m,'').trim()
    const min = Math.max(1,Math.ceil(body.replace(/\s/g,'').length/450))
    const aux = /\/(README|template|learning-log)\.md$/.test(file)
    notes.push({file,title,body,min,aux,topic:topic.id,url:file.slice(0,-3)+'.html',date:dateOf(file,topic)})
  }
}
notes.sort((a,b)=>a.aux-b.aux || b.date.localeCompare(a.date) || a.file.localeCompare(b.file))
const articles = notes.filter(n=>!n.aux)
const inTopic = t=>notes.filter(n=>n.topic===t.id).sort((a,b)=>a.file.localeCompare(b.file))
const lookup = id=>topics.find(t=>t.id===id)
save('search.js','window.notes='+JSON.stringify(notes.map(({url,title,topic,body})=>({url,title,topic:lookup(topic).name,body:body.replace(/\s+/g,' ')}))))

function math(name, level, pattern) {
  return {name,level,start(src){return src.search(level==='block'?/\$\$|\\\[/:/\$|\\\(/)},
    tokenizer(src) {
      const match = pattern.exec(src)
      if (match) return {type:name,raw:match[0],text:(match[1]||match[2]).trim()}
    },
    renderer(t){return katex.renderToString(t.text,{displayMode:level==='block',trust:false,throwOnError:true,strict:'ignore'})}
  }
}
function render(n,toc) {
  const md = new Marked({extensions:[
    math('displayTex','block',/^(?:\$\$([\s\S]+?)\$\$|\\\[([\s\S]+?)\\\])[ \t]*(?:\n|$)/),
    math('inlineTex','inline',/^(?:\$(?![\s$])((?:\\.|[^$\\\n])+?)(?<!\s)\$(?!\d)|\\\((.+?)\\\))/)
  ],renderer:{
    heading(t) {
      const base=t.text.toLowerCase().replace(/[^\p{L}\p{N}\s_-]/gu,'').trim().replace(/\s+/g,'-')||'section'
      let id=base,i=1
      while(toc.some(h=>h.id===id)) id=base+'-'+i++
      toc.push({...t,id})
      return `<h${t.depth} id="${id}">${this.parser.parseInline(t.tokens)}</h${t.depth}>`
    },
    link(t) {
      if(!/^(https?:|mailto:|[#./]|[^:]+$)/i.test(t.href)) return esc(t.text)
      t.href=t.href.replace(/\.md(?=[#?]|$)/,'.html')
      return false
    },
    html(t){return /^<\/?(details|summary)>/i.test(t.text.trim())?t.text:esc(t.text)},
    code(t) {
      const lang=t.lang?.split(/\s/)[0]||'text'
      if(lang==='mermaid') return `<figure><button class="expand" aria-label="放大图表">${icon('expand')}</button><pre class="mermaid">${esc(t.text)}</pre></figure>`
      if(lang==='math') return katex.renderToString(t.text,{displayMode:true})
      const code=hl.getLanguage(lang)?hl.highlight(t.text,{language:lang}).value:esc(t.text)
      return `<div class="code"><div>${esc(lang)}<button class="copy">${icon('copy')}复制</button></div><pre><code>${code}</code></pre></div>`
    }
  }})
  return md.parse(n.body).replaceAll('<table>','<div class="scroll"><table>').replaceAll('</table>','</table></div>')
    .replace(/<blockquote>\s*<p>\[!CONSENSUS\]/gi,'<blockquote class="consensus"><strong>共识</strong><p>')
}
const mark=n=>`<button class="bookmark" data-url="${esc(n.url)}" aria-label="收藏笔记" aria-pressed="false">${icon('bookmark')}</button>`
function shell(title,root,content,chart=false) {
  return `<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>${esc(title)} · Learn</title><link rel="icon" href="${root}logo.svg">
<script>try{document.documentElement.dataset.theme=localStorage.getItem('learn-theme')||'light'}catch{}</script>
<link rel="stylesheet" href="${root}style.css"><link rel="stylesheet" href="${root}katex.min.css">
<script defer src="${root}search.js"></script><script defer src="${root}app.js"></script>
${chart?`<script defer src="${root}mermaid.min.js"></script>`:''}
</head><body data-root="${root}">${svg}
<header><div class="wrap bar">
<a class="logo" href="${root}index.html"><img alt="" src="${root}logo.svg">Learn</a>
<nav><a href="${root}index.html">首页</a><a href="${root}index.html#all">全部笔记</a><a href="${root}index.html#saved">我的收藏</a></nav>
<div class="actions"><button id="search" aria-label="搜索笔记">${icon('search')}<span>搜索笔记</span><kbd>⌘ K</kbd></button>
<button id="theme" aria-label="切换明暗主题">${icon('moon')}${icon('sun')}</button>
<a href="${repo}" aria-label="GitHub 仓库" target="_blank" rel="noopener">${icon('github')}</a></div>
</div></header>
<main class="wrap">${content}</main>
<footer class="wrap"><span>© BubblyFace · Learn</span><a href="#">回到顶部 ↑</a></footer>
<dialog id="finder"><div>${icon('search')}<input type="search" placeholder="搜索标题和正文…" aria-label="搜索标题和正文"><button data-close>关闭</button></div><section id="results"></section></dialog>
<dialog id="zoom"><button data-close>关闭</button><div></div></dialog>
</body></html>`
}
function row(n) {
  const t=lookup(n.topic)
  return `<li data-topic="${t.id}" data-aux="${n.aux}" class="row ${t.art}">
  <a href="${esc(n.url)}"><span class="doc">${icon('doc')}</span><strong>${esc(n.title)}</strong>
  <span class="tag">${t.name}</span><time>${n.date.replaceAll('-','.')}</time></a>${mark(n)}</li>`
}
const home = `<section class="hero"><div>
  <div class="eyebrow">BUBBLYFACE’S NOTEBOOK</div>
  <h1>学习<span>手记<svg viewBox="0 0 136 14" aria-hidden="true"><path d="M3 10 Q51 -2 133 6 Q62 5 18 13" fill="none" stroke="#ff742c" stroke-width="3" stroke-linecap="round"/></svg></span></h1>
  <p>记录 AI 工程实践、投资阅读与日常思考。</p>
  <div class="stats">${icon('folder')}${topics.length} 个专题<i></i>${icon('doc')}${articles.length} 篇笔记</div>
</div><img src="desk.svg" alt=""></section>
<section class="subjects"><h2>学习专题</h2><div class="cards">${topics.map(t=>`
<a href="#${t.id}" class="card ${t.art}"><h3>${t.name}</h3><p>${t.text}</p>
<span>${articles.filter(n=>n.topic===t.id).length} 篇笔记 ${icon('arrow')}</span><img src="${t.art}.svg" alt=""></a>`).join('')}</div></section>
<section id="list"><div class="heading"><h2>最近更新</h2><a href="#all">查看全部 ${icon('arrow')}</a></div>
<div id="filters" hidden><a href="#all">全部</a>${topics.map(t=>`<a href="#${t.id}">${t.name}</a>`).join('')}</div>
<ul>${notes.map(row).join('')}</ul><p id="empty" hidden>还没有收藏。点击笔记旁的书签，就能在这里找到它。</p></section>`
save('index.html',shell('学习手记','',home))
for(const n of notes){
  const t=lookup(n.topic), root='../'.repeat(n.url.split('/').length-1), toc=[]
  const html=render(n,toc)
  const list=inTopic(t), pos=list.indexOf(n)
  const step=(item,label)=>item?`<a href="${root}${esc(item.url)}"><small>${label}</small>${esc(item.title)}</a>`:'<span></span>'
  const content=`<div class="reading"><article>
  <div class="trail"><a href="${root}index.html">首页</a> / <a href="${root}index.html#${t.id}">${t.name}</a>${mark(n)}</div>
  <h1>${esc(n.title)}</h1><div class="meta">${n.date}　·　约 ${n.min} 分钟　·　<a href="${repo}/blob/main/${esc(n.file)}">Markdown 原文 ↗</a></div>
  <div class="prose">${html}</div>
  <div class="steps">${step(list[pos-1],'← 上一篇')}${step(list[pos+1],'下一篇 →')}</div></article>
  <aside>${toc.some(h=>h.depth===2)?'<b>文章目录</b>':''}${toc.filter(h=>h.depth===2).map(h=>`<a href="#${h.id}">${esc(h.text)}</a>`).join('')}
  <details><summary>同专题笔记</summary>${list.map(x=>`<a href="${root}${esc(x.url)}">${esc(x.title)}</a>`).join('')}</details></aside></div>`
  save(n.url,shell(n.title,root,content,html.includes('class="mermaid"')))
}
console.log(`Built ${articles.length} notes, ${notes.length-articles.length} supporting pages`)
