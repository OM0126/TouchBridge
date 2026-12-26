"""Decode off the GUI thread. Paint only the newest completed video frame."""

import asyncio
import queue
import threading

import av
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtWidgets import QWidget


class Decoder:
    def __init__(self):
        self.codec = av.CodecContext.create("h264", "r")
        self.codec.thread_count = 2
        self.codec.thread_type = "SLICE"
        self.reformatter = av.video.reformatter.VideoReformatter()
        self.codec.options = {"max_pixels": "2097152"}
        self.codec.flags |= av.codec.context.Flags.low_delay

    def decode(self, data: bytes) -> QImage | None:
        frames = self.codec.decode(av.Packet(data))
        if not frames:
            return None
        frame = frames[-1]
        if max(frame.width, frame.height) > 1920 or min(frame.width, frame.height) > 1088:
            raise ValueError("Unexpected video size")
        rgb = self.reformatter.reformat(frame, format="rgb24")
        plane = rgb.planes[0]
        return QImage(
            memoryview(plane), rgb.width, rgb.height, plane.line_size, QImage.Format.Format_RGB888
        ).copy()


class Playback:
    def __init__(self):
        self.queue = queue.Queue(maxsize=3)
        self.closed = threading.Event()
        self.thread = threading.Thread(target=self.play, daemon=True)
        self.thread.start()

    def play(self):
        try:
            import sounddevice
        except (OSError, ImportError, RuntimeError):
            self.closed.set()
            return
        try:
            with sounddevice.RawOutputStream(
                samplerate=48000, channels=1, dtype="int16", latency="low", blocksize=960
            ) as output:
                while not self.closed.is_set():
                    try:
                        output.write(self.queue.get(timeout=0.2))
                    except queue.Empty:
                        continue
        except (OSError, RuntimeError, sounddevice.PortAudioError):
            # PortAudio errors should not interrupt the video.
            self.closed.set()

    def push(self, data: bytes):
        if self.closed.is_set():
            return
        if self.queue.full():
            try:
                self.queue.get_nowait()
            except queue.Empty:
                pass
        self.queue.put_nowait(data)


class Viewer(QWidget):
    def __init__(self, stop):
        super().__init__()
        self.stop = stop
        self.decoder = Decoder()
        self.sound = None
        self.frame = None
        self.resize(900, 560)
        self.setWindowTitle("TouchBridge · Double-click for full screen")

    async def video(self, data: bytes):
        frame = await asyncio.to_thread(self.decoder.decode, data)
        if frame is None:
            return
        self.frame = frame
        if not self.isVisible():
            self.show()
            self.raise_()
        self.update()

    def audio(self, data: bytes):
        if not self.sound:
            self.sound = Playback()
        self.sound.push(data)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), Qt.GlobalColor.black)
        if self.frame:
            size = self.frame.size().scaled(self.size(), Qt.AspectRatioMode.KeepAspectRatio)
            rect = self.rect()
            rect.setSize(size)
            rect.moveCenter(self.rect().center())
            painter.drawImage(rect, self.frame)
        painter.end()

    def mouseDoubleClickEvent(self, event):
        if self.isFullScreen():
            self.showNormal()
        else:
            self.showFullScreen()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.showNormal()
        else:
            super().keyPressEvent(event)

    def closeEvent(self, event):
        if self.sound:
            self.sound.closed.set()
        self.frame = None
        if self.stop:
            self.stop()
        event.accept()
