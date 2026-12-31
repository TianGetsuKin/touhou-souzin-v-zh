"""Compile an indexed Chinese manuscript or update a local bilingual table."""
from pathlib import Path
import json
import sys
from compile_text import sha,read,encode

REFERENCE='473e3a301c3a42e15ae5a7b46df0dbde4e46b60506ea174994cc3733a7d506b2'

def validate(value,entry):
    text=value['source']
    if sha(text.encode())!=entry['source_sha256'] or value['source_sha256']!=entry['source_sha256']:
        raise ValueError(entry['id']+' 原文不符')

def compile_table(base,out,table):
    data=base.read_bytes()
    if sha(data)!=REFERENCE:
        raise ValueError('请使用文档所列版本的未修改精修译表')
    rows=[]
    seen=set()
    for line in data.decode('utf-8-sig').split('\n'):
        if not line.strip():
            continue
        r=json.loads(line)
        uid=r['unit_id']
        if uid in table:
            entry=table[uid]
            validate(r,entry)
            r['translation']=entry['zh']
            if uid in seen:
                raise ValueError(uid+' 重复')
            seen.add(uid)
        rows.append(r)
    if seen!=table.keys():
        raise ValueError('未找到全部输入条目')
    with out.open('x',encoding='utf-8',newline='\n')as f:
        for r in rows:
            f.write(encode(r)+'\n')
    if [json.loads(line)for line in out.read_bytes().split(b'\n')if line]!=rows:
        raise ValueError('输出回读失败')
    print(len(seen),len(rows))

def split_table(root,table):
    # The location is a project key, never an instruction to overwrite the game's database.
    groups={}
    for uid,r in table.items():
        parts=uid.split('/')
        group=parts[2] if parts[1].isdigit() else parts[1]
        if not group.isidentifier() and not group.replace('-','_').isidentifier():
            raise ValueError('非法分组名')
        groups.setdefault(group,[]).append(r)
    root.mkdir(parents=True,exist_ok=False)
    for i,(key,entries) in enumerate(sorted(groups.items())):
        target=root/f'{i:03}-{key}.jsonl'
        with target.open('x',encoding='utf-8',newline='\n')as f:
            for r in entries:
                f.write(encode({'unit_id':r['id'],'category':r['category'],'source_sha256':r['source_sha256'],'translation':r['zh']})+'\n')
        saved=[json.loads(v) for v in target.read_bytes().split(b'\n') if v]
        if [(v['unit_id'],v['translation'])for v in saved]!=[(r['id'],r['zh']) for r in entries]:
            raise ValueError('分组回读失败')
    print(len(groups),len(table))

if __name__=='__main__':
    table={r['id']:r for r in read()}
    if len(sys.argv)==2:
        split_table(Path(sys.argv[1]),table)
    elif len(sys.argv)==3:
        compile_table(Path(sys.argv[1]),Path(sys.argv[2]),table)
    else:
        raise SystemExit('python rebuild.py 新建目录   或   python rebuild.py 精修译表.jsonl 新表.jsonl')
