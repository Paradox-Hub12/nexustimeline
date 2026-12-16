#!/usr/bin/env python3
"""Browser smoke coverage of every HTML route, plus representative interactions."""
from pathlib import Path
from playwright.sync_api import sync_playwright
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from functools import partial
from threading import Thread
import json,os,traceback
ROOT=Path('docs').resolve()
OUT=Path('audit-results'); OUT.mkdir(exist_ok=True)
class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*a):pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(ROOT)))
Thread(target=server.serve_forever,daemon=True).start()
base=f'http://127.0.0.1:{server.server_port}'
routes=['/'+(p.relative_to(ROOT).as_posix()[:-10] if p.name=='index.html' else p.relative_to(ROOT).as_posix()) for p in sorted(ROOT.rglob('*.html'))]
issues=[]; checks=[]
with sync_playwright() as pw:
    browser=pw.chromium.launch(headless=True,args=['--no-sandbox'])
    ctx=browser.new_context(viewport={'width':1440,'height':900},service_workers='block')
    # External fonts/media aren't necessary for local runtime verification.
    ctx.route('**/*',lambda r:r.continue_() if r.request.url.startswith(base) or r.request.url.startswith('data:') else r.abort())
    page=ctx.new_page(); current=['']
    page.on('pageerror',lambda e:issues.append({'page':current[0],'type':'javascript_runtime','detail':str(e)[:500]}))
    page.on('response',lambda r:issues.append({'page':current[0],'type':'local_http_error','detail':str(r.status)+' '+r.url}) if r.url.startswith(base) and r.status>=400 and not r.url.endswith('/favicon.ico') else None)
    for route in routes:
        current[0]=route
        try:
            page.goto(base+route,wait_until='load',timeout=15000)
            if page.locator('main').count()!=1:issues.append({'page':route,'type':'main_count','detail':str(page.locator('main').count())})
            if page.locator('details.n11-spoiler,details.n3-spoiler').count():issues.append({'page':route,'type':'old_spoiler','detail':'Legacy markup visible'})
            if page.locator('#main-tabs').count() and not page.locator('#main-tabs a[href="/fan-theories/"]').count():issues.append({'page':route,'type':'missing_navigation','detail':'Fan theories tab absent'})
            if page.evaluate('document.documentElement.scrollWidth > innerWidth+4'):issues.append({'page':route,'type':'desktop_overflow','detail':'Horizontal overflow'})
        except Exception as e:issues.append({'page':route,'type':'navigation_error','detail':str(e)[:500]})
    def test(name,fn):
        try:fn();checks.append({'test':name,'pass':True})
        except Exception as e:checks.append({'test':name,'pass':False,'detail':str(e)[:500] or traceback.format_exc()[-900:]})
    def go(route):
        current[0]=route;page.goto(base+route,wait_until='load')
    def watch():
        go('/my-nexus/movies/')
        card=page.locator('[data-mn-title="movies/iron-man/"]')
        card.locator('[data-set="watched"]').click()
        assert card.get_attribute('data-mn-state')=='watched'
        go('/my-nexus/watched/')
        assert page.locator('[data-mn-title="movies/iron-man/"]').is_visible()
    def planner():
        go('/watch-planner/')
        assert page.locator('#n3-plan-list article').count()>0
        assert page.locator('#n5-plan-status').inner_text().strip()
    def theory():
        go('/fan-theories/')
        card=page.locator('.ft-card').first
        card.locator('[data-ft-pick="yes"]').click()
        page.reload(wait_until='load')
        assert page.locator('.ft-card').first.locator('[data-ft-pick="yes"]').get_attribute('aria-pressed')=='true'
    def explained():
        go('/explained/')
        assert page.locator('#main-tabs a[href="/explained/"]').get_attribute('aria-current')=='page'
    def atlas_labels():
        go('/places/')
        labels=page.locator('.map .pin text')
        assert labels.count()>=30, 'Missing Atlas labels'
        styles=labels.evaluate_all("""nodes=>nodes.map(n=>{const s=getComputedStyle(n);return {label:n.textContent,fill:s.fill,stroke:s.stroke,width:s.strokeWidth}})""")
        assert all(x['fill']=='rgb(23, 23, 33)' and x['stroke']=='rgb(255, 253, 244)' and float(x['width'].replace('px',''))<=3 for x in styles), styles
        assert page.locator('.map-canvas').count()==3
        for i, el in enumerate(page.locator('.map-canvas').all()):
            el.screenshot(path=str(OUT/f'atlas-desktop-{i+1}.png'))
    for name,fn in [('watch history across collections',watch),('planner populates',planner),('theory prediction persistence',theory),('explained navigation',explained),('atlas label contrast',atlas_labels)]:test(name,fn)

    def nexus_map():
        go('/multiverse-map/')
        assert page.locator('[data-map-node]').count()==9
        page.locator('[data-map-choice="1127"]').click()
        assert page.locator('#world-1127').is_visible()
        assert not page.locator('#world-616').is_visible()
        page.locator('[data-map-filter="reported"]').uncheck()
        assert page.locator('[data-map-record="reported"]').count()==1
        assert not page.locator('[data-map-record="reported"]').is_visible()
        page.locator('#nx-map-reset').click()
        assert page.locator('#world-616').is_visible()
        page.screenshot(path=str(OUT/'multiverse-map-desktop.png'))
    def nexus_graph():
        go('/relationship-explorer/?entry=encyclopedia/cerebro/')
        page.locator('#nx-focus h2').filter(has_text='Cerebro').wait_for(timeout=10000)
        assert page.locator('#nx-neighbors article').count()>0
        page.locator('#nx-query').fill('Cerebro')
        assert page.locator('#nx-results button').count()>0
        page.locator('#nx-neighbors button').first.click()
        assert page.locator('#nx-back').is_enabled(), 'Back should be enabled after neighbor selection'
        page.locator('#nx-back').click()
        page.locator('#nx-focus[data-nx-selected="encyclopedia/cerebro/"]').wait_for(timeout=10000)
        assert page.locator('#nx-focus h2').text_content().strip()=='Cerebro', 'Back should restore Cerebro'
        page.locator('#nx-edge-kind').select_option('screen_context')
        assert page.locator('#nx-neighbors article').count()>0
        page.screenshot(path=str(OUT/'relationship-explorer-desktop.png'))
    test('M31 multiverse selection and evidence filters',nexus_map)
    test('M32 relationship search, navigation and filters',nexus_graph)

    def nexus_journeys():
        go('/artifact-histories/?entry=encyclopedia/space-stone/')
        page.locator('#nj-columns .nj-panel').first.wait_for(timeout=10000)
        assert page.locator('.nj-track').count()==2
        page.locator('#nj-compare').select_option('encyclopedia/mjolnir/')
        assert page.locator('.nj-panel').count()==2
        assert page.locator('.nj-track').count()==4, 'Expected two Space Stone tracks and two Mjolnir tracks'
        b=page.locator('.nj-milestone').first
        b.click()
        assert b.get_attribute('aria-expanded')=='false', 'Milestone should collapse'
        page.locator('#nj-reset').click()
        assert page.locator('.nj-panel').count()==1
        go('/character-journeys/?entry=characters/loki/')
        page.locator('#nj-columns .nj-panel').first.wait_for(timeout=10000)
        assert page.locator('.nj-track').count()==2
        page.locator('#nj-search').fill('Spider-Man')
        page.locator('#nj-search').fill('Peter Parker')
        page.locator('#nj-primary').select_option('characters/spider-man/')
        assert page.locator('.nj-panel[data-entry="characters/spider-man/"]').count()==1, 'Selected MCU Spider-Man dossier'
        assert 'Tom Holland' in page.locator('.nj-panel h2').first.text_content(), 'Search should select Tom Holland profile'
        assert page.locator('#nj-watch article').count()>0
    test('M33/M34 comparison, tracks, selection and viewing links',nexus_journeys)

    def nexus_events_atlas():
        go('/marvel-events/?entry=encyclopedia/the-snap/')
        page.locator('#ne-panel[data-ne-selected="encyclopedia/the-snap/"]').wait_for(timeout=10000)
        event_register=json.loads((ROOT/'assets/nexus-events-atlas.json').read_text())
        assert page.locator('#ne-chains article').count()==len(event_register['chains'])
        page.locator('#ne-category').select_option('earth828')
        assert page.locator('#ne-list button').count()==1
        assert 'Galactus' in page.locator('#ne-panel h3').inner_text()
        page.locator('#ne-reset').click()
        assert page.locator('#ne-list button').count()==len(event_register['events'])
        page.locator('#ne-category').select_option('fox')
        assert page.locator('#ne-list button').count()==4
        page.locator('#ne-list button[data-ne-entry="encyclopedia/sentinel-dystopia/"]').click()
        assert page.locator('#ne-panel[data-ne-selected="encyclopedia/sentinel-dystopia/"]').count()==1
        page.locator('#ne-reset').click()
        page.locator('#ne-scope').select_option('fox')
        assert page.locator('#ne-list button').count()==4
        page.locator('#ne-reset').click()
        go('/places/?entry=places/wakanda/')
        page.locator('#ne-panel[data-ne-selected="places/wakanda/"]').wait_for(timeout=10000)
        assert page.locator('#ne-panel a').filter(has_text='Wakanda').count()>0
        page.locator('#ne-category').select_option('headquarters')
        assert page.locator('#ne-list button').count()==6
        page.locator('#ne-scope').select_option('earth828')
        assert page.locator('#ne-list button').count()==1
        assert 'Baxter' in page.locator('#ne-panel h3').inner_text()
        page.locator('#ne-reset').click()
        assert page.locator('#ne-list button').count()==55
        page.locator('#ne-q').fill('Wakanda')
        assert page.locator('#ne-list button').count()>0
    test('M35/M36 event and location filters, chains and deep links',nexus_events_atlas)

    def nexus_compare_planner():
        go('/universe-comparison/?left=616&right=828&identity=reed')
        page.locator('.nc-card[data-nc-world="828"]').wait_for(timeout=10000)
        assert page.locator('#nc-versions article').count()==4
        page.locator('#nc-swap').click()
        assert page.locator('#nc-left').input_value()=='828'
        page.locator('#nc-identity').select_option('loki')
        assert page.locator('#nc-versions article').count()==2
        go('/watch-planner/?route=doomsday-quick')
        assert page.locator('#n3-plan').input_value()=='doomsday-quick'
        page.locator('#n38-week').click()
        assert page.locator('#n5-days').input_value()=='7'
        page.reload(wait_until='load')
        assert page.locator('#n5-days').input_value()=='7'
        page.locator('#n3-plan').select_option('journey-characters-loki')
        assert 'journey' in page.locator('#n38-route-note').inner_text().lower()
        page.locator('#n38-reset').click()
        assert page.locator('#n3-plan').input_value()=='release'
    test('M37/M38 comparisons, route selection and saved planner preferences',nexus_compare_planner)
    def nexus_search():
        go('/search/?q=wanda&type=Characters')
        page.locator('.n39-page .search-results a').first.wait_for(timeout=10000)
        assert page.locator('.n39-page .search-results a').first.get_attribute('href').endswith('/characters/scarlet-witch/'), 'Wanda alias rank'
        page.locator('.n39-page input').fill('Cerebo')
        page.locator('.n39-page select').select_option('Encyclopedia')
        assert 'approximate' in page.locator('.n39-page .search-status').text_content().lower(), 'Typo fallback label'
        assert page.locator('.n39-page .search-results a').first.get_attribute('href').endswith('/encyclopedia/cerebro/'), 'Cerebro typo rank'
        page.locator('[data-search-open]').click()
        page.locator('.archive-search input').fill('tva')
        page.locator('.archive-search select').select_option('Encyclopedia')
        assert page.locator('.archive-search .search-results a').first.get_attribute('href').endswith('/encyclopedia/time-variance-authority/'), 'TVA alias rank'
        page.locator('.archive-search input').focus()
        page.keyboard.press('Escape')
        page.locator('.archive-search').wait_for(state='hidden',timeout=5000)
        assert not page.locator('.archive-search').evaluate('(d) => d.open'), 'Search dialog closes'
    test('M39 alias, typo tolerance, filters and keyboard dismissal',nexus_search)
    def nux_discovery():
        go('/')
        assert page.locator('.nux-path-grid a').count()==4
        assert page.locator('.nux-path[href="/character-journeys/"]').is_visible()
        go('/explore/')
        assert page.locator('.nux-explore-group').count()>=3
        assert page.locator('.nux-explore-group a.n3-feature[href="/relationship-explorer/"]').count()==1
        go('/explained/')
        assert page.locator('.nux-path-grid a').count()==4
        go('/encyclopedia/darkhold/')
        article=page.locator('#phase-ii-story-depth')
        assert article.is_visible()
        assert float(article.locator('.open-archive-section p').first.evaluate("n=>parseFloat(getComputedStyle(n).lineHeight)"))>=27
    test('N1 discovery and editorial readability',nux_discovery)
    def nux_visual_stories():
        for route in ('/road-to-doomsday/','/x-men-timeline/','/infinity-stones/','/sacred-timeline-explained/','/encyclopedia/baxter-foundation/'):
            go(route)
            figure=page.locator('.nux-storymap')
            assert figure.count()==1
            assert figure.locator('.nux-map-row').count()>=2
            assert figure.locator('.nux-map-flow a').count()>=4
            assert figure.locator('figcaption').is_visible()
            figure.screenshot(path=str(OUT/('n2-'+route.strip('/').replace('/','-')+'.png')))
        go('/characters/professor-x/')
        assert page.locator('.nux-profile-nav a').count()==2
        go('/movies/fantastic-four-2015/')
        assert page.locator('.nux-profile-nav a').count()==2
    test('N2 visual story diagrams and profile shortcuts',nux_visual_stories)
    def seo_disney_route():
        go('/avengers-doomsday-guide/')
        assert page.locator('#disney-watch-guide ol li').count()==16
        assert page.locator('#disney-watch-guide a[href="/watch-planner/?route=doomsday-disney"]').count()==1
        go('/watch-planner/?route=doomsday-disney')
        assert page.locator('#n3-plan').input_value()=='doomsday-disney'
        assert page.evaluate("window.NEXUS_ROUTES['doomsday-disney'].length")==16
        assert page.locator('#n3-plan-list article').count()>0
    test('O2 Disney-based viewing route and source list',seo_disney_route)
    def secret_wars_growth():
        go('/movies/avengers-secret-wars/')
        assert page.locator('#secret-wars-viewing a[href="/watch-planner/?route=secret-wars-core"]').count()==1
        go('/watch-planner/?route=secret-wars-core')
        assert page.locator('#n3-plan').input_value()=='secret-wars-core'
        assert page.evaluate("window.NEXUS_ROUTES['secret-wars-core'].length")==8
        assert page.locator('#n3-plan-list article').count()>0
        assert 'not official prerequisites' in page.locator('#n38-route-note').inner_text()
        go('/encyclopedia/incursions/')
        assert page.locator('#compare-reality-crises article').count()==4
        go('/daily-nexus/')
        assert page.locator('#practice-reading article').count()==4
        assert page.evaluate("window.NEXUS_DAILY.questions.length")==76
        go('/explained/')
        assert page.locator('#crossover-answers article').count()==3
    test('V-05–08 crossover discovery, learning and planner',secret_wars_growth)
    def depth_and_evidence_lab():
        for route in ('/movies/x-men-apocalypse/','/movies/the-wolverine/'):
            go(route)
            assert page.locator('#film-story-depth').count()==1
        for route in ('/characters/apocalypse/','/characters/wolverine/'):
            go(route)
            assert page.locator('#film-relationship-context').count()==1
            assert page.locator('#film-relationship-context a[href*="#film-story-depth"]').count()==1
        go('/multiverse-map/')
        lab=page.locator('#map-evidence-lab')
        assert lab.locator('article').count()==3
        disclosure=lab.locator('details').first
        disclosure.locator('summary').click()
        assert disclosure.get_attribute('open') is not None
        go('/daily-nexus/')
        assert page.evaluate("window.NEXUS_DAILY.dailyRotationCount")==70
        assert page.evaluate("window.NEXUS_DAILY.questions.length")==76
        assert page.evaluate("new Set(window.NEXUS_DAILY.questions.map(q=>q[0])).size")==76
        assert page.evaluate("window.NEXUS_DAILY.questions.slice(70).every(q=>q.length===8 && q[1].length===4 && q[2]>=0 && q[2]<4)")
        assert '76 questions available' in page.locator('#n8-available').inner_text()
    test('VI-01–04 film depth, relationships, map evidence and expanded practice',depth_and_evidence_lab)
    def quality_and_reference():
        go('/movies/the-wolverine/')
        assert page.evaluate("typeof window.NEXUS_DAILY")=='undefined', 'Unused daily data still loaded on reviewed movie page'
        assert page.locator('main').get_attribute('tabindex')=='-1'
        page.locator('a.skip').focus()
        page.keyboard.press('Enter')
        assert page.locator('main').evaluate("(el)=>el===document.activeElement")
        go('/daily-nexus/')
        assert page.evaluate("window.NEXUS_DAILY.questions.length")==76
        go('/encyclopedia/incursions/')
        figure=page.locator('#reality-crises-reference')
        assert figure.count()==1
        img=figure.locator('img')
        img.scroll_into_view_if_needed()
        page.wait_for_function("document.querySelector('#reality-crises-reference img').naturalWidth > 0")
        assert img.get_attribute('width')=='1200'
        assert img.get_attribute('height')=='1200'
        assert img.get_attribute('alt')
        assert page.locator('a[download="nexus-reality-crises.svg"]').count()==1
    test('VI-05–08 unused payload, keyboard skip and reference graphic',quality_and_reference)
    def fox_archive_expansion():
        go('/characters/')
        for slug in ('jean-grey-fox','yukio-2013','mariko-yashida','psylocke-2016','angel-2016'):
            assert page.locator('a.who[href="/characters/'+slug+'/"]').count()==1
        go('/characters/wolverine/')
        assert page.locator('main a[href="/characters/jean-grey-fox/"]').count()>=1
        assert page.locator('main a[href="/characters/jean-grey-mcu/"]').count()==0
        go('/relationship-explorer/?entry=characters/jean-grey-fox/')
        page.locator('#nx-focus[data-nx-selected="characters/jean-grey-fox/"]').wait_for(timeout=10000)
        assert page.locator('#nx-neighbors article').count()>0
        go('/encyclopedia/four-horsemen/')
        for slug in ('psylocke-2016','angel-2016'):
            assert page.locator('main a[href="/characters/'+slug+'/"]').count()>=1
        go('/movies/dark-phoenix/')
        assert page.locator('#film-story-depth a[href="/characters/jean-grey-fox/"]').count()==1
    test('VII-01–04 new Fox profiles, continuity and graph discovery',fox_archive_expansion)
    def continuity_integration():
        go('/characters/')
        for slug in ('angel-2006','yukio-deadpool'):
            assert page.locator('a.who[href="/characters/'+slug+'/"]').count()==1
        go('/characters/wolverine/')
        assert 'made him the anchor being' not in page.locator('main').inner_text()
        assert page.locator('main a[href="/movies/the-wolverine/"]').count()>=1
        go('/relationship-explorer/?entry=characters/angel-2006/')
        page.locator('#nx-focus[data-nx-selected="characters/angel-2006/"]').wait_for(timeout=10000)
        go('/encyclopedia/phoenix-manifestations/')
        img=page.locator('#phoenix-reference img')
        img.scroll_into_view_if_needed()
        page.wait_for_function("document.querySelector('#phoenix-reference img').naturalWidth > 0")
        assert img.get_attribute('alt')
        go('/daily-nexus/')
        lab=page.locator('#continuity-lab')
        lab.locator('[data-cl-start]').click()
        seen=set()
        for i in range(6):
            question=lab.locator('[data-cl-question]').inner_text()
            assert question not in seen
            seen.add(question)
            assert lab.locator('[data-cl-choices] button').count()==3
            lab.locator('[data-cl-choices] button').first.click()
            assert lab.locator('[data-cl-feedback] a').count()==1
            assert lab.locator('[data-result="correct"]').count()==1
            lab.locator('[data-cl-next]').click()
        assert 'Round complete' in lab.locator('[data-cl-status]').inner_text()
        lab.locator('[data-cl-start]').click()
        assert 'Case 1 of 6' in lab.locator('[data-cl-status]').inner_text()
    test('VII-05–08 variant accuracy, reference graphic and continuity lab',continuity_integration)
    def seo_contextual_links():
        for source,target in json.loads('[["/movies/captain-america-the-first-avenger/","/characters/abraham-erskine/"],["/movies/captain-america-the-first-avenger/","/characters/howard-stark/"],["/movies/iron-man/","/characters/ho-yinsen/"],["/movies/x2-x-men-united/","/characters/cyclops/"],["/movies/x2-x-men-united/","/characters/nightcrawler/"],["/movies/deadpool/","/characters/colossus/"],["/movies/captain-america-brave-new-world/","/characters/isaiah-bradley/"],["/shows/moon-knight/","/characters/layla-el-faouly/"],["/movies/doctor-strange-in-the-multiverse-of-madness/","/encyclopedia/cross-universe-portals/"],["/movies/the-incredible-hulk/","/encyclopedia/gamma-enhancement/"],["/characters/invisible-woman/","/encyclopedia/invisibility-force-fields/"],["/movies/the-marvels/","/encyclopedia/light-power-entanglement/"],["/shows/cloak-and-dagger/","/encyclopedia/roxxon/"],["/movies/avengers-infinity-war/","/encyclopedia/stark-nanotechnology/"],["/shows/agents-of-shield/","/encyclopedia/terrigenesis/"],["/","/search/"],["/updates/","/weekly-nexus/2026-12-12/"]]'):
            go(source)
            assert page.locator('main a[href="'+target+'"]').count()>=1,(source,target)
        go('/')
        assert page.locator('.comic-hero-art img').get_attribute('fetchpriority')=='high'
        assert page.locator('img.n6-art[loading="lazy"]').count()==3
        assert page.locator('script[src^="/assets/"]:not([defer])').count()==0
        page.locator('[data-search-open]').click()
        page.locator('.archive-search input').fill('wanda')
        page.locator('.archive-search .search-results a').first.wait_for(timeout=10000)
        assert page.locator('.archive-search .search-results a').first.get_attribute('href').endswith('/characters/scarlet-witch/')
        page.keyboard.press('Escape')
        page.locator('.archive-search').wait_for(state='hidden',timeout=5000)
    test('O3 contextual links and homepage loading',seo_contextual_links)
    def seo_image_guides():
        for route in ('/road-to-doomsday/','/x-men-timeline/','/infinity-stones/','/sacred-timeline-explained/'):
            go(route)
            image=page.locator('.nux-guide-illustration img')
            assert image.count()==1
            image.scroll_into_view_if_needed()
            page.wait_for_function("document.querySelector('.nux-guide-illustration img').complete && document.querySelector('.nux-guide-illustration img').naturalWidth===1280")
            assert image.get_attribute('alt')
            assert page.locator('.nux-editorial-credit').is_visible()
            image.screenshot(path=str(OUT/('o4-'+route.strip('/')+'.png')))
    test('O4 original visual guide rendering and editorial credit',seo_image_guides)
    def o6_reference_sections():
        for slug in ('sokovia','madripoor','xandar','westview','kamar-taj'):
            go('/places/'+slug+'/')
            ref=page.locator('#story-reference')
            assert ref.count()==1
            assert ref.locator('.nux-reference-steps li').count()>=2
            assert ref.locator('input').input_value().endswith('/'+slug+'/#story-reference')
            ref.locator('[data-nux-copy-reference]').click()
            page.wait_for_function("document.querySelector('.nux-reference-share [role=status]').textContent.length>0")
        go('/multiverse-earth-numbers/')
        assert page.locator('#earth-number-reference tbody tr').count()==10
        assert page.locator('#universe-explorer .n4-world').count()==10
        go('/places/')
        assert page.locator('main a[href="/places/sokovia/#story-reference"]').count()==1
    test('O6 shareable location and Earth-number references',o6_reference_sections)
    def o6_saved_setups():
        go('/watch-planner/?route=doomsday-quick&setup=1&hours=3&sessions=5&format=Film&estimate=1&film=140&season=360&episode=45&special=60&hide=0')
        page.evaluate("localStorage.removeItem('nexus-viewing-setups-v1')")
        assert page.locator('#n5-hours').input_value()=='3'
        assert page.locator('#n5-days').input_value()=='5'
        assert not page.locator('#n3-unwatched').is_checked()
        assert page.locator('#n5-format').input_value()=='Film'
        assert 'route=doomsday-quick' in page.locator('#nux-plan-link').input_value()
        assert 'setup=1' in page.locator('#nux-plan-link').input_value()
        assert 'sessions=5' in page.locator('#nux-plan-link').input_value()
        page.locator('#nux-plan-pin').click()
        assert 'saved' in page.locator('#nux-plan-message').inner_text().lower()
        page.locator('#nux-plan-pin').click()
        assert 'already saved' in page.locator('#nux-plan-message').inner_text().lower()
        assert page.evaluate("JSON.parse(localStorage.getItem('nexus-viewing-setups-v1')).length")==1
        go('/my-nexus/#saved-viewing-setups')
        assert page.locator('.nux-saved-item').count()==1
        link=page.locator('.nux-saved-item a').get_attribute('href')
        go(link.replace('https://nexustimeline.com',''))
        assert page.locator('#n5-days').input_value()=='5'
        page.locator('#n3-plan').select_option('saved-only')
        assert page.locator('#nux-plan-copy').is_disabled()
        assert page.locator('#nux-plan-pin').is_disabled()
        go('/my-nexus/#saved-viewing-setups')
        page.locator('.nux-saved-item button').click()
        assert page.locator('.nux-saved-item').count()==0
        go('/watch-planner/?route=doomsday-quick&setup=1&hours=999&sessions=0')
        assert 1<=float(page.locator('#n5-hours').input_value())<=24
        assert 1<=int(page.locator('#n5-days').input_value())<=30
        page.locator('#n38-reset').click()
        assert page.locator('#n5-hours').input_value()=='4'
    test('O6B reusable viewing setup and private saved plans',o6_saved_setups)
    def p2_personal_discovery():
        go('/my-nexus/')
        original=page.evaluate("localStorage.getItem('nexus-v3-watch-v1')")
        try:
            page.evaluate("""localStorage.setItem('nexus-v3-watch-v1',JSON.stringify({watched:['movies/iron-man/'],saved:['movies/x-men/'],episodes:{'shows/loki-season-1/':[1]}}))""")
            page.reload(wait_until='load')
            panel=page.locator('#personal-discovery')
            assert panel.locator('[data-discovery-path="shows/loki-season-1/"]').first.is_visible()
            assert 'next episode 2' in panel.locator('[data-discovery-path="shows/loki-season-1/"]').first.inner_text().lower()
            assert 'from your watchlist' in panel.locator('[data-discovery-path="movies/x-men/"]').first.text_content().lower()
            panel.locator('#nux-discovery-guides [data-discovery-path="characters/iron-man/"]').wait_for(timeout=10000)
            panel.locator('#nux-discovery-scope').select_option('xmen')
            assert panel.locator('#nux-discovery-watch [data-discovery-path="movies/x-men/"]').count()==1
            assert panel.locator('#nux-discovery-watch [data-discovery-path="shows/loki-season-1/"]').count()==0
            panel.locator('#nux-discovery-scope').select_option('mcu')
            assert panel.locator('#nux-discovery-watch [data-discovery-path="movies/iron-man/"]').count()==0
            assert panel.locator('#nux-discovery-watch [data-discovery-path="movies/x-men/"]').count()==0
            page.evaluate("localStorage.setItem('nexus-v3-watch-v1',JSON.stringify({watched:[],saved:[],episodes:{}}))")
            page.reload(wait_until='load')
            assert panel.locator('#nux-discovery-watch [data-discovery-path="movies/iron-man/"]').count()==1
            assert '0 of' in panel.locator('#nux-discovery-status').inner_text()
            page.locator('#personal-discovery').screenshot(path=str(OUT/'p2-personal-discovery.png'))
        finally:
            page.evaluate("""original=>{if(original===null)localStorage.removeItem('nexus-v3-watch-v1');else localStorage.setItem('nexus-v3-watch-v1',original)}""",original)
    test('P2 local discovery, progress, watchlist, scopes and cold start',p2_personal_discovery)
    def p3_daily_discovery_and_review():
        go('/daily-nexus/')
        cards=page.locator('#nux-daily-cards [data-daily-entry]')
        cards.first.wait_for(timeout=10000)
        assert cards.count()==4
        today=page.locator('#nux-discovery-date').inner_text()
        entries=cards.evaluate_all("nodes=>nodes.map(n=>n.dataset.dailyEntry)")
        page.locator('#nux-discovery-prev').click()
        assert page.locator('#nux-discovery-date').inner_text()!=today
        assert cards.evaluate_all("nodes=>nodes.map(n=>n.dataset.dailyEntry)")!=entries
        for i in range(5):page.locator('#nux-discovery-prev').click()
        assert page.locator('#nux-discovery-prev').is_disabled()
        page.locator('#nux-discovery-today').click()
        assert page.locator('#nux-discovery-date').inner_text()==today
        assert cards.evaluate_all("nodes=>nodes.map(n=>n.dataset.dailyEntry)")==entries
        assert page.evaluate("window.NEXUS_DAILY.questions.length")==76
        page.locator('#daily-discoveries').screenshot(path=str(OUT/'p3-daily-discoveries.png'))
        keys=['nexus-v8-review-v1','nexus-v8-practice-v1']
        original=page.evaluate("keys=>keys.map(k=>localStorage.getItem(k))",keys)
        try:
            page.evaluate("localStorage.setItem('nexus-v8-review-v1','[0]')")
            page.reload(wait_until='load')
            page.locator('#n8-pool').select_option('review')
            assert '1 questions available' in page.locator('#n8-available').text_content()
            page.locator('#n8-start').click()
            assert page.locator('#n8-question').text_content()==page.evaluate("window.NEXUS_DAILY.questions[0][0]")
            correct=page.evaluate("window.NEXUS_DAILY.questions[0][2]")
            page.locator('#n8-answers [data-choice="'+str(correct)+'"]').click()
            assert '0 questions' in page.locator('#n8-review-status').text_content()
            page.locator('#n8-next').click()
            assert page.locator('#n8-result').is_visible()
            assert page.evaluate("JSON.parse(localStorage.getItem('nexus-v8-review-v1')).length")==0
            page.locator('#n8-result button').click()
            assert page.locator('#n8-start').is_disabled()
            page.locator('#n8-pool').select_option('all')
            page.locator('#n8-start').click()
            question=page.locator('#n8-question').text_content()
            wrong=page.evaluate("q=>{const row=window.NEXUS_DAILY.questions.find(x=>x[0]===q);return (row[2]+1)%4}",question)
            page.locator('#n8-answers [data-choice="'+str(wrong)+'"]').click()
            assert page.evaluate("JSON.parse(localStorage.getItem('nexus-v8-review-v1')).length")==1
        finally:
            page.evaluate("([keys,vals])=>keys.forEach((k,i)=>vals[i]===null?localStorage.removeItem(k):localStorage.setItem(k,vals[i]))",[keys,original])
    test('P3 daily archive rotation and missed-question review',p3_daily_discovery_and_review)
    def p4_achievements():
        go('/my-nexus/activity/')
        keys=['nexus-v3-watch-v1','nexus-v4-trivia-v1','nexus-v8-practice-v1']
        original=page.evaluate("keys=>keys.map(k=>localStorage.getItem(k))",keys)
        try:
            page.evaluate("""()=>{const watched=window.NEXUS_CATALOG.filter(x=>x.group==='MCU'&&x.phase<=3).map(x=>x.path);localStorage.setItem('nexus-v3-watch-v1',JSON.stringify({watched,saved:[],episodes:{}}));localStorage.setItem('nexus-v8-practice-v1',JSON.stringify({rounds:5,correct:25,answered:25,perfect:3}));const daily={};for(let i=1;i<=5;i++)daily['2026-01-0'+i]={question:0,choice:window.NEXUS_DAILY.questions[0][2]};localStorage.setItem('nexus-v4-trivia-v1',JSON.stringify(daily))}""")
            page.reload(wait_until='load')
            panel=page.locator('#achievements')
            assert panel.locator('[data-badge]').count()==14
            for badge in ('first','five','ten','infinity-saga','daily-five','practice-five','perfect-three'):
                assert panel.locator('[data-badge="'+badge+'"]').get_attribute('data-earned')=='true',badge
            assert panel.locator('[data-badge="hundred"]').get_attribute('data-earned')=='false'
            panel.locator('#nux-badge-select').select_option('infinity-saga')
            assert 'Infinity Saga' in panel.locator('#nux-badge-text').input_value()
            assert 'movies/' not in panel.locator('#nux-badge-text').input_value()
            with page.expect_download(timeout=10000) as dl:
                panel.locator('#nux-badge-download').click()
            assert dl.value.suggested_filename=='nexus-badge-infinity-saga.png'
            dl.value.save_as(str(OUT/'p4-infinity-saga.png'))
            panel.screenshot(path=str(OUT/'p4-achievements.png'))
            page.evaluate("localStorage.setItem('nexus-v3-watch-v1',JSON.stringify({watched:[],saved:[],episodes:{}}));localStorage.removeItem('nexus-v4-trivia-v1');localStorage.removeItem('nexus-v8-practice-v1')")
            page.reload(wait_until='load')
            assert panel.locator('[data-earned="true"]').count()==0
            assert panel.locator('#nux-badge-download').is_disabled()
        finally:
            page.evaluate("([keys,vals])=>keys.forEach((k,i)=>vals[i]===null?localStorage.removeItem(k):localStorage.setItem(k,vals[i]))",[keys,original])
    test('P4 earned badge calculation, empty state and PNG sharing',p4_achievements)
    def p5_css_bundle_rendering():
        report_path=OUT/'css-bundles.json'
        if not report_path.is_file():
            # Source-only developer runs remain supported; CI always builds bundles.
            return
        report=json.loads(report_path.read_text())
        assert report['homepage']['after_requests']<report['homepage']['before_requests']
        assert report['pages_with_fewer_css_requests']>0
        go('/')
        links=page.locator('link[rel=stylesheet][href^="/assets/nexus-css-"]')
        assert links.count()>=1
        assert links.evaluate_all("nodes=>nodes.every(n=>n.sheet&&n.sheet.cssRules.length>0)")
        assert page.locator('.comic-hero').is_visible()
        go('/my-nexus/activity/')
        assert page.locator('#achievements [data-badge]').count()==14
        go('/watch-planner/')
        assert page.locator('#n3-plan-list article').count()>0
    test('P5 ordered production CSS bundles and representative rendering',p5_css_bundle_rendering)
    def p5b_keyboard_navigation():
        go('/characters/')
        a=page.locator('main a[data-quick]').first
        a.focus()
        a.press('Enter')
        modal=page.locator('#modal')
        modal.wait_for(state='visible',timeout=10000)
        assert page.locator('main').evaluate('e=>e.inert')
        assert page.locator('.mclose').evaluate('e=>e===document.activeElement')
        page.keyboard.press('Shift+Tab')
        assert modal.evaluate('e=>e.contains(document.activeElement)')
        page.keyboard.press('Tab')
        assert page.locator('.mclose').evaluate('e=>e===document.activeElement')
        page.keyboard.press('Escape')
        assert modal.is_hidden()
        assert not page.locator('main').evaluate('e=>e.inert')
        assert a.evaluate('e=>e===document.activeElement')
        go('/')
        if (OUT/'accessibility-source.json').is_file():
            assert page.locator('main').get_attribute('tabindex')=='-1'
            assert page.locator('script[src="/assets/nexus-v5.js"]').count()==0
        page.locator('[data-search-open]').click()
        search=page.locator('.archive-search')
        search.locator('input').fill('wanda')
        search.locator('a.search-result').first.wait_for()
        search.locator('input').press('ArrowDown')
        assert search.locator('a.search-result').first.evaluate('e=>e===document.activeElement')
        page.keyboard.press('ArrowUp')
        assert search.locator('input').evaluate('e=>e===document.activeElement')
        page.keyboard.press('Escape')
        assert search.is_hidden()
        assert page.locator('[data-search-open]').evaluate('e=>e===document.activeElement')
    test('P5B keyboard modal, focus return and search navigation',p5b_keyboard_navigation)
    def p5d_editorial_rendering():
        go('/avengers-doomsday-guide/')
        main=page.locator('main')
        assert 'VOX Saudi Arabia' in main.inner_text()
        assert 'previous Marvel viewing is optional' in main.inner_text()
        assert page.locator('#watch').is_visible()
        page.screenshot(path=str(OUT/'p5d-doomsday-guide-desktop.png'))
        go('/doomsday-character-guide/')
        assert page.locator('article.dc-character').count()==36
        assert page.locator('#recap-kate .dc-cast').inner_text()=='Official cast'
        assert page.locator('#recap-love .dc-cast').inner_text()=='Official teaser appearance'
        assert 'not principal billing' in page.locator('#recap-monica .dc-cast').inner_text()
        page.screenshot(path=str(OUT/'p5d-character-guide-desktop.png'))
        go('/multiverse-earth-numbers/')
        earth828=page.locator('[data-world="828"]')
        assert earth828.locator('.n4-badge').text_content().strip()=='Screen designation'
        assert earth828.locator('.n4-badge').inner_text().strip().casefold()=='screen designation'
        assert page.locator('tr').filter(has_text='Earth-828').filter(has_text='Screen designation').count()==1
        page.locator('[data-world-filter="Screen designation"]').click()
        assert earth828.is_visible(), 'Earth-828 should appear in screen-designation results'
        page.locator('[data-world-filter="Archive designation"]').click()
        assert earth828.is_hidden(), 'Earth-828 should not appear in archive-designation results'
        go('/x-men-timeline/')
        assert page.locator('.tl-row').filter(has_text='The New Mutants').filter(has_text='Undated').count()==1
        go('/encyclopedia/latverian-witches/')
        assert 'Haazareth' in page.locator('main').inner_text()
        assert 'official attraction material' in page.locator('main').inner_text()
        go('/movies/ghost-rider-spirit-of-vengeance/')
        assert 'second Nicolas Cage Ghost Rider film' in page.locator('main').inner_text()
        assert 'Made before Marvel Studios existed' not in page.locator('main').inner_text()
    test('P5D editorial evidence and chronology rendering',p5d_editorial_rendering)
    def phase3_viewing_routes():
        go('/avengers-doomsday-guide/')
        page.locator('a.chip[href="#after-viewing"]').click()
        section=page.locator('#after-viewing')
        assert section.is_visible()
        assert section.locator('a.enc-card').count()==4
        assert 'does not reveal the new film' in section.inner_text()
        assert 'not verified the finished film' in section.inner_text()
        go('/doomsday-post-credit-scenes/')
        assert 'not the credits-scene count for Avengers: Doomsday' in page.locator('main').inner_text()
        assert page.locator('article.n17-scene').count()==6
        go('/movies/avengers-doomsday/')
        assert page.locator('a[href="/avengers-doomsday-guide/#after-viewing"]').is_visible()
        for slug in ['howard-the-duck','the-punisher-1989','captain-america','the-punisher-2004','man-thing','punisher-war-zone']:
            go('/movies/'+slug+'/')
            assert 'Made before Marvel Studios existed' not in page.locator('main').inner_text()
            assert page.locator('meta[name="description"]').get_attribute('content').find('Made before Marvel Studios existed')==-1
    test('Phase III after-viewing navigation and legacy film descriptions',phase3_viewing_routes)
    def phase_iii_03_sony_archive():
        for slug in ('venom','venom-let-there-be-carnage','venom-the-last-dance','morbius','madame-web','kraven-the-hunter'):
            go('/movies/'+slug+'/')
            assert page.locator('#sony-viewing-context').count()==1
            assert page.locator('main .plot').text_content().strip()
            assert page.locator('#sony-viewing-context a[href*="sonypictures.com"]').count()>=1
            assert 'Part of Sony' not in page.locator('main .plot').text_content()
            assert page.locator('meta[name="description"]').get_attribute('content')==page.locator('meta[property="og:description"]').get_attribute('content')
            assert page.locator('[data-watch="movies/'+slug+'/"]').count()==1
        go('/beyond-the-mcu/#sony-viewing-routes')
        links=page.locator('#sony-viewing-routes ol a').evaluate_all("els=>els.map(e=>e.getAttribute('href'))")
        assert links==['/movies/venom/','/movies/venom-let-there-be-carnage/','/movies/venom-the-last-dance/']
        assert page.locator('#sony-viewing-routes').is_visible()
    test('Phase III-03 Sony title profiles and trilogy viewing order',phase_iii_03_sony_archive)
    def phase_iii_04_eternals_profiles():
        for slug,count in [('kingo',4),('thena',3),('ajak',3),('ikaris',4),('sersi',5)]:
            go('/characters/'+slug+'/')
            assert page.locator('#eternals-character-context').count()==1
            assert page.locator('.ctl-row').count()==count,slug
            assert page.locator('#eternals-character-context a[href*="d23.com"]').count()==1
            assert page.locator('#eternals-character-context').is_visible()
        go('/characters/kingo/')
        assert 'Taken by Arishem' in page.locator('.open-archive-status').text_content()
        go('/encyclopedia/eternals/#eternals-roster')
        assert page.locator('#eternals-roster tbody tr').count()==10
        assert page.locator('#eternals-roster tbody a').count()==5
        go('/movies/eternals/')
        assert page.locator('#eternals-story-context').is_visible()
        assert page.locator('a[href="/encyclopedia/eternals/#eternals-roster"]').count()==1
    test('Phase III-04 Eternals character profiles and ten-member roster',phase_iii_04_eternals_profiles)
    def phase_iii_05_cosmic_chain():
        for route,section in [["/encyclopedia/celestials/","cosmic-cycle"],["/encyclopedia/deviants/","deviant-history"],["/places/celestial-island/","island-resource-history"],["/encyclopedia/adamantium/","adamantium-continuities"],["/movies/captain-america-brave-new-world/","celestial-island-context"],["/encyclopedia/sam-wilson-captain-america/","sam-mantle-context"],["/encyclopedia/eternals/","eternals-legacy"]]:
            go(route)
            assert page.locator('#'+section).count()==1,route
            assert page.locator('#'+section+' a[target="_blank"]').count()>=2,route
            assert page.locator('#'+section).is_visible(),route
        go('/encyclopedia/adamantium/')
        assert page.locator('#adamantium-continuities tbody tr').count()==3
        assert page.locator('#adamantium-continuities a[href="/encyclopedia/weapon-x/"]').count()==1
        go('/places/celestial-island/')
        assert 'No permanent population established' in page.locator('.facts-grid').text_content()
    test('Phase III-05 connected Celestial history and adamantium continuity',phase_iii_05_cosmic_chain)
    def phase_iii_06_story_connections():
        for route,link,source_count in [["/shows/loki-season-2/","/encyclopedia/time-variance-authority/",2],["/movies/deadpool-and-wolverine/","/movies/logan/",2],["/movies/spider-man-no-way-home/","/movies/doctor-strange-in-the-multiverse-of-madness/",2],["/movies/doctor-strange-in-the-multiverse-of-madness/","/movies/spider-man-no-way-home/",2],["/movies/the-marvels/","/characters/monica-rambeau/",2],["/movies/thunderbolts/","/encyclopedia/new-avengers/",2],["/movies/the-fantastic-four-first-steps/","/movies/thunderbolts/",2],["/encyclopedia/incursions/","/movies/doctor-strange-in-the-multiverse-of-madness/",4],["/encyclopedia/anchor-beings/","/movies/logan/",2],["/encyclopedia/time-variance-authority/","/shows/loki-season-2/",2],["/road-to-doomsday/","/shows/loki-season-2/",6]]:
            go(route)
            section=page.locator('#story-evidence-chain')
            assert section.count()==1 and section.is_visible(),route
            assert section.locator('a[href="'+link+'"]').count()==1,route
            assert section.locator('a[target="_blank"]').count()==source_count,route
            assert 'What remains unresolved:' in section.text_content(),route
    test('Phase III-06 released story evidence chains and continuity boundaries',phase_iii_06_story_connections)
    def phase_iii_07_visual_starts():
        for route,count in [["/multiverse-map/",9],["/relationship-explorer/",9],["/character-journeys/",4],["/artifact-histories/",3],["/marvel-events/",8],["/places/",7],["/road-to-doomsday/",7],["/explore/",7]]:
            go(route)
            box=page.locator('#visual-starts')
            assert box.is_visible() and box.locator('a').count()==count,route
        go('/multiverse-map/#world-828')
        assert page.locator('#nx-world-select').input_value()=='828'
        page.locator('#nx-world-select').select_option('10005')
        assert page.locator('#world-10005').is_visible()
        assert page.locator('#nx-world-jump').get_attribute('href')=='#world-10005'
        page.locator('[data-map-choice="838"]').click()
        assert page.locator('#nx-world-select').input_value()=='838'
        page.locator('#nx-map-reset').click()
        assert page.locator('#nx-world-select').input_value()=='616'
        go('/character-journeys/?entry=characters%2Fprofessor-x%2F&compare=characters%2Fmagneto%2F')
        page.wait_for_function("document.querySelector('#nj-primary').value==='characters/professor-x/' && document.querySelector('#nj-compare').value==='characters/magneto/'")
        go('/artifact-histories/?entry=encyclopedia%2Fspace-stone%2F&compare=encyclopedia%2Ftesseract%2F')
        page.wait_for_function("document.querySelector('#nj-primary').value==='encyclopedia/space-stone/' && document.querySelector('#nj-compare').value==='encyclopedia/tesseract/'")
    test('Phase III-07 guided visual starts and synchronized world picker',phase_iii_07_visual_starts)
    def phase_iii_08_atlas_consistency():
        go('/artifacts/')
        assert 'Compare 35 selected object histories' in page.locator('main').text_content()
        go('/places/?entry=places%2Fcelestial-island%2F')
        page.wait_for_function("document.querySelector('#ne-panel').textContent.includes('contested adamantium')")
        assert 'No permanent population established' in page.locator('#ne-panel').text_content()
        go('/places/?entry=places%2Fwitches-road%2F')
        page.wait_for_function("document.querySelector('#ne-panel').textContent.includes('created by Billy')")
        go('/places/?entry=places%2Ftva%2F')
        page.wait_for_function("document.querySelector('#ne-panel').textContent.includes('precise spatial relationship')")
        go('/places/witches-road/')
        assert page.locator('meta[name="description"]').get_attribute('content')==page.locator('meta[property="og:description"]').get_attribute('content')
    test('Phase III-08 atlas directory, explorer and dossier consistency',phase_iii_08_atlas_consistency)
    def phase_iv_02_evidence_readiness():
        go('/avengers-doomsday-guide/')
        section=page.locator('#doomsday-evidence-status')
        assert section.is_visible()
        assert section.locator('a[href="#after-viewing"]').count()==1
        assert section.locator('a[href="#facts"]').count()==1
        assert section.locator('a[href="/editorial-standards/#screen-evidence-policy"]').count()==1
        go('/editorial-standards/#screen-evidence-policy')
        assert page.locator('#screen-evidence-policy').is_visible()
        go('/fan-theories/')
        assert page.locator('a[href="/editorial-standards/#screen-evidence-policy"]').count()==1
    test('Phase IV-02 spoiler-safe evidence navigation',phase_iv_02_evidence_readiness)
    def phase_viii_02_story():
        go('/movies/avengers-doomsday/')
        section=page.locator('#reported-opening-story')
        assert section.count()==1 and section.get_attribute('open') is None
        section.locator('summary').click()
        assert section.get_attribute('open') is not None
        assert section.locator('a[target="_blank"]').count()==13
        assert section.locator('a[href="/characters/spider-man-tobey-maguire/"]').count()==1
        assert section.locator('a[href="/characters/peggy-carter/"]').count()==1
        assert 'Opening crossover' in section.inner_text()
        assert 'not direct viewing' in section.inner_text()
        assert section.locator('a[href="/characters/gambit/"]').count()==1
        assert section.locator('a[href="/characters/cyclops/"]').count()==1
        assert 'Three threatened realities' in section.inner_text()
        assert 'Early crisis and proposed response' in section.inner_text()
        section.locator('summary').click()
        assert section.get_attribute('open') is None
        assert not any(h.is_visible() for h in section.locator('h3,h4').all())
        for route in ['/doomsday-character-guide/','/multiverse-map/']:
            go(route)
            assert page.locator('main a[href="/movies/avengers-doomsday/#reported-opening-story"]').count()==1
    test('VIII-02 opt-in opening story evidence',phase_viii_02_story)
    def phase_viii_05_06():
        go('/doomsday-post-credit-scenes/')
        credits=page.locator('#doomsday-credits-availability')
        assert credits.is_visible()
        assert 'Infinity Vision' in credits.inner_text()
        assert credits.locator('a[target="_blank"]').count()==4
        assert page.locator('article.n17-scene').count()==6
        go('/multiverse-saga-post-credit-scenes/')
        assert page.locator('main a[href="/doomsday-post-credit-scenes/#doomsday-credits-availability"]').count()==1
        go('/movies/avengers-secret-wars/')
        assert page.locator('#after-doomsday a[href="/doomsday-post-credit-scenes/#doomsday-credits-availability"]').count()==1
        go('/movies/avengers-doomsday/')
        story=page.locator('#reported-opening-story')
        assert story.get_attribute('open') is None
        story.locator('summary').click()
        filt=story.locator('[data-story-filter]')
        filt.select_option('encounters')
        assert story.locator('[data-story-topic="encounters"]').is_visible()
        assert not story.locator('[data-story-topic="alliance"]').is_visible()
        assert '1 of 4' in story.locator('[data-story-status]').inner_text()
        filt.select_option('all')
        assert all(s.is_visible() for s in story.locator('[data-story-topic]').all())
        assert '4 of 4' in story.locator('[data-story-status]').inner_text()
        story.locator('summary').click()
        assert not filt.is_visible()
    test('VIII-05–06 credits availability and spoiler-gated topic explorer',phase_viii_05_06)
    def phase_iv_03_mutant_profiles():
        for route,links,sources in [["/characters/beast/",4,3],["/characters/cyclops/",3,3],["/characters/storm/",3,2],["/characters/nightcrawler/",3,2],["/characters/mystique/",4,2],["/characters/rogue/",5,3],["/characters/iceman/",4,3],["/characters/kitty-pryde/",3,2],["/characters/colossus/",4,3],["/characters/gambit/",3,2],["/characters/x-23/",4,2],["/characters/cassandra-nova/",4,2]]:
            go(route)
            section=page.locator('#screen-history-context')
            assert section.count()==1 and section.is_visible(),route
            assert section.locator('.enc-links a').count()==links,route
            assert section.locator('a[target="_blank"]').count()==sources,route
            assert 'No new Doomsday plot claims' in section.text_content(),route
    test('Phase IV-03 mutant screen histories and continuity boundaries',phase_iv_03_mutant_profiles)
    def phase_iv_03b_avengers_profiles():
        for route,links,sources in [["/characters/yelena-belova/",6,3],["/characters/red-guardian/",5,2],["/characters/us-agent/",5,3],["/characters/ghost/",5,3],["/characters/sentry/",4,2],["/characters/valentina-allegra-de-fontaine/",5,3],["/characters/winter-soldier/",5,2],["/characters/war-machine/",4,2],["/characters/hawkeye/",5,2],["/characters/black-widow/",5,3],["/characters/hulk/",5,2],["/characters/monica-rambeau/",6,2]]:
            go(route)
            section=page.locator('#screen-history-context')
            assert section.count()==1 and section.is_visible(),route
            assert section.locator('.enc-links a').count()==links,route
            assert section.locator('a[target="_blank"]').count()==sources,route
            assert 'No new Doomsday plot claims' in section.text_content(),route
        go('/characters/war-machine/')
        assert 'precise substitution date' in page.locator('dl.facts').text_content()
        go('/characters/hawkeye/')
        assert 'permanent retirement is not established' in page.locator('dl.facts').text_content()
    test('Phase IV-03B Avengers screen histories and identity boundaries',phase_iv_03b_avengers_profiles)
    def phase_iv_03c_cosmic_profiles():
        for route,links,sources in [["/characters/mister-fantastic/",5,3],["/characters/invisible-woman/",5,3],["/characters/human-torch/",4,3],["/characters/the-thing/",5,3],["/characters/silver-surfer/",6,3],["/characters/galactus/",6,3],["/characters/doctor-doom/",5,3],["/encyclopedia/franklin-richards/",6,2],["/characters/adam-warlock/",5,3],["/characters/the-high-evolutionary/",5,3]]:
            go(route)
            section=page.locator('#screen-history-context')
            assert section.count()==1 and section.is_visible(),route
            assert section.locator('.enc-links a').count()==links,route
            assert section.locator('a[target="_blank"]').count()==sources,route
            assert 'No new Doomsday plot claims' in section.text_content(),route
        go('/characters/silver-surfer/')
        assert 'subsequent fate unknown' in page.locator('dl.facts').text_content()
        go('/characters/galactus/')
        assert 'death and exact destination not established' in page.locator('dl.facts').text_content()
    test('Phase IV-03C Fantastic Four and cosmic profiles',phase_iv_03c_cosmic_profiles)
    def phase_iv_03d_mystic_profiles():
        for route,links,sources in [["/characters/doctor-strange/",6,3],["/characters/scarlet-witch/",6,3],["/characters/wong/",5,3],["/characters/clea/",4,2],["/characters/america-chavez/",5,2],["/characters/loki/",5,2],["/characters/sylvie/",5,2],["/characters/kang/",5,3],["/characters/mobius-m-mobius/",5,2],["/characters/miss-minutes/",4,2],["/characters/agatha-harkness/",4,2],["/characters/wiccan/",6,3]]:
            go(route)
            section=page.locator('#screen-history-context')
            assert section.count()==1 and section.is_visible(),route
            assert section.locator('.enc-links a').count()==links,route
            assert section.locator('a[target="_blank"]').count()==sources,route
            assert 'No new Doomsday plot claims' in section.text_content(),route
        for route,expected in [['/characters/clea/','Portal-opening demonstrated'],['/characters/mobius-m-mobius/','Steps away from the TVA'],['/characters/scarlet-witch/','Seen awakening after Doom addresses her']]:
            go(route)
            assert expected in page.locator('dl.facts').text_content(),route
    test('Phase IV-03D mystic and multiverse character boundaries',phase_iv_03d_mystic_profiles)
    def phase_iv_03e_street_profiles():
        for route,links,sources in [["/characters/daredevil/",6,4],["/characters/kingpin/",6,3],["/characters/punisher/",5,3],["/characters/jessica-jones/",5,3],["/characters/luke-cage/",5,2],["/characters/iron-fist-danny-rand/",5,2],["/characters/moon-knight/",2,1],["/characters/maya-lopez/",4,3],["/characters/bullseye-dex/",5,2],["/characters/foggy-nelson/",5,3],["/characters/karen-page/",5,2],["/characters/kilgrave/",4,3]]:
            go(route)
            section=page.locator('#screen-history-context')
            assert section.count()==1 and section.is_visible(),route
            assert section.locator('.enc-links a').count()==links,route
            assert section.locator('a[target="_blank"]').count()==sources,route
            assert 'No new Doomsday plot claims' in section.text_content(),route
        for route,expected in [['/characters/daredevil/','Daredevil (2015)'],['/characters/punisher/','Daredevil (2016, season 2)'],['/characters/kingpin/','Relinquishes the mayoralty']]:
            go(route)
            assert expected in page.locator('dl.facts').text_content(),route
    test('Phase IV-03E street-level histories and first appearances',phase_iv_03e_street_profiles)
    def phase_iv_03f_legacy_profiles():
        for route,links,sources in [["/characters/spider-man-tobey-maguire/",6,4],["/characters/spider-man-andrew-garfield/",5,3],["/characters/green-goblin/",4,3],["/characters/doctor-octopus/",4,3],["/characters/lizard-curt-connors/",3,3],["/characters/electro-max-dillon/",4,3],["/characters/sandman-flint-marko/",3,3],["/characters/venom/",6,3],["/characters/blade/",6,2],["/characters/elektra/",5,3],["/characters/ghost-rider-johnny-blaze/",4,3],["/characters/blackheart/",3,1]]:
            go(route)
            section=page.locator('#screen-history-context')
            assert section.count()==1 and section.is_visible(),route
            assert section.locator('.enc-links a').count()==links,route
            assert section.locator('a[target="_blank"]').count()==sources,route
            assert 'No new Doomsday plot claims' in section.text_content(),route
        go('/characters/venom/')
        assert 'Eddie survives The Last Dance' in page.locator('dl.facts').text_content()
    test('Phase IV-03F legacy and Sony character boundaries',phase_iv_03f_legacy_profiles)
    def phase_iv_03g_secondary_profiles():
        for route,links,sources in [["/characters/rocket/",4,2],["/characters/gamora/",5,2],["/characters/nebula/",5,3],["/characters/mantis/",4,2],["/characters/yondu-udonta/",3,2],["/characters/shuri/",5,3],["/characters/namor/",4,2],["/characters/valkyrie/",5,2],["/characters/jane-foster/",4,2],["/characters/heimdall/",5,2],["/characters/hela/",4,2],["/characters/gorr/",5,2]]:
            go(route)
            section=page.locator('#screen-history-context')
            assert section.count()==1 and section.is_visible(),route
            assert section.locator('.enc-links a').count()==links,route
            assert section.locator('a[target="_blank"]').count()==sources,route
            assert 'No new Doomsday plot claims' in section.text_content(),route
        go('/characters/hela/')
        assert 'Presumed dead after Ragnarok' in page.locator('dl.facts').text_content()
    test('Phase IV-03G secondary character histories and status',phase_iv_03g_secondary_profiles)
    def phase_iv_03h_character_directory():
        go('/characters/')
        assert page.locator('#character-review-scope').is_visible()
        assert page.locator('a.who').count()==186
        assert 'Coverage varies by character' in page.locator('main').text_content()
        assert page.locator('#character-review-scope a[href="/editorial-standards/#screen-evidence-policy"]').count()==1
    test('Phase IV-03H character directory coverage and review scope',phase_iv_03h_character_directory)
    def phase_iv_04abcd_encyclopedia():
        for route,links,sources in [["/encyclopedia/oxe-group/",4,2],["/encyclopedia/sentry-project/",4,2],["/encyclopedia/sword/",5,2],["/encyclopedia/damage-control/",4,2],["/encyclopedia/captain-america-shield/",5,2],["/encyclopedia/temporal-loom/",4,2],["/encyclopedia/tesseract/",5,2],["/encyclopedia/quantum-bands/",5,1],["/encyclopedia/darkhold/",4,2],["/encyclopedia/book-of-vishanti/",4,1],["/encyclopedia/witchcraft-runes/",4,2],["/encyclopedia/astral-projection/",5,2],["/places/quantum-realm/",6,2],["/places/dark-dimension/",6,2],["/places/mirror-dimension/",5,3],["/places/kamar-taj/",6,2]]:
            go(route)
            section=page.locator('#encyclopedia-context')
            assert section.count()==1 and section.is_visible(),route
            assert section.locator('.enc-links a').count()==links,route
            assert section.locator('a[target="_blank"]').count()==sources,route
            assert 'No new Doomsday plot claims' in section.text_content(),route
        go('/places/quantum-realm/')
        assert 'about five hours himself' in page.locator('main').text_content()
        go('/places/mirror-dimension/')
        assert 'occupants can still be harmed' in page.locator('main').text_content()
    test('Phase IV-04A-D encyclopedia continuity, source and location checks',phase_iv_04abcd_encyclopedia)
    def phase_iv_04efgh_encyclopedia():
        for route,links,sources in [["/encyclopedia/battle-of-new-york/",5,2],["/encyclopedia/battle-of-sokovia/",5,2],["/encyclopedia/avengers-civil-war/",5,2],["/encyclopedia/time-heist/",5,3],["/encyclopedia/incursions/",5,2],["/encyclopedia/anchor-beings/",5,1],["/encyclopedia/canon-events/",5,2],["/encyclopedia/consciousness-time-travel/",5,2],["/encyclopedia/planet-zero/",5,2],["/encyclopedia/quantum-gate-2015/",5,2],["/encyclopedia/symbiote-codex/",5,2],["/encyclopedia/light-power-entanglement/",5,2]]:
            go(route)
            section=page.locator('#encyclopedia-context')
            assert section.count()==1 and section.is_visible(),route
            assert section.locator('.enc-links a').count()==links,route
            assert section.locator('a[target="_blank"]').count()==sources,route
            assert 'No new Doomsday plot claims' in section.text_content(),route
        go('/encyclopedia/')
        assert page.locator('#encyclopedia-review-scope').is_visible()
        assert page.locator('main a.enc-card').count()==224
        go('/places/')
        assert page.locator('#atlas-review-scope').is_visible()
        assert page.locator('main a.pcard').count()==49
    test('Phase IV-04E-H encyclopedia context and directory coverage',phase_iv_04efgh_encyclopedia)
    def phase_iv_05_seo_growth():
        for route,title,desc in [["/places/sokovia/","Sokovia in Marvel: Fictional Country, Battle & Accords | Nexus Timeline","Sokovia is a fictional MCU country. Learn what happened in Age of Ultron, how Wanda and Zemo connect to it, and why the Sokovia Accords followed."],["/places/xandar/","Xandar in Marvel: Nova Corps, Power Stone & Thanos | Nexus Timeline","Explore Xandar in Guardians of the Galaxy, its Nova Corps and the Power Stone. Understand what is shown and what is reported about Thanos."],["/characters/kingpin/","Wilson Fisk (Kingpin): Daredevil, Echo & Born Again | Nexus Timeline","Follow Vincent D’Onofrio’s Wilson Fisk from Daredevil through Echo and Born Again, with his major relationships, political role and screen history."],["/characters/peggy-carter/","Peggy Carter: Agent Carter, Captain Carter & MCU History | Nexus Timeline","Explore Hayley Atwell’s Peggy Carter, her wartime and intelligence career, and how alternate Captain Carter stories differ from her main history."],["/multiverse-earth-numbers/","Marvel Earth Numbers Explained: Earth-616, 838, 828 & More | Nexus Timeline","Compare Marvel screen Earth numbers, including the MCU, Illuminati world, Fantastic Four and legacy universes. See evidence and continuity distinctions."],["/mcu-watch-order/","MCU Watch Order: Marvel Movies & Shows in Release Order (2026) | Nexus Timeline","Watch Marvel movies and shows in release order, organized by phase. Compare chronological order and choose a shorter Doomsday preparation route."],["/mcu-timeline/","MCU Timeline: Marvel Movies & Shows in Chronological Order (2026) | Nexus Timeline","Explore MCU movies and shows in chronological story order, with linked summaries and guidance for separate realities and upcoming titles."],["/encyclopedia/incursions/","Marvel Incursions Explained: What Happens When Universes Collide | Nexus Timeline","Understand incursions in Doctor Strange in the Multiverse of Madness, how they differ from timeline branches, and what remains unconfirmed."],["/explained/","Marvel Explained: Multiverse, Characters, Places & Story Guides | Nexus Timeline","Find concise Marvel story guides, from Earth numbers and incursions to Sokovia, Xandar, character journeys and Avengers crossover context."]]:
            go(route)
            assert page.title()==title,route
            assert page.locator('meta[name="description"]').get_attribute('content')==desc,route
        for route,links in [["/explained/",6],["/mcu-watch-order/",3],["/mcu-timeline/",3],["/multiverse-earth-numbers/",5],["/places/sokovia/",3],["/places/xandar/",3]]:
            go(route)
            section=page.locator('#search-topic-paths')
            assert section.count()==1 and section.is_visible(),route
            assert section.locator('a').count()==links,route
    test('Phase IV-05 search metadata and topic links',phase_iv_05_seo_growth)
    def phase_iv_06_daily_checkpoint():
        go('/daily-nexus/')
        keys=['nexus-v4-trivia-v1','nexus-timeline-challenge-v1','nexus-character-challenge-v1']
        original=page.evaluate("keys=>keys.map(k=>localStorage.getItem(k))",keys)
        try:
            page.evaluate("keys=>keys.forEach(k=>localStorage.removeItem(k))",keys)
            go('/daily-nexus/')
            assert '0 of 3' in page.locator('[data-nux-daily-status]').text_content()
            page.locator('#n6-answers button').first.click()
            assert '1 of 3' in page.locator('[data-nux-daily-status]').text_content()
            go('/timeline-challenge/')
            page.locator('#n13-check').click()
            go('/character-challenge/')
            page.locator('#n14-reveal').click()
            go('/my-nexus/')
            assert '3 of 3' in page.locator('[data-nux-daily-status]').text_content()
            assert page.locator('[data-nux-daily][data-completed="true"]').count()==3
            go('/')
            assert '3 of 3' in page.locator('[data-nux-daily-status]').text_content()
            page.evaluate("localStorage.setItem('nexus-timeline-challenge-v1','broken');document.dispatchEvent(new Event('nexus:daily-change'))")
            assert 'Some local records are unavailable' in page.locator('[data-nux-daily-status]').text_content()
        finally:
            page.evaluate("([keys,vals])=>keys.forEach((k,i)=>vals[i]===null?localStorage.removeItem(k):localStorage.setItem(k,vals[i]))",[keys,original])
    test('Phase IV-06 daily checkpoint shares actual local challenge records',phase_iv_06_daily_checkpoint)
    def phase_iv_06_planner_progress():
        go('/watch-planner/?route=release')
        key='nexus-v3-watch-v1'
        original=page.evaluate("k=>localStorage.getItem(k)",key)
        try:
            page.evaluate("k=>localStorage.setItem(k,JSON.stringify({watched:['movies/iron-man/'],saved:[],episodes:{}}))",key)
            go('/watch-planner/?route=release')
            assert page.locator('#nux-route-progress').evaluate("e=>e.value")==1
            assert '1 of ' in page.locator('#nux-route-progress-text').text_content()
            page.select_option('#n3-plan','saved-only')
            assert '0 released saved titles' in page.locator('#nux-route-progress-text').text_content()
            go('/explore/')
            assert page.locator('#explore-start-here a').count()==4
        finally:
            page.evaluate("([k,v])=>v===null?localStorage.removeItem(k):localStorage.setItem(k,v)",[key,original])
    test('Phase IV-06 planner completion and visitor start paths',phase_iv_06_planner_progress)
    mobile=browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,service_workers='block')
    mobile.route('**/*',lambda r:r.continue_() if r.request.url.startswith(base) or r.request.url.startswith('data:') else r.abort())
    m=mobile.new_page(); mobile_current=['']
    m.on('pageerror',lambda e:issues.append({'page':mobile_current[0],'type':'mobile_javascript_runtime','detail':str(e)[:500]}))
    for route in routes:
        try:
            mobile_current[0]=route
            m.goto(base+route,wait_until='load',timeout=15000)
            if m.evaluate('document.documentElement.scrollWidth > innerWidth+4'):issues.append({'page':route,'type':'mobile_overflow','detail':'Horizontal overflow at 390px'})
        except Exception as e:issues.append({'page':route,'type':'mobile_navigation_error','detail':str(e)[:500]})
    try:
        mobile_current[0]='/places/'
        m.goto(base+'/places/',wait_until='load')
        maps=m.locator('.map-canvas')
        assert maps.count()==3
        assert maps.evaluate_all("nodes=>nodes.every(n=>n.scrollWidth>n.clientWidth)")
        assert not m.evaluate('document.documentElement.scrollWidth > innerWidth+4')
        maps.first.evaluate("n=>n.scrollLeft=160")
        assert maps.first.evaluate("n=>n.scrollLeft")>0
        maps.first.screenshot(path=str(OUT/'atlas-mobile-scroll.png'))
        checks.append({'test':'atlas mobile scrolling','pass':True})
    except Exception as e:
        checks.append({'test':'atlas mobile scrolling','pass':False,'detail':str(e)[:500]})
    try:
        mobile_current[0]='/multiverse-map/'
        m.goto(base+'/multiverse-map/',wait_until='load')
        assert not m.evaluate('document.documentElement.scrollWidth > innerWidth+4')
        m.locator('[data-map-choice="1127"]').tap()
        assert m.locator('#world-1127').is_visible()
        m.screenshot(path=str(OUT/'multiverse-map-mobile.png'))
        mobile_current[0]='/relationship-explorer/'
        m.goto(base+'/relationship-explorer/',wait_until='load')
        m.locator('#nx-neighbors article').first.wait_for(timeout=10000)
        assert not m.evaluate('document.documentElement.scrollWidth > innerWidth+4')
        m.locator('#nx-neighbors button').first.tap()
        assert m.locator('#nx-back').is_enabled()
        m.screenshot(path=str(OUT/'relationship-explorer-mobile.png'))
        checks.append({'test':'M31/M32 mobile interaction and overflow','pass':True})
    except Exception as e:
        checks.append({'test':'M31/M32 mobile interaction and overflow','pass':False,'detail':str(e)[:500]})
    try:
        mobile_current[0]='/artifact-histories/'
        m.goto(base+'/artifact-histories/',wait_until='load')
        m.locator('.nj-panel').first.wait_for(timeout=10000)
        m.locator('#nj-compare').select_option('encyclopedia/mjolnir/')
        assert m.locator('.nj-panel').count()==2
        assert not m.evaluate('document.documentElement.scrollWidth > innerWidth+4')
        m.screenshot(path=str(OUT/'artifact-histories-mobile.png'))
        mobile_current[0]='/character-journeys/'
        m.goto(base+'/character-journeys/?entry=characters/loki/',wait_until='load')
        m.locator('.nj-track').first.wait_for(timeout=10000)
        assert m.locator('.nj-track').count()==2
        assert not m.evaluate('document.documentElement.scrollWidth > innerWidth+4')
        m.screenshot(path=str(OUT/'character-journeys-mobile.png'))
        checks.append({'test':'M33/M34 mobile comparison and overflow','pass':True})
    except Exception as e:
        checks.append({'test':'M33/M34 mobile comparison and overflow','pass':False,'detail':str(e)[:500]})
    try:
        mobile_current[0]='/places/'
        m.goto(base+'/places/?entry=places/wakanda/',wait_until='load')
        m.locator('#ne-panel[data-ne-selected="places/wakanda/"]').wait_for(timeout=10000)
        m.locator('#ne-category').select_option('headquarters')
        assert m.locator('#ne-list button').count()==6
        assert not m.evaluate('document.documentElement.scrollWidth > innerWidth+4')
        m.locator('#advanced-atlas').screenshot(path=str(OUT/'advanced-atlas-mobile.png'))
        mobile_current[0]='/marvel-events/'
        m.goto(base+'/marvel-events/',wait_until='load')
        m.locator('#ne-chains article').first.wait_for(timeout=10000)
        m.locator('#ne-chains button').first.tap()
        assert m.locator('#ne-panel[data-ne-selected="encyclopedia/battle-of-sokovia/"]').count()==1
        assert not m.evaluate('document.documentElement.scrollWidth > innerWidth+4')
        m.locator('#advanced-events').screenshot(path=str(OUT/'event-explorer-mobile.png'))
        checks.append({'test':'M35/M36 mobile filters and overflow','pass':True})
    except Exception as e:
        checks.append({'test':'M35/M36 mobile filters and overflow','pass':False,'detail':str(e)[:500]})
    try:
        mobile_current[0]='/universe-comparison/'
        m.goto(base+'/universe-comparison/',wait_until='load')
        m.locator('.nc-card[data-nc-world="828"]').wait_for(timeout=10000)
        m.locator('#nc-identity').select_option('reed')
        assert m.locator('#nc-versions article').count()==4
        assert not m.evaluate('document.documentElement.scrollWidth > innerWidth+4')
        m.screenshot(path=str(OUT/'universe-comparison-mobile.png'))
        mobile_current[0]='/watch-planner/'
        m.goto(base+'/watch-planner/?route=doomsday-combined',wait_until='load')
        assert m.locator('#n3-plan').input_value()=='doomsday-combined'
        m.locator('#n38-quick').tap()
        assert m.locator('#n5-hours').input_value()=='3'
        assert not m.evaluate('document.documentElement.scrollWidth > innerWidth+4')
        checks.append({'test':'M37/M38 mobile comparison and planner','pass':True})
    except Exception as e:
        checks.append({'test':'M37/M38 mobile comparison and planner','pass':False,'detail':str(e)[:500]})
    try:
        for width in (320, 768):
            m.set_viewport_size({'width':width,'height':844})
            mobile_current[0]='/'
            m.goto(base+'/',wait_until='load')
            assert not m.evaluate('document.documentElement.scrollWidth > innerWidth+4')
            m.locator('.nav-toggle').tap()
            assert m.locator('.nav-toggle').get_attribute('aria-expanded')=='true'
            assert m.locator('#main-tabs a[href="/explore/"]').is_visible()
            m.locator('#main-tabs a[href="/explore/"]').tap()
            m.wait_for_url(base+'/explore/',timeout=10000)
            m.locator('.nux-explore-group').first.wait_for(timeout=10000)
            assert m.locator('.nux-explore-group').count()>=3
            assert not m.evaluate('document.documentElement.scrollWidth > innerWidth+4')
            assert m.locator('.mobile-dock a').count()==6
            m.screenshot(path=str(OUT/f'n1-explore-{width}px.png'))
        checks.append({'test':'N1 mobile navigation and compact discovery','pass':True})
    except Exception as e:
        checks.append({'test':'N1 mobile navigation and compact discovery','pass':False,'detail':str(e)[:500] or traceback.format_exc()[-900:]})
    m.set_viewport_size({'width':390,'height':844})
    try:
        for route, name in [('/avengers-doomsday-guide/','doomsday-guide'),('/doomsday-character-guide/','character-guide'),('/multiverse-earth-numbers/','earth-numbers'),('/encyclopedia/baxter-foundation/','baxter-foundation')]:
            mobile_current[0]=route
            m.goto(base+route,wait_until='load')
            assert m.locator('main').is_visible()
            assert not m.evaluate('document.documentElement.scrollWidth > innerWidth+4'), route
            m.screenshot(path=str(OUT/f'p5d-{name}-mobile.png'))
        checks.append({'test':'P5D priority editorial pages mobile rendering','pass':True})
    except Exception as e:
        checks.append({'test':'P5D priority editorial pages mobile rendering','pass':False,'detail':str(e)[:500] or traceback.format_exc()[-900:]})
    browser.close()
report={'desktop_routes':len(routes),'mobile_samples':len(routes),'issues':issues,'interactions':checks,'scope':'Local Chromium smoke test; not exhaustive visual, accessibility or factual review. External requests blocked.'}
(OUT/'browser-smoke.json').write_text(json.dumps(report,indent=2))
print('M29 BROWSER SMOKE',json.dumps({'desktop_routes':len(routes),'mobile_samples':len(routes),'issue_count':len(issues),'issues_sample':issues[:20],'interactions':checks}))
