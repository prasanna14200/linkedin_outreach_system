from sqlalchemy import Column, Integer, String, Text, TIMESTAMP, Boolean, ForeignKey, func, ARRAY
from pgvector.sqlalchemy import VECTOR
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship

Base = declarative_base()

class People(Base):
    __tablename__ = 'people'

    id = Column(Integer, primary_key=True)
    linkedin_url = Column(Text, unique=True, nullable=False)
    name = Column(Text)
    title = Column(Text)
    company = Column(Text)
    about = Column(Text)
    domain_tags = Column(ARRAY(String))  # Array of strings
    relevance_score = Column(Integer, default=0)
    last_contacted = Column(TIMESTAMP)
    status = Column(String, default='new')  # new | contacted | replied | ignored | followup
    embedding = Column(VECTOR(384))  # pgvector
    created_at = Column(TIMESTAMP, default=func.now())

class Messages(Base):
    __tablename__ = 'messages'

    id = Column(Integer, primary_key=True)
    person_id = Column(Integer, ForeignKey('people.id'))
    sent_message = Column(Text)
    sent_at = Column(TIMESTAMP, default=func.now())
    reply_received = Column(Text)
    reply_at = Column(TIMESTAMP)

    person = relationship("People")

class Opportunities(Base):
    __tablename__ = 'opportunities'

    id = Column(Integer, primary_key=True)
    type = Column(String)  # job | internship | tool | founder | collaboration
    source_url = Column(Text)
    description = Column(Text)
    priority = Column(Integer, default=0)
    seen = Column(Boolean, default=False)
    found_at = Column(TIMESTAMP, default=func.now())

class Tasks(Base):
    __tablename__ = 'tasks'

    id = Column(Integer, primary_key=True)
    task_name = Column(String)
    person_id = Column(Integer, ForeignKey('people.id'))
    scheduled_for = Column(TIMESTAMP)
    completed = Column(Boolean, default=False)
    created_at = Column(TIMESTAMP, default=func.now())

    person = relationship("People")