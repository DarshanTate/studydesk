import pytest
from app.services.youtube import parse_url
from app.ai.pipeline import Question

def test_url():
 assert parse_url('https://youtu.be/rfscVS0vtbw')=='https://www.youtube.com/watch?v=rfscVS0vtbw'
 with pytest.raises(ValueError): parse_url('https://youtube.com.evil/watch?v=rfscVS0vtbw')
def test_quiz():
 with pytest.raises(ValueError): Question(question='Q',options=['a']*4,correct_index=0,explanation='E',difficulty='easy',related_topic='T')
