"""Official metadata first; captions fetched separately, never download media."""
from urllib.parse import urlparse, parse_qs
import re, asyncio, os, json, logging
import httpx
import yt_dlp
from youtube_transcript_api import YouTubeTranscriptApi
log = logging.getLogger(__name__)

def parse_url(url):
    p=urlparse(url.strip()); q=parse_qs(p.query)
    if p.scheme!='https' or p.hostname not in ('youtube.com','www.youtube.com','m.youtube.com','youtu.be'): raise ValueError('Enter a valid HTTPS YouTube link')
    if q.get('list') and re.fullmatch(r'[\w-]{10,100}',q['list'][0]): return 'https://www.youtube.com/playlist?list='+q['list'][0]
    v=p.path.strip('/').split('/')[-1] if p.hostname=='youtu.be' or p.path.startswith(('/shorts/','/live/','/embed/')) else q.get('v',[''])[0]
    if not re.fullmatch(r'[\w-]{11}',v): raise ValueError('Invalid video ID')
    return 'https://www.youtube.com/watch?v='+v

def duration_seconds(value):
    m=re.fullmatch(r'P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?',value or '')
    return sum(int(x or 0)*n for x,n in zip(m.groups(),(86400,3600,60,1))) if m else 0

def chapters_from_description(text):
    result=[]
    for line in text.splitlines():
        m=re.match(r'^\s*(?:(\d+):)?(\d{1,2}):(\d{2})\s+[-–]?\s*(.+)',line)
        if m:
            h,mi,s,title=m.groups(); result.append({'start_time':int(h or 0)*3600+int(mi)*60+int(s),'title':title})
    return sorted(result,key=lambda x:x['start_time'])

def metadata(url,limit):
    with yt_dlp.YoutubeDL({'quiet':True,'no_warnings':True,'extract_flat':'in_playlist','playlistend':limit+1,'skip_download':True,'socket_timeout':12,'retries':1,'extractor_retries':1}) as y:
        d=y.extract_info(url,download=False); entries=list(d.get('entries') or [d])
        if len(entries)>limit: raise ValueError('Playlist exceeds configured limit')
        return [dict(id=x['id'],title=x.get('title') or 'Video',duration=x.get('duration') or 0,chapters=x.get('chapters') or chapters_from_description(x.get('description') or ''),description=x.get('description') or '',channel=x.get('channel') or x.get('uploader') or '',thumbnail=x.get('thumbnail') or f"https://i.ytimg.com/vi/{x['id']}/hqdefault.jpg") for x in entries if x and x.get('id')]

async def official_metadata(url,limit):
    key=os.getenv('YOUTUBE_API_KEY')
    if not key: raise RuntimeError('YouTube API key not configured')
    q=parse_qs(urlparse(url).query)
    async with httpx.AsyncClient(timeout=12,base_url='https://www.googleapis.com/youtube/v3/') as client:
        async def get(endpoint,**params):
            res=await client.get(endpoint,params={**params,'key':key}); res.raise_for_status(); return res.json()
        ids=[]
        if 'list' in q:
            token=None
            while True:
                page=await get('playlistItems',part='contentDetails',playlistId=q['list'][0],maxResults=50,**({'pageToken':token} if token else {}))
                if page.get('pageInfo',{}).get('totalResults',0)>limit: raise ValueError('Playlist exceeds configured limit')
                ids.extend(x['contentDetails']['videoId'] for x in page.get('items',[]))
                if len(ids)>limit: raise ValueError('Playlist exceeds configured limit')
                token=page.get('nextPageToken')
                if not token: break
        else: ids=q['v']
        found={}
        for i in range(0,len(ids),50):
            page=await get('videos',part='snippet,contentDetails',id=','.join(ids[i:i+50]))
            for v in page.get('items',[]):
                s=v['snippet']; desc=s.get('description',''); thumbs=s.get('thumbnails',{}); thumb=next((thumbs[k]['url'] for k in ('high','medium','default') if k in thumbs),'')
                found[v['id']]=dict(id=v['id'],title=s['title'],description=desc,duration=duration_seconds(v['contentDetails'].get('duration')),channel=s.get('channelTitle',''),thumbnail=thumb,chapters=chapters_from_description(desc))
        if not found: raise RuntimeError('No accessible videos')
        if any(v not in found for v in ids): raise ValueError('Playlist contains unavailable videos; remove those videos or use a public playlist')
        return [found[v] for v in ids]

async def get_metadata(url,limit,redis):
    k='metadata:v2:'+url; cached=await redis.get(k)
    if cached: return json.loads(cached)
    try: videos=await official_metadata(url,limit)
    except ValueError: raise
    except Exception as e:
        log.info('Metadata fallback: %s',type(e).__name__)
        videos=await asyncio.to_thread(metadata,url,limit)
    if not videos: raise ValueError('No accessible videos')
    await redis.set(k,json.dumps(videos),ex=3600); return videos

def transcript(v):
    api=YouTubeTranscriptApi(); tracks=list(api.list(v)); tracks.sort(key=lambda t:(not t.language_code.startswith('en'),t.is_generated))
    if not tracks: raise ValueError('No captions')
    return [{'start':x.start,'end':x.start+x.duration,'text':x.text} for x in tracks[0].fetch()]

def subtitle_track(v):
    with yt_dlp.YoutubeDL({'quiet':True,'no_warnings':True,'skip_download':True,'socket_timeout':10,'retries':1,'extractor_retries':1}) as y:
        info=y.extract_info('https://www.youtube.com/watch?v='+v,download=False)
        tracks=[(lang,items) for source in (info.get('subtitles') or {},info.get('automatic_captions') or {}) for lang,items in source.items() if lang!='live_chat']
        tracks.sort(key=lambda x:not x[0].startswith('en'))
        for _,items in tracks:
            for item in items:
                if item.get('ext')=='json3' and item.get('url'): return item['url'],info.get('http_headers',{})
    raise ValueError('No usable subtitle track')

async def get_transcript(v,redis):
    key='transcript:v2:'+v; cached=await redis.get(key)
    if cached: return json.loads(cached)
    timeout=float(os.getenv('TRANSCRIPT_TIMEOUT','20'))
    try: rows=await asyncio.wait_for(asyncio.to_thread(transcript,v),timeout)
    except Exception as e:
        log.info('Caption fallback for %s: %s',v,type(e).__name__)
        try:
            url,headers=await asyncio.wait_for(asyncio.to_thread(subtitle_track,v),timeout)
            async with httpx.AsyncClient(timeout=12) as c:
                r=await c.get(url,headers=headers); r.raise_for_status(); data=r.json()
            rows=[{'start':e['tStartMs']/1000,'end':(e['tStartMs']+e.get('dDurationMs',0))/1000,'text':''.join(s.get('utf8','') for s in e.get('segs',[]))} for e in data.get('events',[]) if 'tStartMs' in e]
        except Exception: return []
    rows=[{'start':round(x['start'],2),'end':round(max(x['start'],x['end']),2),'text':' '.join(x['text'].split())} for x in rows if x['text'].strip()]
    if rows: await redis.set(key,json.dumps(rows,ensure_ascii=False),ex=604800)
    return rows
