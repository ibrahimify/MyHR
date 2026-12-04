"""Populate only a new recorder-owned SQLite fixture for browser recording.

Default data is a deterministic artificial demonstration, not research evidence.
--desktop-source instead reads the owner-authorized existing desktop work data,
omitting private/contact fields and all source credential/user records.
It refuses databases outside .scratch/web-demo and anything beyond the three
base seed employees. Run after Alembic and backend.scripts.seed_local_demo.
"""
from __future__ import annotations
import argparse
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sys
import hashlib
import sqlite3

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session
from src.database.models import (
    Commendation, Employee, OrgUnit, PerformanceScore, PromotionHistory,
    PromotionRule, SalaryIncrementHistory, Sanction, SystemUser, Title, Organization,
)

def copy_desktop_work_data(database_url: str, source: Path) -> dict:
    """Copy authorized work records only; never read source login/private fields."""
    url = make_url(database_url)
    target = Path(url.database or '').resolve()
    allowed = (ROOT/'.scratch/web-demo').resolve()
    if url.get_backend_name() != 'sqlite' or target.parent != allowed or not target.name.startswith('demo-'):
        raise ValueError('Only recorder-owned SQLite fixture targets are allowed')
    source = source.resolve(strict=True)
    if source == target:
        raise ValueError('Source and target must differ')
    before = hashlib.sha256(source.read_bytes()).hexdigest()
    src = sqlite3.connect(source.as_uri()+'?mode=ro', uri=True)
    dst = sqlite3.connect(target)
    tables = ('title','org_unit','employee','promotion_rule','promotion_history',
              'commendation','commendation_employee','sanction','salary_increment_history','performance_score')
    excluded = {'date_of_birth','phone','personal_email','address','profile_picture','linkedin_url','work_email','work_phone'}
    counts = {}
    try:
        dst.execute('PRAGMA foreign_keys=OFF')
        existing = {r[0] for r in dst.execute('SELECT employee_id FROM employee')}
        if existing != {'DEMO-EMP-0001','DEMO-EMP-0002','DEMO-EMP-0003'}:
            raise ValueError('Target must be a fresh base recorder fixture')
        actor = dst.execute("SELECT id FROM system_user WHERE username='local-demo-actor'").fetchone()[0]
        with dst:
            dst.execute("UPDATE organization SET name='MyHR' WHERE id=1")
            for table in reversed(tables):
                dst.execute(f'DELETE FROM {table}')
            for table in tables:
                source_columns = [r[1] for r in src.execute(f'PRAGMA table_info({table})')]
                target_columns = {r[1] for r in dst.execute(f'PRAGMA table_info({table})')}
                columns = [c for c in source_columns if c in target_columns and c not in excluded]
                # The SELECT omits private columns, rather than scrubbing after reading.
                rows = src.execute(f'SELECT {",".join(columns)} FROM {table}').fetchall()
                output_columns = columns + ([] if 'organization_id' in columns or 'organization_id' not in target_columns else ['organization_id'])
                mapped=[]
                for row in rows:
                    values=dict(zip(columns,row))
                    if 'organization_id' in output_columns: values['organization_id']=1
                    for field in ('approved_by_id','issued_by_id','evaluator_id'):
                        if field in values: values[field]=actor
                    mapped.append(tuple(values[c] for c in output_columns))
                dst.executemany(f'INSERT INTO {table} ({",".join(output_columns)}) VALUES ({",".join("?" for _ in output_columns)})',mapped)
                counts[table]=len(mapped)
            violations=dst.execute('PRAGMA foreign_key_check').fetchall()
            if violations:
                raise ValueError(f'Copied fixture has {len(violations)} foreign-key violations')
        private_present = dst.execute('SELECT COUNT(*) FROM employee WHERE date_of_birth IS NOT NULL OR phone IS NOT NULL OR personal_email IS NOT NULL OR address IS NOT NULL OR profile_picture IS NOT NULL OR linkedin_url IS NOT NULL OR work_email IS NOT NULL OR work_phone IS NOT NULL').fetchone()[0]
        assert private_present == 0
    finally:
        src.close();dst.close()
    after=hashlib.sha256(source.read_bytes()).hexdigest()
    if before != after:
        raise RuntimeError('Desktop source changed during read-only snapshot; do not use recording')
    return {'counts':counts,'source_sha256':before,'source_unchanged':True,'private_contact_fields_copied':0,'source_credentials_copied':False,'data':'Owner-authorized existing desktop work-data snapshot; source opened read-only; private/contact fields and source users excluded; attribution uses disposable local actor'}

