"""Conservative PCM CDB editor. Numeric, bit-packed, existing string rows; guarded row cloning.
Observed schema: PCM26 Local.cdb and DatabaseDump.sql. Unknown formats rejected.
"""
import struct as S, zlib, math
from pathlib import Path
from dataclasses import dataclass

class CDBError(Exception): pass

def check(ok,msg):
    if not ok: raise CDBError(msg)

AA=b'\xaa'*4; BB=b'\xbb'*4; CC=b'\xcc'*4; DD=b'\xdd'*4

def u(b,p): return S.unpack_from('<I',b,p)[0]
def chunk(b,p,end):
    check(p>=0 and p+28<=end and b[p:p+4]==AA,'Неизвестная структура CDB')
    size=u(b,p+4); e=p+size
    check(size>=28 and size%4==0 and e<=end and b[e-4:e]==CC,'Некорректный размер блока CDB')
    k=b.find(BB,p+20,min(e-4,p+4096))
    check(k>=0 and k%4==0,'Не найден заголовок блока CDB')
    return u(b,p+8),k+4,e

def children(b,p,end):
    if b[p:p+4]==DD:p+=8
    while p<end:
        if p+4==end and b[p:end]==b"\xee"*4: return
        typ,k,e=chunk(b,p,end);yield p,typ,k,e;p=e
    check(p==end,'Неверная граница блока CDB')

