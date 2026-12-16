"""Пълна проверка на FIT в Chromium: всички екрани, менюта, бутони, прозорци.
Пуска се в два режима: уеб (без Capacitor) и „Android“ (с фалшиви плъгини)."""
import sys, json, asyncio
from playwright.async_api import async_playwright

import pathlib
URL = (pathlib.Path(__file__).resolve().parent.parent / "www" / "index.html").as_uri()
CLOUD = {}  # облачен архив на фалшивия FIT сървър (fit.test)
FAKE_CAP = """
window.__calls=[];
const mk=(name)=>new Proxy({}, {get:(t,k)=>async(...a)=>{ window.__calls.push(name+'.'+String(k));
  if(k==='checkPermissions'||k==='requestPermissions') return {display:'granted',location:'granted'};
  if(k==='getPending') return {notifications:[]};
  if(k==='getCurrentPosition') return {coords:{latitude:42.6977,longitude:23.3219}};
  if(k==='canOpenUrl') return {value:false};
  if(k==='addListener') return {remove(){}};
  return {}; }});
window.Capacitor={isNativePlatform:()=>true, Plugins:new Proxy({}, {get:(t,k)=>mk(String(k))})};
"""
WX = {"current":{"temperature_2m":14,"apparent_temperature":12,"relative_humidity_2m":70,"precipitation":0,"weather_code":2,"wind_speed_10m":10,"wind_gusts_10m":20,"uv_index":2,"pressure_msl":1015},
 "hourly":{"time":[f"2026-10-31T{h:02d}:00" for h in range(24)]+[f"2026-11-01T{h:02d}:00" for h in range(24)],"temperature_2m":[12]*48,"precipitation_probability":[10]*48,"weather_code":[2]*48,"wind_speed_10m":[8]*48},
 "daily":{"time":[f"2026-11-0{i}" for i in range(1,8)],"weather_code":[2,61,3,95,0,71,45],"temperature_2m_max":[16,14,15,12,18,2,9],"temperature_2m_min":[6]*7,"precipitation_probability_max":[10,80,20,90,0,60,30],"precipitation_sum":[0,5,0,12,0,3,0],"uv_index_max":[3]*7,"sunrise":["2026-11-01T06:55"]*7,"sunset":["2026-11-01T17:10"]*7,"wind_speed_10m_max":[15,20,10,55,8,25,12]}}
AQ = {"current":{"pm10":15,"pm2_5":8,"european_aqi":30}}
OVERPASS = {"elements":[{"type":"way","center":{"lat":42.67,"lon":23.31},"tags":{"name":"Южен парк","leisure":"park"}},
 {"type":"node","lat":42.56,"lon":23.29,"tags":{"name":"Черни връх","natural":"peak","ele":"2290"}},
 {"type":"way","center":{"lat":42.64,"lon":23.43},"tags":{"name":"Панчарево","natural":"water","water":"reservoir"}},
 {"type":"node","lat":42.6,"lon":23.3,"tags":{"name":"Хижа Алеко","tourism":"alpine_hut"}},
 {"type":"node","lat":42.699,"lon":23.325,"tags":{"name":"Pulse Fitness","leisure":"fitness_centre","opening_hours":"Mo-Su 07:00-23:00"}},
 {"type":"node","lat":42.694,"lon":23.318,"tags":{"leisure":"fitness_station"}},
 {"type":"way","center":{"lat":42.688,"lon":23.336},"tags":{"name":"Национален стадион „Васил Левски“","leisure":"stadium"}},
 {"type":"node","lat":42.697,"lon":23.33,"tags":{"amenity":"pharmacy","name":"Аптека Субра"}},
 {"type":"way","center":{"lat":42.693,"lon":23.31},"tags":{"amenity":"hospital","name":"УМБАЛ „Александровска“"}},
 {"type":"way","center":{"lat":42.6958,"lon":23.3328},"tags":{"name":"Храм-паметник „Св. Александър Невски“","tourism":"attraction"}},
 {"type":"node","lat":42.7,"lon":23.31,"tags":{"name":"Decathlon","shop":"sports"}},
 {"type":"node","lat":42.696,"lon":23.322,"tags":{"amenity":"drinking_water"}},
 {"type":"way","center":{"lat":42.686,"lon":23.322},"tags":{"name":"Басейн Спартак","leisure":"swimming_pool"}}]}

