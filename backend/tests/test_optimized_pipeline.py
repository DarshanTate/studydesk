import asyncio,json
from unittest.mock import AsyncMock,patch
import httpx
from app.services.youtube import duration_seconds,chapters_from_description,official_metadata,get_metadata,get_transcript
from app.ai.pipeline import split_transcript,gather_strict

class FakeRedis:
    def __init__(self): self.data={}
    async def get(self,key): return self.data.get(key)
    async def set(self,key,value,**kw): self.data[key]=value

def test_metadata_helpers():
    assert duration_seconds('PT1H2M3S')==3723
    assert duration_seconds('P1DT2H')==93600
    assert chapters_from_description('00:00 Intro\n1:02:03 Recap')==[{'start_time':0,'title':'Intro'},{'start_time':3723,'title':'Recap'}]

def test_chunking_preserves_all_rows():
    rows=[{'start':i,'end':i+1,'text':'text '*20} for i in range(100)]
    chunks=split_transcript(rows,1000)
    assert len(chunks)>1
    assert [r for chunk in chunks for r in chunk]==rows
    assert split_transcript(rows,100000)==[rows]

def test_metadata_batch_preserves_playlist_order(monkeypatch):
    monkeypatch.setenv('YOUTUBE_API_KEY','test-key')
    calls=[]
    def handler(req):
        calls.append(req.url.path)
        if req.url.path.endswith('playlistItems'):
            return httpx.Response(200,json={'items':[{'contentDetails':{'videoId':'bbbbbbbbbbb'}},{'contentDetails':{'videoId':'aaaaaaaaaaa'}}],'pageInfo':{'totalResults':2}})
        return httpx.Response(200,json={'items':[{'id':v,'snippet':{'title':v,'description':'00:00 Intro'},'contentDetails':{'duration':'PT10M'}} for v in ['aaaaaaaaaaa','bbbbbbbbbbb']]})
    original=httpx.AsyncClient
    def factory(*a,**kw): return original(*a,**kw,transport=httpx.MockTransport(handler))
    with patch('app.services.youtube.httpx.AsyncClient',side_effect=factory):
        result=asyncio.run(official_metadata('https://www.youtube.com/playlist?list=PL1234567890',50))
    assert [v['id'] for v in result]==['bbbbbbbbbbb','aaaaaaaaaaa']
    assert result[0]['duration']==600
    assert len(calls)==2

def test_metadata_cache_avoids_second_request():
    r=FakeRedis(); source='https://www.youtube.com/watch?v=aaaaaaaaaaa'; result=[{'id':'aaaaaaaaaaa'}]
    async def exercise():
        with patch('app.services.youtube.official_metadata',new=AsyncMock(return_value=result)) as provider:
            assert await get_metadata(source,50,r)==result
            assert await get_metadata(source,50,r)==result
            provider.assert_awaited_once()
    asyncio.run(exercise())

def test_caption_cache_avoids_second_extraction():
    r=FakeRedis(); rows=[{'start':0,'end':2,'text':'hello   world'}]
    async def exercise():
        with patch('app.services.youtube.transcript',return_value=rows) as provider:
            assert (await get_transcript('aaaaaaaaaaa',r))[0]['text']=='hello world'
            assert (await get_transcript('aaaaaaaaaaa',r))[0]['text']=='hello world'
            provider.assert_called_once()
    asyncio.run(exercise())

def test_gather_preserves_input_order():
    async def exercise():
        async def work(i):
            await asyncio.sleep((2-i)*.001); return i
        assert await gather_strict(*(work(i) for i in range(3)))==[0,1,2]
    asyncio.run(exercise())
