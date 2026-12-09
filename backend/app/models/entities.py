from sqlalchemy import String, ForeignKey, Boolean, Integer, JSON, UniqueConstraint, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base
import uuid
def uid(): return str(uuid.uuid4())
class User(Base):
 __tablename__='users'
 id:Mapped[str]=mapped_column(String,primary_key=True,default=uid)
 email:Mapped[str]=mapped_column(String,unique=True)
 password:Mapped[str|None]=mapped_column(String,nullable=True)
class OAuth(Base):
 __tablename__='oauth_accounts'
 subject:Mapped[str]=mapped_column(String,primary_key=True)
 user_id:Mapped[str]=mapped_column(ForeignKey('users.id',ondelete='CASCADE'))
class Course(Base):
 __tablename__='courses'
 id:Mapped[str]=mapped_column(String,primary_key=True,default=uid)
 user_id:Mapped[str]=mapped_column(ForeignKey('users.id',ondelete='CASCADE'),index=True)
 source:Mapped[str]=mapped_column(String,index=True)
 content:Mapped[dict]=mapped_column(JSON)
 deleted:Mapped[bool]=mapped_column(Boolean,default=False)
class Job(Base):
 __tablename__='generation_jobs'
 id:Mapped[str]=mapped_column(String,primary_key=True,default=uid)
 user_id:Mapped[str]=mapped_column(ForeignKey('users.id',ondelete='CASCADE'),index=True)
 source:Mapped[str]=mapped_column(String)
 status:Mapped[str]=mapped_column(String,index=True,default='queued')
 stage:Mapped[str]=mapped_column(String,default='Queued')
 percent:Mapped[int]=mapped_column(Integer,default=0)
 error:Mapped[str|None]=mapped_column(Text,nullable=True)
 course_id:Mapped[str|None]=mapped_column(String,nullable=True)
class Progress(Base):
 __tablename__='progress'
 __table_args__=(UniqueConstraint('course_id','topic_id'),)
 id:Mapped[str]=mapped_column(String,primary_key=True,default=uid)
 course_id:Mapped[str]=mapped_column(ForeignKey('courses.id',ondelete='CASCADE'),index=True)
 topic_id:Mapped[str]=mapped_column(String)
class Attempt(Base):
 __tablename__='quiz_attempts'
 id:Mapped[str]=mapped_column(String,primary_key=True,default=uid)
 course_id:Mapped[str]=mapped_column(ForeignKey('courses.id',ondelete='CASCADE'),index=True)
 section_id:Mapped[str]=mapped_column(String)
 score:Mapped[int]=mapped_column(Integer)
 answers:Mapped[dict]=mapped_column(JSON)
