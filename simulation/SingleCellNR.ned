//
// Single-cell 5G NR standalone network.
//
//   server <-> router <-> UPF <-> gNB ~~~ ue[0 .. numUe-1]
//
// The six extCell modules are the first tier of neighbour cells. They carry no
// traffic of their own and only add downlink inter-cell interference.
//
package ceng645;

import inet.networklayer.configurator.ipv4.Ipv4NetworkConfigurator;
import inet.node.ethernet.Eth10G;
import inet.node.inet.Router;
import inet.node.inet.StandardHost;
import simu5g.common.binder.Binder;
import simu5g.common.carrierAggregation.CarrierAggregation;
import simu5g.nodes.ExtCell;
import simu5g.nodes.NR.NRUe;
import simu5g.nodes.NR.gNodeB;
import simu5g.nodes.Upf;
import simu5g.world.radio.LteChannelControl;

network SingleCellNR
{
    parameters:
        int numUe = default(15);
        int numExtCells = default(6);
        @display("bgb=1000,1000;bgg=100,1,grey95");

    submodules:
        // Simulation-wide helpers
        channelControl: LteChannelControl {
            @display("p=150,50;is=s");
        }
        configurator: Ipv4NetworkConfigurator {
            @display("p=150,130;is=s");
        }
        binder: Binder {
            @display("p=150,210;is=s");
        }
        carrierAggregation: CarrierAggregation {
            @display("p=150,290;is=s");
        }

        // Wired side: remote application server and 5G core user plane
        server: StandardHost {
            @display("p=120,500;i=device/server");
        }
        router: Router {
            @display("p=230,500;i=device/smallrouter");
        }
        upf: Upf {
            @display("p=340,500");
        }

        // Radio access network
        gnb: gNodeB {
            @display("p=500,500;is=vl");
        }
        ue[numUe]: NRUe {
            @display("p=600,600");
        }
        extCell[numExtCells]: ExtCell {
            @display("p=840,60;is=s");
        }

    connections:
        server.pppg++ <--> Eth10G <--> router.pppg++;
        router.pppg++ <--> Eth10G <--> upf.filterGate;
        upf.pppg++ <--> Eth10G <--> gnb.ppp;
}
