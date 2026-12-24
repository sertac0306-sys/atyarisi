"""Veritabanı şeması (SQLAlchemy). SQLite (yerel) ve Postgres (sunucu) ile çalışır."""
from __future__ import annotations

import datetime as dt

from sqlalchemy import (JSON, Boolean, Date, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint,
                        create_engine, select)
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship, sessionmaker

from .settings import DATABASE_URL


class Base(DeclarativeBase):
    pass


class Race(Base):
    __tablename__ = "race"
    __table_args__ = (UniqueConstraint("date", "city", "no"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    date: Mapped[dt.date] = mapped_column(Date, index=True)
    city: Mapped[str] = mapped_column(String(20), index=True)       # slug: istanbul, izmir...
    no: Mapped[int] = mapped_column(Integer)
    time: Mapped[str] = mapped_column(String(5))                   # "14.30"
    type: Mapped[str] = mapped_column(String(80))
    dist: Mapped[int] = mapped_column(Integer, default=0)
    surface: Mapped[str] = mapped_column(String(12), default="")
    breed: Mapped[str] = mapped_column(String(1), default="")
    header: Mapped[str] = mapped_column(Text, default="")
    bets_start: Mapped[list] = mapped_column(JSON, default=list)
    pist: Mapped[str] = mapped_column(String(40), default="")
    ekuri: Mapped[list] = mapped_column(JSON, default=list)
    payouts: Mapped[list] = mapped_column(JSON, default=list)
    video: Mapped[str | None] = mapped_column(String(20), nullable=True)  # 'okundu' / 'yok' (videodan stil okuma)
    finished: Mapped[bool] = mapped_column(Boolean, default=False)
    runners: Mapped[list["Runner"]] = relationship(back_populates="race", cascade="all, delete-orphan",
                                                   order_by="Runner.sort")


class Runner(Base):
    __tablename__ = "runner"
    __table_args__ = (UniqueConstraint("race_id", "no"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    race_id: Mapped[int] = mapped_column(ForeignKey("race.id"), index=True)
    race: Mapped[Race] = relationship(back_populates="runners")
    no: Mapped[str] = mapped_column(String(4))
    sort: Mapped[int] = mapped_column(Integer, default=0)
    name: Mapped[str] = mapped_column(String(80))
    horse_id: Mapped[str] = mapped_column(String(20), default="")
    taki: Mapped[list] = mapped_column(JSON, default=list)
    age: Mapped[str] = mapped_column(String(20), default="")
    sire: Mapped[str] = mapped_column(String(80), default="")
    dam: Mapped[str] = mapped_column(String(80), default="")
    kg: Mapped[str] = mapped_column(String(20), default="")
    jockey: Mapped[str] = mapped_column(String(60), default="")
    trainer: Mapped[str] = mapped_column(String(60), default="")
    owner: Mapped[str] = mapped_column(String(80), default="")
    start: Mapped[str] = mapped_column(String(20), default="")
    hp: Mapped[str] = mapped_column(String(10), default="")
    son6: Mapped[str] = mapped_column(String(20), default="")
    best_time: Mapped[str] = mapped_column(String(12), default="")
    scratched: Mapped[bool] = mapped_column(Boolean, default=False)
    erken: Mapped[int | None] = mapped_column(Integer, nullable=True)   # videodan: koşunun 1/4'ündeki sıra (None = 10'dan geride)
    orta: Mapped[int | None] = mapped_column(Integer, nullable=True)
    son_duzluk: Mapped[int | None] = mapped_column(Integer, nullable=True)
    stil: Mapped[str | None] = mapped_column(String(10), nullable=True)  # Önde / Takip / Geride
    ganyan_m: Mapped[float | None] = mapped_column(Float, nullable=True)  # muhtemel ganyan (tjk programı)
    m_ikili: Mapped[float | None] = mapped_column(Float, nullable=True)  # müşterek ikili payı % (6gneverir; normal yoksa sıralı)
    m_cifte: Mapped[float | None] = mapped_column(Float, nullable=True)  # müşterek çifte payı %
    agf: Mapped[float | None] = mapped_column(Float, nullable=True)
    agf_rank: Mapped[int | None] = mapped_column(Integer, nullable=True)
    puan: Mapped[float | None] = mapped_column(Float, nullable=True)       # puan-v0
    p: Mapped[float | None] = mapped_column(Float, nullable=True)          # motor olasılığı
    q_tek: Mapped[float | None] = mapped_column(Float, nullable=True)
    notes: Mapped[list] = mapped_column(JSON, default=list)
    galop: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    galop_puan: Mapped[float | None] = mapped_column(Float, nullable=True)
    yorum: Mapped[str] = mapped_column(Text, default="")
    pos: Mapped[int | None] = mapped_column(Integer, nullable=True)        # bitiş sırası
    time: Mapped[str] = mapped_column(String(12), default="")
    ganyan: Mapped[float | None] = mapped_column(Float, nullable=True)
    fark: Mapped[str] = mapped_column(String(30), default="")
    late_start: Mapped[str] = mapped_column(String(20), default="")


class AgfSnapshot(Base):
    __tablename__ = "agf_snapshot"
    id: Mapped[int] = mapped_column(primary_key=True)
    taken_at: Mapped[dt.datetime] = mapped_column(DateTime, index=True)
    date: Mapped[dt.date] = mapped_column(Date, index=True)
    city: Mapped[str] = mapped_column(String(20))
    race_no: Mapped[int] = mapped_column(Integer)
    no: Mapped[str] = mapped_column(String(4))
    agf: Mapped[float | None] = mapped_column(Float, nullable=True)
    # 6gneverir.com müşterek havuz payları (%): sıralı ikili, normal ikili, çifte
    agf2: Mapped[float | None] = mapped_column(Float, nullable=True)  # iki altılıya giren koşuda 2. altılı tablosu
    m_sirali: Mapped[float | None] = mapped_column(Float, nullable=True)
    m_normal: Mapped[float | None] = mapped_column(Float, nullable=True)
    m_cifte: Mapped[float | None] = mapped_column(Float, nullable=True)


class Coupon(Base):
    __tablename__ = "coupon"
    id: Mapped[int] = mapped_column(primary_key=True)
    date: Mapped[dt.date] = mapped_column(Date, index=True)
    city: Mapped[str] = mapped_column(String(20))
    bet: Mapped[str] = mapped_column(String(20))                   # "1. altılı"
    first_race: Mapped[int] = mapped_column(Integer)
    first_time: Mapped[str] = mapped_column(String(5), default="")
    legs: Mapped[dict] = mapped_column(JSON)                       # {"1": ["4","2"], ...} koşu no -> at noları
    tek_race: Mapped[int | None] = mapped_column(Integer, nullable=True)
    komb: Mapped[int] = mapped_column(Integer)
    cost_tl: Mapped[float] = mapped_column(Float)
    cov: Mapped[float] = mapped_column(Float)                     # tahmini isabet
    motor: Mapped[str] = mapped_column(String(120))
    shadow: Mapped[bool] = mapped_column(Boolean, default=True)   # gölge kupon mu
    is_main: Mapped[bool] = mapped_column(Boolean, default=False)
    status: Mapped[str] = mapped_column(String(12), default="Bekliyor")   # Bekliyor / Tuttu / Yattı / İptal
    hits: Mapped[int | None] = mapped_column(Integer, nullable=True)
    leg_results: Mapped[dict] = mapped_column(JSON, default=dict)          # koşu -> {winner, won, eküri}
    payout_tl: Mapped[float | None] = mapped_column(Float, nullable=True)
    notes: Mapped[list] = mapped_column(JSON, default=list)
    detail: Mapped[dict] = mapped_column(JSON, default=dict)
    version: Mapped[int] = mapped_column(Integer, default=1)               # revizyonlarda artar
    active: Mapped[bool] = mapped_column(Boolean, default=True)            # revizyonda eski sürüm False olur
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)


class JobLog(Base):
    __tablename__ = "job_log"
    id: Mapped[int] = mapped_column(primary_key=True)
    job: Mapped[str] = mapped_column(String(40))
    date: Mapped[dt.date | None] = mapped_column(Date, nullable=True)
    started_at: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)
    finished_at: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)
    ok: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    message: Mapped[str] = mapped_column(Text, default="")


engine = create_engine(DATABASE_URL, future=True)
SessionLocal = sessionmaker(engine, expire_on_commit=False)


def init_db():
    Base.metadata.create_all(engine)
    # Basit göç: sonradan eklenen sütunlar (var olan veritabanında yoksa eklenir)
    from sqlalchemy import inspect, text
    ins = inspect(engine)
    for table in Base.metadata.sorted_tables:
        have = {c["name"] for c in ins.get_columns(table.name)}
        for col in table.columns:
            if col.name not in have:
                typ = col.type.compile(engine.dialect)
                with engine.begin() as cx:
                    cx.execute(text(f'ALTER TABLE {table.name} ADD COLUMN {col.name} {typ}'))


def get_race(s: Session, date: dt.date, city: str, no: int) -> Race | None:
    return s.scalar(select(Race).where(Race.date == date, Race.city == city, Race.no == no))
