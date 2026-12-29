const path = require('node:path')
const esbuild = require('esbuild')
esbuild.buildSync({
  entryPoints: [path.join(__dirname,'source.js')],
  bundle:true, minify:true, format:'esm',
  nodePaths:[process.env.NODE_PATH].filter(Boolean),
  banner:{ js:'(async()=>{' },
  footer:{ js:'})().catch(e=>document.querySelector("main").textContent=e.message)' },
  outfile:path.join(__dirname,'lab.js')
})
