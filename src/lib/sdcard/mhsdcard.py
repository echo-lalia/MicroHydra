"""This simple module configures and mounts an SDCard."""

# mh_if shared_sdcard_spi:
from .sdcard import _SDCard
# mh_end_if

import machine
import os
import struct



_ENODEV = const(19)
_IOCTL_BLOCK_COUNT = const(4)


_MH_SDCARD_SLOT = const(1)
_MH_SDCARD_SCK = const(40)
_MH_SDCARD_MISO = const(38)
_MH_SDCARD_MOSI = const(41)
_MH_SDCARD_CS = const(39)



class _Partition:
    """Expose a range of blocks of a block device as its own block device."""

    def __init__(self, dev, start: int, count: int):
        self.dev = dev
        self.start = start
        self.count = count

    def readblocks(self, block_num: int, buf, *args) -> None:
        return self.dev.readblocks(self.start + block_num, buf, *args)

    def writeblocks(self, block_num: int, buf, *args) -> None:
        return self.dev.writeblocks(self.start + block_num, buf, *args)

    def ioctl(self, op: int, arg) -> int | None:
        if op == _IOCTL_BLOCK_COUNT:
            return self.count
        return self.dev.ioctl(op, arg)



def _gpt_first_partition(dev) -> tuple[int, int] | None:
    """Return (first_lba, block_count) of the first GPT partition, or None if dev is not GPT."""
    buf = bytearray(512)
    dev.readblocks(1, buf)
    if buf[:8] != b'EFI PART':
        return None
    dev.readblocks(struct.unpack_from('<Q', buf, 72)[0], buf)
    first, last = struct.unpack_from('<QQ', buf, 32)
    if not first or last < first:
        return None
    return first, last - first + 1



class SDCard:
    """SDCard control."""

    def __init__(self):
        """Initialize the SDCard."""
        # mh_if shared_sdcard_spi:
        self.sd = _SDCard(
            machine.SPI(
                _MH_SDCARD_SLOT, # actually SPI id
                sck=machine.Pin(_MH_SDCARD_SCK),
                miso=machine.Pin(_MH_SDCARD_MISO),
                mosi=machine.Pin(_MH_SDCARD_MOSI),
            ),
            cs=machine.Pin(_MH_SDCARD_CS),
        )
        # mh_else:
        # self.sd = machine.SDCard(
        #     slot=_MH_SDCARD_SLOT,
        #     sck=machine.Pin(_MH_SDCARD_SCK),
        #     miso=machine.Pin(_MH_SDCARD_MISO),
        #     mosi=machine.Pin(_MH_SDCARD_MOSI),
        #     cs=machine.Pin(_MH_SDCARD_CS)
        # )
        # mh_end_if


    def mount(self):
        """Mount the SDCard."""
        if "sd" in os.listdir("/"):
            return
        try:
            os.mount(self.sd, '/sd')
        except OSError as e:
            if e.errno == _ENODEV and self._mount_gpt():
                return
            print(f"Could not mount SDCard: {e}")
        except (NameError, AttributeError) as e:
            print(f"Could not mount SDCard: {e}")


    def _mount_gpt(self) -> bool:
        """Try mounting the first partition of a GPT formatted card."""
        try:
            part = _gpt_first_partition(self.sd)
            if part is None:
                return False
            os.mount(_Partition(self.sd, *part), '/sd')
        except OSError:
            return False
        return True


    def deinit(self):
        """Unmount and deinit the SDCard."""
        os.umount('/sd')
        # mh_if not shared_sdcard_spi:
        # self.sd.deinit()
        # mh_end_if
