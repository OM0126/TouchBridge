import asyncio
import os

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PySide6.QtWidgets import QApplication
from qasync import QEventLoop

from touchbridge.gui.main_window import MainWindow


def test_offscreen():
    async def exercise():
        window = MainWindow(mock=True)
        window.show()
        await window.start()
        assert window.heading.text() == "TouchBridge"
        assert window.mouse.isVisible() and window.share.isVisible()
        assert not window.button.isVisible()
        assert await window.connected("phone", "peer") is None
        window.share.click()
        assert window.mode == "screen"
        assert not window.mouse.isVisible()
        assert await window.connected("phone", "peer") is None
        window.button.click()
        assert window.mode is None
        for allow in (False, True):
            window.mouse.click()
            await window.operation
            assert window.mode == "mouse"
            assert not await window.approve_screen("123456")
            task = asyncio.create_task(window.connected("<b>phone</b>", "demo"))
            await asyncio.sleep(0)
            assert window.reject.isVisible() and window.controller is None
            (window.button if allow else window.reject).click()
            controller = await task
            assert (controller is not None) == allow
            if controller:
                controller.press_left()
            window.radio_ended()
            if controller:
                assert list(controller.events)[-2:] == [("button", "left", False), ("close",)]
        window.close()
        await window.stop()
        assert window.done.is_set()

    app = QApplication.instance() or QApplication([])
    app.setQuitOnLastWindowClosed(False)
    with QEventLoop(app) as loop:
        asyncio.set_event_loop(loop)
        loop.run_until_complete(exercise())
