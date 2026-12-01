# Chipone recovery-only module experiment

The existing working recovery remains unchanged. This branch builds a candidate
ICNL9916C touch driver with the Samsung factory command interface disabled
using its own SEC_TSP_FACTORY_TEST source guard. It does not load, flash or
modify a device automatically and does not use sec_cmd. The source, compiler
and stock reference are pinned. The target kernel config is extracted directly
from the boot-tested original recovery kernel.

The workflow builds a real kernel symbol table, reads the actual export CRCs
from already-embedded dependencies, builds a candidate, and checks symbol CRCs
against both the stock touch driver and original recovery modules. Any detected
conflict prevents upload. The actual kernel's signature enforcement remains
intact; static check success is not proof that the hardware works. No original
kernel or other image is replaced. A later test must confirm real input events
before integrating the module into recovery.
