import base64, hashlib, io, json, math, os, re, time, zipfile
from xml.etree import ElementTree
from pathlib import Path
from pydantic import BaseModel, Field
from fastapi import HTTPException
from openai import OpenAI

class Upload(BaseModel):
    name:str=Field(max_length=180)
    data:str=Field(max_length=1400000)

def parse(f):
    try:
        raw=base64.b64decode(f.data,validate=True)
        ext=Path(f.name).suffix.lower()
        assert_size=0<len(raw)<=1000000
        if not assert_size: raise ValueError()
        if ext in ('.txt','.md','.json'):
            text=raw.decode('utf-8-sig')
            if ext=='.json':
                item=json.loads(text)
                if not isinstance(item,(list,dict)) or not item: raise ValueError()
                text=json.dumps(item,indent=2,ensure_ascii=False)
        elif ext=='.docx':
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                if sum(x.file_size for x in z.infolist())>5000000: raise ValueError()
                xml=z.read("word/document.xml")
                if b'<!' in xml or b'\0' in xml: raise ValueError()
                root=ElementTree.fromstring(xml)
                text='\n'.join(''.join(t.text or '' for t in p.iter() if t.tag.endswith('}t'))
                               for p in root.iter() if p.tag.endswith('}p'))
        elif ext=='.pdf' and raw.startswith(b'%PDF-'):
            from pypdf import PdfReader
            reader=PdfReader(io.BytesIO(raw),strict=True)
            if reader.is_encrypted or len(reader.pages)>25: raise ValueError()
            text='\n'.join(p.extract_text() or '' for p in reader.pages)
        else: raise ValueError()
        return clean(text)
    except Exception:
        raise HTTPException(422,"Use readable TXT, Markdown, JSON, DOCX or text PDF up to 1 MB and 12,000 characters. No OCR.") from None

def clean(text):
    if not text.strip() or len(text)>12000 or re.search(r'[\x00-\x08\x0b\x0c\x0e-\x1f]',text):
        raise HTTPException(422,"Invalid document text")
    return text.strip()

def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()

def parts(doc):
    text=clean(doc['text'])
    target=int(os.getenv("CHUNK_TARGET","500"))
    overlap=int(os.getenv("CHUNK_OVERLAP","65"))
    def size(x): return max(len(x)//4,len(x.split()))
    if size(text)<=target:
        return [(doc['title'],text)]
    result=[]
    for section in re.split(r'(?m)(?=^#{1,4} )',text):
        title=section.split('\n')[0].strip('# ')[:150] if section.startswith('#') else doc['title']
        block=''
        for para in re.split(r'\n\s*\n',section):
            if not para.strip(): continue
            if block and size(block+'\n\n'+para)>target:
                result.append((title,block))
                last=block.split('\n\n')[-1]
                block=last if size(last)<=overlap and size(last+para)<target else ''
            block=(block+'\n\n'+para).strip()
        if block: result.append((title,block))
    return result

def settings():
    mode=os.getenv('EMBEDDING_MODE','mock')
    model=os.getenv('OPENAI_EMBEDDING_MODEL','text-embedding-3-small')
    dims=int(os.getenv('EMBEDDING_DIMENSIONS','1536'))
    if mode not in ('mock','live') or model not in ('text-embedding-3-small','text-embedding-3-large') or not 64<=dims<=(1536 if model.endswith('small') else 3072):
        raise HTTPException(503,'Check embedding configuration')
    return ('local-concepts-v2' if mode=='mock' else model),dims

def words(x):
    return [w for w in re.findall('[a-z0-9]+',x.lower()) if len(w)>2 and w not in
            'the and for with how can are what our you your have that there please from about does will this when are where need'.split()]

def vector(text,dims):
    from evidence import topics
    v=[0]*dims
    # Weight the document heading separately from incidental cross-references.
    heading,sep,_=text.partition('\n')
    extra=words(heading)*4 if sep else []
    for w in words(text)+extra+['topic'+str(i) for i in topics(heading if sep else text)]*5:
        v[int(digest(w)[:8],16)%dims]+=1
    norm=math.sqrt(sum(x*x for x in v)) or 1
    return [round(x/norm,7) for x in v]

def embed(texts,meter,paid=False,client=None):
    if len(texts)>int(os.getenv("EMBEDDING_BATCH_LIMIT","128")):raise HTTPException(429,"Embedding batch too large")
    model,dims=settings()
    if model.startswith('local-'): return [vector(t,dims) for t in texts]
    if not paid or not os.getenv('OPENAI_API_KEY'): raise HTTPException(403,'Explicit paid embedding test required')
    if client is None:
        with OpenAI(timeout=15,max_retries=2,base_url='https://api.openai.com/v1') as sdk:
            return embed(texts,meter,paid,sdk)
    out=[]
    for start in range(0,len(texts),16):
        from intelligence.privacy import redact
        batch=[redact(text) for text in texts[start:start+16]]
        try:
            r=client.embeddings.create(model=model,input=batch,dimensions=dims)
            meter['tokens']+=r.usage.total_tokens
            data=sorted(r.data,key=lambda x:x.index)
            if r.model!=model or [x.index for x in data]!=list(range(len(batch))): raise ValueError()
            for x in data:
                if len(x.embedding)!=dims or not all(map(math.isfinite,x.embedding)) or not any(x.embedding): raise ValueError()
                out.append(x.embedding)
        except Exception:
            raise HTTPException(502,"Embedding failure. Index unchanged.") from None
    return out
