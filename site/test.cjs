const {test} = require('node:test')
const assert = require('node:assert/strict')
const fs = require('node:fs')
const path = require('node:path')
const read = name=>fs.readFileSync(path.join('dist',name),'utf8')
const pages=fs.readdirSync('dist',{recursive:true}).filter(file=>file.endsWith('.html'))
test('Each article, internal link and asset resolves under a project subdirectory',()=>{
  assert.ok(pages.length>1)
  for (const file of pages) {
    const html=read(file)
    for (const [,href] of html.matchAll(/(?:src|href)="([^"]+)"/g)) {
      if(/^(#|https?:|mailto:)/.test(href)) continue
      const target=path.join('dist',path.dirname(file),decodeURIComponent(href.split(/[?#]/)[0]))
      assert.ok(!href.startsWith('/') && target.startsWith('dist/') && fs.existsSync(target),file+' → '+href)
    }
  }
})
test('Markdown produces KaTeX, Mermaid, tables, disclosure and highlighted code',()=>{
  const html=pages.map(read).join('')
  for(const token of ['class="katex-display"','class="katex"','class="mermaid"','<table>','<summary>展开核对思路','hljs-']) assert.ok(html.includes(token),token)
  assert.ok(!html.includes('katex-error'))
})
test('Search covers every published article',()=>{
  const index=JSON.parse(read('search.js').slice('window.notes='.length))
  assert.deepEqual(index.map(n=>n.url).sort(),pages.filter(p=>p!=='index.html').sort())
})