async def run(native):
    errs, logs = [], []
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width":390,"height":844}, geolocation={"latitude":42.6977,"longitude":23.3219}, permissions=["geolocation"])
        page = await ctx.new_page()
        page.on("pageerror", lambda e: errs.append("PAGEERROR: "+str(e)+" | "+(e.stack or "")[:600]))
        page.on("console", lambda m: logs.append(m.type+": "+m.text) if m.type in ("error",) else None)
        async def route(r):
            u = r.request.url
            if "api.open-meteo.com" in u: return await r.fulfill(json=WX)
            if "air-quality-api" in u: return await r.fulfill(json=AQ)
            if "overpass" in u: return await r.fulfill(json=OVERPASS)
            if "api.github.com" in u and "per_page" in u: return await r.fulfill(json=[{"tag_name":"v1.0.27","published_at":"2026-11-05T08:00:00Z","body":"### Какво ново\n- Напомняне за обновяване\n- Новости\n\nminNative: 14"},{"tag_name":"v1.0.26","published_at":"2026-11-05T06:00:00Z","body":"### Какво ново\n- Home & Street"}])
            if "api.github.com" in u: return await r.fulfill(json={"tag_name":"v1.0.12","body":"### Какво ново\n- Тест\n\nminNative: 11","assets":[{"name":"web.zip","browser_download_url":"https://x/web.zip"}]})
            if "openfoodfacts" in u:
                if "5449000000996" in u: return await r.fulfill(json={"status":1,"product":{"code":"5449000000996","product_name":"Протеинов шейк","brands":"Тест","allergens_tags":["en:milk"],"traces_tags":["en:soybeans"],"ingredients_text":"обезмаслено мляко, суроватъчен протеин, какао, E407, E955","nutriscore_grade":"a","nova_group":4,"additives_tags":["en:e407","en:e955"],"nutriments":{"energy-kcal_100g":60,"fat_100g":0.5,"saturated-fat_100g":0.3,"sugars_100g":3,"salt_100g":0.2,"proteins_100g":10,"fiber_100g":1},"serving_quantity":330}})
                return await r.fulfill(json={"status":0})
            if u.startswith("https://fit.test/api/backup"):
                m = r.request.method; i = u.split("id=")[-1] if "id=" in u else ""
                if m == "PUT":
                    j = json.loads(r.request.post_data or "{}"); CLOUD[j["id"]] = j["box"]; return await r.fulfill(json={"ok":True})
                if m == "GET": return await r.fulfill(json={"box":CLOUD[i]}) if i in CLOUD else await r.fulfill(status=404, json={"error":"not found"})
                if m == "DELETE": CLOUD.pop(i, None); return await r.fulfill(json={"ok":True})
            if u.startswith("https://fit.test/api/report"): CLOUD["reports"] = CLOUD.get("reports",0)+1; return await r.fulfill(json={"ok":True})
            if "nominatim" in u: return await r.fulfill(json=[{"lat":"42.69","lon":"23.32"}])
            if u.startswith("file://"): return await r.continue_()
            return await r.abort()
        await page.route("**/*", route)
        if native: await page.add_init_script(FAKE_CAP)
        await page.goto(URL)
        await page.wait_for_timeout(800)
        first_restore = await page.locator("#csRestore").count()
        # онбординг
        await page.click("#csOk")
        await page.fill("#o-name", "Тест")
        await page.click("#o-next"); await page.click("[data-g=muscle]"); await page.click("[data-g=posture]"); await page.click("#o-next")
        await page.click("[data-lim=knee]"); await page.click("#o-next"); await page.click("#o-next")
        await page.wait_for_timeout(2500)
        steps = []
        async def closesheets():
            for _ in range(3):
                if await page.locator("#scrim").count():
                    await page.evaluate("closeSheet()")
        async def step(name, js):
            try:
                await page.evaluate(js); await page.wait_for_timeout(350); steps.append("ok   "+name)
            except Exception as e:
                steps.append("FAIL "+name+": "+str(e)[:160])
            await closesheets()
        await closesheets()
        for t in ["today","plan","scan","mama","world"]:
            await step("tab "+t, f'show("{t}")')
        for sg in ["places","nature","events","pilates","food","weather","gyms","subst","shops","news","people"]:
            await step("seg "+sg, f'worldSeg="{sg}"; show("world")')
            await page.wait_for_timeout(300)
        # бутони
        await step("drawer", 'openDrawer()')
        await step("drawer item nature", 'openDrawer(); document.querySelector("[data-dr=\\"w:nature\\"]").click()')
        await step("ai sheet", 'aiSheet()'); await step("notif sheet", 'notifSheet()')
        await step("nav sheet", 'navSheet("LAVA LAB","LAVA LAB София")'); await page.wait_for_timeout(1500)
        await step("add place sheet", 'worldSeg="places"; show("world"); addPlaceSheet()')
        await step("class sheet book", 'classSheet("book","LAVA LAB")')
        await step("class sheet watch", 'classSheet("watch","Angel\'s Pilates")')
        await step("save class", 'classSheet("book","LAVA LAB"); document.querySelector("#cl-ok").click()')
        await step("save watch", 'classSheet("watch","LAVA LAB"); document.querySelector("#cl-ok").click()')
        await step("pilates render with data", 'worldSeg="pilates"; show("world")')
        await step("wspots free spot", 'const b=document.querySelector("[data-wspots]"); b&&b.click(); document.querySelector("#ws-v").value="7/8"; document.querySelector("#ws-ok").click()')
        await step("gotspot", 'worldSeg="pilates"; show("world"); const b=document.querySelector("[data-gotspot]"); b&&b.click()')
        await step("gym note", 'worldSeg="gyms"; show("world"); gymNoteSheet(0); document.querySelector("#gn-price").value="60 €"; document.querySelector("#gn-ok").click()')
        await step("allergy toggle", 'worldSeg="subst"; show("world"); document.querySelector("[data-alg=milk]").click()')
        await step("subst danger filter", 'substF="danger"; show("world")')
        await step("nat idea", 'worldSeg="nature"; show("world")'); await page.wait_for_timeout(1500)
        await step("nat sheet", 'showNatSheet(natCandidates())')
        await step("nat next", 'showNatSheet(natCandidates()); document.querySelector("#natNext").click()')
        await step("venues filter", 'worldSeg="food"; show("world"); document.querySelectorAll("[data-vf]")[1].click()')
        await step("after workout venue", 'afterWorkoutVenue()'); await page.wait_for_timeout(2600)
        await step("live: start from today", 'show("today"); const g=document.querySelector("#liveGo"); if(g){ g.click(); } else { document.querySelector("#quickGo").click(); document.querySelector("#qGo").click(); } document.querySelector("#rcSkip").click()')
        for i in range(3):
            await step(f"live: set {i+1}", 'document.querySelector("#lvStart").click(); document.querySelector("[data-kg=\'2.5\']") && document.querySelector("[data-kg=\'2.5\']").click(); document.querySelector("#lvEnd").click(); document.querySelector("#lvSkipRest") && document.querySelector("#lvSkipRest").click()')
        await step("livebar: visible on other tab, orange during set", 'show("today"); const b=document.querySelector("#liveBar"); if(!b||b.hidden) throw "no bar"; document.querySelector("#lbAct").click(); if(document.querySelector("#liveBar").dataset.st!=="set") throw "not set:"+document.querySelector("#liveBar").dataset.st')
        await step("livebar: end set from bar → rest green", 'document.querySelector("#lbAct").click(); const st=document.querySelector("#liveBar").dataset.st; if(st!=="rest"&&st!=="ready") throw "st "+st; document.querySelector("#lbAct").click(); show("live"); if(!document.body.classList.contains("live-on")) throw "no live-on"')
        await step("voice: reorder live by text", 'document.querySelector("#vcLive").click(); const ta=document.querySelector("#vcTxt"); ta.value="пътека, после лег преса"; ta.dispatchEvent(new Event("input"))')
        await page.wait_for_timeout(900)
        await step("voice: apply order", 'document.querySelector("#vcGo").click(); const s=liveSession(); if(s.exercises[0].machineId!=="tread") throw "first "+s.exercises[0].machineId; if(s.exercises[1].machineId!=="legpress") throw "second "+s.exercises[1].machineId')
        await step("live: switch machine", 'document.querySelectorAll("[data-lx]")[1].click()')
        await step("gym: route with pictures", 'const s=liveSession(); const n=document.querySelectorAll(".fg-stop .fg-pic").length; if(n!==s.exercises.length) throw "pics "+n; if(!document.querySelector(".fg-hero .fg-pic")) throw "no hero"; if(!document.querySelector("#fgSig")) throw "no signals btn"')
        await step("gym: kg quick buttons", 'const k=document.querySelector("#lvKg"); if(!k) throw "no kg (cardio first?)"; const a=parseFloat(k.textContent); document.querySelector("[data-fgk=\'5\']").click(); const b=parseFloat(k.textContent); if(b!==a+5) throw a+" -> "+b')
        await page.screenshot(path="/tmp/fit-live.png", full_page=True)
        await step("live: add machine sheet", 'document.querySelector("#lvAdd").click(); document.querySelector("#amNew").click(); document.querySelector("#nmN").value="Хак клек"; document.querySelector("#nmOk").click()')
        await step("live: set on new machine", 'document.querySelector("#lvStart").click(); document.querySelector("#lvEnd").click()')
        await step("live: edit set", 'document.querySelector("[data-ed]").click(); document.querySelector("#esR").value="11"; document.querySelector("#esOk").click()')
        await step("live: pause/resume", 'document.querySelector("#lvSkipRest") && document.querySelector("#lvSkipRest").click(); document.querySelector("#lvPause").click(); document.querySelector("#lvResume").click()')
        live = await page.evaluate('(()=>{const s=liveSession(); return s?FITCore.summary(s).sets+" серии, "+s.exercises.length+" уреда, state "+s.state:"няма"})()')
        steps.append("ok   ↳ live: "+live)
        await step("live: finish", 'document.querySelector("#lvFinish").click()')
        done = await page.evaluate('(()=>{const p=P(); return (p.log[todayISO()]||{}).complete+" | сесии "+p.wk.sessions.length+" | активна "+p.wk.activeId})()')
        steps.append("ok   ↳ след край: "+done)
        await step("voice: what I did (today card)", 'show("today"); document.querySelector("#vcToday").click(); document.querySelector("#vcB").click(); const ta=document.querySelector("#vcTxt"); ta.value="лег преса 3 серии по 80 кг, гребна 3 по 12, пътека 15 минути"; ta.dispatchEvent(new Event("input"))')
        await page.wait_for_timeout(900)
        await step("voice: save + remember as my day", 'document.querySelector("#vcRem").click(); document.querySelector("#vcGo").click(); const p=P(); const s=p.wk.sessions[p.wk.sessions.length-1]; if(!s.voice||FITCore.summary(s).sets!==7) throw "sets "+FITCore.summary(s).sets; if(FITCore.lastByMachine([s]).legpress.weightKg!==80) throw "kg"; if(!(p.myDays&&Object.values(p.myDays).some(a=>a.includes("legpress")))) throw "not remembered"; closeSheet()')
        await step("quick sheet", 'show("live"); document.querySelector("#lvQuick").click(); document.querySelector("[data-mn=\'20\']").click()')
        await step("recovery light", 'closeSheet(); recoverySheet(l=>window.__load=l); document.querySelector("[data-en=\'2\']").click(); document.querySelector("#rcGo").click(); document.querySelector("#rcLight").click()')
        await step("missed: reschedule", 'const p=P(); p.start="2026-01-01"; missedSheet("2026-11-02"); document.querySelector("#msRe").click(); document.querySelector("[data-rs=work]").click(); document.querySelector("#msWhen").value="2026-11-04T18:00"; document.querySelector("#msWhen").dispatchEvent(new Event("change")); document.querySelector("#msOk").click()')
        ms = await page.evaluate('JSON.stringify({skip:P().log["2026-11-02"].skip.reason, res:P().resched})')
        steps.append("ok   ↳ missed: "+ms)
        await step("missed: injury no gym", 'missedSheet("2026-10-30"); document.querySelector("#msSkip").click(); document.querySelector("[data-rs=injury]").click(); if(document.querySelector("[data-alt=gym]")) throw new Error("gym offered for injury")')
        await step("path: card + 6 months", 'show("plan"); document.querySelector("[data-ph=\'6\']").click()')
        pc = await page.evaluate('document.querySelector("#pathCard").innerText.split("\\n").slice(0,3).join(" | ")')
        steps.append("ok   ↳ path: "+pc)
        await step("path: change goal (G)", 'document.querySelector("#pathGoal").click(); document.querySelector("[data-ng=strength]").click(); document.querySelector("#ngOk").click()')
        gr = await page.evaluate('JSON.stringify({goals:P().goals, rev:P().path.revisions.length})')
        steps.append("ok   ↳ path goal: "+gr)
        await step("privacy sheet", 'openDrawer(); document.querySelector("[data-dr=\'x:privacy\']").click(); document.querySelector("[data-cs=loc]").click(); document.querySelector("#qFrom").value="23:00"; document.querySelector("#pvOk").click()')
        pv = await page.evaluate('(async()=>JSON.stringify({loc:S.consent.loc, quiet:S.quiet.from, pos: await myPosition()}))()')
        steps.append("ok   ↳ privacy: "+pv)
        await step("privacy restore", 'S.consent.loc=true; save()')
        # облачен архив, отчети за грешки, политика за поверителност (fit-cloud.js)
        steps.append(("ok   ↳ cloud: първо пускане има „Имам архив“" if first_restore else "FAIL cloud: няма бутон „Имам архив“ при първо пускане"))
        await step("cloud: server url", 'S.ai={url:"https://fit.test/api/scan"}; save()')
        await step("cloud: drawer item", 'openDrawer(); document.querySelector("[data-dr=\'x:backup\']").click(); if(!document.querySelector("#bkOn")) throw "no bkOn"')
        await step("cloud: enable + code", 'FCL.backupSheet(); document.querySelector("#bkOn").click(); if(!/^[0-9A-Z]{5}(-[0-9A-Z]{5}){3}$/.test(document.querySelector(".sheet .card").textContent.trim())) throw "no code"; document.querySelector("#scOk").click()')
        await page.wait_for_timeout(2500)
        bk = await page.evaluate('JSON.parse(localStorage.getItem("fit_backup")||"{}")')
        steps.append(("ok   ↳ cloud: архивиран, "+str(bk.get("kb"))+" KB, в облака "+str(len([k for k in CLOUD if k!="reports"]))+" блок") if bk.get("at") and any(k!="reports" for k in CLOUD) else "FAIL cloud: архивът не е качен "+json.dumps(bk))
        plain = json.dumps(CLOUD, ensure_ascii=False)
        steps.append("ok   ↳ cloud: сървърът не вижда името" if "Тест" not in plain else "FAIL cloud: открит текст в архива")
        await closesheets()
        await page.evaluate('FCL.restoreCodeSheet(); document.querySelector("#rcIn").value=JSON.parse(localStorage.getItem("fit_backup")).code.toLowerCase(); document.querySelector("#rcGo").click()')
        await page.wait_for_timeout(3000)
        rs = await page.evaluate('document.querySelector("#rsGo")?document.querySelector(".sheet").textContent.replace(/\\s+/g," ").slice(0,140):""')
        steps.append(("ok   ↳ cloud: възстановяване намира архива: "+rs) if "Тест" in rs else "FAIL cloud: възстановяването не намери архива: "+await page.evaluate("(document.querySelector('.sheet')?.textContent||'no sheet').slice(0,160)+' | '+document.querySelector('#toastT').textContent"))
        await closesheets()
        await step("cloud: wrong code", 'FCL.restoreCodeSheet(); document.querySelector("#rcIn").value="ABCDE-FGHJK-MNPQR-STVWX"; document.querySelector("#rcGo").click()')
        await step("privacy: new buttons", 'privacySheet(); ["#pvBk","#pvDg","#pvPol"].forEach(id=>{ if(!document.querySelector(id)) throw "missing "+id; }); document.querySelector("#pvPol").click(); if(!document.querySelector("iframe[src=\'privacy.html\']")) throw "no policy"')
        await page.evaluate('setTimeout(()=>{ throw new Error("FIT тестова грешка") },0)'); await page.wait_for_timeout(400)
        await step("diag: logged + sheet", 'if(!(JSON.parse(localStorage.getItem("fit_diag")||"[]")).some(x=>x.m.includes("тестова"))) throw "not logged"; FCL.diagSheet()')
        await step("diag: consent + send", 'S.consent.diag=true; save(); FCL.sendDiag()'); await page.wait_for_timeout(800)
        steps.append("ok   ↳ cloud: отчетът е изпратен" if CLOUD.get("reports") else "FAIL cloud: отчетът не е изпратен")
        await step("diag: consent off", 'S.consent.diag=false; save()')
        await step("export data", 'exportData()')
        await step("delete sheet opens", 'deleteSheet(); document.querySelector("#dlTxt").value="не"; document.querySelector("#dlGo").click()')
        await step("food: open + milk allergy", 'P().allergies=["soy"]; show("food"); document.querySelector("[data-fa=milk]").click()')
        await step("food: barcode lookup", 'gotBarcode("5449000000996")'); await page.wait_for_timeout(600)
        fd = await page.evaluate('JSON.stringify({al:FOOD_CUR.res.allergy.level, contains:FOOD_CUR.res.allergy.contains, nut:FOOD_CUR.res.nutrition.overall, add:FOOD_CUR.res.additives.map(a=>a.code+":"+a.level), nova:FOOD_CUR.res.processing.group})')
        steps.append("ok   ↳ food D: "+fd)
        await step("food: confirm", 'document.querySelector("#fdOk").click()')
        await step("food: not found", 'gotBarcode("96385074")'); await page.wait_for_timeout(500)
        nf = await page.evaluate('FOOD_ERR')
        steps.append("ok   ↳ food notfound: "+nf)
        await step("food: invalid code", 'gotBarcode("123")')
        await step("food: manual ingredients", 'manualIngredients(); document.querySelector("#miT").value="брашно, захар. Може да съдържа следи от сусам."; document.querySelector("#miOk").click()')
        await step("food: history reopen", 'show("food"); document.querySelector("[data-fh]").click()')
        await step("food: mama card", 'show("mama"); document.querySelector(".food-cta").click()')
        await step("watch: start plan from watch", 'if(liveSession()) liveDo({type:"CANCEL_WORKOUT"}); onWatchAction(JSON.stringify({opId:"w1",type:"START_PLAN",at:new Date().toISOString()}))')
        await step("watch: set with HR + duplicates", '''const s=liveSession(); const q=[{opId:"w2",type:"START_SET",setId:"ws1",weightKg:40,reps:10,at:"2019-01-01T00:00:00Z"},{opId:"w3",type:"COMPLETE_SET",setId:"ws1",reps:9,weightKg:42.5,source:"wearable",hrAvg:131}]; q.concat(q).forEach(a=>onWatchAction(JSON.stringify(a)));''')
        await step("watch: switch + skip rest", 'const s=liveSession(); onWatchAction(JSON.stringify({opId:"w4",type:"SKIP_REST"})); onWatchAction(JSON.stringify({opId:"w5",type:"SWITCH_EXERCISE",exerciseId:s.exercises[1].id}))')
        ws = await page.evaluate('(()=>{ const s=liveSession(); const st=watchState(); return JSON.stringify({sets:FITCore.completedSets(s).length, hr:s.sets[0].hrAvg, src:s.sets[0].source, kg:s.sets[0].weightKg, cur:st.cur===s.exercises[1].id, acks:st.acks.length}); })()')
        steps.append("ok   ↳ watch: "+ws)
        await step("lead: auto-advance after last set", 'const s=liveSession(); const e=s.exercises.find(x=>x.id===s.activeExerciseId); const need=e.targetSets-FITCore.completedSets(s,e.id).length; for(let i=0;i<need;i++){ onWatchAction(JSON.stringify({opId:"na"+i,type:"START_SET",setId:"nas"+i,weightKg:20,reps:10})); onWatchAction(JSON.stringify({opId:"nb"+i,type:"COMPLETE_SET",setId:"nas"+i,reps:10,weightKg:20,source:"notification"})); } window.__prevEx=e.id;')
        la = await page.evaluate('(()=>{ const s=liveSession(); return JSON.stringify({moved:s.activeExerciseId!==window.__prevEx, src:s.sets.at(-1).source}); })()')
        steps.append("ok   ↳ watch lead: "+la)
        await step("watch: end from watch", 'onWatchAction(JSON.stringify({opId:"w6",type:"END_WORKOUT"})); closeSheet()')
        we = await page.evaluate('JSON.stringify({active:!!liveSession(), state:watchState().active, done:(P().log[todayISO()]||{}).complete})')
        steps.append("ok   ↳ watch end: "+we)
        await step("watch sheet", 'watchSheet()')
        await step("cant today: park now", 'if(liveSession()) liveDo({type:"CANCEL_WORKOUT"}); cantTodaySheet(); document.querySelector("[data-cr=work]").click(); document.querySelector("[data-cw=today]").click(); document.querySelector("[data-ce=park]").click(); document.querySelector("[data-cm=\'20\']").click(); document.querySelector("#ctGo").click()')
        ct = await page.evaluate('(()=>{ const s=liveSession(); return JSON.stringify({kind:s.kind, n:s.exercises.length, bw:s.exercises.every(e=>e.machineId.startsWith("bw-")), first:s.exercises[0].name, alt:P().log[todayISO()].alt.env}); })()')
        steps.append("ok   ↳ alt today: "+ct)
        await step("cant today: cancel alt", 'liveDo({type:"CANCEL_WORKOUT"}); show("today")')
        await step("cant today: tomorrow at home", 'cantTodaySheet(); document.querySelector("[data-cw=tomorrow]").click(); document.querySelector("[data-ce=home]").click(); document.querySelector("#ctGo").click()')
        ctm = await page.evaluate('(()=>{ const r=P().resched.at(-1); r.at=todayISO()+"T18:00"; save(); const ex=planExercises(); return JSON.stringify({env:r.env, mins:r.minutes, planBW:ex.every(e=>e.machineId.startsWith("bw-")), n:ex.length}); })()')
        steps.append("ok   ↳ alt tomorrow: "+ctm)
        await step("cant today: injury only mobility", 'cantTodaySheet(); document.querySelector("[data-cr=injury]").click(); if(document.querySelector("[data-ce=park]")) throw new Error("park offered for injury"); closeSheet(); P().resched=[]; save(); show("today")')
        await step("health: import test dossier", 'importDossier({fitDossier:1,records:[{id:"t1",date:"2026-01-02",title:"Тест",values:[{name:"LDL холестерол",value:"4.0",unit:"mmol/L",ref:"0 – 3.35",flag:"H",group:"Биохимия"},{name:"Глюкоза",value:"5",unit:"mmol/L",ref:"2.8 – 6.1",flag:"",group:"Биохимия"}],docs:[{name:"a.txt",type:"text/plain",b64:btoa("test"),html:"<p onclick=x>Здравей<script>bad()</script></p>"}]}]}).then(()=>{ healthOpen="t1"; show("health"); })')
        await page.wait_for_timeout(500)
        hv = await page.evaluate('(async()=>{ const r=healthOf(P()).records.find(x=>x.id==="t1"); const f=await hdbGet(r.docs[0].id); return JSON.stringify({vals:r.values.length, flagged:flagged(r).length, html:f.html, rows:document.querySelectorAll(".hv").length}); })()')
        steps.append("ok   ↳ health: "+hv)
        await step("health: open doc + share summary", 'openHealthDoc(healthOf(P()).records.find(x=>x.id==="t1").docs[0].id).then(()=>closeSheet())')
        await step("hs: open from today card", 'show("today"); document.querySelector(".hs-cta").click()')
        await step("hs: pick equipment + minutes", 'document.querySelector("[data-he=bar]").click(); document.querySelector("[data-he=kb]").click(); document.querySelector("[data-he=band]").click(); document.querySelector("[data-hm=\'20\']").click(); document.querySelector("[data-hg=back]").click()')
        hs1 = await page.evaluate('JSON.stringify({equip:P().hs.equip, lib:document.querySelectorAll("[data-hadd]").length, plan:hsPlan(P()).exercises.map(e=>e.name).slice(0,4)})')
        steps.append("ok   ↳ hs: "+hs1)
        await step("hs: street + map", 'document.querySelector("[data-hp=street]").click(); document.querySelector("#hsMap").click()')
        await step("hs: start workout", 'P().hs.place="home"; show("hs"); document.querySelector("#hsGo").click(); document.querySelector("#rcSkip") && document.querySelector("#rcSkip").click()')
        hs2 = await page.evaluate('(()=>{ const s=liveSession(); return JSON.stringify({kind:s&&s.kind, n:s&&s.exercises.length}); })()')
        steps.append("ok   ↳ hs live: "+hs2)
        await step("hs: cancel + drawer", 'liveDo({type:"CANCEL_WORKOUT"}); openDrawer(); document.querySelector("[data-dr=hs]").click()')
        await step("upd: news sheet", 'newsSheet()'); await page.wait_for_timeout(600)
        nw = await page.evaluate('JSON.stringify({cards:document.querySelectorAll("#sheetHost .card").length, seen:S.upd&&S.upd.newsSeen})')
        steps.append("ok   ↳ upd news: "+nw)
        await step("upd: reminders plan", 'closeSheet(); BUILD=12; updateReminders()'); await page.wait_for_timeout(600)
        ur = await page.evaluate('JSON.stringify({pending:updState().pendingApk, apkAt:!!updState().apkAt, calls:(window.__calls||[]).filter(c=>c.startsWith("LocalNotifications.schedule")).length})')
        steps.append("ok   ↳ upd plan: "+ur)
        await step("upd: drawer item", 'openDrawer(); document.querySelector("[data-dr=\'x:upd\']").click()'); await page.wait_for_timeout(300)
        await step("finish workout", 'show("today"); const f=document.querySelector("#finishBtn"); f&&f.click()')
        await step("check exercise", 'show("today"); const c=document.querySelector("[data-done]"); c&&c.click()')
        await step("events add", 'worldSeg="events"; show("world"); document.querySelector("#ev-name").value="Поход Мусала"; document.querySelector("#ev-date").value="2026-12-01"; document.querySelector("#ev-add").click()')
        await step("plan partner", 'show("plan")')
        await step("scan manual", 'show("scan"); document.querySelector("[data-eq=legpress]").click()')
        await step("scan add manual", 'document.querySelector("#addManual") && document.querySelector("#addManual").click()')
        await step("mode chip", 'show("scan"); document.querySelector("[data-mode=str]").click()')
        await step("who sheet", 'document.querySelector("#whoBtn").click()')
        await step("edit profile", 'onboarding(false,P())')
        await step("add person", 'onboarding(true)')
        await step("weather city", 'worldSeg="weather"; show("world"); const s=document.querySelector("#wxCity"); s.value="Варна"; s.dispatchEvent(new Event("change"))')
        await page.wait_for_timeout(800)
        await step("schedule notifs", 'scheduleNotifs()'); await page.wait_for_timeout(600)
        for q in ["Какво тренирам днес?","Какво да ям след тренировка?","Безопасен ли е кофеинът за мен?","Къде да изляза навън?","Как да запиша час за пилатес?","Какво е времето?","DMAA","здрасти как си"]:
            await step("chat: "+q, 'openChat(); chatSend('+json.dumps(q)+')')
            ans = await page.evaluate('CHAT.length?CHAT[CHAT.length-1].t:""')
            steps.append("ok   ↳ "+ans[:110])
        await step("chat go button", 'openChat(); const b=document.querySelector("[data-chatgo]"); b&&b.click()')
        await step("guide open", 'show("guide")'); await page.wait_for_timeout(1500)
        await step("guide filter", 'document.querySelector("[data-gf=park]").click()')
        await step("guide radius", 'const s=document.querySelector("#gdRad"); s.value="5"; s.dispatchEvent(new Event("change"))'); await page.wait_for_timeout(1200)
        await step("guide nav", 'show("guide"); const b=document.querySelector("[data-gnav]"); b&&b.click()')
        await step("guide today card", 'show("today"); document.querySelector(".guide-cta").click()')
        await step("check updates", 'BUILD=10; checkUpdates(true)'); await page.wait_for_timeout(800)
        await step("drawer version", 'openDrawer()')
        await step("chat fab", 'document.querySelector("#chatFab").click()')
        # хоризонтален скрол
        overflow = await page.evaluate('document.documentElement.scrollWidth > window.innerWidth+1')
        calls = await page.evaluate('window.__calls||[]')
        await b.close()
    return steps, errs, logs, overflow, calls

async def main():
    for native in (False, True):
        steps, errs, logs, ov, calls = await run(native)
        print("=== режим", "ANDROID" if native else "УЕБ", "===")
        print("\n".join(s for s in steps if not s.startswith("ok")) or "всички стъпки ok ("+str(len(steps))+")")
        print("\n".join(s for s in steps if "↳" in s and ("live" in s or "missed" in s or "след" in s or "path" in s or "privacy" in s or "food" in s or "watch" in s or "alt " in s or "health" in s or "hs" in s or "upd" in s or "cloud" in s)))
        errs = [e for e in errs if "FIT тестова грешка" not in e]
        print("грешки на страницата:", errs or "няма")
        print("console errors:", [l for l in logs if "ERR_FAILED" not in l and "net::" not in l][:10] or "няма")
        print("хоризонтален скрол:", ov)
        if native: print("плъгини:", sorted(set(calls)))
asyncio.run(main())
