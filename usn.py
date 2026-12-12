"""NTFS USN V2 reader prototype. Records are volume-wide, not repository paths."""
import os
import struct
from dataclasses import dataclass

class JournalGap(RuntimeError):
    pass

@dataclass(frozen=True)
class Cursor:
    journal_id: int
    usn: int

@dataclass(frozen=True)
class Record:
    file_id: int
    parent_id: int
    usn: int
    reason: int
    name: str

def validate(cursor, journal_id, first, next_usn, lowest):
    if cursor.journal_id != journal_id or not max(first, lowest) <= cursor.usn <= next_usn:
        raise JournalGap("USN continuity lost")

def parse_page(data):
    if len(data) < 8:
        raise JournalGap("Truncated USN page")
    next_usn, = struct.unpack_from("<q", data)
    records = []
    offset = 8
    while offset < len(data):
        if len(data)-offset < 60:
            raise JournalGap("Truncated record")
        length, major, minor = struct.unpack_from("<IHH", data, offset)
        if major != 2 or length < 60 or length % 8 or offset+length > len(data):
            raise JournalGap("Unsupported or invalid USN record")
        file_id,parent_id,usn = struct.unpack_from("<QQq",data,offset+8)
        reason, = struct.unpack_from("<I",data,offset+40)
        size,start = struct.unpack_from("<HH",data,offset+56)
        if start < 60 or size % 2 or start+size > length:
            raise JournalGap("Invalid filename")
        name=data[offset+start:offset+start+size].decode("utf-16-le")
        records.append(Record(file_id,parent_id,usn,reason,name))
        offset += length
    return next_usn, records

class Volume:
    def __init__(self, drive):
        if os.name != "nt":
            raise OSError("Windows required")
        if len(drive)!=2 or drive[1]!=":" or drive[0].upper() not in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
            raise ValueError("Expected drive letter")
        import ctypes as c
        from ctypes import wintypes as w
        self.c=c
        self.k=c.WinDLL("kernel32",use_last_error=True)
        self.k.CreateFileW.argtypes=[w.LPCWSTR,w.DWORD,w.DWORD,c.c_void_p,w.DWORD,w.DWORD,w.HANDLE]
        self.k.CreateFileW.restype=w.HANDLE
        self.k.DeviceIoControl.argtypes=[w.HANDLE,w.DWORD,c.c_void_p,w.DWORD,c.c_void_p,w.DWORD,c.POINTER(w.DWORD),c.c_void_p]
        self.k.DeviceIoControl.restype=w.BOOL
        self.k.CloseHandle.argtypes=[w.HANDLE]
        self.k.CloseHandle.restype=w.BOOL
        self.handle=self.k.CreateFileW("\\\\.\\"+drive,0x80000000,7,None,3,0,None)
        if self.handle==c.c_void_p(-1).value:
            raise c.WinError(c.get_last_error())
    def ioctl(self,code,data=b"",size=65536):
        c=self.c
        out=c.create_string_buffer(size)
        src=c.create_string_buffer(data) if data else None
        n=c.c_ulong()
        if not self.k.DeviceIoControl(self.handle,code,src,len(data),out,size,c.byref(n),None):
            raise c.WinError(c.get_last_error())
        return out.raw[:n.value]
    def query(self):
        raw=self.ioctl(0x000900f4)
        if len(raw)<56:
            raise JournalGap("Invalid journal metadata")
        return struct.unpack_from("<QqqqqQQ",raw)
    def read(self,cursor):
        jid,first,next_usn,lowest,*_=self.query()
        validate(cursor,jid,first,next_usn,lowest)
        request=struct.pack("<qIIQQQ",cursor.usn,0xffffffff,0,0,0,jid)
        next_cursor,records=parse_page(self.ioctl(0x000900bb,request))
        if next_cursor<cursor.usn:
            raise JournalGap("Cursor moved backwards")
        return Cursor(jid,next_cursor),records
    def close(self):
        if self.handle is not None:
            self.k.CloseHandle(self.handle)
            self.handle=None
    def __enter__(self):
        return self
    def __exit__(self,*args):
        self.close()
