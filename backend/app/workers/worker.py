import os,json,logging
from sqlalchemy import select
from app.core.redis_config import redis_settings
from app.db.base import Session
from app.models.entities import Job,Course
from app.ai.pipeline import generate
async def run_job(ctx,job_id):
 r=ctx['redis']
 async with Session() as db:
  job=await db.get(Job,job_id)
  if not job or job.status not in ('queued','running'): return
  async def update(stage,percent):
   await db.refresh(job)
   if job.status=='cancelled': raise RuntimeError('Cancelled')
   job.stage=stage; job.percent=percent; job.status='running'; await db.commit(); await r.publish('job:'+job_id,'update')
  async def preview(sections,completed,total):
   await r.set('job-preview:'+job_id,json.dumps({'sections':sections,'completed':completed,'total':total}),ex=86400)
  try:
   key='course:v3:'+job.source; cached=await r.get(key)
   data=json.loads(cached) if cached else await generate(job.source,r,update,preview)
   await preview([{'title':s['title'],'topics':[t['title'] for t in s['topics']]} for s in data['sections']],len(data.get('source_videos',[])) or 1,len(data.get('source_videos',[])) or 1)
   await update('Saving',99); await r.set(key,json.dumps(data),ex=604800)
   c=Course(user_id=job.user_id,source=job.source,content=data); db.add(c); await db.flush(); job.course_id=c.id; job.status='done'; job.percent=100; job.stage='Ready'; await db.commit()
  except Exception:
   logging.getLogger(__name__).exception("Generation failed: %s",job_id)
   await db.rollback(); await db.refresh(job)
   if job.status!='cancelled': job.status='failed'; job.error='Unable to process this video. Check captions, availability and AI quota, then retry.'; await db.commit()
  finally: await r.publish('job:'+job_id,'update')
async def recover(ctx):
 # Single-instance demo: ARQ retains queued jobs. Fail missing queued entries;
 # interrupted running jobs are explicitly failed so the user can retry.
 if os.getenv('RECOVER_JOBS','false') != 'true': return
 r=ctx['redis']
 async with Session() as db:
  jobs=(await db.scalars(select(Job).where(Job.status.in_(['queued','running'])))).all()
  for j in jobs:
   if await r.exists('arq:in-progress:'+j.id): continue
   if j.status=='running':
    j.status='failed'; j.error='Generation was interrupted. Please retry.'
   elif not await r.exists('arq:job:'+j.id):
    j.status='failed'; j.error='Queue entry expired. Please retry.'
  await db.commit()
class WorkerSettings:
 functions=[run_job]; redis_settings=redis_settings(); max_jobs=int(os.getenv("WORKER_MAX_JOBS","4")); job_timeout=3600; poll_delay=float(os.getenv("WORKER_POLL_DELAY","0.5")); on_startup=recover
