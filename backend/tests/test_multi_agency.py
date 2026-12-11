import pytest
from database import SessionLocal
from models import User, AutomationEvent


def check(response, code):
    assert response.status_code == code, response.text
    return response.json() if response.content and 'application/json' in response.headers.get('content-type','') else None


def lead(name='Test Customer'):
    return dict(name=name,email='customer@example.com',phone='9876543210',destination='Goa',travellers=2,budget=50000,travel_date='')


@pytest.mark.parametrize('path', ['/auth/me','/enquiries','/dashboard','/packages','/agency-settings','/agency-settings/automation','/automation/summary','/automation/events'])
def test_unauthenticated(client,path):
    check(client.get(path),401)


def test_invalid_token(client):
    check(client.get('/auth/me',headers={'Authorization':'Bearer invalid'}),401)


def test_registration_login(client,agencies):
    a,b=agencies
    assert a['user']['agency_id'] != b['user']['agency_id']
    check(client.post('/auth/register',json=a['payload']),409)
    data=check(client.post('/auth/login',data={'username':a['payload']['email'],'password':a['payload']['password']}),200)
    assert data['user']['agency_id']==a['user']['agency_id']
    check(client.post('/auth/login',data={'username':a['payload']['email'],'password':'wrong'}),401)


def test_enquiry_isolation(client,agencies):
    a,b=agencies
    ah,bh=a['headers'],b['headers']
    before=check(client.get('/dashboard',headers=bh),200)
    e=check(client.post('/enquiries',headers=ah,json={**lead(),'agency_id':b['user']['agency_id']}),201)
    assert e['agency_id']==a['user']['agency_id']
    assert e['id'] in [x['id'] for x in check(client.get('/enquiries',headers=ah),200)]
    assert e['id'] not in [x['id'] for x in check(client.get('/enquiries',headers=bh),200)]
    check(client.patch(f"/enquiries/{e['id']}",headers=bh,json={'status':'Confirmed'}),404)
    assert check(client.get('/dashboard',headers=bh),200)==before
    check(client.patch(f"/enquiries/{e['id']}",headers=ah,json={'status':'Contacted'}),200)


def test_branding(client,agencies):
    a,b=agencies
    before=check(client.get('/agency-settings',headers=b['headers']),200)
    check(client.put('/agency-settings',headers=a['headers'],json={'agency_name':'Alpha Branded','brand_color':'#123456'}),200)
    assert check(client.get('/agency-settings',headers=b['headers']),200)==before
    p=check(client.get('/public/agencies/'+a['user']['agency_slug']),200)
    assert p['agency_name']=='Alpha Branded' and p['brand_color']=='#123456'
    assert not {'notification_email','email','agency_id'} & p.keys()
    check(client.get('/public/agencies/nonexistent-test-agency'),404)


def test_public_routing(client,agencies,monkeypatch):
    import public_enquiry
    monkeypatch.setattr(public_enquiry,'verify_captcha',lambda token: None)
    a,b=agencies
    url='/public/enquiries/'+a['user']['agency_slug']
    payload={**lead('Public Test Customer'),'travel_date':None,'consent':True,'captcha_token':'mock-test-token'}
    check(client.post(url,json={**payload,'consent':False}),400)
    check(client.post('/public/enquiries/nonexistent-test-agency',json=payload),404)
    data=check(client.post(url,json=payload),201)
    eid=int(data['reference'].split('-')[-1])
    assert eid in [x['id'] for x in check(client.get('/enquiries',headers=a['headers']),200)]
    assert eid not in [x['id'] for x in check(client.get('/enquiries',headers=b['headers']),200)]


def test_packages(client,agencies):
    a,b=agencies
    ah,bh=a['headers'],b['headers']
    e=check(client.post('/enquiries',headers=ah,json=lead()),201)
    payload=dict(enquiry_id=e['id'],agency_name='Spoofed Agency',customer_name='Test Customer',destination='Goa',days=3,travellers=2,budget=50000,base_cost=30000,markup=10,travel_style='Leisure',preferences='',itinerary='Day 1: Arrival',terms='',status='Draft')
    check(client.post('/packages',headers=bh,json=payload),404)
    r=client.post('/packages',headers=ah,json=payload)
    assert r.status_code in (200,201),r.text
    p=r.json(); pid=p['id']
    assert p['agency_name']!='Spoofed Agency'
    path=f'/packages/{pid}'
    check(client.get(path,headers=ah),200)
    check(client.get(path,headers=bh),404)
    check(client.put(path,headers=bh,json=payload),404)
    check(client.patch(path+'/status',headers=bh,json={'status':'Sent'}),404)
    check(client.get(path+'/pdf',headers=bh),404)
    check(client.delete(path,headers=bh),404)
    check(client.get(path,headers=ah),200)


def test_automation(client,agencies):
    a,b=agencies
    ah,bh=a['headers'],b['headers']
    before=check(client.get('/automation/summary',headers=bh),200)
    check(client.put('/agency-settings/automation',headers=ah,json={'automation_enabled':True,'notification_email':'notify@example.com'}),200)
    assert not check(client.get('/agency-settings/automation',headers=bh),200)['automation_enabled']
    e=check(client.post('/enquiries',headers=ah,json=lead()),201)
    events=check(client.get('/automation/events',headers=ah),200)['events']
    events=[x for x in events if x['enquiry_id']==e['id']]
    assert len(events)==2
    assert {x['event_type']:x['recipient'] for x in events}=={'Acknowledgement':'customer@example.com','Follow-up':'notify@example.com'}
    assert all(x['status']=='Pending' for x in events)
    assert check(client.get('/automation/summary',headers=bh),200)==before
    eid=events[0]['id']; path=f'/automation/events/{eid}/retry'
    check(client.post(path,headers=bh),404)
    check(client.post(path,headers=ah),400)
    with SessionLocal() as db:
        event=db.get(AutomationEvent,eid); event.status='Failed'; db.commit()
    check(client.post(path,headers=ah),200)
    with SessionLocal() as db:
        assert db.get(AutomationEvent,eid).status=='Pending'
    # Temporarily downgrade the test administrator to verify server-side permissions.
    with SessionLocal() as db:
        user=db.get(User,a['user']['id']); original=user.role; user.role='staff'; db.commit()
    try:
        check(client.get('/agency-settings/automation',headers=ah),403)
        check(client.put('/agency-settings/automation',headers=ah,json={'automation_enabled':False}),403)
        check(client.post(path,headers=ah),403)
    finally:
        with SessionLocal() as db:
            db.get(User,a['user']['id']).role=original; db.commit()
