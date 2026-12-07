import os,sys,time,hashlib,json,math,threading,datetime,traceback
from pathlib import Path
from compatibility import select_profile, profile_for_file, exact_aob_diagnostics
from core import HASHES,SIGS,RaceSession,session_key,require,log
from live import Live,CAREER_KEYS,EXTRA_SIGS
from dayform import read_day_form,SIGS as DAYFORM_SIGS
from morale import SIGS as MORALE_SIGS
from recovery import recovery_plan, recover as recover_injury
from cdb import DB,check,ATTR
import cdb_history
import staff
from ridercreate import SKILL_LABELS, find_template, create_rider
from teamcareer import TeamCareer, TEAM_CAREER_SIGS, file_key
from career_roster import read_roster, candidates
from career_name import find_name
from savefinder import discover
from saveinfo import preview
from windowfit import fit_window, TITLE
from system_features import LANGUAGES, windows_language, game_info, position, NativeWindow, Tray
from runtime_check import ensure_runtime
from teamlive import TeamSession, scope as game_scope, roster as team_roster, TEAM_SIGS
BASE=Path(sys.executable if getattr(sys,'frozen',False) else __file__).resolve().parent
ASSETS=Path(getattr(sys,'_MEIPASS',BASE))
CONFIG=(Path(os.environ.get('LOCALAPPDATA',str(BASE)))/'SST NITOKIN'/'PCM26 Trainer'/'settings.json') if getattr(sys,'frozen',False) else BASE/'settings.json'
class Backend:
    def __init__(self):
        self.game_mode=None;self.team_session=TeamSession();self.team_career=TeamCareer();self.owner_tid=None;self.roster_source_key=None;self.lock=threading.RLock();self.mem=None;self.live=None;self.pid=None;self.session=RaceSession();self.snap=None;self.pending=None;self.confirm=None;self.next_attach=0;self.auto=True;self.manual=False;self.status='Ожидание игры';self.logs=[];self.window=None;self.stop=False;self.career=None;self.career_token=None;self.career_status='Ожидание игры';self.next_career=0;self.career_hold=[False,False,False];self.hold_token=None;self.career_sample=None;self.name_token=None;self.career_name=None;self.name_source=None;self.next_name=0;self.name_worker=None;self.db=None;self.source=None;self.riders=[];self.teams=[];self.mode=None;self.theme='dark';self.language=None;self.flags={'road':[False]*3,'itt':[False]*3,'ttt':[False]*3}
        self.roster_candidate=None;self.roster_scan_at=0;self.roster_worker=None;self.last_team_tid=None;self.presets={};self.game_info=None;self.on_top=False;self.tray_minimize=False;self.position=None;self.native=None;self.tray=None;self.next_position=0
        self.language=windows_language()
        try:
            cfg=json.loads((BASE/'settings.json' if getattr(sys,'frozen',False) and not CONFIG.exists() and (BASE/'settings.json').exists() else CONFIG).read_text('utf-8'))
            for mode,key in [('road','energy'),('itt','itt'),('ttt','ttt')]:
                v=cfg.get(key);self.flags[mode]=[bool(x) for x in v] if isinstance(v,list) and len(v)==3 else [False]*3
            self.presets=cfg.get('team_presets',{}) if isinstance(cfg.get('team_presets'),dict) else {};self.theme='light' if cfg.get('theme')=='light' else 'dark';self.auto=bool(cfg.get('auto',True));self.language=cfg.get('language') if cfg.get('language') in LANGUAGES else windows_language();self.on_top=cfg.get('on_top') is True;self.tray_minimize=cfg.get('tray_minimize') is True;self.position=position(cfg.get('position'))
        except Exception:pass
    def store(self):
        try:
            CONFIG.parent.mkdir(parents=True,exist_ok=True);p=CONFIG.with_suffix('.tmp');p.write_text(json.dumps(dict(energy=self.flags['road'],itt=self.flags['itt'],ttt=self.flags['ttt'],theme=self.theme,auto=self.auto,language=self.language,on_top=self.on_top,tray_minimize=self.tray_minimize,position=self.position,team_presets=self.presets)),encoding='utf-8');p.replace(CONFIG)
        except OSError:pass
    def remember_position(self):
        if self.native and not (self.tray and self.tray.hidden):
            try:
                xy=self.native.get_position()
                if xy is not None and xy!=self.position:self.position=xy;self.store()
            except (OSError,AttributeError):pass
    def report(self,s,tone='info'):
        if s!=self.status or not self.logs:
            self.status=s;self.logs.insert(0,dict(id=str(time.time_ns()),time=time.strftime('%H:%M:%S'),message=s,tone=tone));self.logs=self.logs[:30];log('status',s)
    def drop(self):
        self.game_info=None;self.game_mode=None;self.team_session.clear();self.team_career.clear();self.roster_candidate=None;self.last_team_tid=None;self.roster_scan_at=0
        if self.mem:self.mem.close()
        self.mem=self.live=self.pid=self.snap=self.pending=self.confirm=self.career=None;self.session.reset_process();self.career_token=None;self.career_status='Ожидание игры';self.next_career=0;self.clear_hold();self.career_sample=None;self.clear_name()
    def clear_hold(self):
        self.career_hold=[False,False,False];self.hold_token=None
    def clear_name(self):
        self.name_token=None;self.career_name=None;self.name_source=None;self.next_name=0
    def update_name(self):
        if not self.career:
            self.clear_name();return
        token=self.career_token;cid=self.career['cid']
        if self.name_token!=token:
            self.clear_name();self.name_token=token
        if self.snap and self.snap['id']==cid:
            # Prefer the exact live name; never label a save-derived first name as verified live.
            self.career_name=self.snap['name']
            self.name_source='race';return
        if self.name_source=='race' or time.monotonic()<self.next_name:return
        if self.name_worker and self.name_worker.is_alive():return
        self.next_name=time.monotonic()+15
        def worker():
            try:name=find_name(cid)
            except Exception:name=None
            with self.lock:
                if self.career and self.career_token==token and self.name_token==token and self.name_source!='race':
                    self.career_name=name;self.name_source='cdb' if name else None
        self.name_worker=threading.Thread(target=worker,daemon=True);self.name_worker.start()
    def poll_career(self,force=False):
        if not self.live:return
        if not force and time.monotonic()<self.next_career:return
        self.next_career=time.monotonic()+1.5
        old=self.career
        try:
            new=self.live.career_player(None if force else old)
            if self.snap:require(self.snap['id']==new['cid'],'ID гонки и карьеры не совпадают.')
            if not old or any(old[k]!=new[k] for k in CAREER_KEYS):
                self.clear_hold();self.career_token=str(time.time_ns())
            self.career=new;self.career_status='Гонщик определён автоматически';self.career_sample=time.strftime('%H:%M:%S');self.update_name()
            # Hold only in the verified solo career menu. Never carry consent into a new profile.
            if not self.snap and self.game_mode=='pro' and self.hold_token==self.career_token and any(self.career_hold):
                form=self.career_hold[0] and abs(new['form']-100)>0.001
                fatigue=self.career_hold[1] and abs(new['fatigue'])>0.001
                fresh=self.career_hold[2] and abs(new['fresh']-100)>0.001
                if form or fatigue or fresh:
                    self.career=self.live.set_career(new,form,fatigue,player_only=True,fresh=fresh)
                    log('career_hold',f"ID {new['cid']}: {new['form']:.2f}/{new['fatigue']:.2f}/{new['fresh']:.2f} -> {self.career['form']:.2f}/{self.career['fatigue']:.2f}/{self.career['fresh']:.2f}")
        except Exception as e:
            self.career=self.career_token=None;self.clear_hold();self.career_sample=None;self.clear_name();self.career_status='Ожидание карьеры: '+str(e)
    def tick(self):
        if os.name!='nt' and not self.live:return
        if self.mem and not self.mem.alive():self.drop();self.report('Игра закрыта')
        if not self.live and (self.auto or self.manual) and time.monotonic()>=self.next_attach:
            self.manual=False;self.next_attach=time.monotonic()+2
            info=None
            try:
                from core import discover,WinMem
                pid,b,p=discover();info=game_info(pid,p,HASHES)
                profile=profile_for_file(p,info['sha256'])
                known=profile is not None
                if known and select_profile(info['sha256']) is None:
                    info['compatibility']='checking';info['equivalentBuild']=True;info['supportedVersion']=info.get('version') or ('1.12.0.706' if profile=='patch8' else 'Legacy layout');info['supportedBuild']='Equivalent layout'
                if not known:
                    # Diagnostics only: fixed RVA matches are not proof that object layouts agree.
                    probe=WinMem(pid)
                    try:
                        signatures={**SIGS,**EXTRA_SIGS,**TEAM_SIGS,**TEAM_CAREER_SIGS,**DAYFORM_SIGS,**MORALE_SIGS}
                        matched=0
                        for addr,h in signatures.items():
                            try:
                                expected=bytes.fromhex(h)
                                matched+=probe.read(b+addr,len(expected))==expected
                            except Exception:pass
                        info['signatureMatched']=matched;info['signatureTotal']=len(signatures);info['aobDiagnostics']=exact_aob_diagnostics(p,signatures)
                        if matched==len(signatures):info['compatibility']='unverified'
                    finally:probe.close()
                    self.game_info=info
                    self.report('Сборка не подтверждена · запись заблокирована' if info['compatibility']=='unverified' else 'Несовместимая сборка · запись заблокирована','warning')
                    self.next_attach=time.monotonic()+10
                    return
                self.mem=WinMem(pid);self.live=Live(self.mem,b,profile);self.live.verify()
                self.live.verify_group({**TEAM_SIGS,**TEAM_CAREER_SIGS})
                if self.live.profile=='patch8':self.live.verify_group({**DAYFORM_SIGS,**MORALE_SIGS})
                info['staticPreview']=self.live.profile=='patch8' or info.get('equivalentBuild',False)
                info['compatibility']='compatible';self.game_info=info;self.pid=pid;self.report('Профиль статически проверен, требуется тест в игре.' if info.get('staticPreview') else 'Подключено. Ожидание гонки.')
            except Exception as e:
                self.drop()
                if info:info['compatibility']='unsupported' if info['compatibility']=='unsupported' else 'unverified';self.game_info=info
                self.report(str(e),'warning')
        if not self.live:return
        # Detect mode by concrete game-manager RTTI before selecting any writer.
        # Mock-only legacy backends used by existing regression tests do not expose ptr.
        if hasattr(self.live,'ptr'):
            try:game,_,_=game_scope(self.live)
            except Exception as e:
                self.game_mode=None;self.team_session.clear();self.team_career.clear();self.session.clear_race();self.snap=self.confirm=self.pending=self.career=self.career_token=None;self.clear_hold();self.career_sample=None;self.clear_name();self.report('Ожидание режима: '+str(e));return
            if game!=self.game_mode:
                self.team_career.clear();self.roster_candidate=None;self.last_team_tid=None;self.roster_scan_at=0;self.team_session.clear();self.session.reset_process();self.snap=self.confirm=self.pending=self.career=self.career_token=None;self.clear_hold();self.career_sample=None;self.clear_name();self.next_career=0;self.game_mode=game
            if game in ('team','quick'):
                try:r=team_roster(self.live)
                except Exception as e:
                    self.team_session.clear()
                    if game=='team':
                        self.poll_team_career()
                        if self.team_career.token:
                            self.report('Карьера команды · '+str(self.team_career.tid)+' · '+str(len(self.team_career.members))+' гонщиков');return
                    self.report('Ожидание состава: '+str(e));return
                self.last_team_tid=r['tid'];self.team_career.suspend(self.live,r['tid']);self.team_session.observe(r);self.team_session.apply(self.live)
                self.report('Команда '+str(r['tid'])+' · '+str(len(r['members']))+' гонщиков · '+r['mode'].upper()+' · активных: '+str(len(self.team_session.active)))
                return
        # Menu and race are separate contexts. A missing race never clears career data.
        try:s=self.live.snapshot()
        except Exception as e:self.session.clear_race();self.snap=self.confirm=None;self.poll_career();self.report('Карьера подключена · '+(self.career_name+' · ' if self.career_name else '')+'ID '+str(self.career['cid'])+' · ожидание гонки' if self.career else 'Ожидание гонки: '+str(e));return
        self.snap=s
        self.poll_career()
        if self.career and self.career['cid']!=s['id']:
            self.career=self.career_token=None;self.clear_hold();self.career_sample=None;self.clear_name();self.career_status='ID гонки и карьеры не совпадают.'
        self.update_name()
        if not self.session.observe(s):self.confirm=None;return
        mode=s['mode'];mask=[v or (self.pending is not None and self.pending[0]==mode and self.pending[1][i]) for i,v in enumerate(self.flags[mode])]
        if not any(mask):self.confirm=None;self.report('Гонщик определён ('+mode+'). Режим чтения.');return
        if not self.session.can_write():
            if not self.confirm or self.confirm['key']!=session_key(s):self.confirm=dict(key=session_key(s),token=str(time.time_ns()),text=f"Подтверди гонщика {s['name']} (ID {s['id']}) и одиночный режим {mode}. Сверь показатели с игрой.")
            self.report('Требуется подтверждение гонщика.');return
        self.confirm=None;self.snap=self.live.energy(s,mask)
        if self.pending and self.pending[0]==mode:self.pending=None
        self.report('Энергия активна ('+mode+'): '+', '.join(str(i+1) for i,v in enumerate(mask) if v),'success')
    def loop(self):
        while not self.stop:
            with self.lock:
                if time.monotonic()>=self.next_position:
                    self.next_position=time.monotonic()+2;self.remember_position()
                try:self.tick()
                except Exception as e:
                    self.team_session.clear();self.team_career.clear();self.clear_hold();self.flags={'road':[False]*3,'itt':[False]*3,'ttt':[False]*3};self.store();self.pending=self.confirm=None;self.session.clear_race();self.report('Запись остановлена: '+str(e),'warning')
            time.sleep(.35)
    def poll_team_career(self,force=False):
        # Keep editor and live roster independent. Never auto-confirm a disk candidate.
        c=self.roster_candidate
        if c:
            try:
                if file_key(c['path'])!=c['stamp']:
                    self.team_career.clear();self.roster_candidate=None;c=None
            except OSError:self.team_career.clear();self.roster_candidate=None;c=None
        if c is None and self.source and self.owner_tid:
            try:
                c=read_roster(self.source);self.roster_candidate=c
            except Exception:pass
        if c is None and time.monotonic()>=self.roster_scan_at and not (self.roster_worker and self.roster_worker.is_alive()):
            self.roster_scan_at=time.monotonic()+15;live=self.live;tid=self.last_team_tid
            def scan():
                try:found=candidates(tid)
                except Exception:found=None
                with self.lock:
                    if self.live is live and self.game_mode=='team' and self.roster_candidate is None and found:self.roster_candidate=found
            self.roster_worker=threading.Thread(target=scan,daemon=True);self.roster_worker.start()
        if c:self.team_career.observe(self.live,c['path'],c['stamp'],c['tid'],c['riders'],force)
        else:self.team_career.observe(self.live,None,None,None,[],force)
    def team_career_public(self):
        v=self.team_career.public();c=self.roster_candidate
        saved=self.presets.get(c['key'],{}) if c else {};v['lastSettings']=saved.get('__last__');v['presets']={k:p for k,p in saved.items() if k!='__last__'}
        return v
    def state(self):
        s=self.snap
        return dict(gameInfo=self.game_info,onTop=self.on_top,trayMinimize=self.tray_minimize,gameMode=self.game_mode,teamCareer=self.team_career_public(),teamRace=self.team_session.public(),career={**{k:self.career[k] for k in ('cid','form','fatigue','fresh')},'token':self.career_token,'name':self.career_name,'nameSource':self.name_source} if self.career else None,careerStatus=self.career_status,careerHold=self.career_hold.copy(),careerSample=self.career_sample,pid=self.pid,auto=self.auto,theme=self.theme,language=self.language,flags=self.flags,status=self.status,logs=self.logs,confirmation={k:v for k,v in self.confirm.items() if k!='key'} if self.confirm else None,race={**{k:s[k] for k in ('id','name','index','mode','values')},'dayForm':read_day_form(self.live,s)} if s else None)
    def _open(self,path):
        p=Path(path).expanduser();check(p.suffix.lower()=='.cdb','Выбери CDB');source_stamp=file_key(p);d=DB(p.read_bytes());check(file_key(p)==source_stamp,'Сохранение изменилось. Открой заново.');ids=d.vals('DYN_cyclist','IDcyclist');names=d.vals('DYN_cyclist','gene_sz_lastname');first=d.vals('DYN_cyclist','gene_sz_firstname');check(ids and len(set(ids))==len(ids)==len(names)==len(first),'Некорректный список гонщиков');mode=d.get('GAM_config','fkIDgamemode',0);check(mode in (1,2),'Только одиночные Career/ProCyclist');tids=d.vals('DYN_team','IDteam');tn=d.vals('DYN_team','gene_sz_name');check(tids and len(set(tids))==len(tids)==len(tn),'Некорректный список команд');teams=[dict(id=i,name=n) for i,n in zip(tids,tn)];riders=[dict(id=i,name=f'{n} {f}') for i,n,f in zip(ids,names,first)]
        for rr,tt in zip(riders,d.vals('DYN_cyclist','fkIDteam')):rr['teamId']=tt
        owner_cid=owner_tid=None
        if mode==2:
            try:
                pc=d.vals('DYN_procyclist','fkIDcyclist')
                if len(pc)==1 and pc[0] in ids:
                    owner_cid=pc[0]
                    v=d.get('DYN_cyclist','fkIDteam',ids.index(owner_cid))
                    if v in tids:owner_tid=v
            except Exception:pass
        else:
            try:
                owned={v for v,active in zip(d.vals('GAM_user','fkIDteam_duplicate'),d.vals('GAM_user','game_i_active')) if active and v in tids}
                if len(owned)==1:owner_tid=owned.pop()
            except Exception:pass
        cid=owner_cid if owner_cid is not None else next((r['id'] for r in riders if r['teamId']==owner_tid),ids[0])
        tid=owner_tid if owner_tid is not None else d.get('DYN_cyclist','fkIDteam',ids.index(cid))
        if tid not in tids:tid=0
        self.db,self.source,self.mode,self.riders,self.teams=d,p,mode,riders,teams
        self.team_career.clear();self.roster_candidate=None;self.roster_scan_at=0;self.owner_tid=owner_tid if mode==1 else None;self.roster_source_key=source_stamp
        return dict(info=dict(fileName=p.name,filePath=str(p),sizeLabel=f'{p.stat().st_size/1048576:.2f} MiB',sizeBytes=p.stat().st_size,ridersCount=len(ids),teamsCount=len(tids)),riders=riders,teams=teams,cid=cid,tid=tid,ownerCid=owner_cid,ownerTid=owner_tid,saveMode=mode)
    def _specs(self,cid,tid,d=None):
        d=self.db if d is None else d;check(d is not None,'Открой сохранение');r=d.row('DYN_cyclist','IDcyclist',int(cid));tr=d.row('DYN_team','IDteam',int(tid)) if int(tid)!=0 else None;out={}
        def add(k,label,t,c,row,lo,hi,signed=False):
            try:
                v=d.get(t,c,row,signed);f=d.col(t,c).fmt(signed);check(f and isinstance(v,(int,float)) and math.isfinite(v),'Недоступно');out[k]=(dict(label=label,value=v,min=lo,max=hi,step='any' if f=='f' else 1),(t,c,row,lo,hi,signed,f))
            except Exception:pass
        def text(k,label,t,c,row):
            try:
                v=d.get(t,c,row);check(d.col(t,c).typ==2 and isinstance(v,str),'Недоступно')
                out[k]=(dict(label=label,value=v,kind='text',min=0,max=255,step=1),(t,c,row,0,255,False,'text'))
            except Exception:pass
        text('first','Имя','DYN_cyclist','gene_sz_firstname',r)
        text('last','Фамилия','DYN_cyclist','gene_sz_lastname',r)
        add('height','Рост (см)','DYN_cyclist','gene_i_size',r,130,220)
        add('weight','Вес (кг)','DYN_cyclist','gene_i_weight',r,35,130)
        try:
            types=d.vals('STA_type_rider','IDtype_rider');names=d.vals('STA_type_rider','CONSTANT')
            add('specialty','Специализация','DYN_cyclist','fkIDtype_rider',r,0,max(types))
            if 'specialty' in out:out['specialty'][0]['options']=[dict(id=i,name=n) for i,n in zip(types,names) if i>0]
        except Exception:pass
        for label,k in ATTR:add('a_'+k,label,'DYN_cyclist','charac_i_'+k,r,40,85)
        add('birth','Дата рождения (ГГГГММДД)','DYN_cyclist','gene_i_birthdate',r,19000101,20201231);add('potential','Потенциал (0,5–6)','DYN_cyclist','value_f_potentiel',r,0.5,6)
        if 'potential' in out:out['potential'][0]['step']=0.5
        try:
            q=d.row('DYN_procyclist','fkIDcyclist',int(cid));add('skill','Очки навыков','DYN_procyclist','value_i_pcomp',q,0,127,True);add('xp','Общий опыт (XP)','DYN_procyclist','value_i_xp',q,0,10000000,True)
        except Exception:pass
        if self.mode==2 and 'skill' in out:
            try:
                st='DYN_procyclist_skilltree';ids=d.vals(st,'IDskilltree');keys=d.vals(st,'CONSTANT')
                for j,(sid,key) in enumerate(zip(ids,keys)):
                    if key in SKILL_LABELS:add('skilltree_'+str(sid),SKILL_LABELS[key],st,'value_i_level',j,0,3)
            except Exception:pass
        try:
            q=d.row('DYN_cyclist_fitness','IDcyclist',int(cid))
            for k,label,c in [('fit','Форма','value_f_FIT'),('fat','Усталость','value_f_fat_phy'),('fresh','Свежесть (сырое значение)','value_f_freshness')]:add(k,label,'DYN_cyclist_fitness',c,q,0,100)
        except Exception:pass
        # Explicitly edit existing fields only; never claim these are live effects.
        if self.mode in (1,2):
            add('retire','Планирует завершить карьеру (0/1)','DYN_cyclist','gene_b_will_retire',r,0,1)
            try:
                injury=d.get('DYN_cyclist','fkIDinjury',r)
                check(injury>0 and d.vals('DYN_cyclist','fkIDinjury').count(injury)==1,'Травма не подтверждена')
                ir=d.row('DYN_injury','IDinjury',injury)
                # A short remaining duration is not equivalent to deleting the injury.
                remaining=d.get('DYN_injury','gene_f_timeleft',ir)
                if isinstance(remaining,(int,float)) and math.isfinite(remaining) and remaining>=1:
                    add('injury_time','Оставшийся срок травмы (CDB)','DYN_injury','gene_f_timeleft',ir,1,remaining)
            except Exception:pass
        if self.mode in (1,2):
            try:
                recovery_plan(d,int(cid))
                out['injury_recover']=(dict(label='Снять травму (CDB)',value=0,min=0,max=1,step=1),None)
            except Exception:pass
        add('flat','Частота проколов','GAM_config','gene_f_punctureFrequency',0,0,5);add('fall','Частота падений','GAM_config','gene_f_fallAdjustment',0,0,5)
        if tr is not None:add('budget','Бюджет команды (€)','DYN_team','value_i_budget',tr,0,2000000000)
        if self.mode==1 and tr is not None:
            try:add('balance','Баланс карьеры (SOLDE)','GAM_career_data','value',d.row('GAM_career_data','CONSTANT','SOLDE'),-1000000000,2000000000,True)
            except Exception:pass
        try:
            q=d.row('DYN_contract_cyclist','IDcontract_cyclist',d.get('DYN_cyclist','fkIDcontract',r));check(d.get('DYN_contract_cyclist','fkIDcyclist',q)==int(cid),'Чужой контракт');add('wage','Зарплата выбранного гонщика (€)','DYN_contract_cyclist','finan_i_period_wage',q,0,100000000,True)
            add('contract_start','Начало контракта (год)','DYN_contract_cyclist','iYearBegin',q,0,2100)
            add('contract_end','Окончание контракта (год)','DYN_contract_cyclist','iYearEnd',q,2020,2100)
            add('hierarchy','Иерархия в команде (0–127)','DYN_contract_cyclist','gene_i_hierarchy',q,0,127)
            # Direct transfer only for a rider with a consistent current contract and no dependent assignments.
            try:
                self._transfer_check(d,r,q)
                add('transfer','Перевод в команду (экспериментально)','DYN_cyclist','fkIDteam',r,1,max(x['id'] for x in self.teams))
                if 'transfer' in out:out['transfer'][0]['options']=[dict(id=x['id'],name=x['name']) for x in self.teams]
            except Exception:pass
        except Exception:pass
        try:
            if tr is not None:add('sponsor','Бюджет спонсора (€)','DYN_team_sponsor','value_i_budget',d.vals('DYN_team_sponsor','fkIDteam').index(int(tid)),0,2000000000)
        except Exception:pass
        return out
    def _transfer_check(self,d,r,q):
        t='DYN_cyclist';c='DYN_contract_cyclist';tid=d.get(t,'fkIDteam',r);cid=d.get(t,'IDcyclist',r)
        check(tid>0 and d.get(c,'fkIDteam',q)==tid and d.get(c,'fkIDcyclist',q)==cid and d.get(c,'gene_b_active_contract',q)==1,'Текущий контракт не подтверждён')
        for k in ('fkIDrace','fkIDnextcontract','fkIDstaff_trainer','fkIDcyclist_leader','fkIDworkplan','fkIDtraining_camp'):
            check(k in d.tables[t] and d.get(t,k,r)==0,'Есть связанные назначения: '+k)
        check(cid not in d.vals(t,'fkIDcyclist_leader'),'Гонщик назначен лидером')
        # No transfer while a cyclist appears in a precontract, team selection or race-plan record.
        for table in ('DYN_career_precontract_cyclist','DYN_contract_cyclist_offer','DYN_cyclist_objective','DYN_invitation_cyclist'):
            if table in d.tables and 'fkIDcyclist' in d.tables[table]:check(cid not in d.vals(table,'fkIDcyclist'),'Есть связанные записи: '+table)
        return tid
    def _prepare(self,a,d=None):
        standalone=d is None
        if d is None:
            d=DB(self.source.read_bytes());check(d.original==self.db.original,'Исходный файл изменился. Открой заново.')
        specs=self._specs(a['cid'],a['tid'],d)
        healing='injury_recover' in a['values']
        if healing:check('injury_recover' in specs and a['values']['injury_recover']=='1' and 'injury_time' not in a['values'],'Снятие травмы недоступно или конфликтует со сроком травмы')
        for k,v in a['values'].items():
            if k=='injury_recover':continue
            check(k in specs,'Недоступное поле '+k);meta,(t,c,r,lo,hi,signed,f)=specs[k]
            if f=='text':d.set(t,c,r,v);continue
            v=float(v) if f=='f' else int(str(v));check(math.isfinite(v) and lo<=v<=hi,'Вне диапазона: '+meta['label'])
            if 'options' in meta:check(v in {x['id'] for x in meta['options']},'Неизвестная специализация')
            if k=='birth':datetime.datetime.strptime(str(v),'%Y%m%d')
            if k=='potential':check(abs(v*2-round(v*2))<1e-6,'Потенциал: шаг 0,5')
            if k=='transfer':
                q=d.row('DYN_contract_cyclist','IDcontract_cyclist',d.get('DYN_cyclist','fkIDcontract',r));oldtid=self._transfer_check(d,r,q)
                if v!=oldtid:
                    d.row('DYN_team','IDteam',v);d.set('DYN_contract_cyclist','fkIDteam',q,v)
                    if 'fkIDprevteam' in d.tables['DYN_contract_cyclist']:d.set('DYN_contract_cyclist','fkIDprevteam',q,oldtid)
            d.set(t,c,r,v,signed)
            if k.startswith('a_') and a.get('limit'):
                col='limit_i_'+k[2:];old=d.get(t,col,r)
                if old<v:d.set(t,col,r,v)
        if any(k in a['values'] for k in ('first','last')):
            from ridercreate import sync_name
            sync_name(d,int(a['cid']))
        if any(k in a['values'] for k in ('contract_start','contract_end')):
            q=specs.get('contract_start',specs.get('contract_end'))[1][2]
            begin=d.get('DYN_contract_cyclist','iYearBegin',q);end=d.get('DYN_contract_cyclist','iYearEnd',q)
            check(begin<=end,'Окончание контракта раньше начала')
        if healing:recover_injury(d,int(a['cid']))
        if standalone:check(d.changes,'Нет изменений')
        return d
    def _batch_prepare(self,a):
        """Apply an entire editor session to one disposable copy; no disk writes here."""
        check(self.db is not None and self.source is not None,'Открой сохранение')
        check(a.get('source')==str(self.source),'Открыто другое сохранение')
        ops=a.get('operations');check(isinstance(ops,list) and 0<len(ops)<=10000,'Нет изменений или превышен лимит операций')
        d=DB(self.source.read_bytes());check(d.original==self.db.original,'Исходный файл изменился. Открой заново.')
        # Creation is last: existing row indices remain valid throughout editing.
        for op in sorted(ops,key=lambda x:x.get('kind')=='create'):
            kind=op.get('kind')
            if kind=='edit':
                cid,tid=int(op['cid']),int(op['tid']);values=dict(op['values'])
                check(values and len(values)<=100,'Недоступные поля')
                row=self.db.row('DYN_cyclist','IDcyclist',cid)
                actual=self.db.get('DYN_cyclist','fkIDteam',row)
                check(tid==0 or actual==tid,'Гонщик не принадлежит выбранной команде')
                if 'balance' in values:check(tid==self.owner_tid,'Баланс доступен только для команды игрока')
                # A mass recovery can include healthy riders; explicit individual recovery is still validated.
                if op.get('bulkHeal') and 'injury_recover' in values and not d.get('DYN_cyclist','fkIDinjury',row):values.pop('injury_recover')
                if values:self._prepare(dict(op,values=values),d)
            elif kind=='staff':
                check(self.mode==1,'Открой CDB командной карьеры.')
                staff.update(d,int(op['tid']),op['role'],int(op['id']),op['values'])
            elif kind=='create':
                check(self.mode in (1,2),'Открой сохранение')
                create_rider(d,op['template'],op['first'],op['last'])
            else:check(False,'Неизвестная операция CDB')
        check(d.changes,'Нет изменений');return d
    def _commit(self,d,filename):
        check(isinstance(filename,str) and Path(filename).name==filename,'Укажи только имя файла');dest=self.source.with_name(filename);check(dest.parent==self.source.parent,'Укажи только имя файла')
        cdb_history.save(d,self.source,dest);self.report('Копия сохранена: '+str(dest),'success');return str(dest)
    def _save(self,a):
        d=self._prepare(a);check(d.changes,'Нет изменений');return self._commit(d,a['filename'])
    def _coaches(self,tid):
        d=self.db;check(d is not None and self.mode==1,'Открой CDB командной карьеры.')
        try:
            ids=d.vals('DYN_coach','IDcoach');ts=d.vals('DYN_coach','fkIDteam');first=d.vals('DYN_coach','gene_sz_firstname');last=d.vals('DYN_coach','gene_sz_lastname')
            out=[]
            for i,cid in enumerate(ids):
                if ts[i]!=tid:continue
                fields={}
                for key,col,lo,hi in [('wage','finan_i_wage',0,100000000),('end','gene_i_contract_end',0,2100),('work','gene_i_work_amount',0,32767)]:
                    try:fields[key]=d.get('DYN_coach',col,i)
                    except Exception:pass
                out.append(dict(id=cid,name=first[i]+' '+last[i],fields=fields))
            return out
        except Exception:return []
    def _coach_save(self,a):
        coaches=self._coaches(int(a['tid']));cid=int(a['coach']);check(any(x['id']==cid for x in coaches),'Тренер не принадлежит выбранной команде')
        d=DB(self.source.read_bytes());check(d.original==self.db.original,'Исходный файл изменился. Открой заново.')
        r=d.row('DYN_coach','IDcoach',cid);check(d.get('DYN_coach','fkIDteam',r)==int(a['tid']),'Команда изменилась')
        limits={'wage':('finan_i_wage',0,100000000),'end':('gene_i_contract_end',0,2100),'work':('gene_i_work_amount',0,32767)}
        for k,v in a['values'].items():
            check(k in limits,'Недоступное поле');col,lo,hi=limits[k];v=int(str(v));check(lo<=v<=hi,'Вне диапазона');d.set('DYN_coach',col,r,v)
        check(d.changes,'Нет изменений');return self._commit(d,a['filename'])
    def _team_save(self,a):
        check(self.db is not None and self.mode==1,'Открой CDB командной карьеры.')
        tid=int(a['tid']);ids=a['ids'];check(isinstance(ids,list) and 0<len(ids)<=100 and len(set(ids))==len(ids),'Выбери гонщиков команды.')
        team={r['id'] for r in self.riders if r['teamId']==tid};check(set(ids)<=team,'Выбран гонщик другой команды.')
        values=a['values'];check(isinstance(values,dict) and values and set(values)<=({'fit','fat','fresh','potential','injury_recover'}|{'a_'+k for _,k in ATTR}),'Недоступные массовые поля.')
        d=DB(self.source.read_bytes());check(d.original==self.db.original,'Исходный файл изменился. Открой заново.')
        healing='injury_recover' in values
        if healing:
            check(values['injury_recover']=='1','Неверная команда восстановления')
            # Preflight all injured selected riders: never partly save a conflicting batch.
            for cid in ids:
                r=d.row('DYN_cyclist','IDcyclist',cid)
                if d.get('DYN_cyclist','fkIDinjury',r):recovery_plan(d,cid)
        for cid in ids:
            specs=self._specs(cid,tid)
            for k,v in values.items():
                if k=='injury_recover':continue
                check(k in specs,'Поле '+k+' недоступно для ID '+str(cid));meta,(t,c,r,lo,hi,signed,f)=specs[k];v=float(v) if f=='f' else int(str(v));check(math.isfinite(v) and lo<=v<=hi,'Вне диапазона: '+meta['label'])
                if k=='potential':check(abs(v*2-round(v*2))<1e-6,'Потенциал: шаг 0,5')
                d.set(t,c,r,v,signed)
                if k.startswith('a_') and a.get('limit'):
                    col='limit_i_'+k[2:];old=d.get(t,col,r)
                    if old<v:d.set(t,col,r,v)
        if healing:
            for cid in ids:
                r=d.row('DYN_cyclist','IDcyclist',cid)
                if d.get('DYN_cyclist','fkIDinjury',r):recover_injury(d,cid)
        check(d.changes,'Нет изменений');return self._commit(d,a['filename'])
    def _browse(self,path):
        if not path or path=='@saves':
            found,truncated=discover()
            folders={x['folder'] for x in found}
            if len(folders)==1 and not truncated:
                folder=next(iter(folders))
                return dict(path=folder,parent=str(Path(folder).parent),items=found,discovery='found',truncated=False)
            if found:
                return dict(path='@saves',parent=None,items=found,discovery='found',truncated=truncated)
            base=Path(os.environ.get('APPDATA',str(Path.home())))/'Pro Cycling Manager 2026'/'Cloud'
            result=self._browse(str(base if base.is_dir() else Path.home()))
            return dict(result,discovery='empty',truncated=truncated)
        if path=='@drives':return dict(path='@drives',parent=None,items=[dict(name=f'{c}:\\',path=f'{c}:\\',dir=True) for c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ' if Path(f'{c}:\\').is_dir()])
        p=Path(path).expanduser();check(p.is_dir(),'Папка не найдена');items=[]
        for x in p.iterdir():
            try:
                if x.is_dir():items.append(dict(name=x.name,path=str(x),dir=True))
                elif x.is_file() and x.suffix.lower()=='.cdb':
                    st=x.stat();items.append(dict(name=x.name,path=str(x),dir=False,modified=st.st_mtime,sizeBytes=st.st_size))
            except OSError:pass
        items.sort(key=lambda x:(not x['dir'],x['name'].casefold()));return dict(path=str(p),parent=str(p.parent) if p.parent!=p else '@drives',items=items)
    def call(self,action,a=None):
        a=a or {}
        try:
            if action=='fit_window':
                v=fit_window(float(a['width']),float(a['height']),float(a.get('scale',1)),compact=a.get('compact') is True)
                return dict(ok=True,data=v)
            if action in ('minimize','tray_hide','close'):
                with self.lock:self.remember_position()
                if action=='close':self.window.destroy()
                elif action=='tray_hide' or self.tray_minimize:
                    require(self.tray is not None,'Системный трей недоступен');self.tray.hide()
                else:self.window.minimize()
                return {'ok':True}
            if action=='on_top':
                require(self.native is not None,'Window unavailable')
                enabled=bool(a.get('enabled'))
                self.native.set_topmost(enabled)
                with self.lock:self.on_top=enabled;self.store()
                return {'ok':True}
            if action=='tray_minimize':
                with self.lock:self.tray_minimize=bool(a.get('enabled'));self.store()
                return {'ok':True}
            if action=='browse':return dict(ok=True,data=self._browse(a.get('path')))
            if action=='save_previews':
                paths=a.get('paths');check(isinstance(paths,list) and len(paths)<=4 and all(isinstance(p,str) for p in paths),'Invalid preview batch')
                return dict(ok=True,data={p:preview(p) for p in paths})
            with self.lock:
                v=None
                if action=='state':v=self.state()
                elif action=='theme':self.theme='light' if a['theme']=='light' else 'dark';self.store()
                elif action=='language':
                    require(a.get('language') in LANGUAGES,'Неизвестный язык');self.language=a['language'];self.store()
                elif action=='auto':self.auto=bool(a['enabled']);self.store()
                elif action=='disconnect':self.auto=self.manual=False;self.drop();self.store();self.report('Отключено вручную')
                elif action=='connect':self.drop();self.manual=True;self.next_attach=0;self.report('Поиск процесса...')
                elif action=='team_flags' or action=='team_recover':
                    require(self.game_mode in ('team','quick') and self.live and a.get('confirmed') is True,'Выбери гонщиков и подтверди одиночный режим.')
                    self.team_session.observe(team_roster(self.live));self.team_session.configure(a['token'],a['changes'],action=='team_recover')
                elif action=='team_stop':self.team_session.masks.clear();self.team_session.once.clear();self.team_session.active.clear();self.team_session.confirmed.clear()
                elif action=='flags':
                    require(self.game_mode in (None,'pro'),'Настройки относятся только к карьере гонщика.')
                    m=a['mode'];require(m in self.flags,'Неизвестный режим');mask=a['mask'];require(len(mask)==3,'Неверная маска');self.flags[m]=[bool(x) for x in mask];self.store()
                elif action=='recover':
                    require(self.game_mode in (None,'pro'),'Настройки относятся только к карьере гонщика.')
                    m=a['mode'];require(m in self.flags and len(a['mask'])==3,'Неверный режим');self.pending=(m,[bool(x) for x in a['mask']]);self.report('Восстановление ожидает гонку '+m)
                elif action=='confirm':
                    require(self.confirm and self.confirm['token']==a['token'] and self.live,'Подтверждение устарело');s=self.live.snapshot();require(session_key(s)==self.confirm['key'],'Гонка изменилась');m=s['mode']
                    if a['yes']:self.session.confirm()
                    else:self.flags[m]=[False]*3;self.pending=None;self.store()
                    self.confirm=None
                elif action=='clear':self.logs=[]
                elif action=='open':v=self._open(a['path'])
                elif action=='fields':v={k:m for k,(m,_) in self._specs(a['cid'],a['tid']).items()}
                elif action=='save':v=self._save(a)
                elif action=='compare':v=[dict(table=t,column=c,row=r,before=o,after=n) for t,c,r,o,n in self._prepare(a).changes]
                elif action=='batch_compare':v=[dict(table=t,column=c,row=r,before=o,after=n) for t,c,r,o,n in self._batch_prepare(a).changes]
                elif action=='batch_save':v=self._commit(self._batch_prepare(a),a['filename'])
                elif action=='cdb_history':check(self.source is not None,'Открой сохранение');v=cdb_history.history(self.source)
                elif action=='cdb_restore':check(self.source is not None,'Открой сохранение');v=cdb_history.restore(self.source,a['copy'],a['filename'])
                elif action=='rider_template':
                    check(self.db is not None and self.mode in (1,2),'Открой сохранение');v=find_template(self.db)
                elif action=='rider_create':
                    check(self.db is not None and self.mode in (1,2),'Открой сохранение');d=DB(self.source.read_bytes());check(d.original==self.db.original,'Исходный файл изменился. Открой заново.');new_id=create_rider(d,a['template'],a['first'],a['last']);v={'path':self._commit(d,a['filename']),'id':new_id}
                elif action=='staff_list':
                    check(self.db is not None and self.mode==1,'Открой CDB командной карьеры.');v=staff.members(self.db,int(a['tid']),a['role'])
                elif action=='staff_save':
                    check(self.db is not None and self.mode==1,'Открой CDB командной карьеры.');d=DB(self.source.read_bytes());check(d.original==self.db.original,'Исходный файл изменился. Открой заново.');staff.update(d,int(a['tid']),a['role'],int(a['id']),a['values']);v=self._commit(d,a['filename'])
                elif action=='coaches':v=self._coaches(int(a['tid']))
                elif action=='coach_save':v=self._coach_save(a)
                elif action=='team_save':v=self._team_save(a)
                elif action=='team_career_apply':
                    require(self.game_mode=='team' and self.live,'Только карьера команды.')
                    self.poll_team_career(force=True);self.team_career.configure(a['token'],a['changes'],a.get('confirmed'),a.get('targets'));self.poll_team_career(force=True)
                    require(self.team_career.token==a['token'],'Карьера изменилась.')
                    c=self.roster_candidate
                    if c:
                        per=self.presets.setdefault(c['key'],{});per['__last__']=dict(changes={str(k):v for k,v in self.team_career.masks.items()},targets={str(k):list(v) for k,v in self.team_career.targets.items()});self.store()
                elif action=='team_career_stop':self.team_career.masks.clear();self.team_career.targets.clear()
                elif action=='team_career_preset':
                    c=self.roster_candidate;require(c and self.team_career.token==a.get('token') and not self.team_career.paused,'Карьера не подтверждена.')
                    name=a.get('name','').strip();require(0<len(name)<=60 and name!='__last__','Имя пресета: 1–60 символов.')
                    # Validate without arming writes.
                    old_masks,old_targets=self.team_career.masks,self.team_career.targets
                    try:
                        self.team_career.configure(a['token'],a['changes'],True,a.get('targets'))
                        preset=dict(changes={str(k):v for k,v in self.team_career.masks.items()},targets={str(k):list(v) for k,v in self.team_career.targets.items()})
                    finally:self.team_career.masks,self.team_career.targets=old_masks,old_targets
                    per=self.presets.setdefault(c['key'],{});require(name in per or len(per)<20,'Максимум 20 пресетов.');per[name]=preset;self.store()
                elif action=='team_career_rescan':
                    require(self.live and self.game_mode=='team','Только карьера команды.')
                    self.team_career.clear();self.roster_candidate=None;self.roster_scan_at=0;self.poll_team_career(force=True)
                elif action=='career_read':
                    require(self.game_mode in (None,'pro'),'Только карьера гонщика.')
                    require(self.live,'Игра не подключена');self.poll_career(force=True);require(self.career,self.career_status);v=self.state()['career']
                elif action=='career_hold':
                    mask=a.get('mask');require(isinstance(mask,list) and len(mask) in (2,3) and all(type(x) is bool for x in mask),'Неверная маска')
                    if not any(mask):self.clear_hold()
                    else:
                        require(self.game_mode=='pro' and self.live and self.career and a.get('confirmed') is True and a.get('token')==self.career_token,'Подтверждение устарело. Дождись определения гонщика.')
                        actual=self.live.career_player(self.career)
                        require(all(actual[k]==self.career[k] for k in CAREER_KEYS),'Карьера изменилась. Запись отменена.')
                        self.career_hold=(mask+[False]*3)[:3];self.hold_token=self.career_token
                        self.next_career=0
                elif action=='career_write':
                    require(self.game_mode in (None,'pro'),'Только карьера гонщика.')
                    require(self.live and self.career and self.career['cid']==int(a['cid']) and a.get('confirmed') is True and a.get('token')==self.career_token,'Подтверждение устарело. Дождись определения гонщика.')
                    expected=self.career
                    actual=self.live.career_player()
                    require(all(actual[k]==expected[k] for k in CAREER_KEYS),'Карьера изменилась. Запись отменена.')
                    if self.snap:require(self.snap['id']==actual['cid'],'ID гонки и карьеры не совпадают.')
                    self.career=self.live.set_career(actual,bool(a.get('form')),bool(a.get('fatigue')),player_only=True,fresh=a.get('fresh') is True);self.career_sample=time.strftime('%H:%M:%S');v=self.state()['career']
                else:raise ValueError('Неизвестная команда')
                return dict(ok=True,data=v)
        except Exception as e:return dict(ok=False,error=str(e))

class Bridge:
    def __init__(self,backend):self._backend=backend
    def call(self,action,args=None):return self._backend.call(action,args)

def main():
    require(os.name=='nt' and sys.maxsize>2**32,'Windows x64 required')
    language=windows_language()
    try:
        selected=json.loads(CONFIG.read_text('utf-8')).get('language')
        if selected in LANGUAGES:language=selected
    except (OSError,ValueError,AttributeError):pass
    if not ensure_runtime(language):return
    import webview
    index=ASSETS/'ui'/'dist'/'index.html';require(index.is_file(),'Нет сборки UI. Запусти SETUP.cmd')
    api=Backend();window=webview.create_window(TITLE,str(index),js_api=Bridge(api),width=560,height=680,min_size=(360,100),frameless=True,easy_drag=False,background_color='#0F1729',text_select=True,on_top=api.on_top)
    api.window=window;api.native=NativeWindow(TITLE);api.tray=Tray(window,ASSETS/'assets'/'trainer.png',lambda:api.language)
    started=False
    def shown():
        nonlocal started
        if started:return
        started=True
        try:
            api.native.icon(ASSETS/'assets'/'trainer.ico');api.native.restore_position(api.position)
        except Exception as e:log('window_setup',str(e))
        threading.Thread(target=api.loop,daemon=True).start()
    def closing():
        with api.lock:api.remember_position();api.store()
    window.events.shown+=shown;window.events.closing+=closing
    try:webview.start(gui='edgechromium',debug=False)
    finally:
        api.stop=True;api.tray.stop();api.native.release()
        with api.lock:api.drop();api.store()
if __name__=='__main__':
    try:main()
    except Exception:
        (BASE/'startup_error.log').write_text(traceback.format_exc(),encoding='utf-8')
        raise
