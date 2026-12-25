import contextlib, tempfile, uuid
from types import SimpleNamespace as Obj
from bot_fixture import load, replies


def send(text,group='g',user='admin'):
    replies.clear()
    event=Obj(message=Obj(text=text,id=str(uuid.uuid4())),source=Obj(user_id=user,group_id=group,room_id=None),reply_token='token')
    b.handle_message.__wrapped__(event)
    print(text, replies and replies[0][:70])
    return replies[0] if replies else ''
def restart():
    b.IO_EXECUTOR.shutdown()
    return load()
def add(key,camp,result,base='1',chat='g'):
    st=b.make_round_state(base)
    st.update(round_id=key,camp_name=camp,settled=result is not None,result=result,chat_id=chat,base_min=300,base_max=320,opened_at_ts=len(b.ROUNDS)+1)
    b.ROUNDS[key]=st
    return st
def test_rollback():
    global b
    with tempfile.TemporaryDirectory() as tmp, contextlib.chdir(tmp):
        b=load()
        b.ROUNDS.clear()
        add('old','แดง',400)
        add('new','แดง',500,'2')
        add('other','ฟ้า',None)
        add('green','เขียว',None,'3')
        add('remote','แดง',550,'4','h')
        b.USERS={'a':dict(credit=195,name='A'),'b':dict(credit=0,name='B')}
        b.MATCHES['m']=dict(round_id='old',status='settled',maker_id='a',taker_id='b',amount=100,commission=5,winner_id='a',winning_side='ไล่',result=400,order_no=1,maker_side='ไล่',price_min=300,price_max=320)
        b.PROFIT={'total_profit':5,'rounds':[dict(round_id='old',profit=5)]}
        b.save_profit_db()
        b.save_user_db(force=True)
        b.save_round_backup_db(force=True)
        b=restart()
        assert b.next_available_base_no('g')=='5'
        assert 'ย้อนผล ฐานold' in send('ย้อนผล แดง')
        assert 'ย้อนผล ฐานold' in send('ย้อนผล')
        assert 'ยืนยันย้อนผล ฐานold' in send('ย้อนผล ฐานold')
        assert b.STATE['base_no']=='1'
        assert 'ยังไม่มีคำขอ' in send('ยืนยันย้อนผล ฐาน2')
        send('ยืนยันย้อนผล ฐานold','h')
        send('ยืนยันย้อนผล ฐานold',user='member')
        assert b.ROUNDS['old']['settled']
        b=restart()
        assert 'เรียบร้อย' in send('ยืนยันย้อนผล ฐานold')
        assert b.USERS['a']['credit']==0 and b.PROFIT['total_profit']==0
        assert b.ROUNDS['2']['settled'] and b.ROUNDS['1']['round_id']=='other'
        assert 'ยังไม่ได้แจ้งผล' in send('ยืนยันย้อนผล ฐานold')
        b=restart()
        assert b.MATCHES['m']['status']=='matched' and not b.ROUNDS['old']['settled']
        assert 'ครั้งที่ 1' in send('แจ้งผล แดง จาวทุกแผล')
        send('แจ้งผล แดง จาวทุกแผล')
        assert b.USERS['a']['credit']==b.USERS['b']['credit']==100
        send('ย้อนผล ฐานold')
        b.USERS['a']['credit']=99
        assert 'ไม่พอ' in send('ยืนยันย้อนผล ฐานold')
        assert b.USERS['b']['credit']==100 and b.ROUNDS['old']['settled']
        b.USERS['a']['credit']=100
        send('ย้อนผล ฐานold')
        b.STATE['pending_rollback_ts']-=121
        assert 'หมดอายุ' in send('ยืนยันย้อนผล ฐานold')
        send('ย้อนผล ฐานold')
        assert 'ยกเลิกคำขอ' in send('ยกเลิกย้อนผล ฐานold')
        assert 'ยังไม่มีคำขอ' in send('ยืนยันย้อนผล ฐานold')
        send('ย้อนผล ฐานold')
        assert 'เรียบร้อย' in send('ยืนยันย้อนผล ฐานold')
        assert b.USERS['a']['credit']==b.USERS['b']['credit']==0
        send('แจ้งผล แดง 355')
        send('แจ้งผล แดง 355')
        assert b.MATCHES['m']['status']=='settled'
        assert sum(u['credit'] for u in b.USERS.values())+b.PROFIT['total_profit']==200
        assert 'ยืนยันย้อนผล เขียว' not in send('ย้อนผล เขียว')
        assert 'ยืนยันย้อนผล แดง' in send('ย้อนผล แดง','h')
        assert 'เรียบร้อย' in send('ยืนยันย้อนผล แดง','h')
        assert b.ROUNDS['old']['settled'] and not b.ROUNDS['4']['settled']
        assert 'ไม่พบฐาน' in send('ย้อนผล ฐาน999')
        assert '999' not in b.ROUNDS
        b.IO_EXECUTOR.shutdown()
        print('PASS')

if __name__ == '__main__':
    test_rollback()
