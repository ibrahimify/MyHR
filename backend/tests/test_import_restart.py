"""Real API process restart recovers durable checkpoints without an external worker."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from datetime import datetime, timedelta
from uuid import uuid4

import httpx
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from app.imports import plan_rows
from src.core.time import utc_now
from src.database.models import Base, Organization, SystemUser, Title, Employee, ImportJob


def test_fresh_api_process_recovers_checkpoint_and_restart_does_not_repeat_it(tmp_path, free_tcp_port):
    root=Path(__file__).resolve().parents[2]
    url='sqlite:///'+(tmp_path/'restart.db').as_posix()
    engine=create_engine(url);Base.metadata.create_all(engine)
    job_id=str(uuid4())
    rows=[dict(first_name='Synthetic',last_name='One',degree='BSc',position='Test',join_date='2020-01-01',base_salary='2500',title_id='1'),
          dict(first_name='Synthetic',last_name='Two',degree='BSc',position='Test',join_date='2020-01-01',base_salary='2500',title_id='1')]
    with Session(engine) as s:
        s.add(Organization(id=1,name='Restart test',slug='restart'));s.flush()
        s.add(SystemUser(id=1,organization_id=1,username='restart',password_hash='unusable',role='admin',full_name='Synthetic',is_active=True))
        s.add(Title(id=1,organization_id=1,name='L7',label='Test',degree_requirement='BSc',base_salary_min=2000,base_salary_max=3000));s.flush()
        s.add(Employee(id=1,organization_id=1,employee_id='EMP-0001',first_name='Synthetic',last_name='One',degree='BSc',position='Test',join_date=datetime(2020,1,1),base_salary=2500,status='active',title_id=1))
        s.add(ImportJob(id=job_id,organization_id=1,actor_id=1,idempotency_key=str(uuid4()),request_digest='a'*64,state='interrupted',total=2,processed=1,succeeded=1,failed=0,
            rows_json=json.dumps(plan_rows(rows)),results_json=json.dumps([dict(row=1,status='imported',employee_id=1,employee_reference='EMP-0001',errors=[])]),updated_at=utc_now()-timedelta(seconds=61)))
        s.commit()
    env=os.environ | {'MYHR_DATABASE_URL':url,'MYHR_AUTH_MODE':'local','MYHR_IMPORT_DISPATCHER_ENABLED':'true','MYHR_IMPORT_DISPATCH_INTERVAL_SECONDS':'1','PYTHONPATH':str(root)}
    def start():
        return subprocess.Popen([sys.executable,'-m','uvicorn','app.main:app','--host','127.0.0.1','--port',str(free_tcp_port)],cwd=root/'backend',env=env,
            stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=0x08000000 if os.name=='nt' else 0)
    base=f'http://127.0.0.1:{free_tcp_port}'
    process=None
    try:
        for _ in range(2):
            process=start();deadline=time.monotonic()+30
            while time.monotonic()<deadline:
                try:
                    response=httpx.get(base+'/api/imports/'+job_id,timeout=1)
                    if response.status_code==200 and response.json()['state']=='completed':break
                except httpx.HTTPError:pass
                assert process.poll() is None,'Synthetic API process exited before recovery'
                time.sleep(.1)
            else:raise AssertionError('Synthetic API did not recover the durable job')
            assert response.json()['succeeded']==2 and response.json()['processed']==2
            with Session(engine) as s:
                assert s.query(Employee).count()==2
                assert s.get(ImportJob,job_id).rows_json=='[]'
            process.terminate();process.wait(timeout=10);process=None
    finally:
        if process:process.terminate();process.wait(timeout=10)
        engine.dispose()
