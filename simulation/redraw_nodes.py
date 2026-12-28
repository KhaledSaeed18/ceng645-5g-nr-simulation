#!/usr/bin/env python3
"""Clearer Qtenv drawings of the nodes: more space between modules, no overlapping labels.

    python3 redraw_nodes.py     (qtenv.sh runs it when needed)

The insides of the gNB, UE, UPF, server and router are drawn by Simu5G 1.3.0 and INET 4.5.4.
This script copies the NED files of the installed frameworks to build/drawings/ and changes
only positions, sizes and labels in the copies; the frameworks themselves are never written.
The simulation and its results are the same with either set of files.
"""
import os
import re
import shutil
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "build" / "drawings"


def copy_ned(src: Path, dst: Path) -> None:
    for f in src.rglob("*.ned"):
        target = dst / f.relative_to(src)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(f, target)


def move(path: Path, positions: dict[str, str]) -> None:
    """Replace the first @display after each submodule's declaration."""
    text = path.read_text()
    for name, display in positions.items():
        pattern = re.compile(
            r"(\n\s*" + re.escape(name) + r"(?:\[[^\]\n]*\])?\s*:[^{}]*\{[^{}]*?@display\(\")[^\"]*(\"\))")
        text, n = pattern.subn(rf"\g<1>{display}\g<2>", text)
        assert n == 1, f"{path.name}: {name} matched {n} times"
    path.write_text(text)


def swap(path: Path, old: str, new: str) -> None:
    text = path.read_text()
    assert text.count(old) == 1, f"{path.name}: {old!r} found {text.count(old)} times"
    path.write_text(text.replace(old, new))


ROWS = {"application": 10, "transport": 210, "network": 410, "link": 610, "interface": 810}


def layers(path: Path, width: int, names: str, left: int = 250) -> None:
    """Redraw layer boxes with equal heights and a gap between them for the buses."""
    text = path.read_text()
    for layer in names.split():
        y = ROWS[layer]
        text, a = re.subn(rf"(@figure\[{layer}Layer\]\(type=rectangle; )pos=\d+,\d+; size=\d+,\d+",
                          rf"\g<1>pos={left},{y}; size={width},160", text)
        text, b = re.subn(rf"(@figure\[{layer}Layer\.title\]\(type=text; )pos=\d+,\d+",
                          rf"\g<1>pos={left + width - 5},{y + 5}", text)
        assert a == b == 1, f"{path.name}: {layer}"
    path.write_text(text)


def texts(items: list[tuple[int, int, str, str]], prefix: str) -> str:
    return "".join(
        f'\n        @figure[{prefix}{i}](type=text; pos={x},{y}; anchor={a}; color=#3F6049; font=,13; text="{t}");'
        for i, (x, y, a, t) in enumerate(items))


frameworks = {name: os.environ.get(name) for name in ("SIMU5G_ROOT", "INET_ROOT")}
missing = [name for name, root in frameworks.items() if not root]
if missing:
    sys.exit(f"{' and '.join(missing)} not set. Source the frameworks' setenv first.")
if OUT.exists():
    shutil.rmtree(OUT)
S, INET = OUT / "simu5g", OUT / "inet"
copy_ned(Path(frameworks["SIMU5G_ROOT"]) / "src", S)
copy_ned(Path(frameworks["INET_ROOT"]) / "src", INET)

# --- gNB -------------------------------------------------------------------------
enb = S / "nodes/eNodeB.ned"
layers(enb, 1200, "application transport network link")
swap(enb, "bgb=1260,600", "bgb=1470,800")
swap(S / "nodes/NR/gNodeB.ned", "bgb=1260,600", "bgb=1470,800")
move(enb, {
    "interfaceTable": "p=125,190;is=s", "cellInfo": "p=125,330;is=s", "mobility": "p=125,530;is=s",
    "collector": "p=125,690;is=s", "app": "p=750,90,row,150", "x2App": "p=350,90,row,150",
    "sctp": "p=400,290", "udp": "p=620,290", "tcp": "p=1100,290",
    "ipv4": "p=400,490;q=queue", "ipv6": "p=550,490;q=queue", "gtpUserX2": "p=640,490",
    "gtpUser": "p=1080,490", "trafficFlowFilter": "p=1300,490",
    "cellularNic": "p=400,690", "pppMEHostIf": "p=640,690", "pppIf": "p=1100,690", "x2ppp": "p=1270,690",
    "at": "p=850,190;b=1200,5,,,,1", "tn": "p=850,390;b=1200,5,,,,1", "nl": "p=850,590;b=1200,5,,,,1",
})

