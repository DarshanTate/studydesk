import os,json,asyncio,time,secrets,uuid
from contextlib import asynccontextmanager
from fastapi import FastAPI,Request,Response,HTTPException,Depends
from fastapi.responses import StreamingResponse,RedirectResponse,PlainTextResponse,JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel,EmailStr,Field
from sqlalchemy import select,func,delete,text
from sqlalchemy.dialects.postgresql import insert
from arq import create_pool
from app.core.redis_config import redis_settings
from argon2 import PasswordHasher
import jwt,httpx
from prometheus_client import generate_latest,Counter
from app.db.base import Session
from app.models.entities import User,Course,Job,Progress,Attempt,OAuth
from app.services.youtube import parse_url
SECRET=os.environ['JWT_SECRET']; FRONT=os.getenv('FRONTEND_URL','http://localhost:3000'); PROD=os.getenv('ENV')=='production'; TEST=not PROD and os.getenv('ENABLE_TEST_LOGIN','false')=='true'; ph=PasswordHasher(); requests=Counter('coursetube_requests','HTTP requests')
@asynccontextmanager
async def lifespan(app):
 app.state.redis=await create_pool(redis_settings())
 if TEST:
  async with Session() as db:
   u=await db.scalar(select(User).where(User.email=='testcourse@gmail.com'))
   if not u:
    u=User(email='testcourse@gmail.com',password=await asyncio.to_thread(ph.hash,'test@12345')); db.add(u); await db.flush(); db.add(Course(user_id=u.id,source='sample',content=json.load(open('sample.json')))); await db.commit()
 yield
 await app.state.redis.aclose()
app=FastAPI(title='CourseTube',lifespan=lifespan); app.add_middleware(CORSMiddleware,allow_origins=[FRONT],allow_credentials=True,allow_methods=['*'],allow_headers=['*']); P='/api/v1'
@app.middleware('http')
async def guard(req,call):
 requests.inc(); rid=str(uuid.uuid4())
 if req.method not in ('GET','HEAD','OPTIONS') and req.headers.get('origin')!=FRONT: return JSONResponse({'detail':'Invalid origin'},403)
 res=await call(req); res.headers['X-Request-ID']=rid; res.headers['Cache-Control']='no-store'; return res
async def db_session():
 async with Session() as db: yield db
async def user(req:Request,db=Depends(db_session)):
 try:
  p=jwt.decode(req.cookies.get('access',''),SECRET,algorithms=['HS256']); assert p['kind']=='access'; u=await db.get(User,p['sub']); assert u; return u
 except Exception: raise HTTPException(401,'Sign in required')
def cookies(res,u):
 for kind,ttl in [('access',900),('refresh',604800)]:
  res.set_cookie(kind,jwt.encode({'sub':u.id,'kind':kind,'exp':int(time.time())+ttl,'jti':secrets.token_hex(16)},SECRET,algorithm='HS256'),httponly=True,secure=PROD,samesite='lax',max_age=ttl,path='/')
class Credentials(BaseModel): email:EmailStr; password:str=Field(min_length=8,max_length=128)
@app.post(P+'/auth/register')
async def register(body:Credentials,res:Response,db=Depends(db_session)):
 if await db.scalar(select(User).where(User.email==body.email.lower())): raise HTTPException(409,'Email already registered')
 u=User(email=body.email.lower(),password=await asyncio.to_thread(ph.hash,body.password)); db.add(u); await db.commit(); cookies(res,u); return {'email':u.email}
@app.post(P+'/auth/login')
async def login(body:Credentials,res:Response,req:Request,db=Depends(db_session)):
 if body.email.lower()=='testcourse@gmail.com' and not TEST: raise HTTPException(401,'Test account disabled')
 key='login:'+body.email.lower(); n=await req.app.state.redis.incr(key); await req.app.state.redis.expire(key,60)
 if n>10: raise HTTPException(429,'Try again later')
 u=await db.scalar(select(User).where(User.email==body.email.lower()))
 try: assert u and u.password and await asyncio.to_thread(ph.verify,u.password,body.password)
 except Exception: raise HTTPException(401,'Invalid credentials')
 cookies(res,u); return {'email':u.email}
