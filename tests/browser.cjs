const {chromium}=require('playwright'),{pathToFileURL}=require('url'),fs=require('fs'),assert=require('assert')
const folder=__dirname+'/../';
(async()=>{
 const b=await chromium.launch({headless:true,executablePath:process.env.BROWSER_PATH||undefined})
 try{
 const p=await b.newPage(),errors=[],requests=[];
 p.on('pageerror',e=>errors.push(e.message));p.on('request',r=>{if(r.url().startsWith('http'))requests.push(r.url())})
 await p.goto(pathToFileURL(folder+'index.html').href)
 p.setDefaultTimeout(2700)
 const button=async id=>p.locator('#'+id).click(), get=async id=>p.locator('#'+id).inputValue()
 await button('example'); await button('apply')
 assert.equal(await get('out18'),fs.readFileSync(folder+'examples/shelf.txt','utf8').trim())
 const raw=await get('out18')
 assert.match(await p.textContent('#note18'),/6 册为示例地址/)
 for(const bad of ['https://github.com/user/repo/blob/main/test.png','https://example.org/file.PDF','https://example.org/a.htm']){
  await p.fill('#bulk','A\t0\t'+bad);await button('inspect')
  assert(await p.isDisabled('#apply'));assert.match(await p.textContent('#verdict'),/图片直链/)
 }
 await p.fill('#bulk','A\t0\thttps://example.org/a\nB\t0\thttps://EXAMPLE.org/a')
 await button('inspect');assert.match(await p.textContent('#verdict'),/第 2 册与第 1 册网址重复/)
 assert.equal(await get('out18'),raw)
 for(const bad of [raw+'|test~0~https://example.org/q.png','X\t小说\thttps://example.org/a?q=1','X\t历史\thttps://example.org/a\nY\t历史\thttps://example.org/a','LW18|X|Z~7~https://example.org/x.png','LW18|X|<i>~2~https://example.org/z.png']){
 await p.fill('#bulk',bad);await button('inspect');assert(await p.isDisabled('#apply'));assert.equal(await get('out18'),raw)}
 await p.fill('#bulk','湖上读物\t诗歌\thttps://example.org/my.png\n湖上读物乙\t小说\thttps://example.org/n.png')
 await button('inspect');await button('apply');assert.equal(await get('out18'),'LW18|我的选读|湖上读物~5~https://example.org/my.png|湖上读物乙~1~https://example.org/n.png')
 await p.reload();await p.fill('#find','湖 诗歌');assert.equal(await p.locator('.book').count(),1)
 await button('example');await button('apply');assert.equal(await get('out18'),raw)
 const make=n=>Array.from({length:n},(_,i)=>'第'+(i+1)+'卷\t综合\thttps://example.org/b'+i+'.png').join('\n')
 await p.fill('#bulk',make(37));await button('inspect');assert(await p.isDisabled('#apply'))
 for(const n of [7,9,36]){
 await p.fill('#bulk',make(n));await button('inspect');await button('apply');
 const code=await get('out18');assert.match(await p.textContent('#note18'),/检查格式.*导入书单/);
 const {execFileSync}=require('child_process')
 const regenerated=execFileSync(process.env.PYTHON||'python',['-X','utf8',folder+'reader.py','encode','-'],{input:make(n),encoding:'utf8'}).trim()
 assert.equal(code,regenerated)
 assert(code.startsWith('LW34|')&&code.split('|').length===n+2)
 assert.equal(await p.locator('#titles18 li').count(),6)
 for(let i=1;i<Math.ceil(n/6);i++)await button('next34')
 assert.equal(await p.locator('#titles18 li').count(),(n-1)%6+1)
 assert.equal(await get('out18'),code)
 await p.fill('#bulk',code);await button('inspect');await button('apply');assert.equal(await get('out18'),code)
 }
 for(let width of [1280,390]){
 await p.setViewportSize({width,height:860})
 assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'overflow '+width)
 }
 await p.reload()
 await p.fill('#title','测试隐私');await p.selectOption('#topic',{label:'小说'})
 await p.fill('#review','PRIVATE_NOTE');await p.fill('#progress','23')
 await p.fill('#link','https://example.invalid/secret.png');await button('commit')
 await p.locator('.book input[type=checkbox]').first().check()
 assert.equal(await get('out18'),'LW18|本期选读|测试隐私~1~https://example.invalid/secret.png')
 if(process.env.TEST_PNG){
 await button('makeTab');await p.setInputFiles('#load',process.env.TEST_PNG)
 await p.waitForFunction(()=>document.getElementById('num').textContent==='1 / 30')
 const pages=await p.evaluate(()=>{
   const slider=document.getElementById('slider'),ctx=document.getElementById('page').getContext('2d')
   let result=[]
   for(let n=1;n<=30;n++){
     slider.value=n;slider.dispatchEvent(new Event('input'))
     const row=ctx.getImageData(0,120,960,1).data
     result.push(Array.from({length:30},(_,i)=>i+1).filter(i=>row[(i*30+5)*4]<128))
   }
   return result
 })
 assert.deepEqual(pages,Array.from({length:30},(_,i)=>[i+1]))
 }
 assert(!errors.length,errors.join(','));assert(!requests.length)
 console.log('offline OK')
 }finally{await b.close()}
})()
