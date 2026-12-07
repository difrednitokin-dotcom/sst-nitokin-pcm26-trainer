"""Verified copy-only backups and audit history. Never overwrite a career."""
import hashlib,json,datetime,os
from pathlib import Path
from cdb import DB,check

def digest(data):return hashlib.sha256(data).hexdigest()
def paths(dest):return Path(str(dest)+'.nitokin.json'),Path(str(dest)+'.nitokin.bak')
def exclusive(p,data):
    with p.open('xb') as f:f.write(data);f.flush();os.fsync(f.fileno())
def save(db,source,dest):
    source,dest=Path(source),Path(dest);check(source.resolve()!=dest.resolve() and not dest.exists(),'Выбери новый файл: исходное сохранение не перезаписывается')
    check(dest.suffix.lower()=='.cdb','Расширение должно быть .cdb')
    original=source.read_bytes();check(DB(original).b==db.original,'Исходный файл изменился. Открой заново.')
    output=db.packed();meta,bak=paths(dest);check(not meta.exists() and not bak.exists(),'Резервная копия уже существует')
    record=dict(version=1,source=source.name,copy=dest.name,date=datetime.datetime.now().isoformat(timespec='seconds'),sourceSha=digest(original),copySha=digest(output),changes=[dict(table=t,column=c,row=r,before=o,after=n) for t,c,r,o,n in db.changes])
    created=[]
    try:
        exclusive(bak,original);created.append(bak);check(bak.read_bytes()==original,'Ошибка резервной копии')
        exclusive(dest,output);created.append(dest);check(dest.read_bytes()==output,'Ошибка проверки записи')
        exclusive(meta,json.dumps(record,ensure_ascii=False,indent=2).encode('utf-8'));created.append(meta)
    except Exception:
        for p in created:p.unlink(missing_ok=True)
        raise

def history(source):
    source=Path(source);out=[]
    for p in source.parent.glob('*.cdb.nitokin.json'):
        try:
            d=json.loads(p.read_text('utf-8'));name=d['copy'];check(Path(name).name==name and p==paths(p.parent/name)[0],'Неверный журнал')
            if source.name not in (d['source'],name):continue
            out.append(dict(**d,backup=paths(p.parent/name)[1].is_file()))
        except (ValueError,OSError,KeyError,TypeError):continue
        except Exception:continue
    return sorted(out,key=lambda x:x['date'],reverse=True)

def restore(source,copy,filename):
    source=Path(source);check(Path(copy).name==copy and Path(filename).name==filename and filename.lower().endswith('.cdb'),'Укажи только имя файла CDB')
    rec=next((r for r in history(source) if r['copy']==copy),None);check(rec is not None,'Запись истории не найдена')
    bak=paths(source.parent/copy)[1];raw=bak.read_bytes();check(digest(raw)==rec['sourceSha'],'Резервная копия повреждена');DB(raw)
    dest=source.parent/filename;exclusive(dest,raw);return str(dest)
