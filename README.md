# Single-cell 5G NR downlink performance study

A system-level simulation of one 5G New Radio cell, built with OMNeT++ 6.1, INET 4.5.4 and
Simu5G 1.3.0 for the CENG645 Mobile Communication course project. It answers two questions:

1. **How does a 5G cell behave as more users share it?** Throughput, delay, packet loss,
   resource usage and fairness for 5, 15 and 30 users.
2. **Which downlink scheduler serves a loaded cell better?** Max C/I against Proportional Fair
   at 30 users.

Every number comes from 60 simulation runs, 10 random seeds per configuration, and every result
table and chart in this repository is regenerated from raw simulator output by one command.

![The network running in the OMNeT++ graphical runtime](figures/screenshots/qtenv_network.png)
<sub>The baseline network in Qtenv, 6.24 s into a run: the gNB at the centre of the 1 km × 1 km
coverage area with 15 moving UEs, the wired path from the application server on the left, and the
six interfering neighbour cells (`extCell`) around it.</sub>

## Contents

- [Results at a glance](#results-at-a-glance)
- [What is simulated](#what-is-simulated)
- [Background: resource blocks, CQI and scheduling](#background-resource-blocks-cqi-and-scheduling)
- [Experiments and method](#experiments-and-method)
- [Results in detail](#results-in-detail)
- [Metrics](#metrics)
- [Limits](#limits)
- [Reproducing the study](#reproducing-the-study)
- [Repository layout](#repository-layout)

## Results at a glance

Mean over 10 independent replications, with the 95 % confidence half-width. Every UE is offered
1 Mbit/s of constant-bit-rate downlink traffic.

| Scenario | Cell throughput (Mbit/s) | Edge-UE throughput (Mbit/s) | Mean delay (ms) | Packet loss (%) | RB utilisation (%) | Jain index |
|---|--:|--:|--:|--:|--:|--:|
| 5 UEs, Max C/I | 4.62&nbsp;±&nbsp;0.28 | 0.74 | 13.6&nbsp;±&nbsp;6.8 | 7.6&nbsp;±&nbsp;5.7 | 22.5 | 0.964 |
| 15 UEs, Max C/I (baseline) | 14.41&nbsp;±&nbsp;0.28 | 0.90 | 21.8&nbsp;±&nbsp;15.0 | 4.0&nbsp;±&nbsp;1.8 | 59.5 | 0.986 |
| 30 UEs, Max C/I | 26.10&nbsp;±&nbsp;1.27 | 0.69 | 953&nbsp;±&nbsp;228 | 14.1&nbsp;±&nbsp;4.5 | 81.7 | 0.930 |
| 30 UEs, Proportional Fair | 22.46&nbsp;±&nbsp;1.43 | 0.53 | 3063&nbsp;±&nbsp;526 | 27.6&nbsp;±&nbsp;5.4 | 75.4 | 0.896 |

- **Up to 15 UEs the cell delivers 92–96 % of the offered load.** At 30 UEs the offered
  30 Mbit/s exceeds what the cell can deliver; queues grow for the whole run, so the mean delay
  there reflects the run length rather than a steady state.
- **Resource-block usage follows link-level theory.** A capacity model built only from the
  CQI each UE reports predicts the simulated RB utilisation closely until the cell saturates.
- **Proportional Fair does worse than Max C/I here, including for edge users.** With a fixed
  demand per UE, the efficiency Max C/I gains on near users frees resource blocks for the far
  ones. Proportional Fair spends them on the least efficient links, the cell delivers 14 % less,
  and the larger backlog raises delay for everyone.
- **In overload, most of the loss is backlog.** At 30 UEs, 10 of the 14 % lost with Max C/I
  and 25 of the 28 % lost with Proportional Fair were packets still queued when the run ended.
  Proportional Fair actually drops fewer packets (2.6 % against 4.1 %).
- **At low load, loss is a coverage effect.** With 5 UEs the cell is mostly idle, yet UEs that
  wander towards the corners of the area fall below 0 dB SINR and lose packets.

## What is simulated

![End-to-end downlink path](figures/architecture.png)

The network follows the 5G standalone user plane from an application server on the internet to
the phones:

- **Server.** A standard host running one constant-bit-rate sender per UE: a 1250-byte UDP packet
  every 10 ms, so 1 Mbit/s per UE.
- **Router and UPF.** IPv4 routing over 10 Gbit/s Ethernet to the User Plane Function, the
  5G core node that tunnels each packet to the gNB over GTP-U. The wired side is never a
  bottleneck, so every effect measured comes from the radio interface.
- **gNB.** The base station: PDCP, RLC, MAC and PHY of the NR protocol stack, and the downlink
  scheduler, which decides every 0.5 ms slot which UE gets which resource blocks.
- **UEs.** 5, 15 or 30 phones that move across the 1000 m × 1000 m area at walking speed
  (random waypoint, 1.5 m/s). Each reports its channel quality (CQI) to the gNB, decodes its
  packets and records their delay.
- **Neighbour cells.** Six cells around the serving one, on the same carrier, each using a random
  half of the resource blocks. They carry no traffic of their own; they only add interference,
  so a UE near the edge of the area sees a weaker signal and stronger interference.

The same structure, inside the simulator (drawn by `make qtenv`):

| The gNB node | Its NR radio interface |
|---|---|
| ![gNB node internals in Qtenv](figures/screenshots/qtenv_gnb.png) | ![gNB cellular NIC internals in Qtenv](figures/screenshots/qtenv_gnb_nic.png) |
| Application, transport, network and link layers. GTP-U and the traffic flow filter connect the gNB to the 5G core; `cellularNic` is the radio side. | `ip2nic` hands packets to PDCP, then RLC, MAC (where the scheduler runs) and PHY, with the channel model that computes each UE's SINR. |

| Parameter | Value |
|---|---|
| Carrier | 3.5 GHz (band n78), numerology μ = 1: 30 kHz subcarriers, 0.5 ms slots |
| Bandwidth | 51 resource blocks, the NR allocation for a 20 MHz channel at 30 kHz |
| gNB | 40 dBm, at the centre of the area |
| UEs | 26 dBm (power class 2), random waypoint mobility at 1.5 m/s |
| Channel | 3GPP urban macro (UMa) path loss, non-line-of-sight, with log-normal shadowing and Jakes fading |
| Link adaptation | CQI feedback every 6 ms, target block error rate 1 %, error curves shifted by 5 dB |
| Interference | 6 first-tier neighbour cells, 40 dBm, 50 % random RB load |
| Traffic | CBR over UDP: 1250 B every 10 ms (1 Mbit/s) per UE |
| Scheduler | Max C/I, or Proportional Fair (α = 0.01) |
| Run length | 30 s, of which the first 5 s are warm-up and discarded |

The parameters are split by topic under [`simulation/params/`](simulation/params); the
experiments are defined in [`simulation/omnetpp.ini`](simulation/omnetpp.ini).

## Background: resource blocks, CQI and scheduling

**Resource blocks.** NR divides the carrier into resource blocks (RBs) of 12 subcarriers. With
30 kHz subcarriers one RB is 360 kHz wide, and a 20 MHz channel holds 51 of them. Time is cut
into 0.5 ms slots of 14 OFDM symbols, so the gNB hands out 51 RBs, 2000 times a second.

**CQI and link adaptation.** Each UE measures its signal-to-interference-plus-noise ratio (SINR)
and reports it as a channel quality indicator from 1 to 15. The gNB picks the modulation and
coding for that UE from the CQI: a UE near the gNB at CQI 15 carries 5.55 bit per resource
element, a UE at the edge at CQI 4 carries 0.60. The same 1 Mbit/s therefore costs an edge UE
about nine times as many resource blocks as a centre UE.

**Scheduling.** In every slot the gNB ranks the UEs that have data waiting and gives resource
blocks to the best-ranked first:

- **Max C/I** ranks by the rate a UE could achieve on one RB right now. It maximises cell
  throughput, and in a full-buffer cell it starves users with poor channels.
- **Proportional Fair** ranks by that achievable rate divided by the rate the UE has received on
  average. A UE that has been served little rises in the ranking, which normally trades some
  cell throughput for fairness. The average is an exponential moving average with α = 0.01,
  a memory of about 100 slots (50 ms).

## Experiments and method

| Experiment | Configuration | Runs |
|---|---|--:|
| Baseline | 15 UEs, Max C/I | 10 |
| V1, user load | 5, 15 and 30 UEs, Max C/I | 30 |
| V2-B, scheduler | 30 UEs, Max C/I and Proportional Fair | 20 |

![From configuration to figures](figures/pipeline.png)

- **Replications.** Each configuration runs 10 times with independent random-number seeds
  (seed sets 0 to 9): UE start positions, movement, shadowing and fading all change between
  replications. Results are reported as the mean with a Student-t 95 % confidence interval.
- **Reproducibility.** Two configurations appear twice (baseline and V1 at 15 UEs; V1 and V2-B
  Max C/I at 30 UEs) and produce identical results run for run, so every run is exactly
  reproducible from its seed.
- **Warm-up.** The first 5 s of every run are discarded. Traffic starts at 0.5 s, which leaves
  time for the queues and the CQI reports to settle. In the recorded window the cell throughput
  shows no start-up trend (left figure below).
- **Number of replications.** With 10 replications, the 95 % confidence half-width of the cell
  throughput is 1.9 % of the mean at 15 UEs, 4.8 % at 30 UEs and 6.1 % at 5 UEs (right figure
  below). At 15 UEs the interval stays below 3 % from the fourth replication on; the noisier
  5-UE case is the one that needs all ten.

| Warm-up check | Confidence interval against replications |
|---|---|
| ![Cell throughput over time](figures/warmup.png) | ![CI half-width against replications](figures/ci_convergence.png) |

## Results in detail

### Baseline: 15 UEs

![SINR, CQI and throughput against distance](figures/baseline_radio.png)

Radio quality falls steadily with distance from the gNB: the mean SINR drops from 63 dB for a UE
16 m away to about −3 dB near the corners of the area, and the reported CQI from 15 to
about 3.5. The CQI spread at a given distance comes from shadowing and from the interfering
cells. Every UE within 300 m of the gNB receives at least 95 % of its 1 Mbit/s; beyond 300 m,
22 % of UEs fall short of that. Centre UEs see 3.8 ms mean delay and no loss, edge UEs 29 ms and 10 % loss.

### V1: increasing the number of users

![Cell performance against the number of users](figures/v1_user_load.png)

- **(a) Cell throughput** grows with the number of UEs until the cell saturates: 4.6, 14.4 and
  26.1 Mbit/s for 5, 15 and 30 UEs, against 5, 15 and 30 Mbit/s offered.
- **(b) Per-UE throughput.** The nearest third of the UEs always get their full rate. The
  farthest third drop from 0.90 Mbit/s at 15 UEs to 0.69 at 30.
- **(c) Delay** stays in the tens of milliseconds while the cell has spare capacity and jumps to
  about one second at 30 UEs. In overload the queues never drain, so this value grows with the
  length of the run.
- **(d) Loss and RB utilisation.** Utilisation rises from 22 % to 60 % to 82 %. Loss is lowest at
  15 UEs: with only 5 UEs the edge third is a single UE, and when it wanders into poor coverage,
  loss there is high and varies widely between runs. At 30 UEs, 10 of the 14 % are packets
  still queued when the run ends; the share dropped on the way, 4.1 %, is about the same as
  at 15 UEs.

**Checking against theory.** If a UE with mean CQI *c* has spectral efficiency η(*c*) from the
3GPP CQI table (TS 38.214, Table 5.2.2.1-2), carrying its demand *D* needs
*D* / (η(*c*) · 12 · 14 · 2000) resource blocks per slot. Summing this over the UEs of a run and
dividing by 51 predicts the RB utilisation without running the scheduler at all.

<img src="figures/v1_capacity_check.png" alt="Predicted against simulated RB utilisation" width="420">

Below saturation the points follow the diagonal, on average a few percentage points above it:
the simulation also spends resource blocks on retransmissions, which the model leaves out. At
30 UEs the model predicts 77–100 % of the carrier, while the simulated utilisation levels off near
82 %: the cell is saturated, and the excess demand turns into queueing delay and loss instead of
more RB usage.

### V2-B: Max C/I against Proportional Fair at 30 UEs

![Max C/I against Proportional Fair](figures/v2b_scheduler.png)

Proportional Fair is behind on almost every metric: 14 % less cell throughput (22.5 against
26.1 Mbit/s), lower edge-UE throughput (0.53 against 0.69 Mbit/s), a lower Jain index (0.90
against 0.93), three times the delay and twice the loss. Panel (e) splits the loss:
Proportional Fair drops fewer packets (2.6 % against 4.1 %) but leaves far more still queued
at the end of the run (25.0 % against 10.0 %). Its extra loss is backlog, the same effect as
its longer delay.

Both schedulers run with the same seeds, so the UEs start and move identically under both and the
comparison can be made seed by seed ([`results/v2b_paired.csv`](results/v2b_paired.csv)).
Proportional Fair is behind on cell throughput, edge-UE throughput, Jain index and satisfied UEs
in all ten seeds, and every difference above, the fewer dropped packets included, is larger than
its paired 95 % confidence interval.

![Per-UE throughput against distance for both schedulers](figures/v2b_distance.png)
<sub>Every UE of every run. Values above 1 Mbit/s come from UEs that drain a backlog built up during
the warm-up.</sub>

The reason is the traffic. Proportional Fair is designed for full-buffer users who would take
any capacity offered; here every UE wants exactly 1 Mbit/s. Max C/I serves the near UEs first,
and since they need few resource blocks for their 1 Mbit/s, their queues empty quickly and the
remaining blocks go to the far UEs anyway. Proportional Fair moves blocks towards the far UEs,
whose links carry up to nine times fewer bits per block. The cell then delivers less in total,
the backlog grows, and the damage spreads: centre-UE delay rises from 78 ms to 830 ms and
centre-UE loss from 0.3 % to 4 %, nearly all of it still queued at the end. With finite
demand per user, the more efficient scheduler turns out to be the fairer one as well.

![Transmissions during a run](figures/screenshots/qtenv_transmission.png)

<sub>A moment of a run in Qtenv: a CBR packet on its way from the server, and downlink air frames
and HARQ feedback between the gNB and several UEs.</sub>

## Metrics

All metrics use the window from the end of the warm-up to the end of the run.

- **Throughput**: application bytes received in the window over its length, per UE and summed
  over the cell.
- **Delay**: mean one-way delay from the server application to the UE application.
- **Packet loss**: share of packets sent in the window that never arrive. Packets sent in the last
  second are excluded, because they may still be in flight when the run ends. Delivery to a UE
  is in order, so the loss splits in two: a missing packet sent before the last delivered one
  was dropped on the way, and one sent after it was still queued when the run stopped.
- **RB utilisation**: mean allocated downlink resource blocks per slot over the 51 of the carrier.
- **Centre and edge UEs**: the nearest and the farthest third of the UEs in each run, by mean
  distance to the gNB.
- **Jain fairness index** of the per-UE throughputs, from 1/N (one UE gets everything) to 1 (all
  equal), and the share of UEs that receive at least 95 % of their demand.

Each value is computed per run and then averaged over the replications.

## Limits

- **Run length.** At 30 UEs the queues grow until the run ends, so the delay and the queued loss
  depend on the 30 s duration. They show that the cell is overloaded, not a steady-state value.
- **Neighbour cells.** They are modelled as interference with a fixed 50 % load, not as full cells
  with their own users.
- **Error model.** The NR block error rate is approximated by shifted LTE curves.
- **Traffic.** The scheduler comparison holds for a fixed demand of 1 Mbit/s per UE. Users who
  take any capacity offered could favour Proportional Fair.

## Reproducing the study

Requirements: Linux (tested on Ubuntu 22.04), OMNeT++ 6.1, INET 4.5.4 and Simu5G 1.3.0 built and on
the `PATH` (each framework's `setenv`), and Python 3.10 or later.

```bash
pip install -e "analysis[dev]"   # numpy, pandas, scipy, matplotlib; pytest and ruff for development
make smoke                       # 2-second run to check the installation
make simulate                    # all 60 runs in parallel (JOBS=n to limit); about an hour on a laptop
make analyze                     # KPI tables in results/ and figures in figures/
make test lint                   # unit tests and style checks of the analysis code
```

Raw simulation output (about 500 MB) is written to `simulation/results/` and is not part of the
repository.

To watch a run in the graphical runtime:

```bash
make qtenv                             # the baseline, run 0
./simulation/qtenv.sh V2B_Scheduler 10 # any configuration and run number
```

This also redraws the inside of the gNB, UEs, UPF, server and router with more space between the
modules, as in the pictures above. `redraw_nodes.py` makes the redrawn copies of the INET and
Simu5G NED files in `build/`; only positions, sizes and labels change, and a baseline run gives
identical results with both sets. The project also opens in the OMNeT++ IDE next to `inet` and
`simu5G`: the `Baseline` launch configuration shows the same network, with the frameworks'
original drawings inside the nodes.

## Repository layout

```
simulation/           OMNeT++ project
  SingleCellNR.ned    network: gNB, UPF, router, server, UEs, interfering cells
  omnetpp.ini         experiments and run control
  params/             scenario parameters by topic (radio, channel, interference, topology, traffic, recording)
  run.sh              parallel batch runner
  qtenv.sh            opens a run in the graphical runtime
  redraw_nodes.py     clearer drawings of the node internals for qtenv.sh
analysis/             Python package `ceng645`
  ceng645/            result export, KPIs, statistics, CQI capacity model, figures and diagrams
  tests/              unit tests
results/              KPI tables (CSV): per UE, per run, summary, time series, CI convergence,
                      V2-B paired comparison
figures/              figures as PDF and PNG; screenshots/ from the graphical runtime
```

## Licence

Released under the GNU Lesser General Public License v3.0, the licence of INET and Simu5G. See
[LICENSE](LICENSE).
