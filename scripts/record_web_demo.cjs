/* Record actual Chromium interaction against a disposable local synthetic DB.
 * Run from repo root: node scripts/record_web_demo.cjs
 * PYTHON_BIN may select the Python environment with backend dependencies.
 * Only the public hosted login is shown; no credentials or hosted records are used.
 */
const { spawn, spawnSync } = require('node:child_process');
const fs = require('node:fs');
const path = require('node:path');
const { createRequire } = require('node:module');
const root = path.resolve(__dirname, '..');
const { chromium } = createRequire(path.join(root, 'frontend/package.json'))('playwright');
const scratch = path.join(root, '.scratch', 'web-demo');
const python = process.env.PYTHON_BIN || 'python';
const front = 'http://127.0.0.1:3200', api = 'http://127.0.0.1:8200';
const children = [];
const captureOnly = process.argv.includes('--capture-only');
const reviewSample = process.argv.includes('--review-sample');
const production = process.argv.includes('--production');
// Use only when the existing local production build matches the current source.
const reuseBuild = process.argv.includes('--reuse-build');
fs.mkdirSync(scratch, { recursive: true });
const database = path.join(scratch, `demo-${Date.now()}.db`);
function sourceFingerprint(){
  const files=spawnSync('git',['ls-files','--cached','--others','--exclude-standard','--','frontend/src','backend/app','src'],{cwd:root,encoding:'utf8'}).stdout.trim().split(/\r?\n/).filter(Boolean).sort();
  const hash=require('node:crypto').createHash('sha256');
  for(const file of files){hash.update(file+'\0');hash.update(fs.readFileSync(path.join(root,file)));hash.update('\0');}
  return hash.digest('hex');
}
const env = { ...process.env, MYHR_DATABASE_URL: `sqlite:///${database.replaceAll('\\', '/')}`,
  MYHR_AUTH_MODE: 'local', MYHR_CORS_ORIGINS: front, PYTHONPATH: root,
  NEXT_PUBLIC_API_URL: api, NEXT_PUBLIC_AUTH_MODE: 'local' };
