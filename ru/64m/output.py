"""Streaming 22.05 kHz PCM to the Windows default playback device."""
import ctypes as c
from collections import deque

mm=c.WinDLL('winmm')
U=c.c_uint32
class Format(c.Structure):
    _fields_=[('tag',c.c_ushort),('channels',c.c_ushort),('rate',U),('bps',U),
              ('align',c.c_ushort),('bits',c.c_ushort),('extra',c.c_ushort)]
class Header(c.Structure):
    _fields_=[('data',c.c_void_p),('size',U),('used',U),('user',c.c_size_t),
              ('flags',U),('loops',U),('next',c.c_void_p),('reserved',c.c_size_t)]

def check(code):
    if code:
        msg=c.create_unicode_buffer(256)
        mm.waveOutGetErrorTextW(code,msg,256)
        raise OSError(msg.value or f'Ошибка звука {code}')

class Player:
    def __init__(self):
        self.queue=deque()
        self.handle=c.c_void_p()
        fmt=Format(1,1,22050,44100,2,16,0)
        check(mm.waveOutOpen(c.byref(self.handle),-1,c.byref(fmt),0,0,0))

    def reap(self):
        while self.queue and self.queue[0][0].flags & 1:
            h,buf=self.queue[0]
            check(mm.waveOutUnprepareHeader(self.handle,c.byref(h),c.sizeof(h)))
            self.queue.popleft()

    def push(self,pcm):
        buf=c.create_string_buffer(pcm)
        h=Header(c.addressof(buf),len(pcm))
        check(mm.waveOutPrepareHeader(self.handle,c.byref(h),c.sizeof(h)))
        try:
            check(mm.waveOutWrite(self.handle,c.byref(h),c.sizeof(h)))
        except Exception:
            mm.waveOutUnprepareHeader(self.handle,c.byref(h),c.sizeof(h))
            raise
        self.queue.append((h,buf))

    def close(self):
        check(mm.waveOutReset(self.handle))
        self.reap()
        check(mm.waveOutClose(self.handle))

def play(chunks,cancel,started):
    player=Player()
    try:
        for i,chunk in enumerate(chunks):
            player.reap()
            while len(player.queue)>=5:
                if cancel.wait(.01):return
                player.reap()
            if cancel.is_set():return
            player.push(chunk)
            if not i:started()
        while player.queue and not cancel.wait(.01):
            player.reap()
    finally:
        player.close()

