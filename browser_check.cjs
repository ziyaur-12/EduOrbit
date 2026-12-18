const {chromium} = require('playwright');
const assert = require('node:assert/strict');

(async () => {
  const browser = await chromium.launch({channel:'chrome'});
  try {
    const page = await browser.newPage({baseURL:process.argv[2]});
    page.setDefaultTimeout(15000);
    const errors = [];
    page.on('response', res => {if (res.status() >= 400) errors.push(res.url())});
    const click = text => page.getByText(text,{exact:true}).first().click();
    const fill = async data => {
      for (const [name,value] of Object.entries(data)) {
        const el = page.locator('#id_'+name);
        if (await el.evaluate(e=>e.tagName==='SELECT')) await el.selectOption({label:value});
        else await el.fill(value);
      }
    };
    let step = 0;
    const check = async () => {
      step++;
      for (const width of [375,1366]) {
        await page.setViewportSize({width,height:820});
        await page.evaluate(()=>document.fonts.ready);
        if (process.env.PORTAL_PREVIEW) {
          await page.screenshot({fullPage:true,path:process.env.PORTAL_PREVIEW+'/'+step+'-'+width+'.png'});
        }
        assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),page.url());
      }
    };
    await page.emulateMedia({colorScheme:'light'});
    await page.goto('/');
    assert.equal(await page.locator('#features h3').count(),15);
    await check();
    await page.emulateMedia({colorScheme:'dark'});
    await page.waitForSelector('html[data-theme="dark"]');
    await check();
    await page.emulateMedia({colorScheme:'light'});
    for (const role of ['Parent','Teacher','Admin','Student']) {
      await page.getByRole('button',{name:role,exact:true}).click();
      await page.locator('#'+role.toLowerCase()+':visible').waitFor();
    }
    await page.locator('summary').first().click();
    await page.locator('details[open] p').waitFor();
    await page.locator('header').getByRole('link',{name:'Sign in'}).click();
    const theme = page.getByRole('button',{name:/^Theme:/});
    const palette = name => page.waitForSelector('html[data-theme="'+name+'"]');
    assert.equal(await theme.locator('[data-icon=system]').isVisible(),true);
    await palette('light');
    await page.emulateMedia({colorScheme:'dark'});
    await palette('dark');
    await theme.click();
    await page.reload();
    await palette('light');
    assert.equal(await theme.locator('[data-icon=light]').isVisible(),true);
    await theme.press('Enter');
    await page.emulateMedia({colorScheme:'light'});
    await palette('dark');
    await check();
    assert.equal(await page.title(),'EduOrbit | Sign in');
    for (const width of [375,1366]) {
      await page.setViewportSize({width,height:820});
      const active = page.locator('.slide:visible');
      const next = page.getByRole('button',{name:'Next slide'});
      await next.click();
      assert.match(await active.innerText(), /Every day/);
      await next.press('ArrowRight');
      assert.match(await active.innerText(), /closer look/);
      await page.getByRole('button',{name:'School portal'}).click();
      const stage = await active.boundingBox();
      await page.mouse.move(stage.x+150,stage.y+40);
      await page.mouse.down();
      await page.mouse.move(stage.x+40,stage.y+42);
      await page.mouse.up();
      assert.match(await active.innerText(), /Every day/);
      await page.getByRole('button',{name:'Previous slide'}).click();
      assert.match(await active.innerText(), /Your school/);
      await page.getByRole('button',{name:'Show password'}).click();
      assert.equal(await page.locator('#id_password').getAttribute('type'),'text');
      await page.getByRole('button',{name:'Hide password'}).press('Enter');
      assert.equal(await page.locator('#id_password').getAttribute('type'),'password');
    }
    await click('Forgot password?');
    await check();
    await click('Back to sign in');
    await fill({username:'testadmin',password:'test-pass-123'});
    await page.getByRole('button',{name:'Sign in',exact:true}).click();
    await fill({code:'012345'});
    await check();
    await click('Verify and sign in');
    await check();
    await palette('dark');
    assert.equal(await theme.locator('[data-icon=dark]').isVisible(),true);
    await theme.click();
    await palette('light');
    await click('Backup & Recovery');
    await check();
    await fill({'new-admin_password':'test-pass-123', 'new-passphrase':'test-only-phrase-574',
                'new-confirm':'test-only-phrase-574'});
    await click('Create encrypted backup');
    await page.getByText('Download latest').waitFor();
    await check();
    await click('Courses');
    await click('Add course');
    await fill({name:'Math'});
    await click('Save');
    await click('Dashboard');
    await click('Add new student');
    await check();
    await fill({name:'Dev',roll_number:'101',phone:'9876543210',course_name:'Class 5 A',section:'B',gender:'Male',address:'Delhi'});
    await click('Save');
    await check();
    await page.locator('[name=q]').fill('101');
    await click('Search');
    await click('Dev');
    await click('Edit student');
    await fill({name:'David'});
    await click('Save');
    await click('Attendance');
    await click('Mark attendance');
    await fill({student:'101 · David',status:'Present'});
    await click('Save');
    await check();
    await click('Dashboard');
    await check();
    await page.locator('header .brand').click();
    await page.waitForURL(process.argv[2] + '/');
    await page.locator('.intro h1').waitFor();
    await page.locator('header').getByRole('link',{name:'Dashboard'}).click();
    await page.waitForURL('**/dashboard/');
    await click('View website');
    await page.locator('.intro h1').waitFor();
    await check();
    await page.locator('header').getByRole('link',{name:'Dashboard'}).click();
    await click('Monthly attendance sheet');
    await check();
    await page.locator('.sheet .P').waitFor();
    await Promise.all([page.waitForEvent('download'),click('Export CSV')]);
    await click('Reports');
    await click('Filter');
    await check();
    await Promise.all([page.waitForEvent('download'),click('Export CSV')]);
    await click('Teachers');
    await click('Add teacher');
    await fill({name:'Alex',subject:'Math',email:'alex@example.org'});
    await click('Save');
    await click('Search');
    await check();
    await click('Edit');
    await click('Save');
    const temporary = 'Example-testing-742!';
    const issue = async (kind, username) => {
      await click('Accounts');
      await click('Create '+kind.toLowerCase()+' account');
      if (kind==='Teacher') {
        await page.locator('#id_teacher').selectOption({index:1});
        await page.getByLabel('Class 5 A').check();
      } else if (kind==='Parent') {
        await page.locator('input[name=children]').first().check();
      } else {
        await page.locator('#id_student').selectOption({index:1});
      }
      if (kind !== 'Student') await fill({email:username+'@example.org'});
      await fill({username,password1:temporary,password2:temporary});
      await click('Save');
      await page.getByText('Account saved.').waitFor();
    };
    await issue('Student','pupil');
    await issue('Parent','family');
    await issue('Teacher','tutor');
    await click('Activity logs');
    await page.getByText('Account created').first().waitFor();
    await check();
    await click('Accounts');
    await check();
    const switchTo = async (username) => {
      await click('Sign out');
      await fill({username,password:username==='testadmin'?'test-pass-123':temporary});
      await page.getByRole('button',{name:'Sign in',exact:true}).click();
      if (username==='testadmin') {
        await fill({code:'012345'});
        await click('Verify and sign in');
      } else {
        await fill({old_password:temporary,new_password1:'Final-example-712!',new_password2:'Final-example-712!'});
        await click('Save');
        await check();
      }
    };
    await switchTo('tutor');
    await click('Take attendance');
    await click('Mark all absent');
    await click('Save attendance');
    await page.getByText('Absent 1',{exact:false}).first().waitFor();
    for (const username of ['pupil','family']) {
      await switchTo(username);
      await page.locator('.calendar .A').waitFor();
      assert.equal(await page.locator('a[href*="/accounts/manage/"]').count(),0);
      await click('View report');
      await check();
    }
    await switchTo('testadmin');
    await click('Teachers');
    await click('Delete');
    await click('Confirm delete');
    await click('Students');
    await click('Delete');
    await click('Cancel');
    await click('Delete');
    await click('Confirm delete');
    await click('Courses');
    await click('Edit');
    await click('Save');
    await click('Delete');
    await click('Confirm delete');
    await click('Settings');
    await check();
    await click('Save');
    await click('Sign out');
    await page.locator('#id_username').waitFor();
    assert.deepEqual(errors,[]);
    console.log('Browser checks passed');
  } finally { await browser.close(); }
})().catch(error => {console.error(error); process.exitCode=1});