# --- UE --------------------------------------------------------------------------
ue = S / "nodes/Ue.ned"
layers(ue, 1240, "application transport network link", left=360)
swap(ue, "bgb=858,659", "bgb=1620,800")
move(ue, {
    "interfaceTable": "p=180,190;is=s", "mobility": "p=180,400;is=s", "pcapRecorder": "p=180,540,r,10",
    "ueCollector": "p=180,680;is=s", "app": "p=510,90,row,150",
    "udp": "p=510,290", "tcp": "p=1300,290", "sctp": "p=1500,290",
    "ipv4": "p=510,490;q=queue", "ipv6": "p=1300,490;q=queue",
    "cellularNic": "p=510,690", "lo": "p=760,690,row,150", "eth": "p=1500,690,row,150;q=txQueue",
    "encap": "p=1300,690",
    "at": "p=980,190;b=1240,5,,,,1", "tn": "p=980,390;b=1240,5,,,,1", "nl": "p=980,590;b=1240,5,,,,1",
})

# --- server, router and UPF -------------------------------------------------------
# All three build on INET's node base types, one file per layer.
nb = INET / "inet/node/base"
swap(nb / "NodeBase.ned", "bgb=1256,1125", "bgb=2270,990")
layers(nb / "LinkLayerNodeBase.ned", 2000, "link interface")
layers(nb / "NetworkLayerNodeBase.ned", 2000, "network")
layers(nb / "TransportLayerNodeBase.ned", 2000, "transport")
layers(nb / "ApplicationLayerNodeBase.ned", 2000, "application")
BUS = "b=2000,5,,,,1"
move(nb / "LinkLayerNodeBase.ned", {
    "cb": f"p=1250,650;{BUS}", "bl": f"p=1250,730;{BUS}", "li": f"p=1250,790;{BUS}",
    "ppp": "p=400,890,row,300;q=txQueue", "lo": "p=950,890,row,150",
})
move(nb / "NetworkLayerNodeBase.ned", {"ipv4": "p=400,490;q=queue", "nl": f"p=1250,590;{BUS}"})
move(nb / "TransportLayerNodeBase.ned", {
    "udp": "p=400,290", "tcp": "p=750,290", "sctp": "p=1000,290", "tn": f"p=1250,390;{BUS}",
})
# 15 sender apps side by side inside the application layer
move(nb / "ApplicationLayerNodeBase.ned", {"app": "p=320,85,row,130", "at": f"p=1250,190;{BUS}"})

upf = S / "nodes/Upf.ned"
layers(upf, 2000, "application transport")
swap(upf, "bgb=1348,1103", "bgb=2270,990")
move(upf, {
    "udp": "p=400,290", "gtp_user": "p=1600,90", "trafficFlowFilter": "p=2000,90", "pppIf": "p=1800,890",
    "at": f"p=1250,190;{BUS}", "tn": f"p=1250,390;{BUS}",
})

# --- the radio interface of the gNB and of the UE ----------------------------------
# INET moves modules without gates to y = 100, 200, ... in declaration order at start-up
# (NetworkInterface, last init stage) and keeps x, so those get matching positions here.
stack = S / "stack"
base = stack / "LteNicBase.ned"
swap(base, "bgb=704,443", "bgb=1000,760")
move(base, {
    "ip2nic": "p=450,80", "pdcpRrc": "p=450,220", "rlc": "p=450,360", "mac": "p=450,500", "phy": "p=450,650",
    "channelModel": "p=130,100", "packetFlowManager": "p=130,360",
})
move(stack / "LteNicEnb.ned", {
    "x2Manager": "p=850,360,row", "compManager": "p=650,500,row", "handoverManager": "p=650,360,row",
    "dualConnectivityManager": "p=650,220,row", "bgTrafficGenerator": "p=130,200,row",
})
move(stack / "LteNicEnbD2D.ned", {"d2dModeSelection": "p=130,300,row"})
swap(stack / "NRNicEnb.ned", '@display("bgb=694,443");', '@display("bgb=1000,760");' + texts([
    (400, 80, "e", "from / to IP"), (400, 220, "e", "PDCP: numbering"),
    (400, 360, "e", "RLC: one queue per UE"), (400, 500, "e", "MAC: scheduler, HARQ"),
    (400, 650, "e", "PHY: radio"),
], "note"))
swap(stack / "LteNicUeD2D.ned", "bgb=704,443", "bgb=1000,760")
move(stack / "LteNicUe.ned", {"dlFbGen": "p=130,200;is=s"})
nrue = stack / "NRNicUe.ned"
move(nrue, {
    "nrRlc": "p=680,360", "nrMac": "p=680,500", "nrPhy": "p=680,650", "nrChannelModel": "p=980,300",
    "nrDlFbGen": "p=980,400;is=s", "nrPacketFlowManager": "p=980,500",
})
swap(nrue, '@display("bgb=694,443");', '@display("bgb=1120,760");' + texts([
    (400, 360, "e", "LTE branch (not used)"), (730, 360, "w", "NR branch: RLC"),
    (730, 500, "w", "MAC: HARQ"),
], "note"))

print("redrawn NED files written to", OUT)