@dataclass
class Col:
    name:str; typ:int; start:int; end:int; pool:tuple|None; count:int
    def fmt(self,signed=False):
        return {0:'i' if signed else 'I',1:'f',3:'?',4:'b' if signed else 'B',5:'h' if signed else 'H'}.get(self.typ)
    def values(self,b,signed=False):
        if self.typ==3:
            n=(self.count+7)//8
            check(0<=self.end-self.start-n<4 and self.pool is None,'Неверная длина битового столбца')
            return [(b[self.start+i//8]>>(i%8))&1 for i in range(self.count)]
        if self.typ==2:
            check(self.pool is not None and self.end-self.start==4*self.count,'Неизвестный формат строк')
            n=list(S.unpack_from('<'+'I'*self.count,b,self.start)); p,e=self.pool
            check(p+sum(n)<=e and e-p-sum(n)<4,'Повреждённый пул строк')
            out=[]
            for length in n:
                x=b[p:p+length];check(not length or x[-1:]==b'\0','Неверная строка');out.append(x[:-1].decode('utf-8',errors='replace') if length else '');p+=length
            return out
        f=self.fmt(signed);check(f is not None,'Тип столбца не поддержан: '+self.name+' / '+str(self.typ));w=S.calcsize(f)
        check(0<=self.end-self.start-w*self.count<4 and self.pool is None,'Неверная длина столбца '+self.name)
        return list(S.unpack_from('<'+f*self.count,b,self.start))
    def set(self,b,row,value,signed=False):
        f=self.fmt(signed);check(f is not None and 0<=row<self.count,'Нельзя изменить этот столбец')
        old=self.values(b,signed);w=S.calcsize(f)
        check(f!='f' or math.isfinite(value),'Недопустимое число')
        if self.typ==3:
            check(value in (0,1),'Допустимы только 0 и 1');pos=self.start+row//8;mask=1<<(row%8)
            b[pos]=(b[pos]|mask) if value else (b[pos]&~mask)
        else:S.pack_into('<'+f,b,self.start+row*w,value)
        got=self.values(b,signed)[row];check(math.isclose(got,value,rel_tol=1e-6,abs_tol=1e-6),'Проверка записи не пройдена')
        return old[row],got

class DB:
    def __init__(self,packed):
        check(len(packed)>12 and u(packed,0)==0xffffffff and u(packed,8)==len(packed)-12,'Неподдерживаемый контейнер CDB')
        n=u(packed,4);check(0<n<600_000_000,'Неподдерживаемый размер CDB')
        dec=zlib.decompressobj();raw=dec.decompress(packed[12:],n+1);check(dec.eof and not dec.unused_data and len(raw)==n,'Повреждённый CDB')
        self.b=bytearray(raw);self.original=bytes(raw);self.tables={};self.changes=[]
        b=self.b;t,k,e=chunk(b,0,len(b));check(t==0 and e==len(b) and b'cyanide database' in b[:k],'Не Cyanide Database')
        for p,t,k,e in children(b,k,e-4):
            if t!=1: continue
            for p,t,k,e in children(b,k,e-4):
                if t!=0x10:continue
                name=bytes(b[p+24:k-4]).split(b'\0')[0].decode('ascii');check(name not in self.tables,'Повтор таблицы')
                nodes=list(children(b,k,e-4)); rows=[u(b,a) for _,t,a,_ in nodes if t==0x11];check(len(rows)==1 and rows[0]<2_000_000,'Нет количества строк '+name); count=rows[0]
                cols={}
                for _,t,k,e in nodes:
                    if t!=0x12:continue
                    for p,t,k,e in children(b,k,e-4):
                        if t!=0x20:continue
                        cn=bytes(b[p+24:k-4]).split(b'\0')[0].decode('ascii');parts={t:(a,e) for _,t,a,e in children(b,k,e-4)}
                        check(cn not in cols and 0x21 in parts and 0x22 in parts,'Некорректный столбец '+cn)
                        a,ae=parts[0x21];check(ae-a==8,'Неизвестное описание типа '+cn); typ=u(b,a);d,de=parts[0x22];pool=None
                        if 0x23 in parts:
                            pp,pe=parts[0x23]; length=u(b,pp);check(pp+4+length<=pe-4 and pe-4-(pp+4+length)<4,'Неверный пул '+cn);pool=(pp+4,pp+4+length)
                        cols[cn]=Col(cn,typ,d,de-4,pool,count)
                self.tables[name]=cols
    def col(self,t,c):
        check(t in self.tables and c in self.tables[t],f'В сохранении нет {t}.{c}');return self.tables[t][c]
    def vals(self,t,c,signed=False):return self.col(t,c).values(self.b,signed)
    def get(self,t,c,row,signed=False):return self.vals(t,c,signed)[row]
    def row(self,t,c,value):
        found=[i for i,v in enumerate(self.vals(t,c)) if v==value];check(len(found)==1,f'Нужна ровно одна строка {t}.{c}={value}');return found[0]
    def set(self,t,c,row,value,signed=False):
        if self.col(t,c).typ==2:
            return self.set_text(t,c,row,value)
        old,new=self.col(t,c).set(self.b,row,value,signed)
        if old!=new:self.changes.append((t,c,row,old,new))
    def set_text(self,t,c,row,value):
        col=self.col(t,c);check(col.typ==2 and col.pool is not None and 0<=row<col.count,'Строка недоступна')
        check(isinstance(value,str) and bool(value.strip()) and '\0' not in value and len(value.encode('utf-8'))<=255,'Недопустимый текст')
        old=self.get(t,c,row)
        if old==value:return
        b=self.b;start,end=col.pool;lengths=list(S.unpack_from('<'+'I'*col.count,b,col.start));p=start+sum(lengths[:row]);q=p+lengths[row]
        new=value.encode('utf-8')+b'\0';pool=bytes(b[start:p])+new+bytes(b[q:end]);body=S.pack('<I',len(pool))+pool+b'\0'*(-len(pool)%4)
        # Only traverse recognized container chunks. Preserve unknown leaf bytes unchanged.
        def locate(pos,limit,chain):
            typ,k,e=chunk(b,pos,limit)
            if typ==0x23 and k+4==start:return chain+[pos],k,e
            if typ in (0,1,0x10,0x12,0x20):
                for child,_,_,_ in children(b,k,e-4):
                    found=locate(child,e-4,chain+[pos])
                    if found:return found
        found=locate(0,len(b),[]);check(found is not None,'Пул строк не найден')
        chain,k,e=found;delta=len(body)-(e-4-k)
        S.pack_into('<I',b,col.start+4*row,len(new))
        for pos in chain:S.pack_into('<I',b,pos+4,u(b,pos+4)+delta)
        b[k:e-4]=body
        packed=zlib.compress(b,6);parsed=DB(S.pack('<III',0xffffffff,len(b),len(packed))+packed)
        check(parsed.get(t,c,row)==value,'Проверка строки не пройдена');self.tables=parsed.tables;self.changes.append((t,c,row,old,value))
    def packed(self):
        data=zlib.compress(self.b,6);out=S.pack('<III',0xffffffff,len(self.b),len(data))+data
        check(DB(out).b==self.b,'Обратная проверка CDB не прошла');return out
    def save_copy(self,source,dest):
        source=Path(source);dest=Path(dest)
        check(source.resolve()!=dest.resolve() and not dest.exists(),'Выбери новый файл: исходное сохранение не перезаписывается')
        check(dest.suffix.lower()=='.cdb','Расширение должно быть .cdb')
        out=self.packed()
        with dest.open('xb') as f:f.write(out)
        check(dest.read_bytes()==out,'Ошибка проверки записи')

ATTR=[('Горы','mountain'),('Среднегорье','medium_mountain'),('Холмы','hill'),('Равнина','plain'),('Спринт','sprint'),('Ускорение','acceleration'),('Раздельная гонка','timetrial'),('Брусчатка','cobble'),('Пролог','prologue'),('Спуск','downhilling'),('Атаки / отрыв','baroudeur'),('Выносливость','endurance'),('Сопротивление','resistance'),('Восстановление','recuperation')]