function run(args) { const result = spawnSync(python, args, {cwd:path.join(root,'backend'),env,encoding:'utf8'}); if(result.status !== 0) throw Error(`Local database setup failed: ${result.stderr}`); return result.stdout; }
function start(command,args,cwd,label) {
  const log = fs.openSync(path.join(scratch,`${label}.log`),'w');
  const child = spawn(command,args,{cwd,env,stdio:['ignore',log,log],windowsHide:true});
  fs.closeSync(log);
  child.on('error',error=>{console.error(`Could not start owned ${label}: ${error.message}`);cleanup();process.exitCode=1;});
  children.push(child); return child;
}
function cleanup(){
  for(const child of children){if(!child.pid || child.exitCode!==null)continue;if(process.platform==='win32')spawnSync('taskkill',['/PID',String(child.pid),'/T','/F'],{stdio:'ignore',windowsHide:true});else child.kill('SIGTERM');}
  for(const suffix of ['', '-wal', '-shm', '-journal'])fs.rmSync(database+suffix,{force:true});
}
for(const signal of ['SIGINT','SIGTERM'])process.on(signal,()=>{cleanup();process.exit(130);});
async function ready(url) { for(let i=0;i<120;i++){if(children.some(child=>child.exitCode!==null))throw Error('Local service exited; see private service logs');try{if((await fetch(url)).ok)return;}catch{} await new Promise(r=>setTimeout(r,1000));} throw Error(`Local server unavailable: ${url}`); }
async function screenshots(browser,fixture,sourceHash){
  const directory=path.join(root,'.scratch','parity-2026-12-04',reviewSample?'web-populated-review':'web-populated');
  fs.mkdirSync(directory,{recursive:true});
  const context=await browser.newContext();
  const page=await context.newPage();const captures=[];const overflow=[];const pageErrors=[];let mutations=0;
  page.on('pageerror',error=>pageErrors.push(error.message));
  page.on('request',request=>{if(request.url().startsWith(api)&&!['GET','HEAD','OPTIONS'].includes(request.method()))mutations++;});
  const routes=reviewSample?['/dashboard','/','/org-hierarchy']:['/dashboard','/','/org-hierarchy','/titles','/promotions','/commendations','/sanctions','/reports','/audit','/imports','/settings','/account'];
  async function save(prefix,surface,fullPage=false){
    await page.waitForLoadState('networkidle');await page.waitForTimeout(300);
    await page.evaluate(()=>window.scrollTo({top:0,left:0,behavior:'instant'}));await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(resolve)));
    const file=`${prefix}-${surface}${fullPage?'-full':''}.png`;
    const dimensions=await page.evaluate(()=>({document_width:document.documentElement.scrollWidth,viewport_width:innerWidth}));
    if(dimensions.document_width>dimensions.viewport_width)overflow.push({file,...dimensions});
    await page.screenshot({path:path.join(directory,file),fullPage});captures.push(file);
  }
  try{
    for(const viewport of [{width:1366,height:768},{width:1920,height:1080}])for(const language of ['en','hu','ar'])for(const theme of ['light','dark']){
      if(reviewSample&&!((viewport.width===1366&&language==='en'&&theme==='light')||(viewport.width===1920&&language==='ar'&&theme==='dark')))continue;
      await page.setViewportSize(viewport);await page.emulateMedia({reducedMotion:'reduce'});
      const prefix=`${language}-${theme}-${viewport.width}x${viewport.height}`;
      await page.goto(front+'/dashboard');await page.waitForLoadState('networkidle');
      await page.locator('.language-select select').selectOption(language);
      await page.locator(`.theme-toggle button[title="${theme==='dark'?'Dark':'Light'} theme"]`).click();
      for(const route of routes){
        await page.goto(front+route);await page.waitForLoadState('networkidle');
        await page.addStyleTag({content:'nextjs-portal{display:none!important}html{scroll-behavior:auto!important}*,*::before,*::after{animation-duration:0s!important;transition-duration:0s!important}'});
        await save(prefix,route.slice(1)||'employees');
        if(route==='/dashboard')await save(prefix,'dashboard',true);
        if(route==='/org-hierarchy'){
          await page.locator('.organization-diagram > .diagram-tools').nth(1).locator('button').first().click();
          await save(prefix,'hierarchy-fit');
          await page.locator('.hierarchy-panel > .diagram-tools button[aria-pressed]').click();
          await page.locator('.diagram-node').filter({hasText:process.env.MYHR_DESKTOP_DEMO_SOURCE?'Peter Ahmed':'Ada Lovelace'}).first().click();
          await save(prefix,'hierarchy-reporting');
        }
        if(route==='/'){
          const search=page.locator('.search-control input');
          await search.fill(process.env.MYHR_DESKTOP_DEMO_SOURCE?'Peter Ahmed':'Ada Lovelace');await search.press('Enter');
          await page.getByRole('button',{name:process.env.MYHR_DESKTOP_DEMO_SOURCE?/Peter Ahmed/:/Ada Lovelace/}).click();
          for(let tab=0;tab<5;tab++){
            await page.getByRole('tab').nth(tab).click();await save(prefix,`profile-${tab}`);
            if(tab===1){await page.locator('.performance-visuals').scrollIntoViewIfNeeded().catch(()=>{});await save(prefix,'performance',true);}
          }
        }
      }
    }
    if(process.env.MYHR_DESKTOP_DEMO_SOURCE){
      const afterHash=require('node:crypto').createHash('sha256').update(fs.readFileSync(process.env.MYHR_DESKTOP_DEMO_SOURCE)).digest('hex');
      if(afterHash!==fixture.source_sha256)throw Error('Desktop source changed during screenshot capture');
      fixture.source_unchanged_after_capture=true;
    }
    const metadata={fixture,captures,scope:reviewSample?'Two representative configurations for independent review':'Full twelve-configuration screenshot matrix',viewport_overflow:overflow,page_errors:pageErrors,employee_mutation_requests:mutations,environment:'Local loopback services; owner-authorized copied desktop work data; no native desktop or hosted evidence',instrumentation:'Next.js development indicator hidden; animations and transitions disabled for settled screenshots',git_revision:spawnSync('git',['rev-parse','HEAD'],{cwd:root,encoding:'utf8'}).stdout.trim(),application_source_tree_sha256:sourceFingerprint(),captured_at:new Date().toISOString()};
    if(mutations)throw Error('Unexpected API mutation during screenshot-only capture');
    if(sourceFingerprint()!==sourceHash)throw Error('Application source changed during screenshot capture; recapture required');
    fs.writeFileSync(path.join(directory,'manifest.json'),JSON.stringify(metadata,null,2));
    console.log(JSON.stringify({captures:captures.length,mutation_requests:mutations,directory:path.relative(root,directory)}));
  }finally{await context.close();}
}
async function main(){
  for(const endpoint of [front,api+'/health']) { let occupied=false; try{await fetch(endpoint);occupied=true;}catch{} if(occupied)throw Error('Dedicated demo port already in use'); }
  run(['-m','alembic','upgrade','head']);
  run(['-m','scripts.seed_local_demo','--database-url',env.MYHR_DATABASE_URL]);
  const fixtureArgs=[path.join(root,'scripts/seed_web_recording_fixture.py'),'--database-url',env.MYHR_DATABASE_URL];
  if(process.env.MYHR_DESKTOP_DEMO_SOURCE)fixtureArgs.push('--desktop-source',process.env.MYHR_DESKTOP_DEMO_SOURCE);
  const fixture = JSON.parse(run(fixtureArgs));
  const sourceHash=sourceFingerprint();
  if(production&&!reuseBuild){
    const build=spawnSync(process.execPath,[path.join(root,'frontend/node_modules/next/dist/bin/next'),'build'],{cwd:path.join(root,'frontend'),env,encoding:'utf8',maxBuffer:10*1024*1024,windowsHide:true});
    fs.writeFileSync(path.join(scratch,'production-build.log'),(build.stdout||'')+(build.stderr||''));
    if(build.status!==0)throw Error('Local production demo build failed; see private build log');
  }
  start(python,['-m','uvicorn','app.main:app','--host','127.0.0.1','--port','8200'],path.join(root,'backend'),'backend');
  start(process.execPath,[path.join(root,'frontend/node_modules/next/dist/bin/next'),production?'start':'dev','--hostname','127.0.0.1','--port','3200'],path.join(root,'frontend'),'frontend');
  await Promise.all([ready(api+'/health'),ready(front+'/dashboard')]);
  const browser=await chromium.launch();
  let context;
  try{
    if(captureOnly){await screenshots(browser,fixture,sourceHash);return;}
    // Warm route compilation outside the recorded context.
    const warm=await browser.newPage();
    for(const route of ['/dashboard','/','/org-hierarchy','/reports']){await warm.goto(front+route);await warm.waitForLoadState('networkidle');}
    await warm.close();
    context=await browser.newContext({viewport:{width:1440,height:820},recordVideo:{dir:path.join(scratch,'raw'),size:{width:1440,height:820}}});
    const page=await context.newPage();
    const pageErrors=[];let mutationRequests=0;
    page.on('pageerror',error=>pageErrors.push(error.message));
    page.on('request',request=>{if(request.url().startsWith(api)&&!['GET','HEAD','OPTIONS'].includes(request.method()))mutationRequests++;});
    const marks=[]; const startAt=Date.now();
    const settled=async()=>{await page.waitForLoadState('networkidle');await page.waitForTimeout(150);await page.waitForFunction(()=>![...document.querySelectorAll('[role="status"]')].some(element=>element.checkVisibility()&&/Loading|Preparing/.test(element.textContent||'')));};
    const hold=async(label,ms)=>{await settled();marks.push({label,raw_seconds:(Date.now()-startAt)/1000});await page.waitForTimeout(Math.max(ms,4200));};
    const navigate=async route=>{await page.locator(`aside a[href="${route}"]:visible`).first().click();await page.waitForURL(front+route);await settled();};
    // Show the actual hosted login without entering credentials. Local demo follows.
    await page.goto('https://project-lw3ef.vercel.app/login');await page.waitForLoadState('networkidle');
    await page.getByRole('button',{name:/sign in/i}).waitFor();
    await hold('Hosted sign-in page (no authentication performed)',5000);
    await page.goto(front+'/dashboard');await settled();
    // 2. Dashboard overview + charts.
    await hold('Workforce dashboard',3000);
    await page.mouse.wheel(0,600);await hold('Dashboard distribution and trend charts',2800);
    // 3. Employees directory + a populated profile.
    await navigate('/');
    await hold('Employee directory',2200);
    const profileName=process.env.MYHR_DESKTOP_DEMO_SOURCE?'Peter Ahmed':'Ada Lovelace';
    await page.getByRole('textbox',{name:'Search employees'}).fill(profileName);
    await page.getByRole('textbox',{name:'Search employees'}).press('Enter');await settled();
    const viewBtn=page.getByRole('button',{name:new RegExp('View '+profileName)});
    await (await viewBtn.count()?viewBtn:page.getByRole('button',{name:new RegExp(profileName)})).first().click();
    await hold('Employee profile and promotion race',2800);
    for(let i=1;i<5;i++){await page.getByRole('tab').nth(i).click();if(i===1){await page.locator('.performance-visuals').scrollIntoViewIfNeeded().catch(()=>{});await hold('Performance review charts',2800);}else await hold(`Profile tab ${i+1}`,1100);}
    // 4. MID-VIDEO: switch to dark mode.
    await page.locator('.theme-toggle button[title="Dark theme"]:visible').first().click();await hold('Dark mode',2600);
    // 5. MID-VIDEO: switch language (Hungarian), then Arabic (RTL).
    await page.locator('.language-select select:visible').first().selectOption('hu');await hold('Hungarian interface',2200);
    await page.locator('.language-select select:visible').first().selectOption('ar');await hold('Arabic right-to-left interface',2200);
    await page.locator('.language-select select:visible').first().selectOption('en');await settled();
    // 6. Org hierarchy (dark).
    await navigate('/org-hierarchy');await hold('Organization hierarchy',2600);
    await page.getByRole('button',{name:'Focus selected',exact:true}).first().click();await hold('Hierarchy focused view',2200);
    // 7. Yearly report, then back to light dashboard to close.
    await page.goto(front+'/reports');await settled();
    await page.getByRole('button',{name:'Prepare report',exact:true}).click();await settled();await hold('Yearly report preview',2600);
    await page.locator('.theme-toggle button[title="Light theme"]:visible').first().click().catch(()=>{});
    await navigate('/dashboard');await hold('Back to the workforce dashboard',2600);
    const video=page.video();await context.close();context=null;
    const raw=await video.path();
    if(pageErrors.length||mutationRequests)throw Error('Recording rejected: browser errors or unexpected API mutations');
    if(sourceFingerprint()!==sourceHash)throw Error('Application source changed during video capture; recapture required');
    if(process.env.MYHR_DESKTOP_DEMO_SOURCE){
      const afterHash=require('node:crypto').createHash('sha256').update(fs.readFileSync(process.env.MYHR_DESKTOP_DEMO_SOURCE)).digest('hex');
      if(afterHash!==fixture.source_sha256)throw Error('Desktop source changed during capture; recording rejected');
      fixture.source_unchanged_after_capture=true;
    }
    const git=args=>spawnSync('git',args,{cwd:root,encoding:'utf8'}).stdout.trim();
    fs.writeFileSync(path.join(scratch,'capture.json'),JSON.stringify({raw_path:path.relative(root,raw),raw_sha256:require('node:crypto').createHash('sha256').update(fs.readFileSync(raw)).digest('hex'),browser:browser.version(),playwright:createRequire(path.join(root,'frontend/package.json'))('playwright/package.json').version,viewport:{width:1440,height:820},browser_window_capture:false,marks,fixture,page_errors:pageErrors,api_mutation_requests:mutationRequests,production_build:production,production_build_reused:reuseBuild,git_revision:git(['rev-parse','HEAD']),application_source_tree_sha256:sourceFingerprint(),application_diff_sha256:require('node:crypto').createHash('sha256').update(git(['diff','HEAD','--','frontend/src','backend/app','src'])).digest('hex'),captured_at:new Date().toISOString(),data:fixture.data,environment:'Hosted login shown without authentication, then isolated local demo on frontend3200/API8200; no credentials entered; browser presentation frame is added in post-processing',database:path.relative(root,database)},null,2));
  }finally{if(context)await context.close();await browser.close();}
}
main().catch(error=>{console.error(error.message);process.exitCode=1;}).finally(cleanup);
