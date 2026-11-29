import asyncio, json, os, time, uuid
from pathlib import Path
from datetime import datetime, timezone
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, Field
from anthropic import AsyncAnthropic

ROOT = Path(__file__).parent
MODEL = os.getenv('CLAUDE_MODEL', 'claude-haiku-4-5-20251001')
AGENTS = {'web_research':'Search public sources for market trends', 'document_analysis':'Analyze the supplied fictional internal research document', 'competitor_analysis':'Analyze the supplied fictional competitor dataset'}
app = FastAPI(title='Market Research Demo')

def prompt(name): return (ROOT/'prompts'/f'{name}.md').read_text()

def stamp(): return datetime.now(timezone.utc).isoformat(timespec='milliseconds')

class Request(BaseModel):
    query: str = Field(min_length=1, max_length=2000)

@app.get('/')
async def home(): return FileResponse(ROOT/'index.html')

@app.post('/research')
async def research(req: Request):
    if not os.getenv('ANTHROPIC_API_KEY'): raise HTTPException(400, 'Set ANTHROPIC_API_KEY before starting the app.')
    async def stream():
        queue = asyncio.Queue()
        client = AsyncAnthropic(max_retries=0, timeout=60)
        totals = {'calls':0,'input_tokens':0,'output_tokens':0,'web_searches':0}
        counts = {a:0 for a in AGENTS}
        def emit(kind, **kw): queue.put_nowait(dict(kind=kind, time=stamp(), **kw))
        async def call(agent, messages, tools=None, max_tokens=512):
            totals['calls'] += 1
            args = dict(model=MODEL, system=prompt(agent), messages=messages, max_tokens=max_tokens)
            if tools: args['tools'] = tools
            response = await client.messages.create(**args)
            usage = response.usage.model_dump()
            for k in ('input_tokens','output_tokens'): totals[k] += usage.get(k,0) or 0
            totals['web_searches'] += (usage.get('server_tool_use') or {}).get('web_search_requests',0) or 0
            emit('usage', agent=agent, totals=dict(totals), usage=usage, stop_reason=response.stop_reason)
            return response
        def blocks(r): return [b.model_dump(exclude_none=True) for b in r.content]
        def extract(r):
            parts=[]
            sources=[]
            for b in blocks(r):
                if b['type']=='text':
                    parts.append(b['text'])
                    for c in b.get('citations',[]):
                        if c.get('url'): sources.append({'title':c.get('title','Source'),'url':c['url']})
            return {'text':'\n'.join(parts), 'sources':list({s['url']:s for s in sources}.values())}
        async def worker(name, task, task_id):
            start=time.monotonic()
            emit('agent_start', agent=name, task=task, task_id=task_id, system_prompt=prompt(name))
            try:
                context=''
                tools=None
                if name=='web_research': tools=[{'type':'web_search_20250305','name':'web_search','max_uses':1}]
                elif name=='document_analysis': context=(ROOT/'data'/'market_research.txt').read_text()
                else: context=(ROOT/'data'/'competitors.json').read_text()
                r=await call(name,[{'role':'user','content':task+'\n\nReference data (if any):\n'+context}],tools,384)
                result=extract(r)
                result['status']='complete' if r.stop_reason=='end_turn' and result['text'] else 'incomplete'
                for b in blocks(r):
                    if b['type']=='web_search_tool_result' and isinstance(b.get('content'),dict):
                        result['status']='incomplete'; result['warning']='Web search error: '+str(b['content'].get('error_code','unknown'))
                if name=='web_research' and not result['sources']:
                    result['status']='incomplete'; result['warning']=result.get('warning','No verified web citations returned.')
            except Exception as e: result={'status':'error','text':str(e),'sources':[]}
            emit('agent_end',agent=name,task_id=task_id,result=result,duration_ms=round((time.monotonic()-start)*1000))
            return result
        async def run():
            try:
                tools=[{'name':name,'description':desc,'input_schema':{'type':'object','properties':{'task':{'type':'string','description':'Self-contained task, including relevant findings from earlier agents if needed'}},'required':['task'],'additionalProperties':False}} for name,desc in AGENTS.items()]
                messages=[{'role':'user','content':req.query}]
                emit('coordinator',message='Analyzing request',system_prompt=prompt('coordinator'),model=MODEL)
                for round_no in range(1,5):
                    r=await call('coordinator',messages,tools,512)
                    calls=[b for b in blocks(r) if b['type']=='tool_use']
                    if r.stop_reason=='end_turn':
                        emit('final',result=extract(r),totals=dict(totals)); return
                    if r.stop_reason!='tool_use' or not calls:
                        emit('error',message='Coordinator stopped without a complete report: '+str(r.stop_reason)); return
                    emit('batch',round=round_no, agents=[b['name'] for b in calls],message='Concurrent delegation' if len(calls)>1 else 'Single delegation')
                    async def dispatch(b):
                        name=b['name']; task=b.get('input',{}).get('task')
                        if name not in AGENTS or not isinstance(task,str) or not task.strip() or len(task)>2500:
                            result={'status':'error','text':'Invalid delegation','sources':[]}
                        elif counts[name]>=1:
                            result={'status':'error','text':'Demo budget: each specialist may run only once.','sources':[]}
                        else:
                            counts[name]+=1
                            result=await worker(name,task,b['id'])
                        return {'type':'tool_result','tool_use_id':b['id'],'content':json.dumps(result),'is_error':result['status']=='error'}
                    results=await asyncio.gather(*(dispatch(b) for b in calls))
                    messages.extend([{'role':'assistant','content':blocks(r)},{'role':'user','content':results}])
                    emit('coordinator',message='Received specialist results; deciding next step')
                emit('error',message='Orchestration round limit reached; no complete report.')
            except Exception as e: emit('error',message=str(e))
            finally:
                try: await client.close()
                finally: queue.put_nowait(None)
        task=asyncio.create_task(run())
        try:
            while True:
                event=await queue.get()
                if event is None: break
                yield json.dumps(event)+'\n'
        finally:
            if not task.done(): task.cancel()
            await asyncio.gather(task,return_exceptions=True)
    return StreamingResponse(stream(),media_type='application/x-ndjson',headers={'Cache-Control':'no-cache','X-Accel-Buffering':'no'})

if __name__=='__main__':
    import uvicorn
    uvicorn.run(app,host='127.0.0.1',port=5051)