def seed(database_url: str, as_of: datetime) -> dict:
    url = make_url(database_url)
    allowed = (ROOT/'.scratch/web-demo').resolve()
    target = Path(url.database or '').resolve()
    if url.get_backend_name() != 'sqlite' or target.parent != allowed or not target.name.startswith('demo-'):
        raise ValueError('Only recorder-owned .scratch/web-demo/demo-*.db SQLite fixtures are allowed')
    engine = create_engine(database_url)
    try:
        with Session(engine) as session, session.begin():
            people = session.query(Employee).order_by(Employee.id).all()
            if len(people) != 3 or {p.employee_id for p in people} != {'DEMO-EMP-0001','DEMO-EMP-0002','DEMO-EMP-0003'}:
                raise ValueError('Expected exactly the three base synthetic employees in a fresh fixture')
            actor = session.query(SystemUser).filter_by(username='local-demo-actor').one()
            titles = session.query(Title).filter_by(organization_id=1).order_by(Title.id).all()
            first = next(t for t in titles if t.name == 'DEMO-L1')
            second = next(t for t in titles if t.name == 'DEMO-L2')
            third = Title(organization_id=1,name='DEMO-L3',label='Senior Specialist',degree_requirement='any',base_salary_min=4500,base_salary_max=6500)
            session.add(third);session.flush()
            session.add(PromotionRule(organization_id=1,from_title_id=second.id,to_title_id=third.id,base_months=36,is_active=True))
            session.get(Organization, 1).name = 'MyHR'
            top = session.query(OrgUnit).filter_by(name='MyHR Demo Organization').one()
            top.name = 'MyHR'
            top.name='Meridian Sample Company'
            departments=[]
            for division_name, department_names in [
                ('Technology',('Engineering','Product Design')),
                ('Business Operations',('Finance','People Operations')),
                ('Customer Experience',('Client Success','Service Delivery')),
            ]:
                division=OrgUnit(organization_id=1,name=division_name,unit_type='division',parent_id=top.id)
                session.add(division);session.flush()
                for department_name in department_names:
                    department=OrgUnit(organization_id=1,name=department_name,unit_type='department',parent_id=division.id)
                    session.add(department);session.flush()
                    unit=OrgUnit(organization_id=1,name=department_name+' Unit',unit_type='unit',parent_id=department.id)
                    session.add(unit);session.flush()
                    team=OrgUnit(organization_id=1,name=department_name+' Team',unit_type='team',parent_id=unit.id)
                    session.add(team);session.flush();departments.append(team)
            given=('Emma','Oliver','Sofia','Daniel','Maya','Noah','Lina','Ethan','Amira','Lucas','Nora','Adam')
            family=('Bennett','Kovacs','Rahman','Silva','Martin')
            roles=('Software Engineer','Product Designer','Financial Analyst','HR Specialist','Client Success Manager','Service Analyst')
            for i in range(57):
                person=Employee(organization_id=1,employee_id=f'SAMPLE-{i+1:04d}',first_name=given[i%len(given)],last_name=family[i//len(given)],degree='MSc' if i%4==0 else 'BSc',position=roles[i%6],join_date=as_of-timedelta(days=365*3+(i*29)%1300),base_salary=round(2500+(i%15)*185,2),status='inactive' if i in (54,55) else 'on_leave' if i==56 else 'active',title_id=first.id if i%3 else second.id,org_unit_id=departments[i%6].id,reports_to_id=people[0].id,work_email=f'sample{i+1:02d}@example.invalid')
                session.add(person);people.append(person)
            session.flush()
            for i,p in enumerate(people):
                p.org_unit_id=departments[i%6].id
                p.join_date=as_of-timedelta(days=900+i*23)
                p.work_email=p.work_email or f'{p.first_name.lower()}@example.invalid'
                for quarter in range(3):
                    score=72+(i*7+quarter*3)%25
                    session.add(PerformanceScore(organization_id=1,employee_id=p.id,evaluator_id=actor.id,score=score,max_score=100,review_type='quarterly',review_period=f'Sample review {quarter+1}',goal_score=score,competency_score=score,conduct_score=score,teamwork_score=score,evaluation_date=as_of-timedelta(days=15+quarter*90),notes='Artificial demonstration review; no personnel decision.'))
                if i%2==0:
                    promoted=as_of-timedelta(days=(i*17)%330+1)
                    session.add(PromotionHistory(organization_id=1,employee_id=p.id,from_title_id=first.id,to_title_id=second.id,approved_by_id=actor.id,basis='time_based',months_taken=36,promoted_at=promoted,notes='Sample historical promotion'))
                    p.title_id=second.id
                if i%3==0:
                    applied=as_of-timedelta(days=(i*13)%300+2)
                    session.add(SalaryIncrementHistory(organization_id=1,employee_id=p.id,approved_by_id=actor.id,salary_before=round(p.base_salary/1.04,2),salary_after=p.base_salary,increment_type='percentage',increment_value=4,applied_at=applied,notes='Sample historical increment'))
                    p.annual_increment_last_applied=applied
                if i%4==0:
                    award=Commendation(organization_id=1,commendation_ref=f'SAMPLE-COM-{i:03d}',title='Delivery excellence' if i%8 else 'Team collaboration',description='Artificial recognition record for the product demonstration.',category=1,months_impact=-1,is_team_award=False,issued_by_id=actor.id,issued_at=as_of-timedelta(days=i*3+5))
                    award.employees.append(p);session.add(award)
                if i%13==0:
                    session.add(Sanction(organization_id=1,sanction_ref=f'SAMPLE-SAN-{i:03d}',employee_id=p.id,sanction_type='verbal_warning',reason='Artificial example for reviewing an administrative workflow.',delay_months=1,issued_by_id=actor.id,issued_at=as_of-timedelta(days=i+10),is_resolved=i>26,resolved_at=as_of-timedelta(days=2) if i>26 else None))
            # Remove empty base-seed departments, keeping the populated sample tree.
            for unit in session.query(OrgUnit).filter(OrgUnit.name.in_(['Local Demo Engineering','Local Demo Operations'])):
                unit.head_employee_id=None;session.delete(unit)
            base_division=session.query(OrgUnit).filter_by(name='Product and Operations').one()
            base_division.head_employee_id=None;session.delete(base_division)
            session.flush()
            result={'employees':len(people),'promotions':session.query(PromotionHistory).count(),'increments':session.query(SalaryIncrementHistory).count(),'commendations':session.query(Commendation).count(),'sanctions':session.query(Sanction).count(),'performance_reviews':session.query(PerformanceScore).count(),'as_of':as_of.isoformat(),'data':'Artificial demonstration sample; not research or personnel evidence'}
        return result
    finally:
        engine.dispose()

if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--database-url',required=True)
    parser.add_argument('--as-of',default=datetime.now(timezone.utc).date().isoformat())
    parser.add_argument('--desktop-source',type=Path)
    args=parser.parse_args()
    result = copy_desktop_work_data(args.database_url,args.desktop_source) if args.desktop_source else seed(args.database_url,datetime.fromisoformat(args.as_of))
    print(json.dumps(result))
