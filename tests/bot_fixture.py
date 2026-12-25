"""Load app.py in a temporary working directory with LINE and HTTP mocked."""
import os, sys, types
from pathlib import Path
from unittest.mock import MagicMock, patch

source=(Path(__file__).resolve().parents[1] / 'app.py').read_text(encoding='utf8')
def load():
    mod=types.ModuleType('bot')
    deps={k:MagicMock() for k in ['dotenv','flask','requests','linebot','linebot.v3','linebot.v3.messaging','linebot.v3.webhooks','linebot.v3.exceptions']}
    deps['linebot.v3'].WebhookHandler.return_value.add.side_effect=lambda *a,**kw:lambda fn:fn
    with patch.dict(sys.modules,deps),patch.dict(os.environ,{'ADMIN_USER_IDS':'admin','LINE_CHANNEL_SECRET':'test','LINE_CHANNEL_ACCESS_TOKEN':'test'},clear=True),patch('threading.Thread.start'),patch('atexit.register'):
        exec(compile(source,'app.py','exec'),mod.__dict__)
    mod.reply_text=lambda token,msg,**kw: replies.append(msg)
    mod.reply_flex=lambda token,msg,*a,**kw: replies.append(msg)
    mod.push_flex_async=MagicMock()
    mod.result_summary_flex=MagicMock()
    mod.public_result_reply_payload=lambda val: 'done'
    mod.USER_DB_SAVE_COOLDOWN_SECONDS=mod.BACKUP_COOLDOWN_SECONDS=0
    return mod
replies=[]
