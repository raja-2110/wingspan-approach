from playwright.sync_api import sync_playwright
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=__import__('os').getenv('CHROME'),args=['--no-sandbox'])
 a=b.new_page()
 a.set_default_timeout(3500)
 a.on('pageerror',lambda e:print('ERROR',e))
 a.set_viewport_size({'width':360,'height':830})
 a.goto('http://127.0.0.1:8080/')
 assert not a.is_visible('#trend')
 a.evaluate("""localStorage.setItem('ws_test_history',JSON.stringify([9,7,8,6,7,5,4].map((correct,i)=>({topic:'Air Navigation',date:'Sample test '+(7-i),correct,count:10,subjects:{'Air Navigation':{correct,count:10}}}))))""")
 a.reload()
 assert a.locator('.bars button').count()==7
 a.select_option('#trend select',index=1)
 a.locator('.bars button').first.click()
 assert '40%' in a.inner_text('#trend output')
 a.wait_for_function('document.documentElement.scrollWidth === 360')
 a.set_viewport_size({'width':1024,'height':760})
 a.locator('.bars button').last.click()
 print('passed')
