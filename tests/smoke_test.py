import subprocess,time
from playwright.sync_api import sync_playwright
s=subprocess.Popen(['python3','-m','http.server','8123'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);time.sleep(1)
mock="""const D={};let cb;const snap=()=>cb&&cb({docs:Object.values(D).map(v=>({data:()=>v}))});
window.claude={use:async n=>({doc:p=>({set:async v=>{D[p]=v;snap()}}),collection:()=>({onSnapshot:f=>{cb=f;snap()}})})}"""
try:
 with sync_playwright() as p:
  b=p.chromium.launch();c=b.new_page(viewport={'width':1000,'height':900});er=[];c.on('pageerror',lambda e:er.append(str(e)));c.add_init_script(mock)
  c.goto('http://localhost:8123/');c.wait_for_selector('table.list tbody tr');print('cards',c.locator('table.list tbody tr').count());pass
  c.fill('#q','grid');print('search',c.locator('table.list tbody tr').count());c.fill('#q','');c.click('[data-f=topic][data-v=tax]');print('topic',c.locator('table.list tbody tr').count())
  c.click('table.list a');c.wait_for_selector('#cites');c.click('[data-style=mla]');print(c.inner_text('#cites')[:120]);pass
  c.goto('http://localhost:8123/#editor');c.wait_for_selector('#new');c.click('#new');c.fill('#f-title','My <b>Test</b> Act');c.fill('#f-bill_number','H.R. 9');c.fill('#f-introduced_year','2025');c.fill('#f-one_sentence_summary','x');c.fill('#f-congress_gov_url','https://www.congress.gov/');c.click('#adds')
  print('kept',c.input_value('#f-title'));c.click('[data-rm="0"]');c.click('#save');c.wait_for_selector('main h1');print(c.inner_text('main h1'),c.url)
  c.goto('http://localhost:8123/#home');c.set_viewport_size({'width':360,'height':740});c.wait_for_timeout(300);print('overflow',c.evaluate('document.documentElement.scrollWidth'));pass;c.goto('http://localhost:8123/#bill-sample-grid-queue');c.wait_for_timeout(300);print('overflow',c.evaluate('document.documentElement.scrollWidth'));print('errors',er)
finally:s.kill()
