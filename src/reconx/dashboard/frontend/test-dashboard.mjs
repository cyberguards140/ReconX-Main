import puppeteer from 'puppeteer-core';

async function testInitialLoad() {
  console.log('Launching Chrome with puppeteer-core...');
  const browser = await puppeteer.launch({
    executablePath: '/usr/bin/google-chrome',
    headless: true,
    args: ['--no-sandbox', '--disable-gpu', '--disable-dev-shm-usage'],
  });

  try {
    const page = await browser.newPage();
    await page.setViewport({ width: 1440, height: 900 });

    const errors = [];
    page.on('console', (msg) => {
      const type = msg.type();
      const text = msg.text();
      if (type === 'error') {
        console.error('BROWSER ERROR:', text);
        errors.push(text);
      } else {
        console.log(`[Browser ${type}]:`, text);
      }
    });

    page.on('requestfailed', req => console.log('FAILED REQ:', req.url(), req.failure()?.errorText));
    page.on('response', async res => {
      if (res.status() >= 400) {
        let text = '';
        try { text = await res.text(); } catch (e) {}
        console.log('STATUS', res.status(), res.url(), text);
      }
    });

    page.on('pageerror', (err) => {
      console.error('PAGE ERROR:', err.message);
      errors.push(err.message);
    });

    console.log('Navigating to http://127.0.0.1:8000/ ...');
    const resp = await page.goto('http://127.0.0.1:8000/', { waitUntil: 'networkidle2', timeout: 15000 });
    console.log('Page response status:', resp.status());

    // Wait for the app container
    await page.waitForSelector('#root', { timeout: 5000 });
    const title = await page.title();
    console.log('Page title:', title);

    // Check if sidebar or header is rendered
    const hasSidebar = await page.evaluate(() => {
      return !!document.querySelector('nav') || !!document.querySelector('.sidebar') || !!document.querySelector('aside') || document.body.innerText.includes('Analyst Home');
    });
    console.log('Has Sidebar / Analyst Home:', hasSidebar);

    const bodyTextSnippet = await page.evaluate(() => document.body.innerText.slice(0, 300));
    console.log('Body snippet:\n', bodyTextSnippet);

    console.log('Initial load test completed. Total errors:', errors.length);
  } finally {
    await browser.close();
  }
}

testInitialLoad().catch((err) => {
  console.error('Test failed:', err);
  process.exit(1);
});