@app.post(P+'/auth/refresh')
async def refresh(req:Request,res:Response,db=Depends(db_session)):
 try:
  p=jwt.decode(req.cookies.get('refresh',''),SECRET,algorithms=['HS256']); assert p['kind']=='refresh'; u=await db.get(User,p['sub']); assert u
  assert await req.app.state.redis.set('used:'+p['jti'],'1',nx=True,ex=604800)
 except Exception: raise HTTPException(401,'Session expired')
 cookies(res,u); return {'ok':True}
@app.post(P+'/auth/logout')
async def logout(res:Response):
 for k in ('access','refresh'): res.delete_cookie(k)
 return {'ok':True}
@app.get(P+'/auth/me')
async def me(u=Depends(user)): return {'email':u.email}
@app.get(P+'/auth/config')
async def config(): return {'test':TEST,'google':bool(os.getenv('GOOGLE_CLIENT_ID') and os.getenv('GOOGLE_CLIENT_SECRET'))}
@app.get(P+'/auth/google/login')
async def google_login(req:Request):
 from urllib.parse import urlencode
 state=secrets.token_urlsafe(32); await req.app.state.redis.set('oauth:'+state,'1',ex=600)
 redirect=os.getenv('PUBLIC_API_URL',FRONT+P)+'/auth/google/callback'; res=RedirectResponse('https://accounts.google.com/o/oauth2/v2/auth?'+urlencode(dict(client_id=os.getenv('GOOGLE_CLIENT_ID',''),redirect_uri=redirect,response_type='code',scope='openid email profile',state=state))); res.set_cookie('oauth_state',state,httponly=True,secure=PROD,samesite='lax',max_age=600); return res
@app.get(P+'/auth/google/callback')
async def callback(req:Request,code:str,state:str,db=Depends(db_session)):
 if state!=req.cookies.get('oauth_state') or not await req.app.state.redis.getdel('oauth:'+state): raise HTTPException(400,'Invalid OAuth state')
 async with httpx.AsyncClient() as c:
  r=await c.post('https://oauth2.googleapis.com/token',data=dict(code=code,client_id=os.getenv('GOOGLE_CLIENT_ID'),client_secret=os.getenv('GOOGLE_CLIENT_SECRET'),redirect_uri=os.getenv('PUBLIC_API_URL',FRONT+P)+'/auth/google/callback',grant_type='authorization_code')); r.raise_for_status(); info=(await c.get('https://openidconnect.googleapis.com/v1/userinfo',headers={'Authorization':'Bearer '+r.json()['access_token']})).json()
 if not info.get('email_verified'): raise HTTPException(400,'Unverified email')
 account=await db.get(OAuth,info['sub'])
 if account:
  u=await db.get(User,account.user_id)
 else:
  u=await db.scalar(select(User).where(User.email==info['email'].lower()))
  if u: raise HTTPException(409,'An account with this email already exists. Sign in using your original method.')
  u=User(email=info['email'].lower()); db.add(u); await db.flush()
  db.add(OAuth(subject=info['sub'],user_id=u.id))
 await db.commit(); res=RedirectResponse(FRONT+'/dashboard'); cookies(res,u); return res
