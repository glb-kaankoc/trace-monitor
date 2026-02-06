glb90096816@GAVXNETMNT01 application-study-tool]$ more telegraf/scripts/web-response/trace_monitor.py 
#!/usr/bin/env python3
import time
import os
import sys
import zipfile
import concurrent.futures
import urllib3
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from urllib.parse import urlparse

# --- AYARLAR ---
# PROXY AYARLARINI BURADA DUZENLEMEYI UNUTMA!
PROXY_FULL_URL = "http://fwbrnservis:9yd5D5yR@10.12.50.52:8080"
MAX_WORKERS = 1
TARGET_URLS = ["https://cx.trendyol.com", "https://www.google.com"]

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"

def log(msg):
    # KRITIK DUZELTME: Loglar stderr kanalina yazilmali
    sys.stderr.write(f"[LOG] {msg}\n")
    sys.stderr.flush()

def create_proxy_plugin(proxy_url):
    parsed = urlparse(proxy_url)
    manifest_json = """
    {
        "version": "1.0.0",
        "manifest_version": 2,
        "name": "Chrome Proxy",
        "permissions": ["proxy", "tabs", "unlimitedStorage", "storage", "<all_urls>", "webRequest", "webRequestBlocking"],
        "background": {"scripts": ["background.js"]},
        "minimum_chrome_version":"22.0.0"
    }
    """
    background_js = """
    var config = {
            mode: "fixed_servers",
            rules: {
              singleProxy: {scheme: "http", host: "%s", port: parseInt(%s)},
              bypassList: ["localhost"]
            }
          };
    chrome.proxy.settings.set({value: config, scope: "regular"}, function() {});
    function callbackFn(details) {
        return {authCredentials: {username: "%s", password: "%s"}};
    }
    chrome.webRequest.onAuthRequired.addListener(callbackFn, {urls: ["<all_urls>"]}, ['blocking']);
    """ % (parsed.hostname, parsed.port, parsed.username, parsed.password)

    plugin_file = '/tmp/proxy_auth_plugin.zip'
    with zipfile.ZipFile(plugin_file, 'w') as zp:
        zp.writestr("manifest.json", manifest_json)
        zp.writestr("background.js", background_js)
    return plugin_file

def get_driver():
    chrome_options = Options()
    plugin = create_proxy_plugin(PROXY_FULL_URL)
    chrome_options.add_extension(plugin)
    chrome_options.add_argument("--headless=new")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--ignore-certificate-errors")
    chrome_options.add_argument("--window-size=1920,1080")
    chrome_options.add_argument("--disable-blink-features=AutomationControlled")
    chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
    chrome_options.add_experimental_option('useAutomationExtension', False)
    driver = webdriver.Chrome(options=chrome_options)
    driver.execute_cdp_cmd('Network.setUserAgentOverride', {"userAgent": USER_AGENT})
    driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
    return driver

def process_url(url):
    log(f"Islem basliyor: {url}")
    driver = None
    try:
        driver = get_driver()
        time.sleep(1)
        driver.get(url)
        time.sleep(5)
        
        # Sadece Metrikler print (stdout) ile basilir
        nav = driver.execute_script("return window.performance.getEntriesByType('navigation')[0]")
        if nav:
            load_time = nav['loadEventEnd'] - nav['startTime']
            print(f"web_page_summary,url={url} full_load_ms={load_time}")
            
    except Exception as e:
        log(f"HATA ({url}): {str(e)}")
    finally:
        if driver:
            try: driver.quit()
            except: pass

if __name__ == "__main__":
    if "username" in PROXY_FULL_URL:
        log("UYARI: Proxy bilgilerini duzenleyiniz!")
        sys.exit(1)
    with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        executor.map(process_url, TARGET_URLS)
