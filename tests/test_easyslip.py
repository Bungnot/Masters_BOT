"""Offline tests. Do not load .env or contact EasySlip or LINE."""
import contextlib
import tempfile
import uuid
from types import SimpleNamespace as Obj
from unittest.mock import Mock

from bot_fixture import load, replies


def test_easyslip():
    with tempfile.TemporaryDirectory() as tmp, contextlib.chdir(tmp):
        bot = load()
        bot.BACKOFFICE_GROUP_IDS = {"office"}
        bot.requests.RequestException = OSError
        bot.requests.get = Mock()
        bot.EASYSLIP_API_KEY = ""
        assert "EASYSLIP_API_KEY" in bot.easyslip_info_text()
        bot.requests.get.assert_not_called()
        bot.EASYSLIP_API_KEY = "fake-key"
        quota = dict(max=1000, remaining=750, used=250)
        info = dict(application=dict(quota=quota), account=dict(credit=50, email="hidden"),
                    product=dict(name="Basic"))
        response = bot.requests.get.return_value
        response.status_code = 200
        response.json.return_value = dict(success=True, data=info)
        bot.EXECUTOR.submit = lambda fn, *args: fn(*args)

        def command(user, group):
            replies.clear()
            bot.handle_message.__wrapped__(Obj(
                message=Obj(text="เช็คเครดิต API", id=str(uuid.uuid4())),
                source=Obj(user_id=user, group_id=group, room_id=None), reply_token="token"))
            return replies[0] if replies else ""

        assert not command("admin", "front")
        assert not command("member", "office")
        bot.requests.get.assert_not_called()
        text = command("admin", "office")
        assert "750 จาก 1,000" in text and "50" in text and "hidden" not in text
        assert bot.requests.get.call_args.args[0] == "https://api.easyslip.com/v2/info"
        assert bot.requests.get.call_args.kwargs["headers"]["Authorization"] == "Bearer fake-key"
        quota.update(max=None, remaining=None)
        assert "ไม่จำกัด" in bot.easyslip_info_text()
        response.status_code = 403
        assert "ไม่อนุญาต" in bot.easyslip_info_text()
        response.status_code = 200
        response.json.return_value = {}
        assert "ไม่ครบ" in bot.easyslip_info_text()
        bot.requests.get.side_effect = OSError("hidden")
        assert "เชื่อมต่อ" in bot.easyslip_info_text()

        assert not bot.deposit_account_configured()
        bot.BANK_ACCOUNT_DISPLAY_NUMBER = "000-000-0001"
        bot.BANK_ACCOUNT_NUMBER = "0000000001"
        bot.BANK_ACCOUNT_NAME = "Test"
        assert bot.deposit_account_configured()
        bot.USERS = {"member": dict(member_no=1, name="A", credit=5)}
        bot.queue_profile_refresh = Mock()
        event = Obj(source=Obj(user_id="member", group_id=None, room_id=None), message=Obj(id="image"))
        raw = dict(date=bot.thai_today_str(), amount=dict(amount=100), transRef="ref-1")
        matched = dict(bank=dict(code="004"), bankNumber="000-000-0001")
        data = dict(rawSlip=raw, isDuplicate=False, matchedAccount=matched)
        verify = bot.requests.post.return_value
        verify.status_code = 200
        verify.json.return_value = dict(success=True, data=data)

        def topup():
            assert bot.auto_topup_credit_from_slip(event, b"image")
            return bot.USERS["member"]["credit"]

        matched["bank"]["code"] = "006"
        assert topup() == 5
        matched["bank"]["code"] = "004"
        matched["bankNumber"] = "9999000001"
        assert topup() == 5
        matched["bankNumber"] = "0000000001"
        raw["transRef"] = " "
        assert topup() == 5
        raw["transRef"] = "ref-1"
        raw["amount"]["amount"] = "invalid"
        assert topup() == 5
        raw["amount"]["amount"] = 100
        assert topup() == 105
        assert topup() == 105
        assert bot.requests.post.call_args.args[0] == "https://api.easyslip.com/v2/verify/bank"
        assert bot.requests.post.call_args.kwargs["data"] == {"checkDuplicate":"true", "matchAccount":"true"}
        bot.IO_EXECUTOR.shutdown()
        bot.EXECUTOR.shutdown()


if __name__ == "__main__":
    test_easyslip()
    print("PASS")