class Link(BaseModel): url:str=Field(max_length=2048)
@app.post(P+'/courses/generate',status_code=202)
async def start(body:Link,req:Request,u=Depends(user),db=Depends(db_session)):
 try: source=parse_url(body.url)
 except ValueError as e: raise HTTPException(422,str(e))
 await db.execute(text('SELECT pg_advisory_xact_lock(hashtext(:id))'),{'id':u.id})
 old=await db.scalar(select(Job).where(Job.user_id==u.id,Job.source==source,Job.status.in_(['queued','running'])))
 if old: return {'job_id':old.id}
 n=await db.scalar(select(func.count()).select_from(Job).where(Job.user_id==u.id,Job.status.in_(['queued','running'])))
 if n>=3: raise HTTPException(429,'Three generations already active')
 r=req.app.state.redis; key='daily:'+u.id+':'+str(int(time.time()//86400)); n=await r.incr(key); await r.expire(key,86400)
 if n>int(os.getenv('DAILY_LIMIT','10')): raise HTTPException(429,'Daily limit reached')
 j=Job(user_id=u.id,source=source); db.add(j); await db.commit(); await r.enqueue_job('run_job',j.id,_job_id=j.id); return {'job_id':j.id}
def job_data(j): return {k:getattr(j,k) for k in ['id','source','status','stage','percent','error','course_id']}
async def owned_job(id,u,db):
 j=await db.get(Job,id)
 if not j or j.user_id!=u.id: raise HTTPException(404,'Job not found')
 return j
@app.get(P+'/jobs/{id}')
async def job(id:str,req:Request,u=Depends(user),db=Depends(db_session)):
 data=job_data(await owned_job(id,u,db)); raw=await req.app.state.redis.get('job-preview:'+id)
 if raw: data['preview']=json.loads(raw)
 return data
@app.get(P+'/jobs')
async def jobs(u=Depends(user),db=Depends(db_session)): return [job_data(j) for j in (await db.scalars(select(Job).where(Job.user_id==u.id).limit(100))).all()]
@app.post(P+'/jobs/{id}/cancel')
async def cancel(id:str,u=Depends(user),db=Depends(db_session)):
 j=await owned_job(id,u,db)
 if j.status in ('queued','running'): j.status='cancelled'; await db.commit()
 return job_data(j)
@app.get(P+'/jobs/{id}/stream')
async def stream(id:str,req:Request,u=Depends(user),db=Depends(db_session)):
 await owned_job(id,u,db)
 async def events():
  async with req.app.state.redis.pubsub() as pub:
   await pub.subscribe('job:'+id)
   while not await req.is_disconnected():
    async with Session() as s: j=await s.get(Job,id); data=job_data(j)
    raw=await req.app.state.redis.get('job-preview:'+id)
    if raw: data['preview']=json.loads(raw)
    yield 'data: '+json.dumps(data)+'\n\n'
    if data['status'] in ('done','failed','cancelled'): break
    await pub.get_message(ignore_subscribe_messages=True,timeout=5); await asyncio.sleep(.2)
 return StreamingResponse(events(),media_type='text/event-stream',headers={'X-Accel-Buffering':'no','Cache-Control':'no-cache'})
async def owned(id,u,db):
 c=await db.get(Course,id)
 if not c or c.user_id!=u.id or c.deleted: raise HTTPException(404,'Course not found')
 return c
@app.get(P+'/courses')
async def courses(page:int=1,u=Depends(user),db=Depends(db_session)):
 cs=(await db.scalars(select(Course).where(Course.user_id==u.id,Course.deleted==False).order_by(Course.id).offset(max(0,page-1)*20).limit(20))).all()
 counts=dict((await db.execute(select(Progress.course_id,func.count()).where(Progress.course_id.in_([c.id for c in cs])).group_by(Progress.course_id))).all()) if cs else {}
 return [{'id':c.id,'title':c.content['title'],'description':c.content['description'],'sections':len(c.content['sections']),'topics':sum(len(s['topics']) for s in c.content['sections']),'completed':counts.get(c.id,0),'duration':c.content.get('estimated_duration',''),'difficulty':c.content.get('difficulty',''),'thumbnail':(c.content.get('source_videos') or [{}])[0].get('thumbnail') or 'https://i.ytimg.com/vi/'+c.content['sections'][0]['topics'][0]['source_video_id']+'/hqdefault.jpg'} for c in cs]
@app.get(P+'/auth/stats')
async def stats(u=Depends(user),db=Depends(db_session)):
 ids=select(Course.id).where(Course.user_id==u.id,Course.deleted==False)
 count=await db.scalar(select(func.count()).select_from(Course).where(Course.user_id==u.id,Course.deleted==False))
 topics=await db.scalar(select(func.count()).select_from(Progress).where(Progress.course_id.in_(ids)))
 avg=await db.scalar(select(func.avg(Attempt.score)).where(Attempt.course_id.in_(ids)))
 return {'courses':count,'topics':topics,'average':round(float(avg)) if avg is not None else None}

@app.get(P+'/courses/{id}')
async def course(id:str,u=Depends(user),db=Depends(db_session)):
 c=await owned(id,u,db); data=json.loads(json.dumps(c.content))
 for s in data['sections']:
  for q in s['quiz']: q.pop('correct_index',None); q.pop('explanation',None)
 return {'id':c.id,**data}
@app.delete(P+'/courses/{id}')
async def remove(id:str,u=Depends(user),db=Depends(db_session)):
 c=await owned(id,u,db); c.deleted=True; await db.commit(); return {'ok':True}
@app.get(P+'/courses/{id}/progress')
async def progress(id:str,u=Depends(user),db=Depends(db_session)):
 await owned(id,u,db); rows=(await db.scalars(select(Progress).where(Progress.course_id==id))).all(); attempts=(await db.scalars(select(Attempt).where(Attempt.course_id==id))).all(); best={}
 for a in attempts: best[a.section_id]=max(best.get(a.section_id,0),a.score)
 return {'completed':[r.topic_id for r in rows],'best':best}
@app.post(P+'/progress/topic/{topic_id}/complete')
async def complete(topic_id:str,course_id:str,u=Depends(user),db=Depends(db_session)):
 c=await owned(course_id,u,db)
 if not any(t['id']==topic_id for s in c.content['sections'] for t in s['topics']): raise HTTPException(404,'Topic not found')
 await db.execute(insert(Progress).values(course_id=course_id,topic_id=topic_id).on_conflict_do_nothing(index_elements=['course_id','topic_id'])); await db.commit(); return {'ok':True}
class QuizCheck(BaseModel):
 course_id:str
 question_index:int=Field(ge=0)
 answer:int=Field(ge=0,le=3)
@app.post(P+'/quizzes/{section_id}/check')
async def quiz_check(section_id:str,body:QuizCheck,u=Depends(user),db=Depends(db_session)):
 c=await owned(body.course_id,u,db); s=next((s for s in c.content['sections'] if s['id']==section_id),None)
 if not s or body.question_index>=len(s['quiz']): raise HTTPException(404,'Question not found')
 q=s['quiz'][body.question_index]
 return {'correct':body.answer==q['correct_index'],'correct_index':q['correct_index'],'explanation':q['explanation']}
class Answers(BaseModel): course_id:str; answers:list[int]=Field(max_length=8)
@app.post(P+'/quizzes/{section_id}/submit')
async def submit(section_id:str,body:Answers,u=Depends(user),db=Depends(db_session)):
 c=await owned(body.course_id,u,db); s=next((s for s in c.content['sections'] if s['id']==section_id),None)
 if not s: raise HTTPException(404,'Section not found')
 qs=s['quiz']; a=body.answers
 if len(a)!=len(qs) or any(x not in range(4) for x in a): raise HTTPException(422,'Invalid answers')
 results=[{'correct':x==q['correct_index'],'correct_index':q['correct_index'],'explanation':q['explanation']} for x,q in zip(a,qs)]; score=round(100*sum(r['correct'] for r in results)/len(qs)); db.add(Attempt(course_id=c.id,section_id=section_id,score=score,answers={'answers':a,'results':results})); await db.commit(); return {'score':score,'results':results}
@app.delete(P+'/auth/account')
async def account(res:Response,u=Depends(user),db=Depends(db_session)):
 await db.delete(u); await db.commit(); return await logout(res)
@app.get('/health')
async def health(): return {'ok':True}
@app.get(P+'/ready')
@app.get('/ready')
async def ready(req:Request,db=Depends(db_session)):
 await db.execute(text('SELECT 1')); await req.app.state.redis.ping(); return {'ok':True}
@app.get('/metrics')
async def metrics(): return PlainTextResponse(generate_latest())
